const echarts = require('../../miniprogram_npm/echarts/index');
const { api } = require('../../services/api');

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

function normalizeRawSamples(list) {
  if (!Array.isArray(list)) return [];
  return list.map((item, index) => ({
    id: item.id || index + 1,
    source: item.source || '未知',
    title: item.title || '无标题',
    content: item.content || '',
    engagement: Number.isFinite(Number(item.engagement)) ? Number(item.engagement) : 0,
    sentiment: item.sentiment || 'neutral',
    sentimentText: sentimentLabel(item.sentiment || 'neutral'),
    sentimentClass: `sentiment-${item.sentiment || 'neutral'}`,
    contentType: item.contentType || '测评'
  }));
}

function sentimentLabel(value) {
  if (value === 'positive') return '正面';
  if (value === 'negative') return '负面';
  return '中性';
}

function normalizeLineage(payload) {
  const emptyResult = { nodes: [], edges: [], activeNodeId: '' };
  if (!payload) return emptyResult;

  const nodes = Array.isArray(payload.nodes) ? payload.nodes.map((item, index) => ({
    id: item.id || `stage-${index + 1}`,
    name: item.name || `阶段${index + 1}`,
    description: item.description || '暂无说明',
    recordCount: Number.isFinite(Number(item.recordCount)) ? Number(item.recordCount) : 0,
    qualityScore: Number.isFinite(Number(item.qualityScore)) ? Number(item.qualityScore) : 0,
    updatedAt: item.updatedAt || '',
    status: item.status || 'ready'
  })) : [];
  const edges = Array.isArray(payload.edges) ? payload.edges.map((item) => {
    const fromNode = nodes.find((node) => node.id === item.from);
    const toNode = nodes.find((node) => node.id === item.to);
    return {
      from: item.from || '',
      to: item.to || '',
      fromName: fromNode ? fromNode.name : (item.from || ''),
      toName: toNode ? toNode.name : (item.to || ''),
      rule: item.rule || '流程处理'
    };
  }) : [];
  const activeNodeId = payload.activeNodeId || (nodes[0] ? nodes[0].id : '');
  return { nodes, edges, activeNodeId };
}

function getSentimentOption(data = {}) {
  return {
    color: ['#FF6A00', '#94A3B8', '#EF4444'],
    tooltip: { trigger: 'item', formatter: '{b}: {d}%' },
    legend: { bottom: 10, icon: 'circle', textStyle: { color: '#475569', fontSize: 12, fontWeight: 500 } },
    series: [
      {
        name: '情感分析',
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['50%', '40%'],
        itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
        label: { formatter: '{b}\n{d}%', color: '#334155', fontWeight: 600 },
        data: [
          { name: '正面', value: data.positive || 0 },
          { name: '中性', value: data.neutral || 0 },
          { name: '负面', value: data.negative || 0 }
        ]
      }
    ]
  };
}

function getContentTypeOption(contentType = {}) {
  const categories = Object.keys(contentType);
  const values = categories.map((key) => contentType[key]);
  return {
    color: ['#FF6A00'],
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '6%', right: '4%', top: '12%', bottom: '8%', containLabel: true },
    xAxis: {
      type: 'category',
      data: categories,
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#E2E8F0' } },
      axisLabel: { color: '#64748B' }
    },
    yAxis: {
      type: 'value',
      max: 100,
      splitLine: { lineStyle: { color: '#F1F5F9', type: 'dashed' } },
      axisLabel: { color: '#94A3B8' }
    },
    series: [
      {
        type: 'bar',
        barWidth: 32,
        data: values,
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#FF8C00' },
            { offset: 1, color: '#FF6A00' }
          ])
        },
        label: { show: true, position: 'top', formatter: '{c}%', color: '#334155', fontWeight: 600 }
      }
    ]
  };
}

function getAttributionOption(attribution = {}) {
  return {
    color: ['#FF6A00', '#FB923C', '#FDBA74', '#38BDF8', '#34D399'],
    tooltip: { trigger: 'item', formatter: '{b}: {d}%' },
    legend: { bottom: 10, icon: 'circle', textStyle: { color: '#475569', fontSize: 12, fontWeight: 500 } },
    series: [
      {
        name: '转化归因',
        type: 'pie',
        radius: ['45%', '70%'],
        center: ['50%', '40%'],
        itemStyle: { borderColor: '#fff', borderWidth: 2, borderRadius: 4 },
        label: { formatter: '{b}\n{d}%', color: '#334155', fontWeight: 600 },
        data: [
          { name: '抖音热榜', value: attribution.douyin || 0 },
          { name: '小红书', value: attribution.xiaohongshu || 0 },
          { name: '京东搜索', value: attribution.jingdong || 0 },
          { name: '百度搜索', value: attribution.baidu || 0 },
          { name: '竞品监控', value: attribution.competitor || 0 }
        ]
      }
    ]
  };
}

