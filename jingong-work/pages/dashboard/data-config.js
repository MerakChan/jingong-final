const { api, handleError } = require('../../services/api');

const DEFAULT_PLATFORM = 'xiaohongshu';
const DEFAULT_FRESHNESS = '\u4f4e';
const DEFAULT_KEYWORD = '\u869d\u6cb9';
const SOURCE_FALLBACK_OPTIONS = [
  { key: 'xiaohongshu', label: '\u5c0f\u7ea2\u4e66', en: 'Xiaohongshu', enabled: true },
  { key: 'jingdong', label: '\u4eac\u4e1c\u641c\u7d22', en: 'JD Search', enabled: true },
  { key: 'baidu', label: '\u767e\u5ea6\u641c\u7d22', en: 'Baidu Search', enabled: true },
  { key: 'douyin', label: '\u6296\u97f3\u70ed\u699c', en: 'Douyin Hot', enabled: true }
];

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function normalizeFrequency(value) {
  if (value === '1h' || value === '60m') return '1h';
  return '30min';
}

function normalizeKeywords(value) {
  if (!Array.isArray(value)) return [];
  return value.map((item) => `${item || ''}`.trim()).filter(Boolean);
}

function normalizeSelectedSources(value, fallback = [DEFAULT_PLATFORM]) {
  if (!Array.isArray(value)) return [...fallback];
  const seen = new Set();
  const next = value.map((item) => `${item || ''}`.trim()).filter((item) => {
    if (!item || seen.has(item)) return false;
    seen.add(item);
    return true;
  });
  return next.length ? next : [...fallback];
}

function formatLastRunTime(value) {
  return value || '--';
}

