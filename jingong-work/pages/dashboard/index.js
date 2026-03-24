const echarts = require('../../miniprogram_npm/echarts/index');
const { api } = require('../../services/api');

const PLATFORM_COLORS = ['#F97316', '#FB923C', '#FDBA74', '#38BDF8', '#34D399', '#A78BFA'];

function formatTime(value) {
  if (!value) return '--:--';
  const direct = new Date(value);
  if (!Number.isNaN(direct.getTime())) {
    const hh = `${direct.getHours()}`.padStart(2, '0');
    const mm = `${direct.getMinutes()}`.padStart(2, '0');
    return `${hh}:${mm}`;
  }
  const normalized = `${value}`.replace(' ', 'T').replace('Z', '');
  const fallback = new Date(normalized);
  if (!Number.isNaN(fallback.getTime())) {
    const hh = `${fallback.getHours()}`.padStart(2, '0');
    const mm = `${fallback.getMinutes()}`.padStart(2, '0');
    return `${hh}:${mm}`;
  }
  return `${value}`.slice(-5) || '--:--';
}

function getPlatformOption(data) {
  return {
    color: PLATFORM_COLORS,
    tooltip: { trigger: 'item', formatter: '{b}: {d}%' },
    legend: { bottom: 0, icon: 'circle' },
    series: [
      {
        name: '平台占比',
        type: 'pie',
        radius: ['52%', '74%'],
        center: ['50%', '42%'],
        itemStyle: { borderWidth: 2, borderColor: '#fff' },
        label: { formatter: '{b}\n{d}%' },
        data: Array.isArray(data) ? data : []
      }
    ]
  };
}

function getTrendOption(data) {
  return {
    color: ['#F97316'],
    tooltip: { trigger: 'axis' },
    grid: { left: '4%', right: '4%', top: '10%', bottom: '8%', containLabel: true },
    xAxis: { type: 'category', boundaryGap: false, data: data.categories || [] },
    yAxis: { type: 'value', splitLine: { lineStyle: { type: 'dashed' } } },
    series: [
      {
        name: '声量',
        type: 'line',
        smooth: true,
        symbolSize: 6,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(249,115,22,0.28)' },
            { offset: 1, color: 'rgba(249,115,22,0.03)' }
          ])
        },
        data: data.values || []
      }
    ]
  };
}

function getPriceOption(data) {
  const categories = Array.isArray(data.categories) ? data.categories : [];
  const values = Array.isArray(data.values) ? data.values : [];
  return {
    color: ['#FB923C'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '6%', right: '4%', top: '10%', bottom: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      data: categories,
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#E2E8F0' } },
      axisLabel: { color: '#64748B' }
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { type: 'dashed', color: '#E2E8F0' } },
      axisLabel: { color: '#94A3B8' }
    },
    series: [
      {
        type: 'bar',
        barWidth: 24,
        data: values,
        label: { show: true, position: 'top', formatter: '{c}', color: '#334155' },
        itemStyle: { borderRadius: [8, 8, 0, 0] }
      }
    ]
  };
}