Page({
  data: {
    i18n: {
      title: '数据中心',
      qualityTitle: '数据质量概览',
      tagTitle: '智能标签分析',
      sentimentTitle: '情感分析',
      contentTypeTitle: '内容类型',
      attributionTitle: '转化归因分析',
      attributionDesc: '基于规则模型计算小红书、京东搜索、百度搜索、竞品监控与抖音热榜对转化的贡献权重',
      lineageTitle: '数据血缘追踪',
      rawTitle: '原始数据样本',
      rawDesc: '展示抓取到的真实原始记录，支持校验来源、标签与互动量。',
      duplicateRate: '去重率',
      abnormalRate: '异常值占比',
      fillRate: '字段填充率',
      loading: '正在加载数据加工流程...',
      refreshSuccess: '数据已刷新',
      updatedAt: '更新时间',
      refreshBtn: '刷新数据',
      lineageDetailTitle: '节点详情',
      lineageRuleTitle: '加工规则'
    },
    loading: true,
    updateTime: '--:--',
    echarts,
    ecSentiment: { lazyLoad: true },
    ecContentType: { lazyLoad: true },
    ecAttribution: { lazyLoad: true },
    dataQuality: { duplicateRate: 0, abnormalRate: 0, fillRate: 0 },
    tagData: { sentiment: { positive: 0, neutral: 0, negative: 0 }, contentType: {} },
    attribution: { douyin: 0, xiaohongshu: 0, jingdong: 0, baidu: 0, competitor: 0 },
    lineageNodes: [],
    lineageEdges: [],
    activeLineageNodeId: '',
    activeLineageNode: null,
    rawSamples: []
  },

  onLoad() {
    this._loadedOnce = true;
    this.loadAllData();
  },

  onShow() {
    if (this._loadedOnce && !this.data.loading) {
      this.loadAllData();
    }
  },

  onHide() {
    this.destroyCharts();
  },

  onUnload() {
    this.destroyCharts();
  },

  onPullDownRefresh() {
    this.loadAllData(true);
  },

  async loadAllData(fromPullDown = false) {
    this.destroyCharts();
    this.setData({ loading: true });
    try {
      const processing = await api.getProcessingOverview();
      const lineage = normalizeLineage(processing.lineage);
      const activeLineageNode = lineage.nodes.find((item) => item.id === lineage.activeNodeId) || null;
      this.setData({
        dataQuality: processing.dataQuality || { duplicateRate: 0, abnormalRate: 0, fillRate: 0 },
        tagData: processing.tagData || { sentiment: { positive: 0, neutral: 0, negative: 0 }, contentType: {} },
        attribution: processing.attribution || { douyin: 0, xiaohongshu: 0, jingdong: 0, baidu: 0, competitor: 0 },
        lineageNodes: lineage.nodes,
        lineageEdges: lineage.edges,
        activeLineageNodeId: lineage.activeNodeId,
        activeLineageNode,
        rawSamples: normalizeRawSamples(processing.rawSamples),
        updateTime: formatTime(processing.lastUpdatedAt)
      });
    } catch (err) {
      wx.showToast({ title: '加载失败', icon: 'none' });
    } finally {
      this.setData({ loading: false }, () => {
        wx.nextTick(() => this.renderCharts());
      });
      if (fromPullDown) {
        wx.stopPullDownRefresh();
        wx.showToast({ title: this.data.i18n.refreshSuccess, icon: 'success', duration: 900 });
      }
    }
  },

  destroyCharts() {
    ['sentimentChart', 'contentTypeChart', 'attributionChart'].forEach((chartKey) => {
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
    this.renderSentimentChart();
    this.renderContentTypeChart();
    this.renderAttributionChart();
  },

  renderSentimentChart() {
    this.initChart('sentimentChart', '#sentimentChart', () => getSentimentOption(this.data.tagData.sentiment));
  },

  renderContentTypeChart() {
    this.initChart('contentTypeChart', '#contentTypeChart', () => getContentTypeOption(this.data.tagData.contentType));
  },

  renderAttributionChart() {
    this.initChart('attributionChart', '#attributionChart', () => getAttributionOption(this.data.attribution));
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
  },

  onLineageTap(e) {
    const nodeId = e.currentTarget.dataset.id;
    const activeLineageNode = this.data.lineageNodes.find((item) => item.id === nodeId) || null;
    this.setData({ activeLineageNodeId: nodeId, activeLineageNode });
  },

  onRefreshTap() {
    this.loadAllData();
  }
});
