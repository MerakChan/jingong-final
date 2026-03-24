# 微信小程序对接文档（Crawler 配置与调度）

## 1. 文档目的
本文档用于微信小程序前端对接 FastAPI 的「数据源配置 + 爬虫调度」接口，覆盖配置保存、配置读取、手动触发、状态查询。

## 2. 基础信息
- Base URL（本地开发）：`http://127.0.0.1:8000`
- Swagger：`http://127.0.0.1:8000/docs`
- Content-Type：`application/json`
- 当前平台仅支持：`douyin`

> 小程序真机调试时，`127.0.0.1` 不可用，请替换为可访问的后端 IP 或域名。

## 3. 统一返回格式
所有接口返回：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

判定规则：
- `code === 0`：业务成功
- `code !== 0`：业务失败（例如参数不合法）

## 4. 数据结构

### 4.1 CrawlerConfig
```ts
interface CrawlerConfig {
  platform: 'douyin';
  competitorKeywords: string[];   // 可空
  sentimentKeywords: string[];    // 可空
  frequency: '30min' | '1h';
  lastRunTime: string | null;     // 格式: YYYY-MM-DD HH:mm
  totalCount: number;
}
```

### 4.2 CrawlerStatus
```ts
interface CrawlerStatus {
  lastRunTime: string | null;
  totalCount: number;
  freshness: '高' | '中' | '低';
}
```

## 5. 接口定义

---
### 5.1 获取配置
- 方法：`GET`
- 路径：`/api/crawler/config`

响应 `data` 示例：
```json
{
  "platform": "douyin",
  "competitorKeywords": ["海天", "千禾"],
  "sentimentKeywords": ["零添加"],
  "frequency": "30min",
  "lastRunTime": "2026-03-21 10:00",
  "totalCount": 1200
}
```

---
### 5.2 保存配置
- 方法：`POST`
- 路径：`/api/crawler/config`

请求体：
```json
{
  "platform": "douyin",
  "competitorKeywords": ["海天"],
  "sentimentKeywords": [],
  "frequency": "1h"
}
```

说明：
- `competitorKeywords` 可空数组
- `sentimentKeywords` 可空数组
- 保存成功后会自动启动（或重启）模拟调度器

---
### 5.3 手动触发爬虫
- 方法：`POST`
- 路径：`/api/crawler/run`

请求体：无

响应 `data`：
```json
{
  "status": "running"
}
```

说明：
- 接口返回即表示任务已投递为后台异步执行
- 真正执行完成后，`/api/crawler/status` 会体现最新时间与累计量

---
### 5.4 获取运行状态
- 方法：`GET`
- 路径：`/api/crawler/status`

响应 `data` 示例：
```json
{
  "lastRunTime": "2026-03-21 10:05",
  "totalCount": 1300,
  "freshness": "高"
}
```

`freshness` 规则：
- 5 分钟内：`高`
- 5~30 分钟：`中`
- 超过 30 分钟：`低`

---
### 5.5（可选扩展）抓取详情接口
如果前端页面需要展示抓取明细，可调用：
- `GET /api/crawler/fetch`
- `POST /api/crawler/fetch`

该接口返回热点、竞品、社媒讨论量等明细数据。

## 6. 微信小程序代码示例

### 6.1 请求封装（`utils/http.js`）
```js
const BASE_URL = 'http://127.0.0.1:8000'

function request({ url, method = 'GET', data }) {
  return new Promise((resolve, reject) => {
    wx.request({
      url: BASE_URL + url,
      method,
      data,
      header: { 'Content-Type': 'application/json' },
      success: (res) => {
        const body = res.data || {}
        if (res.statusCode >= 200 && res.statusCode < 300 && body.code === 0) {
          resolve(body.data)
          return
        }
        reject({
          statusCode: res.statusCode,
          message: body.message || 'request failed',
          raw: body,
        })
      },
      fail: (err) => reject(err),
    })
  })
}

module.exports = { request }
```

### 6.2 Crawler API（`api/crawler.js`）
```js
const { request } = require('../utils/http')

function getCrawlerConfig() {
  return request({ url: '/api/crawler/config' })
}

function saveCrawlerConfig(payload) {
  return request({ url: '/api/crawler/config', method: 'POST', data: payload })
}

function runCrawler() {
  return request({ url: '/api/crawler/run', method: 'POST' })
}

function getCrawlerStatus() {
  return request({ url: '/api/crawler/status' })
}

module.exports = {
  getCrawlerConfig,
  saveCrawlerConfig,
  runCrawler,
  getCrawlerStatus,
}
```

### 6.3 页面调用示例（`pages/crawler-config/index.js`）
```js
const api = require('../../api/crawler')

Page({
  data: {
    form: {
      platform: 'douyin',
      competitorKeywords: [],
      sentimentKeywords: [],
      frequency: '30min',
    },
    status: {
      lastRunTime: null,
      totalCount: 0,
      freshness: '低',
    },
    loading: false,
  },

  async onLoad() {
    await this.loadConfigAndStatus()
  },

  async loadConfigAndStatus() {
    this.setData({ loading: true })
    try {
      const [config, status] = await Promise.all([
        api.getCrawlerConfig(),
        api.getCrawlerStatus(),
      ])
      this.setData({ form: config, status })
    } catch (e) {
      wx.showToast({ title: '加载失败', icon: 'none' })
    } finally {
      this.setData({ loading: false })
    }
  },

  async onSaveConfig() {
    try {
      await api.saveCrawlerConfig(this.data.form)
      wx.showToast({ title: '保存成功', icon: 'success' })
      await this.loadConfigAndStatus()
    } catch (e) {
      wx.showToast({ title: e.message || '保存失败', icon: 'none' })
    }
  },

  async onManualRun() {
    try {
      await api.runCrawler()
      wx.showToast({ title: '已触发采集', icon: 'success' })
      setTimeout(() => this.loadConfigAndStatus(), 1000)
    } catch (e) {
      wx.showToast({ title: e.message || '触发失败', icon: 'none' })
    }
  },
})
```

## 7. 前端联调步骤（推荐）
1. 启动后端：`python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload`
2. 打开 Swagger 检查 4 个核心接口都可访问
3. 小程序先调用 `GET /api/crawler/config` 渲染页面默认值
4. 点击保存调用 `POST /api/crawler/config`
5. 点击“立即抓取”调用 `POST /api/crawler/run`
6. 1 秒后轮询 `GET /api/crawler/status`，刷新时间、累计量、新鲜度

## 8. 对接注意事项
- `platform` 非 `douyin` 会返回业务错误
- 关键词为空数组是合法场景，后端会跳过筛选统计
- 模拟调度周期映射：
  - `30min` -> 每 60 秒执行一次
  - `1h` -> 每 120 秒执行一次
- 小程序需在「开发设置」中配置合法 request 域名

## 9. 验收标准（前端）
- 可加载并展示当前配置
- 可保存配置并立即回显
- 可手动触发采集
- 可实时看到 `lastRunTime / totalCount / freshness` 变化
