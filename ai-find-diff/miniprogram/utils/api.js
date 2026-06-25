const BASE_URL = 'http://localhost:8000'

module.exports = {
  getQuestion(level = 1) {
    return new Promise((resolve, reject) => {
      wx.request({
        url: `${BASE_URL}/api/generate`,
        method: 'POST',
        data: { level },
        header: {
          'Content-Type': 'application/json'
        },
        success: res => resolve(res.data),
        fail: err => reject(err)
      })
    })
  }
}