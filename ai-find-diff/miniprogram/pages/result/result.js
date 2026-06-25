Page({
  data: {
    level: 0,
    isNewRecord: false,
    diffA: '',
    diffB: ''
  },

  onLoad(options) {
    const level = parseInt(options.level) || 0
    const diffA = options.diffA || ''
    const diffB = options.diffB || ''
    const bestLevel = wx.getStorageSync('bestLevel') || 0
    const isNewRecord = level > bestLevel

    if (isNewRecord) {
      wx.setStorageSync('bestLevel', level)
    }

    this.setData({
      level,
      isNewRecord,
      diffA,
      diffB
    })
  },

  replay() {
    wx.redirectTo({ url: '/pages/game/game' })
  },

  goHome() {
    wx.navigateBack({ delta: 2 })
  },

  onShareAppMessage() {
    return {
      title: `我在AI找茬闯到了第${this.data.level}关，你能超过我吗？`,
      path: '/pages/index/index'
    }
  }
})