const { api } = require('../../services/api');

function formatTime(value) {
  if (!value) return '';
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
  return `${value}`;
}

Page({
  data: {
    i18n: {
      title: '分析报告',
      subtitle: '查看最新洞察与行动建议',
      heroTitle: '智能营销分析报告',
      heroSubtitle: '结合舆情、竞品与平台数据自动生成洞察与行动建议',
      daily: '日报',
      weekly: '周报',
      summaryTitle: '数据摘要',
      summaryTip: '实时统计',
      summaryVolume: '今日数据量',
      summaryPositive: '正面占比',
      summaryKeyword: '热门关键词',
      generateTitle: '一键生成专业分析报告',
      generateDesc: '自动归纳趋势变化、竞品动态与用户反馈。',
      generateBtn: '开始分析',
      regenerateBtn: '再次分析',
      loadingText: 'AI 正在分析中...',
      reportTitle: '分析结果',
      shareBtn: '分享报告',
      exportBtn: '导出 PDF',
      preparingShare: '准备分享中...',
      generatingPdf: '正在生成 PDF...',
      loadFailed: '报告加载失败',
      generateFailed: '报告生成失败',
      latestLabel: '最近生成'
    },
    reportType: 'daily',
    reportStatus: 'idle',
    progress: 0,
    summaryData: {
      totalData: 0,
      positiveRate: 0,
      hotWords: ''
    },
    generateTime: '',
    renderedHtml: '',
    isTyping: false,
    scrollTop: 0
  },

  onLoad() {
    this.getSummaryData();
    this.loadLatestReport();
  },

  onShow() {
    this.getSummaryData();
    this.loadLatestReport();
  },

  async getSummaryData() {
    try {
      const summaryData = await api.getReportSummary();
      this.setData({ summaryData });
    } catch (err) {
      wx.showToast({ title: this.data.i18n.loadFailed, icon: 'none' });
    }
  },

  async loadLatestReport() {
    try {
      const report = await api.getLatestReport(this.data.reportType);
      if (!report || !report.html) {
        this.setData({ reportStatus: 'idle', renderedHtml: '', generateTime: '', progress: 0, isTyping: false });
        return;
      }
      this.setData({
        reportStatus: 'done',
        generateTime: formatTime(report.generatedAt || ''),
        renderedHtml: report.html,
        isTyping: false,
        progress: 100
      });
    } catch (err) {
      this.setData({ reportStatus: 'idle', renderedHtml: '', progress: 0, isTyping: false });
    }
  },

  onSwitchType(e) {
    const type = e.currentTarget.dataset.type;
    if (this.data.reportType === type) return;
    this.setData({ reportType: type, reportStatus: 'idle', renderedHtml: '', isTyping: false, progress: 0 }, () => {
      this.loadLatestReport();
    });
  },

  async onGenerateReport() {
    this.setData({ reportStatus: 'generating', progress: 0, isTyping: false });
    let currentProgress = 0;
    const progressTimer = setInterval(() => {
      currentProgress += Math.random() * 15;
      if (currentProgress >= 90) {
        currentProgress = 90;
        clearInterval(progressTimer);
      }
      this.setData({ progress: Number(currentProgress.toFixed(0)) });
    }, 250);

    try {
      const report = await api.generateReport(this.data.reportType);
      clearInterval(progressTimer);
      this.setData({ progress: 100 });

      setTimeout(() => {
        this.setData({ reportStatus: 'done', generateTime: formatTime(report.generatedAt || '') });
        this.startTypingEffect(report.html || '');
      }, 300);
    } catch (err) {
      clearInterval(progressTimer);
      this.setData({ reportStatus: 'idle', progress: 0 });
      wx.showToast({ title: this.data.i18n.generateFailed, icon: 'none' });
    }
  },

  startTypingEffect(htmlString) {
    this.setData({ isTyping: true, renderedHtml: '' });
    const tokens = [];
    const regex = /(<[^>]+>)|([^<]+)/g;
    let match;

    while ((match = regex.exec(htmlString)) !== null) {
      if (match[1]) {
        tokens.push({ type: 'tag', val: match[1] });
      } else if (match[2]) {
        match[2].split('').forEach((char) => tokens.push({ type: 'char', val: char }));
      }
    }

    if (tokens.length > 480) {
      this.setData({ renderedHtml: htmlString, isTyping: false, scrollTop: 9999 });
      return;
    }

    let currentIndex = 0;
    let currentHtml = '';

    const typeWriter = () => {
      if (currentIndex < tokens.length) {
        let step = 0;
        while (currentIndex < tokens.length && step < 10) {
          currentHtml += tokens[currentIndex].val;
          currentIndex += 1;
          step += 1;
          while (currentIndex < tokens.length && tokens[currentIndex].type === 'tag') {
            currentHtml += tokens[currentIndex].val;
            currentIndex += 1;
          }
        }
        this.setData({ renderedHtml: currentHtml, scrollTop: 9999 });
        setTimeout(typeWriter, 16);
      } else {
        this.setData({ isTyping: false });
      }
    };

    typeWriter();
  },

  onShare() {
    wx.showToast({ title: this.data.i18n.preparingShare, icon: 'none' });
  },

  onExport() {
    wx.showToast({ title: this.data.i18n.generatingPdf, icon: 'loading' });
  },

  onBack() {
    wx.navigateBack({
      fail: () => wx.switchTab({ url: '/pages/dashboard/index' })
    });
  },

  onShareAppMessage() {
    return {
      title: '营销分析报告',
      path: '/pages/report/index'
    };
  }
});
