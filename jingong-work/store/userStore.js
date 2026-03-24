const { observable, action } = require('mobx-miniprogram');

const userStore = observable({
  userInfo: {
    id: 1,
    name: 'Admin',
    avatar: '/images/avatar.png',
    role: 'admin'
  },

  get isAdmin() {
    return this.userInfo.role === 'admin';
  },

  setUserInfo: action(function setUserInfo(userInfo) {
    this.userInfo = { ...this.userInfo, ...userInfo };
  }),

  logout: action(function logout() {
    this.userInfo = {
      id: 0,
      name: '',
      avatar: '',
      role: ''
    };
  })
});

module.exports = userStore;