Page({
  data: {
    i18n: {
      title: '\u6570\u636e\u6e90\u914d\u7f6e',
      subtitle: '\u914d\u7f6e\u722c\u866b\u6570\u636e\u6e90\u4e0e\u6293\u53d6\u9891\u7387',
      back: '\u8fd4\u56de',
      loading: '\u52a0\u8f7d\u914d\u7f6e\u4e2d...',
      sourceTitle: '\u6570\u636e\u6e90\u9009\u62e9',
      sourceStateSelected: '\u5df2\u9009\u4e2d',
      sourceStateDisabled: '\u672a\u5f00\u653e',
      sourceStateIdle: '\u70b9\u51fb\u9009\u62e9',
      keywordTitle: '\u5173\u952e\u8bcd\u914d\u7f6e',
      keywordPlaceholder: '\u4e3b\u5173\u952e\u8bcd / \u7ade\u54c1\u5173\u952e\u8bcd',
      keywordTip: '\u8bf7\u8f93\u5165\u8981\u76d1\u63a7\u7684\u5173\u952e\u8bcd\uff0c\u652f\u6301\u591a\u4e2a\u5173\u952e\u8bcd\u7528\u9017\u53f7\u5206\u9694',
      configTitle: '\u914d\u7f6e\u7ba1\u7406',
      competitorKeyword: '\u7ade\u54c1\u5173\u952e\u8bcd',
      sentimentKeyword: '\u8206\u60c5/\u70ed\u8bcd\u5173\u952e\u8bcd',
      add: '+ \u6dfb\u52a0',
      taskTitle: '\u4efb\u52a1\u914d\u7f6e',
      freqLabel: '\u6293\u53d6\u9891\u7387',
      freq30: '\u6bcf 30 \u5206\u949f',
      freq60: '\u6bcf 1 \u5c0f\u65f6',
      lastCrawl: '\u6700\u540e\u6293\u53d6\u65f6\u95f4',
      totalRecords: '\u603b\u8bb0\u5f55\u6570',
      freshness: '\u6570\u636e\u65b0\u9c9c\u5ea6',
      scheduleTitle: '\u8c03\u5ea6\u72b6\u6001',
      scheduleRunning: '\u8c03\u5ea6\u72b6\u6001',
      scheduleInterval: '\u8c03\u5ea6\u95f4\u9694',
      scheduleNextRun: '\u4e0b\u6b21\u8fd0\u884c',
      scheduleOn: '\u8fd0\u884c\u4e2d',
      scheduleOff: '\u5df2\u505c\u6b62',
      sourceStatTitle: '\u6570\u636e\u6e90\u7edf\u8ba1',
      statDouyin: '\u6296\u97f3\u70ed\u70b9',
      statXhs: '\u5c0f\u7ea2\u4e66\u7b14\u8bb0',
      statJd: '\u4eac\u4e1c\u5546\u54c1',
      statBaidu: '\u767e\u5ea6\u641c\u7d22',
      statCompetitor: '\u7ade\u54c1\u76d1\u63a7',
      statSocial: '\u8206\u60c5\u70ed\u8bcd',
      recordUnit: ' \u6761',
      running: '\u6293\u53d6\u4e2d...',
      runNow: '\u7acb\u5373\u6293\u53d6',
      saveSuccess: '\u4fdd\u5b58\u6210\u529f',
      saveFailed: '\u4fdd\u5b58\u5931\u8d25',
      triggerSuccess: '\u5df2\u89e6\u53d1\u6293\u53d6',
      triggerFailed: '\u89e6\u53d1\u5931\u8d25',
      addCompTitle: '\u6dfb\u52a0\u7ade\u54c1\u5173\u952e\u8bcd',
      addSentTitle: '\u6dfb\u52a0\u8206\u60c5\u5173\u952e\u8bcd',
      keywordInput: '\u8bf7\u8f93\u5165\u5173\u952e\u8bcd',
      keywordExists: '\u8be5\u5173\u952e\u8bcd\u5df2\u5b58\u5728',
      runningTip: '\u6b63\u5728\u8fd0\u884c',
      sourceLocked: '\u8be5\u6570\u636e\u6e90\u6682\u672a\u5f00\u653e',
      sourceEmpty: '\u8bf7\u81f3\u5c11\u9009\u62e9\u4e00\u4e2a\u6570\u636e\u6e90',
      sourceTip: '\u70b9\u51fb\u4e0b\u65b9\u6309\u94ae\u53ef\u81ea\u7531\u9009\u62e9\u4e00\u4e2a\u6216\u591a\u4e2a\u6570\u636e\u6e90'
    },
    loading: true,
    saving: false,
    crawling: false,
    sourceOptions: SOURCE_FALLBACK_OPTIONS,
    selectedSources: [DEFAULT_PLATFORM],
    crawlKeyword: DEFAULT_KEYWORD,
    competitorKeywords: [],
    sentimentKeywords: [],
    crawlFrequency: '30min',
    lastCrawlTime: '--',
    totalRecords: 0,
    freshness: DEFAULT_FRESHNESS,
    schedulerRunning: false,
    simulatedIntervalSeconds: 0,
    nextRunTime: '--',
    sourceStats: {
      douyinHotCount: 0,
      xiaohongshuNoteCount: 0,
      jingdongItemCount: 0,
      baiduResultCount: 0,
      competitorBrandCount: 0,
      socialHotWordCount: 0
    }
  },

  async onLoad() {
    await this.loadConfig();
  },

  onKeywordInput(e) {
    this.setData({ crawlKeyword: e.detail.value || '' });
  },

  async onKeywordCommit() {
    const keyword = (this.data.crawlKeyword || '').trim() || DEFAULT_KEYWORD;
    this.setData({ crawlKeyword: keyword });
  },

  async loadConfig() {
    this.setData({ loading: true, sourceOptions: SOURCE_FALLBACK_OPTIONS });
    try {
      const [config, status, sourceData] = await Promise.all([
        api.getCrawlerConfig(),
        api.getCrawlerStatus(),
        api.getCrawlerSources()
      ]);
      const sourceOptions = Array.isArray(sourceData && sourceData.options) && sourceData.options.length
        ? sourceData.options
        : SOURCE_FALLBACK_OPTIONS;
      const selectedSources = normalizeSelectedSources(
        config.selectedSources || status.selectedSources || sourceData.selectedSources || [config.platform || DEFAULT_PLATFORM],
        [DEFAULT_PLATFORM]
      );
      this.setData({
        sourceOptions,
        selectedSources,
        crawlKeyword: config.keyword || DEFAULT_KEYWORD,
        competitorKeywords: normalizeKeywords(config.competitorKeywords),
        sentimentKeywords: normalizeKeywords(config.sentimentKeywords),
        crawlFrequency: normalizeFrequency(config.frequency),
        lastCrawlTime: formatLastRunTime(status.lastRunTime),
        totalRecords: Number(status.totalCount || 0),
        freshness: status.freshness || DEFAULT_FRESHNESS,
        schedulerRunning: Boolean(status.schedulerRunning),
        simulatedIntervalSeconds: Number(status.simulatedIntervalSeconds || 0),
        nextRunTime: formatLastRunTime(status.nextRunTime),
        sourceStats: status.sourceStats || this.data.sourceStats
      });
    } catch (error) {
      handleError(error);
    } finally {
      this.setData({ loading: false });
    }
  },

  async loadStatus() {
    try {
      const status = await api.getCrawlerStatus();
      this.setData({
        lastCrawlTime: formatLastRunTime(status.lastRunTime),
        totalRecords: Number(status.totalCount || 0),
        freshness: status.freshness || DEFAULT_FRESHNESS,
        schedulerRunning: Boolean(status.schedulerRunning),
        simulatedIntervalSeconds: Number(status.simulatedIntervalSeconds || 0),
        nextRunTime: formatLastRunTime(status.nextRunTime),
        sourceStats: status.sourceStats || this.data.sourceStats,
        selectedSources: normalizeSelectedSources(status.selectedSources || this.data.selectedSources)
      });
    } catch (error) {
      console.error('\u52a0\u8f7d\u72b6\u6001\u5931\u8d25:', error);
    }
  },

  async toggleSource(e) {
    const key = e.currentTarget.dataset.key;
    const option = this.data.sourceOptions.find((item) => item.key === key);
    if (!option || !option.enabled) {
      wx.showToast({ title: this.data.i18n.sourceLocked, icon: 'none' });
      return;
    }
    const selected = new Set(this.data.selectedSources);
    if (selected.has(key)) {
      selected.delete(key);
      if (selected.size === 0) {
        wx.showToast({ title: this.data.i18n.sourceEmpty, icon: 'none' });
        return;
      }
    } else {
      selected.add(key);
    }
    this.setData({ selectedSources: Array.from(selected) });
  },

  addKeyword(e) {
    const type = e.currentTarget.dataset.type;
    const keyword = (this.data.crawlKeyword || '').trim();
    if (!keyword) {
      wx.showToast({ title: this.data.i18n.keywordInput, icon: 'none' });
      return;
    }
    if (type === 'competitor') {
      if (this.data.competitorKeywords.includes(keyword)) {
        wx.showToast({ title: this.data.i18n.keywordExists, icon: 'none' });
        return;
      }
      this.setData({ competitorKeywords: [...this.data.competitorKeywords, keyword], crawlKeyword: '' });
      return;
    }
    if (this.data.sentimentKeywords.includes(keyword)) {
      wx.showToast({ title: this.data.i18n.keywordExists, icon: 'none' });
      return;
    }
    this.setData({ sentimentKeywords: [...this.data.sentimentKeywords, keyword], crawlKeyword: '' });
  },

  removeKeyword(e) {
    const { type, index } = e.currentTarget.dataset;
    if (type === 'competitor') {
      const next = [...this.data.competitorKeywords];
      next.splice(index, 1);
      this.setData({ competitorKeywords: next });
      return;
    }
    const next = [...this.data.sentimentKeywords];
    next.splice(index, 1);
    this.setData({ sentimentKeywords: next });
  },

  selectFrequency(e) {
    const frequency = e.currentTarget.dataset.freq;
    this.setData({ crawlFrequency: frequency });
  },

  async persistConfig() {
    const selectedSources = normalizeSelectedSources(this.data.selectedSources);
    await api.saveCrawlerConfig({
      platform: selectedSources[0] || DEFAULT_PLATFORM,
      selectedSources,
      keyword: (this.data.crawlKeyword || '').trim() || DEFAULT_KEYWORD,
      competitorKeywords: this.data.competitorKeywords,
      sentimentKeywords: this.data.sentimentKeywords,
      frequency: this.data.crawlFrequency
    });
  },

  async onSaveConfig() {
    if (this.data.saving) return;
    this.setData({ saving: true });
    try {
      await this.persistConfig();
      wx.showToast({ title: this.data.i18n.saveSuccess, icon: 'success' });
      await this.loadStatus();
    } catch (error) {
      handleError(error);
    } finally {
      this.setData({ saving: false });
    }
  },

  async onTriggerCrawl() {
    if (this.data.crawling) return;
    this.setData({ crawling: true });
    try {
      await this.persistConfig();
      await api.runCrawler();
      wx.showToast({ title: this.data.i18n.triggerSuccess, icon: 'success' });
      await sleep(1000);
      await this.loadStatus();
    } catch (error) {
      handleError(error);
    } finally {
      this.setData({ crawling: false });
    }
  },

  async onRefresh() {
    await this.loadConfig();
  },

  onBack() {
    wx.navigateBack({
      fail: () => {
        wx.switchTab({ url: '/pages/dashboard/index' });
      }
    });
  }
});
