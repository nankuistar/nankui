Page({
  data: {
    bestLevel: 0,
    showModal: false,
    modalTitle: '',
    modalContent: ''
  },

  onLoad() {
    this.loadBestLevel()
  },

  onShow() {
    this.loadBestLevel()
  },

  loadBestLevel() {
    const bestLevel = wx.getStorageSync('bestLevel') || 0
    this.setData({ bestLevel })
  },

  startGame() {
    wx.navigateTo({
      url: '/pages/game/game'
    })
  },

  showRank() {
    this.setData({
      showModal: true,
      modalTitle: '排行榜',
      modalContent: '排行榜功能开发中，敬请期待...'
    })
  },

  showRules() {
    this.setData({
      showModal: true,
      modalTitle: '游戏规则',
      modalContent: '1. 两段文字只有一个字不同\n2. 找到不同的字并点击它\n3. 答对进入下一关\n4. 答错游戏结束\n5. 每关有时间限制\n6. 关数越高，难度越大'
    })
  },

  hideModal() {
    this.setData({ showModal: false })
  }
})