class AppStore {
  constructor() {
    this.state = {
      userInfo: null,
      token: null
    };
  }

  setUserInfo(userInfo) {
    this.state.userInfo = userInfo;
    wx.setStorageSync('userInfo', userInfo);
  }

  getUserInfo() {
    if (!this.state.userInfo) {
      this.state.userInfo = wx.getStorageSync('userInfo');
    }
    return this.state.userInfo;
  }

  setToken(token) {
    this.state.token = token;
    wx.setStorageSync('token', token);
  }

  getToken() {
    if (!this.state.token) {
      this.state.token = wx.getStorageSync('token');
    }
    return this.state.token;
  }
}

module.exports = new AppStore();
