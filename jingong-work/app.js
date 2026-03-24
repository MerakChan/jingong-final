// app.js
App({
  onLaunch() {
    // 灞曠ず鏈湴瀛樺偍鑳藉姏
    const logs = wx.getStorageSync('logs') || []
    logs.unshift(Date.now())
    wx.setStorageSync('logs', logs)

    // 鐧诲綍
    wx.login({
      success: res => {
        // 鍙戦€?res.code 鍒板悗鍙版崲鍙?openId, sessionKey, unionId
      }
    })
  },
  globalData: {
    userInfo: null
  }
})
