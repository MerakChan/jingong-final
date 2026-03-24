const { observable, action } = require('mobx-miniprogram');

const dataStore = observable({
  metrics: {
    totalVisitors: 12345,
    conversionRate: 2.34,
    sales: 123456,
    bounceRate: 45.67
  },

  sentiment: [
    { date: 'Jan', positive: 120, negative: 20, neutral: 60 },
    { date: 'Feb', positive: 200, negative: 30, neutral: 70 },
    { date: 'Mar', positive: 150, negative: 40, neutral: 50 },
    { date: 'Apr', positive: 180, negative: 25, neutral: 65 },
    { date: 'May', positive: 220, negative: 15, neutral: 75 },
    { date: 'Jun', positive: 190, negative: 35, neutral: 60 }
  ],

  competitor: [
    { name: 'Competitor A', marketShare: 35, growth: 12.5 },
    { name: 'Competitor B', marketShare: 28, growth: 8.3 },
    { name: 'Competitor C', marketShare: 18, growth: 5.7 },
    { name: 'Our Brand', marketShare: 19, growth: 15.2 }
  ],

  get totalSentiment() {
    return this.sentiment.reduce((total, item) => total + item.positive + item.negative + item.neutral, 0);
  },

  get ourMarketShare() {
    const our = this.competitor.find((item) => item.name === 'Our Brand');
    return our ? our.marketShare : 0;
  },

  updateMetrics: action(function updateMetrics(metrics) {
    this.metrics = { ...this.metrics, ...metrics };
  }),

  addSentimentData: action(function addSentimentData(data) {
    this.sentiment.push(data);
  }),

  updateCompetitor: action(function updateCompetitor(competitorData) {
    const index = this.competitor.findIndex((item) => item.name === competitorData.name);
    if (index !== -1) {
      this.competitor[index] = { ...this.competitor[index], ...competitorData };
    } else {
      this.competitor.push(competitorData);
    }
  }),

  resetData: action(function resetData() {
    this.metrics = {
      totalVisitors: 0,
      conversionRate: 0,
      sales: 0,
      bounceRate: 0
    };
  })
});

module.exports = dataStore;
