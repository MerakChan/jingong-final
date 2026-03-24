const fs = require('fs');
const path = require('path');

// 读取文件并移除BOM头
function removeBom(filePath) {
    const content = fs.readFileSync(filePath, 'utf8');
    const cleanedContent = content.replace(/^\ufeff/, '');
    fs.writeFileSync(filePath, cleanedContent, 'utf8');
    console.log(`已修复: ${filePath}`);
}

// 修复app.json
removeBom(path.join(__dirname, 'jingong-work', 'app.json'));

// 修复data-config.wxss
removeBom(path.join(__dirname, 'jingong-work', 'pages', 'dashboard', 'data-config.wxss'));

// 修复report/index.wxss
removeBom(path.join(__dirname, 'jingong-work', 'pages', 'report', 'index.wxss'));

// 修复data-config.js
removeBom(path.join(__dirname, 'jingong-work', 'pages', 'dashboard', 'data-config.js'));

console.log('所有BOM头已成功移除，文件编码已修复！');
