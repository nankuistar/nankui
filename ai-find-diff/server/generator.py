import random
import httpx
import json
import os
from dotenv import load_dotenv

load_dotenv()

class QuestionGenerator:
    def __init__(self):
        self.question_count = 0
        self.api_key = os.getenv("MINIMAX_API_KEY", "")
        self.api_base = os.getenv("MINIMAX_API_BASE", "https://api.minimax.chat")
        self.model = os.getenv("MINIMAX_MODEL", "minimax-text-01")
        
        self.fallback_pool = [
            {
                "textA": "小明去超市买了苹果、香蕉和橙子，然后回家做了水果沙拉。",
                "textB": "小明去超市买了苹果、西瓜和橙子，然后回家做了水果沙拉。",
                "diffIndex": 10,
                "diffA": "香",
                "diffB": "西",
                "explanation": "水果不同：香蕉→西瓜"
            },
            {
                "textA": "今天天气真好，我们一起去公园散步吧。",
                "textB": "今天天气真好，我们一起去花园散步吧。",
                "diffIndex": 13,
                "diffA": "公",
                "diffB": "花",
                "explanation": "地点不同：公园→花园"
            },
            {
                "textA": "他每天早上都会喝一杯热牛奶。",
                "textB": "他每天早上都会喝一杯热咖啡。",
                "diffIndex": 13,
                "diffA": "牛",
                "diffB": "咖",
                "explanation": "饮品不同：牛奶→咖啡"
            }
        ]

    def get_length_by_level(self, level):
        if level <= 3:
            return "15-20"
        elif level <= 6:
            return "20-30"
        elif level <= 10:
            return "30-40"
        else:
            return "40-50"

    def get_difficulty_by_level(self, level):
        if level <= 3:
            return "简单（明显的常用字替换）"
        elif level <= 6:
            return "中等（相似含义的词替换）"
        elif level <= 10:
            return "困难（同音字或形近字替换）"
        else:
            return "极难（需要仔细辨认的细微差别）"

    def build_prompt(self, level):
        text_length = self.get_length_by_level(level)
        difficulty = self.get_difficulty_by_level(level)
        
        return f"""你是一个中文文字游戏出题专家。请生成一道"找不同"题目。

要求：
- 生成两段中文文本，长度约 {text_length} 字
- 两段文本只有一个字符不同
- 难度：{difficulty}
- 内容要自然通顺，像日常对话或叙述

请严格按照以下JSON格式返回，不要有任何其他内容：
{{
  "textA": "第一段完整文本",
  "textB": "第二段完整文本",
  "diffIndex": 不同字符在文本中的位置（从0开始计数）,
  "diffA": "textA中该位置的字符",
  "diffB": "textB中该位置的字符",
  "explanation": "简要说明差别"
}}"""

    async def call_llm(self, prompt):
        if not self.api_key:
            return None
            
        try:
            url = f"{self.api_base}/v1/text/chatcompletion_v2"
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": "你是一个专业的中文文字游戏出题助手。请严格按照JSON格式返回结果。"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.8
                    }
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                if json_start != -1 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    return json.loads(json_str)
                return json.loads(content)
        except Exception as e:
            print(f"LLM调用失败: {e}")
            return None

    def validate_question(self, question):
        required_keys = ["textA", "textB", "diffIndex", "diffA", "diffB"]
        if not all(key in question for key in required_keys):
            return False
        
        diff_index = question["diffIndex"]
        if diff_index < 0 or diff_index >= len(question["textA"]):
            return False
        if diff_index >= len(question["textB"]):
            return False
        if question["textA"][diff_index] != question["diffA"]:
            return False
        if question["textB"][diff_index] != question["diffB"]:
            return False
        if question["diffA"] == question["diffB"]:
            return False
            
        return True

    def generate(self, level=1):
        self.question_count += 1
        return random.choice(self.fallback_pool)

    async def generate_async(self, level=1):
        self.question_count += 1
        
        prompt = self.build_prompt(level)
        llm_result = await self.call_llm(prompt)
        
        if llm_result and self.validate_question(llm_result):
            llm_result["id"] = self.question_count
            llm_result["level"] = level
            return llm_result
        
        fallback = random.choice(self.fallback_pool)
        fallback["id"] = self.question_count
        fallback["level"] = level
        return fallback