Page({
  data: {
    i18n: {
      heroTitle: '营销战情室',
      heroSubtitle: '实时追踪平台表现、舆情变化与竞品动态',
      updateLabel: '更新时间',
      refreshBtn: '刷新',
      sourceBtn: '数据源',
      loadingText: '正在加载看板数据...',
      quickEntryTitle: '业务模块入口',
      entryCompetitor: '竞品监控',
      entryCompetitorDesc: '查看竞品价格与动态',
      entrySentiment: '舆情分析',
      entrySentimentDesc: '追踪用户反馈趋势',
      kpiToday: '今日数据量',
      kpiUnit: '条',
      kpiPositive: '正面情感占比',
      chartPlatform: '平台声量占比',
      chartTrend: '舆情趋势（24小时）',
      chartPrice: '竞品价格带分布',
      alertTitle: '异常预警',
      hotWordsTitle: '实时热词',
      noAlert: '暂无预警',
      loadFailed: '加载失败',
      refreshing: '刷新中'
    },
    loading: true,
    echarts,
    updateTime: '',
    statusText: '等待抓取数据',
    kpiTodayDisplay: 0,
    kpiGmvDisplay: 0,
    kpiPositiveDisplay: 0,
    kpiTodayChange: '--',
    kpiPositiveChange: '--',
    platformRatio: [],
    trendData: {},
    priceDistribution: {},
    alerts: [],
    hotWords: [],
    ecPlatform: { lazyLoad: true },
    ecTrend: { lazyLoad: true },
    ecPrice: { lazyLoad: true }
  },

  onLoad() {
    this._loadedOnce = true;
    this.loadDashboard();
  },

  onShow() {
    if (this._loadedOnce && !this.data.loading) {
      this.loadDashboard();
    }
  },

  onHide() {
    this.destroyCharts();
    this.clearAnimationTimers();
  },

  onUnload() {
    this.destroyCharts();
    this.clearAnimationTimers();
  },

  onPullDownRefresh() {
    this.loadDashboard(true);
  },

  async loadDashboard(fromPullDown = false) {
    this.destroyCharts();
    this.setData({ loading: true });
    try {
      const dashboardData = await api.getDashboardOverview();
      const isTodayUp = dashboardData.kpiTodayChange && !dashboardData.kpiTodayChange.startsWith('-');
      const isPositiveUp = dashboardData.kpiPositiveChange && !dashboardData.kpiPositiveChange.startsWith('-');

      this.setData({
        updateTime: formatTime(dashboardData.lastUpdatedAt),
        statusText: dashboardData.statusText || '等待抓取数据',
        platformRatio: dashboardData.platformRatio || [],
        trendData: dashboardData.trendData || {},
        priceDistribution: dashboardData.priceDistribution || {},
        alerts: Array.isArray(dashboardData.alerts) ? dashboardData.alerts : [],
        hotWords: Array.isArray(dashboardData.hotWords) ? dashboardData.hotWords : [],
        kpiGmvDisplay: dashboardData.gmv || '0',
        kpiTodayChange: dashboardData.kpiTodayChange || '+0%',
        kpiTodayUp: isTodayUp,
        kpiPositiveChange: dashboardData.kpiPositiveChange || '+0%',
        kpiPositiveUp: isPositiveUp
      });

      this.animateValue('kpiTodayDisplay', this.data.kpiTodayDisplay, Number(dashboardData.todayData || 0), 420);
      this.animateValue('kpiPositiveDisplay', this.data.kpiPositiveDisplay, Number(dashboardData.positiveRate || 0), 420);
    } catch (e) {
      wx.showToast({ title: this.data.i18n.loadFailed, icon: 'none' });
    } finally {
      this.setData({ loading: false }, () => {
        wx.nextTick(() => {
          this.renderCharts();
          if (fromPullDown) {
            wx.stopPullDownRefresh();
          }
        });
      });
    }
  },

  refreshData() {
    wx.showLoading({ title: this.data.i18n.refreshing });
    this.loadDashboard().finally(() => wx.hideLoading());
  },

  openSettings() {
    wx.navigateTo({ url: '/pages/dashboard/data-config' });
  },

  openCompetitor() {
    wx.navigateTo({ url: '/pages/competitor/index' });
  },

  openSentiment() {
    wx.navigateTo({ url: '/pages/sentiment/index' });
  },

  clearAnimationTimers() {
    ['kpiTodayDisplay', 'kpiPositiveDisplay'].forEach((field) => {
      const timerKey = `_${field}Timer`;
      if (this[timerKey]) {
        clearInterval(this[timerKey]);
        this[timerKey] = null;
      }
    });
  },

  animateValue(field, from, to, duration) {
    const timerKey = `_${field}Timer`;
    if (this[timerKey]) {
      clearInterval(this[timerKey]);
    }
    const start = Date.now();
    this[timerKey] = setInterval(() => {
      const progress = Math.min((Date.now() - start) / duration, 1);
      const nextValue = from + (to - from) * progress;
      this.setData({ [field]: Number(nextValue.toFixed(1)) });
      if (progress >= 1) {
        clearInterval(this[timerKey]);
        this[timerKey] = null;
      }
    }, 16);
  },

  destroyCharts() {
    ['platformChart', 'trendChart', 'priceChart'].forEach((chartKey) => {
      const chart = this[chartKey];
      if (chart && typeof chart.dispose === 'function') {
        try {
          chart.dispose();
        } catch (e) {
          // ignore dispose errors from recycled canvas nodes
        }
      }
      this[chartKey] = null;
    });
  },

  renderCharts() {
    this.renderPlatformChart();
    this.renderTrendChart();
    this.renderPriceChart();
  },

  renderPlatformChart() {
    this.initChart('platformChart', '#platformChart', () => getPlatformOption(this.data.platformRatio));
  },

  renderTrendChart() {
    this.initChart('trendChart', '#trendChart', () => getTrendOption(this.data.trendData));
  },

  renderPriceChart() {
    this.initChart('priceChart', '#priceChart', () => getPriceOption(this.data.priceDistribution || {}));
  },

  initChart(chartKey, selector, optionFactory) {
    const option = optionFactory();
    if (this[chartKey]) {
      this[chartKey].setOption(option, true);
      return;
    }
    const comp = this.selectComponent(selector);
    if (!comp) return;
    comp.init((canvas, width, height, dpr) => {
      if (!canvas.addEventListener) canvas.addEventListener = () => {};
      if (!canvas.removeEventListener) canvas.removeEventListener = () => {};
      const chart = echarts.init(canvas, null, { width, height, devicePixelRatio: dpr });
      canvas.setChart(chart);
      chart.setOption(option);
      this[chartKey] = chart;
      return chart;
    });
  }
});


