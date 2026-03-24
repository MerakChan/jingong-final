// Dashboard椤甸潰鏁版嵁鏈嶅姟
const ApiService = require('../utils/api.js');

class DashboardService {
  async getDashboardData() {
    try {
      const response = await ApiService.get('/dashboard/data');
      return response.data;
    } catch (error) {
      console.error('鑾峰彇Dashboard鏁版嵁澶辫触:', error);
      throw error;
    }
  }

  async getRealTimeData() {
    try {
      const response = await ApiService.get('/dashboard/realtime');
      return response.data;
    } catch (error) {
      console.error('鑾峰彇瀹炴椂鏁版嵁澶辫触:', error);
      throw error;
    }
  }
}

module.exports = new DashboardService();