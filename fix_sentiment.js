const fs = require('fs');

function fixFile(filePath) {
    try {
        let content = fs.readFileSync(filePath, 'utf8');
        
        // Let's just fix the i18n directly by replacing the whole i18n object in sentiment/index.js
        const i18nReplacement = `i18n: {
      title: '舆情分析',
      searchIcon: '搜',
      searchPlaceholder: '搜索评论关键字',
      distTitle: '情感分布',
      positive: '正面',
      neutral: '中性',
      negative: '负面',
      hotTitle: '热门关键字',
      trendTitle: '舆情趋势（24小时）',
      commentTitle: '用户评论',
      filterPrefix: '筛选：',
      empty: '暂无匹配评论',
      lineName: '评论量'
    }`;
        
        content = content.replace(/i18n:\s*\{[\s\S]*?lineName:[^\}]+\}/, i18nReplacement);
        fs.writeFileSync(filePath, content, 'utf8');
        console.log('Fixed', filePath);
    } catch(e) {
        console.error(e);
    }
}

fixFile('D:/chenxuan/jingong/jingong/jingong-work/pages/sentiment/index.js');
