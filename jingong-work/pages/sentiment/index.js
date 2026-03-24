const { api } = require('../../services/api');
const echarts = require('../../miniprogram_npm/echarts/index');

let chartPie = null;
let chartLine = null;

Page({
  data: {
    i18n: {
      title: '舆情分析',
      searchIcon: '搜',
      searchPlaceholder: '搜索评论关键词',
      distTitle: '情感分布',
      positive: '正面',
      neutral: '中性',
      negative: '负面',
      hotTitle: '热门关键词',
      trendTitle: '舆情趋势（24小时）',
      commentTitle: '用户评论',
      filterPrefix: '筛选：',
      empty: '暂无匹配评论',
      lineName: '评论量'
    },
    searchQuery: '',
    activeHotWord: '',
    sentimentData: { positive: 0, neutral: 0, negative: 0 },
    hotWords: [],
    trendData: { categories: [], values: [] },
    allComments: [],
    filteredComments: [],
    echarts,
    ecPie: { lazyLoad: true },
    ecLine: { lazyLoad: true }
  },

  onLoad() {
    this.loadOpinionData();
  },

  onShow() {
    this.loadOpinionData();
  },

  onReady() {
    this.pieComponent = this.selectComponent('#sentiment-pie');
    this.lineComponent = this.selectComponent('#sentiment-line');
    setTimeout(() => {
      this.renderPieChart();
      this.renderLineChart();
    }, 120);
  },

  onHide() {
    this.destroyCharts();
  },

  onUnload() {
    this.destroyCharts();
  },

  destroyCharts() {
    [chartPie, chartLine].forEach((chart) => {
      if (chart && typeof chart.dispose === 'function') {
        try {
          chart.dispose();
        } catch (e) {
          // ignore dispose errors
        }
      }
    });
    chartPie = null;
    chartLine = null;
  },

  async loadOpinionData() {
    try {
      const opinion = await api.getOpinionAnalysis();
      const comments = opinion.comments || [];
      this.setData({
        sentimentData: opinion.sentimentData || { positive: 0, neutral: 0, negative: 0 },
        hotWords: opinion.hotWords || [],
        trendData: opinion.trendData || { categories: [], values: [] },
        allComments: comments,
        filteredComments: comments
      }, () => {
        wx.nextTick(() => {
          this.renderPieChart();
          this.renderLineChart();
        });
      });
    } catch (err) {
      wx.showToast({ title: '加载失败', icon: 'none' });
    }
  },

  renderPieChart() {
    const option = {
      color: ['#F97316', '#94A3B8', '#EF4444'],
      series: [{
        type: 'pie',
        radius: ['56%', '82%'],
        center: ['50%', '44%'],
        avoidLabelOverlap: false,
        label: { show: false, position: 'center' },
        emphasis: {
          label: {
            show: true,
            fontSize: 20,
            fontWeight: 'bold',
            formatter: '{b}\n{d}%'
          }
        },
        labelLine: { show: false },
        data: [
          { value: this.data.sentimentData.positive || 0, name: this.data.i18n.positive },
          { value: this.data.sentimentData.neutral || 0, name: this.data.i18n.neutral },
          { value: this.data.sentimentData.negative || 0, name: this.data.i18n.negative }
        ]
      }]
    };

    if (chartPie) {
      chartPie.setOption(option, true);
      return;
    }
    if (!this.pieComponent) return;
    this.pieComponent.init((canvas, width, height, dpr) => {
      if (!canvas.addEventListener) canvas.addEventListener = () => {};
      if (!canvas.removeEventListener) canvas.removeEventListener = () => {};
      chartPie = echarts.init(canvas, null, { width, height, devicePixelRatio: dpr });
      chartPie.setOption(option);
      return chartPie;
    });
  },

  renderLineChart() {
    const option = {
      color: ['#F97316'],
      grid: { left: '10%', right: '5%', bottom: '10%', top: '15%', containLabel: true },
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: this.data.trendData.categories || [],
        axisLine: { lineStyle: { color: '#E2E8F0' } },
        axisLabel: { color: '#94A3B8' }
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { type: 'dashed', color: '#F1F5F9' } },
        axisLabel: { color: '#94A3B8' }
      },
      series: [{
        name: this.data.i18n.lineName,
        type: 'line',
        smooth: true,
        data: this.data.trendData.values || [],
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(249, 115, 22, 0.28)' },
            { offset: 1, color: 'rgba(249, 115, 22, 0.05)' }
          ])
        }
      }]
    };

    if (chartLine) {
      chartLine.setOption(option, true);
      return;
    }
    if (!this.lineComponent) return;
    this.lineComponent.init((canvas, width, height, dpr) => {
      if (!canvas.addEventListener) canvas.addEventListener = () => {};
      if (!canvas.removeEventListener) canvas.removeEventListener = () => {};
      chartLine = echarts.init(canvas, null, { width, height, devicePixelRatio: dpr });
      chartLine.setOption(option);
      return chartLine;
    });
  },

  onSearchInput(e) {
    this.setData({ searchQuery: e.detail.value || '' });
  },

  onSearch() {
    this.filterComments();
  },

  onHotWordTap(e) {
    const word = e.currentTarget.dataset.word;
    const next = this.data.activeHotWord === word ? '' : word;
    this.setData({ activeHotWord: next }, () => this.filterComments());
  },

  filterComments() {
    const { searchQuery, activeHotWord, allComments } = this.data;
    let filtered = allComments;

    if (searchQuery.trim()) {
      const keyword = searchQuery.trim().toLowerCase();
      filtered = filtered.filter((item) => (
        item.content.toLowerCase().includes(keyword) || item.user.toLowerCase().includes(keyword)
      ));
    }

    if (activeHotWord) {
      filtered = filtered.filter((item) => (
        item.content.includes(activeHotWord) || (item.tags && item.tags.includes(activeHotWord))
      ));
    }

    this.setData({ filteredComments: filtered });
  },

  onBack() {
    wx.navigateBack({
      fail: () => wx.switchTab({ url: '/pages/dashboard/index' })
    });
  }
});
