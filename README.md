# 营销数据中台

## 项目介绍

营销数据中台是一个集数据采集、清洗、分析和可视化于一体的综合性平台，帮助企业实时监控市场动态、竞品信息和用户舆情。

## 技术栈

### 后端
- **Python 3.10+**：主要开发语言
- **FastAPI**：高性能Web框架
- **SQLAlchemy**：ORM数据库框架
- **Redis**：缓存和数据存储
- **Playwright**：浏览器自动化爬虫
- **DeepSeek AI**：文本分析和情感识别

### 前端
- **微信小程序**：移动端应用
- **ECharts**：数据可视化
- **MobX**：状态管理

## 项目结构

```
jingong/
├── jingong-bakend/          # 后端Python项目
│   ├── backend/
│   │   ├── main.py          # FastAPI应用入口
│   │   ├── core/            # 核心配置（数据库、Redis）
│   │   ├── crawler/         # 爬虫模块
│   │   ├── services/        # 业务逻辑
│   │   ├── models/          # 数据库模型
│   │   └── utils/           # 工具函数
│   └── requirements.txt     # Python依赖
├── jingong-work/            # 小程序前端项目
│   ├── pages/               # 小程序页面
│   ├── components/          # 自定义组件
│   ├── services/            # API服务
│   └── utils/               # 工具函数
├── .gitignore               # Git忽略文件
└── README.md                # 项目说明文档
```

## 安装与运行

### 后端安装

1. **创建虚拟环境**
```bash
cd jingong-bakend
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate    # Windows
```

2. **安装依赖**
```bash
pip install -r backend/requirements.txt
```

3. **配置环境变量**
```bash
# 修改 backend/core/config.py
mysql_url: str = "mysql+pymysql://username:password@db-host:3306/data_platform?charset=utf8mb4"
redis_url: str = "redis://redis-host:6379/0"
ai_api_key: str = "your-api-key"
```

4. **启动服务**
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端安装

1. **打开微信开发者工具**
2. **导入小程序项目**：选择`jingong-work`目录
3. **配置AppID**：在`project.config.json`中设置
4. **编译运行**：点击"编译"按钮

## 功能模块

### 1. 数据采集
- **小红书爬虫**：采集笔记内容、点赞数、评论数
- **京东爬虫**：采集竞品商品信息、价格、促销活动
- **抖音爬虫**：采集热点榜单、舆情数据
- **百度爬虫**：搜索结果分析

### 2. 数据清洗
- **去重**：去除重复数据
- **标准化**：统一数据格式
- **情感分析**：使用AI分析用户情感
- **内容分类**：自动分类内容类型

### 3. 数据可视化
- **仪表盘**：实时数据监控
- **竞品分析**：竞品价格对比
- **舆情分析**：用户情感趋势
- **数据中心**：数据质量评估

### 4. AI报告
- **自动生成**：基于数据自动生成分析报告
- **智能洞察**：提供营销建议
- **报告导出**：支持PDF导出

## API文档

### Swagger文档
```
http://localhost:8000/docs
```

### 主要接口
- **GET /api/crawler/config**：获取爬虫配置
- **POST /api/crawler/config**：保存爬虫配置
- **POST /api/crawler/run**：手动触发爬虫
- **GET /api/crawler/status**：获取爬虫状态
- **GET /api/crawler/fetch**：获取爬虫数据

## 部署说明

### 后端部署

1. **使用Gunicorn**
```bash
pip install gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker backend.main:app --bind 0.0.0.0:8000
```

2. **使用Nginx反向代理**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 前端部署

1. **上传代码**：在微信开发者工具中点击"上传"
2. **提交审核**：登录微信公众平台提交审核
3. **发布上线**：审核通过后发布

## 配置说明

### 数据库配置
```python
# backend/core/config.py
mysql_url: str = "mysql+pymysql://root:123456@localhost:3306/data_platform?charset=utf8mb4"
```

### Redis配置
```python
redis_url: str = "redis://127.0.0.1:6379/0"
```

### AI配置
```python
ai_api_key: str = "your-api-key"
ai_base_url: str = "https://api.deepseek.com"
ai_model: str = "deepseek-chat"
```

## 常见问题

### 1. 爬虫失败
- 检查网络连接
- 检查代理配置
- 检查目标网站反爬机制

### 2. 数据异常
- 检查数据库连接
- 检查数据清洗规则
- 检查API返回格式

### 3. 小程序报错
- 检查AppID配置
- 检查网络请求域名
- 检查微信版本兼容性

## 贡献指南

1. Fork本仓库
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

MIT License
---

**更新时间**：2026-03-24