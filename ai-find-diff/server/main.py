"""
AI 找茬 - 后端 API 服务
提供题目生成接口
"""

import json
import random
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="AI Find Diff API")

# 允许跨域（微信小程序需要）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
#  配置
# ============================================================

API_KEY = os.getenv("MIMO_API_KEY")
API_BASE = os.getenv("MIMO_API_BASE", "https://api.minimax.chat")
MODEL = os.getenv("MIMO_MODEL", "mimo-v2.5")

# ============================================================
#  请求/响应模型
# ============================================================

class GenerateRequest(BaseModel):
    level: int  # 当前关卡数，从 1 开始

class GenerateResponse(BaseModel):
    textA: str        # 第一段文本
    textB: str        # 第二段文本（仅一个字符不同）
    diffIndex: int    # 不同字符的位置（从 0 开始）
    diffA: str        # textA 中该位置的字符
    diffB: str        # textB 中该位置的字符

# ============================================================
#  根据关卡确定难度参数
# ============================================================

def get_params_by_level(level: int) -> dict:
    if level <= 5:
        return {
            "length": "15-25字",
            "difficulty": "差异明显。用完全不同的名词替换，例如'苹果'变'西瓜'、'学校'变'医院'。替换后句子仍然通顺。",
            "base_time": 10,
            "penalty": 3
        }
    elif level <= 15:
        return {
            "length": "30-60字",
            "difficulty": "差异稍隐蔽。用近义词替换，例如'美丽'变'漂亮'、'快速'变'迅速'。需要仔细阅读才能发现。",
            "base_time": 8,
            "penalty": 3
        }
    elif level <= 30:
        return {
            "length": "80-150字",
            "difficulty": "差异很隐蔽。用形近字或同音字替换，例如'在'变'再'、'的'变'地'。极易被忽略。",
            "base_time": 6,
            "penalty": 3
        }
    elif level <= 50:
        return {
            "length": "200-350字",
            "difficulty": "差异极隐蔽。替换不影响语法的虚词或修饰词，例如'缓缓'变'慢慢'、'非常'变'十分'。需要逐字对比才能发现。",
            "base_time": 5,
            "penalty": 3
        }
    else:
        return {
            "length": "400-500字",
            "difficulty": "地狱难度。只替换'的/地/得'之间的差别，或者替换一个不影响理解的助词。",
            "base_time": 4,
            "penalty": 3
        }

# ============================================================
#  核心：调用 LLM 生成题目
# ============================================================

PROMPT_TEMPLATE = """
你是一个中文文字游戏题目生成器。请生成一对中文文本用于"大家来找茬"游戏。

【硬性规则 - 违反任何一条都会导致题目作废】
1. 两段文本长度必须完全相同（逐字计数，包括标点）
2. 有且仅有一个汉字不同（不是标点，是汉字）
3. 不同的汉字不在文本的最开头3个字和最末尾3个字内
4. 文本内容自然流畅，像一个正常人说的话或一段正常文章
5. 主题随机变化：日常生活、科普知识、文学描写、新闻片段、幽默段子等

【难度要求】
文本长度：{length}
隐蔽程度：{difficulty}

【输出格式 - 极度重要】
只返回以下 JSON，不要任何解释、不要 markdown 代码块、不要多余文字：

{{"textA":"完整的文本A","textB":"完整的文本B","diffIndex":{diff_example},"diffA":"X","diffB":"Y"}}

其中 diffIndex 是不同汉字的索引位置（从0开始计数）。
"""

async def generate_level(level: int) -> dict:
    """调用 LLM 生成一道题目"""
    
    params = get_params_by_level(level)
    
    prompt = PROMPT_TEMPLATE.format(
        length=params["length"],
        difficulty=params["difficulty"],
        diff_example=random.randint(5, 15)  # 随机示例避免 LLM 总把 diff 放在同一位置
    )
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{API_BASE}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": "你是一个精确的文字游戏题目生成器。你只返回 JSON，绝不返回其他内容。"},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.9,
                "max_tokens": 2000
            }
        )
        
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail=f"LLM API 错误: {response.text}")
        
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        # 尝试解析 JSON（处理 LLM 可能包裹 markdown 的情况）
        return parse_llm_json(content)

def parse_llm_json(raw: str) -> dict:
    """从 LLM 返回中提取 JSON"""
    # 去掉可能的 markdown 代码块标记
    raw = raw.strip()
    if raw.startswith("```"):
        # 找到第一个换行后的内容
        lines = raw.split("\n")
        raw = "\n".join(lines[1:]) if len(lines) > 1 else raw
        if raw.endswith("```"):
            raw = raw[:-3]
    
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        # 尝试用正则提取 JSON 对象
        import re
        match = re.search(r'\{[^{}]*"textA"[^{}]*\}', raw, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            raise HTTPException(status_code=500, detail=f"无法解析 LLM 返回: {raw[:200]}")
    
    # 验证必需字段
    required = ["textA", "textB", "diffIndex", "diffA", "diffB"]
    for field in required:
        if field not in result:
            raise HTTPException(status_code=500, detail=f"LLM 返回缺少字段: {field}")
    
    # 验证 diffIndex 有效性
    if result["diffIndex"] < 0 or result["diffIndex"] >= len(result["textA"]):
        raise HTTPException(status_code=500, detail="diffIndex 超出文本范围")
    
    # 验证确实只有一个字符不同
    a, b = result["textA"], result["textB"]
    if len(a) != len(b):
        raise HTTPException(status_code=500, detail="两段文本长度不一致")
    
    diff_count = sum(1 for i in range(len(a)) if a[i] != b[i])
    if diff_count != 1:
        raise HTTPException(status_code=500, detail=f"不同字符数不是1而是{diff_count}")
    
    return result

# ============================================================
#  API 路由
# ============================================================

@app.post("/api/generate", response_model=GenerateResponse)
async def create_level(req: GenerateRequest):
    """生成一道题目"""
    result = await generate_level(req.level)
    return GenerateResponse(
        textA=result["textA"],
        textB=result["textB"],
        diffIndex=result["diffIndex"],
        diffA=result["diffA"],
        diffB=result["diffB"]
    )

@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok"}

# ============================================================
#  启动
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)