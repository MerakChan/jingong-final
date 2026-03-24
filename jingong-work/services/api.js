const BASE_URL = 'http://127.0.0.1:8000';

const request = (options) => {
  return new Promise((resolve, reject) => {
    wx.request({
      url: `${BASE_URL}${options.url}`,
      method: options.method || 'GET',
      data: options.data || {},
      header: {
        'Content-Type': 'application/json',
        ...(options.header || {})
      },
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.data);
        } else {
          reject(new Error(`\u8bf7\u6c42\u5931\u8d25\uff1a${res.statusCode}`));
        }
      },
      fail: (err) => reject(new Error((err && err.errMsg) || '\u7f51\u7edc\u8bf7\u6c42\u5931\u8d25'))
    });
  });
};

const get = (url, params = {}, header = {}) => request({ url, method: 'GET', data: params, header });
const post = (url, data = {}, header = {}) => request({ url, method: 'POST', data, header });

const requestBiz = (options) => request(options).then((body) => {
  const code = Number(body && body.code);
  if (code === 0 || code === 200) {
    return body.data;
  }
  throw new Error((body && body.message) || '\u8bf7\u6c42\u5931\u8d25');
});

const api = {
  getCrawlerConfig() {
    return requestBiz({ url: '/api/crawler/config', method: 'GET' });
  },

  saveCrawlerConfig(payload) {
    return requestBiz({ url: '/api/crawler/config', method: 'POST', data: payload });
  },

  runCrawler() {
    return requestBiz({ url: '/api/crawler/run', method: 'POST' });
  },

  stopCrawlerScheduler() {
    return requestBiz({ url: '/api/crawler/scheduler/stop', method: 'POST' });
  },

  getCrawlerStatus() {
    return requestBiz({ url: '/api/crawler/status', method: 'GET' });
  },

  getCrawlerDetail() {
    return requestBiz({ url: '/api/crawler/detail', method: 'GET' });
  },

  getCrawlerSources() {
    return requestBiz({ url: '/api/crawler/sources', method: 'GET' });
  },

  getDashboardOverview() {
    return requestBiz({ url: '/api/dashboard/overview', method: 'GET' });
  },

  getProcessingOverview() {
    return requestBiz({ url: '/api/dashboard/processing', method: 'GET' });
  },

  getCompetitorList(params = {}) {
    return requestBiz({ url: '/api/competitor/list', method: 'GET', data: params });
  },

  getMarketNews() {
    return requestBiz({ url: '/api/competitor/news', method: 'GET' });
  },

  getOpinionAnalysis(params = {}) {
    return requestBiz({ url: '/api/opinion/analyze', method: 'GET', data: params });
  },

  getReportSummary() {
    return requestBiz({ url: '/api/report/summary', method: 'GET' });
  },

  generateReport(reportType = 'daily') {
    return requestBiz({ url: '/api/report/generate', method: 'POST', data: { reportType } });
  },

  getLatestReport(reportType = '') {
    return requestBiz({ url: '/api/report/latest', method: 'GET', data: { reportType } });
  },

  getReportList(limit = 10) {
    return requestBiz({ url: '/api/report/list', method: 'GET', data: { limit } });
  },

  getReportDetail(reportId) {
    return requestBiz({ url: `/api/report/${reportId}`, method: 'GET' });
  },

  getCurrentAlerts() {
    return requestBiz({ url: '/api/alert/current', method: 'GET' });
  },

  getAlertHistory(limit = 20) {
    return requestBiz({ url: '/api/alert/history', method: 'GET', data: { limit } });
  }
};

const handleError = (error) => {
  const message = (error && (error.message || error.errMsg)) || '\u8bf7\u6c42\u5931\u8d25';
  wx.showToast({ title: message, icon: 'none', duration: 1800 });
};

module.exports = { request, get, post, api, handleError };
