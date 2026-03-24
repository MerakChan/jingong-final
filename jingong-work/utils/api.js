class ApiService {
  constructor() {
    this.baseUrl = 'https://api.example.com';
  }

  request(options) {
    return new Promise((resolve, reject) => {
      wx.request({
        url: this.baseUrl + options.url,
        method: options.method || 'GET',
        data: options.data || {},
        header: options.header || {},
        success: resolve,
        fail: reject
      });
    });
  }

  get(url, data) {
    return this.request({ url, data });
  }

  post(url, data) {
    return this.request({ url, method: 'POST', data });
  }
}

module.exports = new ApiService();
