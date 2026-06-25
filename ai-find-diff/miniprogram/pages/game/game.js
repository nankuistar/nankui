const api = require('../../utils/api')

Page({
  data: {
    level: 1,
    time: 15,
    textA: '',
    textB: '',
    diffIndex: -1,
    diffA: '',
    diffB: '',
    charsA: [],
    charsB: [],
    streak: 0,
    streakIcons: [],
    showToast: false,
    toastText: '',
    flashRed: false,
    isProcessing: false
  },

  timer: null,

  onLoad(options) {
    if (options.level) {
      this.setData({ level: parseInt(options.level) })
    }
    this.loadQuestion()
  },

  loadQuestion() {
    api.getQuestion(this.data.level).then(res => {
      const { textA, textB, diffIndex, diffA, diffB } = res
      const charsA = textA.split('').map((char, index) => ({
        char,
        index,
        isDiff: false
      }))
      const charsB = textB.split('').map((char, index) => ({
        char,
        index,
        isDiff: false
      }))

      this.setData({
        textA,
        textB,
        diffIndex,
        diffA: diffA || textA[diffIndex],
        diffB: diffB || textB[diffIndex],
        charsA,
        charsB,
        time: this.getTimeForLevel(),
        isProcessing: false
      })
      this.startTimer()
    }).catch(err => {
      console.error('获取题目失败:', err)
      this.showToastMessage('获取题目失败，请重试')
    })
  },

  getTimeForLevel() {
    const level = this.data.level
    if (level <= 5) return 15
    if (level <= 10) return 12
    if (level <= 20) return 10
    return 8
  },

  startTimer() {
    if (this.timer) clearInterval(this.timer)
    this.timer = setInterval(() => {
      if (this.data.time <= 0) {
        clearInterval(this.timer)
        this.gameOver()
        return
      }
      this.setData({ time: this.data.time - 1 })
    }, 1000)
  },

  onCharTap(e) {
    if (this.data.isProcessing) return
    
    const { index } = e.currentTarget.dataset
    const clickedIndex = parseInt(index)

    if (clickedIndex === this.data.diffIndex) {
      this.onCorrect()
    } else {
      this.onWrong()
    }
  },

  onCorrect() {
    this.data.isProcessing = true
    clearInterval(this.timer)

    const streak = this.data.streak + 1
    const streakIcons = []
    for (let i = 0; i < streak && i < 10; i++) {
      streakIcons.push('🔥')
    }

    this.setData({ streak, streakIcons })
    this.showToastMessage('✅ 正确!')

    const charsA = this.data.charsA.map((item, i) => ({
      ...item,
      isDiff: i === this.data.diffIndex
    }))
    const charsB = this.data.charsB.map((item, i) => ({
      ...item,
      isDiff: i === this.data.diffIndex
    }))
    this.setData({ charsA, charsB })

    setTimeout(() => {
      const nextLevel = this.data.level + 1
      const bestLevel = wx.getStorageSync('bestLevel') || 0
      if (nextLevel > bestLevel) {
        wx.setStorageSync('bestLevel', nextLevel)
      }
      this.setData({ level: nextLevel })
      this.loadQuestion()
    }, 800)
  },

  onWrong() {
    const newTime = Math.max(0, this.data.time - 3)
    this.setData({ 
      time: newTime,
      streak: 0,
      streakIcons: [],
      flashRed: true
    })
    this.showToastMessage('❌ 再找找')

    setTimeout(() => {
      this.setData({ flashRed: false })
    }, 300)

    if (newTime <= 0) {
      clearInterval(this.timer)
      this.gameOver()
    }
  },

  showToastMessage(text) {
    this.setData({ showToast: true, toastText: text })
    setTimeout(() => {
      this.setData({ showToast: false })
    }, 1000)
  },

  gameOver() {
    const { level, streak, diffA, diffB } = this.data
    wx.redirectTo({
      url: `/pages/result/result?level=${level}&streak=${streak}&diffA=${diffA}&diffB=${diffB}`
    })
  },

  onUnload() {
    if (this.timer) clearInterval(this.timer)
  }
})