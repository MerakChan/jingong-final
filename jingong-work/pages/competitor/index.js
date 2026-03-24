const { api, handleError } = require('../../services/api');
const echarts = require('../../miniprogram_npm/echarts/index');

function getPriceTrendOption(data) {
  return {
    color: ['#F97316'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '4%', right: '6%', top: '8%', bottom: '8%', containLabel: true },
    xAxis: { type: 'value', splitLine: { lineStyle: { type: 'dashed' } } },
    yAxis: { type: 'category', data: data.categories || [] },
    series: [
      {
        type: 'bar',
        barWidth: 18,
        data: data.values || [],
        itemStyle: { borderRadius: [0, 10, 10, 0] },
        label: { show: true, position: 'right', formatter: '¥{c}' }
      }
    ]
  };
}

Page({
  data: {
    i18n: {
      title: '竞品监控',
      searchIcon: '搜',
      searchPlaceholder: '搜索品牌或关键词',
      loading: '加载中...',
      empty: '暂无竞品数据',
      price: '价格',
      review: '评论',
      currency: '¥',
      fetchBtn: '抓取数据',
      trendBtn: '趋势',
      newsTitle: '市场快讯',
      newsOpen: '查看',
      tabAll: '全部平台',
      tabJd: '京东',
      chartPriceTrend: '竞品价格趋势',
      noNews: '暂无快讯',
      noSummary: '暂无最新市场快讯',
      statusActive: '活跃',
      statusNormal: '常规',
      statusPromo: '促销进行中',
      statusIdle: '暂无活动',
      fetchMsg: '开始抓取竞品 ',
      trendMsg: '查看趋势：竞品 ',
      openNews: '打开快讯ID：',
      refreshed: '刷新完成',
      shareTitle: '竞品监控日报'
    },
    searchQuery: '',
    activeTab: 'all',
    tabOptions: [
      { label: '全部平台', value: 'all' },
      { label: '京东', value: 'jd' }
    ],
    echarts,
    ecPriceTrend: { lazyLoad: true },
    priceTrendData: { categories: [], values: [] },
    competitorList: [],
    newsList: [],
    firstNews: { id: '', title: '', summary: '' },
    loading: false,
    refreshing: false
  },

  onLoad() {
    this._loadedOnce = true;
    this.initData();
  },

  onShow() {
    if (this._loadedOnce && !this.data.loading) {
      this.initData();
    }
  },

  onHide() {
    this.destroyChart();
  },

  onUnload() {
    this.destroyChart();
  },

  destroyChart() {
    if (this.priceTrendChart && typeof this.priceTrendChart.dispose === 'function') {
      try {
        this.priceTrendChart.dispose();
      } catch (e) {
        // ignore dispose errors
      }
    }
    this.priceTrendChart = null;
  },

  initData() {
    this.destroyChart();
    this.setData({ loading: true });
    Promise.all([this.fetchCompetitorList(), this.fetchNews()]).finally(() => {
      this.setData({ loading: false }, () => {
        wx.nextTick(() => this.renderPriceTrendChart());
      });
    });
  },

  fetchCompetitorList() {
    return api.getCompetitorList({
      platform: this.data.activeTab,
      keyword: this.data.searchQuery
    }).then((list) => {
      const competitorList = this.decorateCompetitors(list || []);
      const priceTrendData = this.buildPriceTrendData(competitorList);
      this.destroyChart();
      this.setData({ competitorList, priceTrendData }, () => {
        wx.nextTick(() => this.renderPriceTrendChart());
      });
    }).catch((err) => handleError(err));
  },

  fetchNews() {
    return api.getMarketNews().then((newsList) => {
      const first = (newsList || [])[0] || {};
      this.setData({
        newsList: newsList || [],
        firstNews: {
          id: first.id || '',
          title: first.title || this.data.i18n.noNews,
          summary: first.summary || first.title || this.data.i18n.noSummary
        }
      });
    }).catch((err) => handleError(err));
  },

  decorateCompetitors(list) {
    const toneList = ['image-amber', 'image-gold', 'image-olive', 'image-amber'];

    return list.map((item, index) => ({
      ...item,
      displayName: item.name || '未命名竞品',
      displayPrice: item.displayPrice || '--',
      reviewCount: item.reviewCount || '0',
      statusLabel: Number(item.promotionCount || 0) > 0 ? this.data.i18n.statusActive : this.data.i18n.statusNormal,
      statusDesc: Number(item.promotionCount || 0) > 0 ? this.data.i18n.statusPromo : this.data.i18n.statusIdle,
      statusType: Number(item.promotionCount || 0) > 0 ? 'active' : 'idle',
      shortName: item.name ? item.name.slice(0, 2) : '未命',
      imageTone: toneList[index % toneList.length]
    }));
  },

  buildPriceTrendData(list) {
    return {
      categories: list.map((item) => item.name || item.shortName || item.displayName || this.data.i18n.title),
      values: list.map((item) => {
        const value = Number.parseFloat(item.displayPrice || item.price || 0);
        return Number.isFinite(value) ? value : 0;
      })
    };
  },

  renderPriceTrendChart() {
    const option = getPriceTrendOption(this.data.priceTrendData);
    if (this.priceTrendChart) {
      this.priceTrendChart.setOption(option, true);
      return;
    }
    const comp = this.selectComponent('#priceTrendChart');
    if (!comp) return;
    comp.init((canvas, width, height, dpr) => {
      if (!canvas.addEventListener) canvas.addEventListener = () => {};
      if (!canvas.removeEventListener) canvas.removeEventListener = () => {};
      const chart = echarts.init(canvas, null, { width, height, devicePixelRatio: dpr });
      canvas.setChart(chart);
      chart.setOption(option);
      this.priceTrendChart = chart;
      return chart;
    });
  },

  onSearch(e) {
    const keyword = ((e && e.detail && e.detail.value) || this.data.searchQuery || '').trim();
    this.setData({ searchQuery: keyword }, () => this.fetchCompetitorList());
  },

  onSearchInput(e) {
    this.setData({ searchQuery: e.detail.value || '' });
  },

  onTabChange(e) {
    const tab = e.currentTarget.dataset.tab;
    if (tab === this.data.activeTab) return;
    this.setData({ activeTab: tab }, () => this.fetchCompetitorList());
  },

  onFetchData(e) {
    const id = e.currentTarget.dataset.id;
    wx.showToast({ title: `${this.data.i18n.fetchMsg}${id}`, icon: 'none' });
  },

  onTrendTap(e) {
    const id = e.currentTarget.dataset.id;
    wx.showToast({ title: `${this.data.i18n.trendMsg}${id}`, icon: 'none' });
  },

  onBack() {
    wx.navigateBack({
      fail: () => wx.switchTab({ url: '/pages/dashboard/index' })
    });
  },

  onReadNews(e) {
    const id = e.currentTarget.dataset.id;
    wx.showToast({ title: `${this.data.i18n.openNews}${id}`, icon: 'none' });
  },

  onPullDownRefresh() {
    this.setData({ refreshing: true });
    Promise.all([this.fetchCompetitorList(), this.fetchNews()]).finally(() => {
      this.setData({ refreshing: false });
      wx.stopPullDownRefresh();
      wx.showToast({ title: this.data.i18n.refreshed, icon: 'success', duration: 900 });
    });
  },

  onShareAppMessage() {
    return {
      title: this.data.i18n.shareTitle,
      path: '/pages/competitor/index'
    };
  }
});
