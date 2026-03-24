# 数据中台系统接口测试文档

## 1. 文档目标
本测试文档用于验证 FastAPI 项目接口的可用性、正确性、稳定性与容错能力，重点覆盖 crawler 数据采集模块（抖音热点 + 小红书搜索）。

## 2. 测试范围
- 健康检查接口
- crawler 新模块接口（重点）
- 现有占位业务接口（crawler/dashboard/competitor/opinion/report）

## 3. 测试环境
- Python: 3.12+
- FastAPI: 0.115.12
- Redis: 可选（不可用时应降级为无缓存模式）
- Playwright: 1.52.0（若运行环境限制子进程，自动 fallback）
- Base URL: `http://127.0.0.1:8000`

## 4. 启动方式
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

## 5. 接口清单

| 模块 | 方法 | 路径 | 说明 |
|---|---|---|---|
| health | GET | `/health` | 服务健康检查 |
| crawler-new | GET | `/api/crawler/fetch` | 并发采集抖音热点和小红书搜索 |
| crawler-old | POST | `/crawler/run` | 旧占位接口 |
| dashboard | GET | `/dashboard/overview` | 看板占位接口 |
| competitor | GET | `/competitor/list` | 竞品占位接口 |
| opinion | GET | `/opinion/analyze` | 舆情占位接口 |
| report | POST | `/report/generate` | 报告占位接口 |

## 6. 重点接口测试（/api/crawler/fetch）

### CRAWLER-001 正常关键词采集
- 前置条件: 服务启动成功
- 请求:
```bash
curl "http://127.0.0.1:8000/api/crawler/fetch?keyword=jiangyou"
```
- 预期:
1. HTTP 状态码为 `200`
2. 返回 JSON 包含 `douyin` 和 `xiaohongshu`
3. `douyin` 为数组，元素包含 `title/hot/rank`
4. `xiaohongshu` 为数组，元素包含 `title/likes/content`

### CRAWLER-002 缺失 keyword 参数
- 请求:
```bash
curl "http://127.0.0.1:8000/api/crawler/fetch"
```
- 预期:
1. HTTP 状态码为 `422`
2. 返回参数校验错误信息

### CRAWLER-003 keyword 仅空格
- 请求:
```bash
curl "http://127.0.0.1:8000/api/crawler/fetch?keyword=%20%20%20"
```
- 预期:
1. HTTP 状态码为 `400`
2. 错误信息为 `keyword cannot be empty`

### CRAWLER-004 缓存命中验证
- 前置条件: Redis 可用
- 步骤:
1. 连续两次请求同一关键词 `soy`
2. 观察第二次响应耗时与日志
- 预期:
1. 两次均返回 `200`
2. 第二次日志出现 `Crawler cache hit. key=crawler:soy`
3. 第二次平均响应时间应小于首次

### CRAWLER-005 Redis 不可用降级
- 前置条件: 停止 Redis 或将 redis 地址改为不可达
- 请求:
```bash
curl "http://127.0.0.1:8000/api/crawler/fetch?keyword=soy"
```
- 预期:
1. HTTP 状态码仍为 `200`
2. 返回结构正确
3. 日志出现缓存读写 warning，但接口不报 500

### CRAWLER-006 Playwright 不可用降级
- 前置条件: 无 Playwright 或运行环境禁止子进程
- 请求:
```bash
curl "http://127.0.0.1:8000/api/crawler/fetch?keyword=soy"
```
- 预期:
1. HTTP 状态码为 `200`
2. `xiaohongshu` 返回 fallback 数据
3. 日志出现 `fallback` 相关 warning

### CRAWLER-007 特殊字符关键词
- 请求:
```bash
curl "http://127.0.0.1:8000/api/crawler/fetch?keyword=%E9%85%B1%E6%B2%B9%2B%E4%BD%8E%E9%92%A0"
```
- 预期:
1. HTTP 状态码为 `200`
2. 返回 JSON 不乱码，字段结构完整

### CRAWLER-008 并发稳定性
- 目标: 验证 gather 并发抓取在高并发访问下的稳定性
- 建议命令:
```bash
# 需要先安装 hey: https://github.com/rakyll/hey
hey -n 100 -c 20 "http://127.0.0.1:8000/api/crawler/fetch?keyword=soy"
```
- 预期:
1. 无大规模 5xx
2. 平均延迟可接受
3. 进程无异常退出

## 7. 基础接口冒烟测试

### HEALTH-001 健康检查
```bash
curl "http://127.0.0.1:8000/health"
```
- 预期:
1. HTTP `200`
2. JSON 为 `{"code":0,"message":"success","data":{"status":"ok"}}`

### BASE-001 旧 crawler 接口
```bash
curl -X POST "http://127.0.0.1:8000/crawler/run" -H "Content-Type: application/json" -d "{}"
```
- 预期:
1. HTTP `200`
2. 统一格式 `code/message/data`

### BASE-002 dashboard 接口
```bash
curl "http://127.0.0.1:8000/dashboard/overview"
```
- 预期:
1. HTTP `200`
2. 统一格式 `code/message/data`

### BASE-003 competitor 接口
```bash
curl "http://127.0.0.1:8000/competitor/list"
```
- 预期:
1. HTTP `200`
2. 统一格式 `code/message/data`

### BASE-004 opinion 接口
```bash
curl "http://127.0.0.1:8000/opinion/analyze"
```
- 预期:
1. HTTP `200`
2. 统一格式 `code/message/data`

### BASE-005 report 接口
```bash
curl -X POST "http://127.0.0.1:8000/report/generate" -H "Content-Type: application/json" -d "{}"
```
- 预期:
1. HTTP `200`
2. 统一格式 `code/message/data`

## 8. 缺陷判定标准
- P0: 接口不可用、频繁 5xx、服务崩溃
- P1: 返回结构不符合约定、关键字段缺失
- P2: 缓存异常导致性能明显下降
- P3: 日志或提示信息不清晰

## 9. 回归建议
每次改动 crawler 逻辑后，至少回归以下用例:
1. CRAWLER-001
2. CRAWLER-003
3. CRAWLER-004
4. CRAWLER-006
5. HEALTH-001

## 10. 自动化建议（后续）
建议新增 `pytest + httpx.AsyncClient` 自动化测试套件，按 `smoke / regression / performance` 分层执行。
