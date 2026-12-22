# TravelMate AI 🌍✈️

<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/Language-简体中文-red" alt="简体中文"></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-blue" alt="English"></a>
</p>

多智能体旅行助手：FastAPI + LangGraph 后端，Next.js 14 前端。用自然语言查航班、找酒店、逛目的地，带长期记忆和会话持久化。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-blue.svg)](https://www.typescriptlang.org/)

## 功能特性

- **多智能体协作**：Supervisor 调度航班、酒店、目的地三个专家智能体；最多 3 跳，杜绝死循环
- **中文酒店专员**：根据输入自动判断语种，中文输入走中文酒店专员（默认 CNY 人民币，中文网络搜索优先命中含人民币价格的攻略/评测），英文输入走英文酒店专员；币种随输入判断，价格明确标注为「网络搜索参考价，非实时房价」
- **航班数据源自动分流**：中国大陆航线走飞友（飞常准）Aviation MCP，港澳台及国际航线走 API.SH（Trip.com）；报价附带税费明细与来源说明
- **会话持久化**：SQLite 存储消息历史，每个智能体独立 `thread_id`，刷新页面/重启后端对话不丢
- **长期记忆**：自动从对话中抽取姓名、常住城市、旅行偏好等事实，跨会话生效；支持查看与清除
- **实时日期感知**：系统提示词注入 Asia/Shanghai 当前日期，能正确解析「明天」「下周五」
- **前端体验**：中英双语、自定义对话背景、AI 记忆管理面板、一键新对话

## 架构

```mermaid
flowchart LR
    U[Next.js 前端] -->|POST /api/v1/*/search| API[FastAPI]
    API --> S[Supervisor<br/>team_agent.py]
    S -->|航班| F[flight_agent]
    S -->|酒店| H[hotels_agent]
    S -->|目的地| D[destination_agent]
    S -->|简单问题| S
    F --> V{国内航线?}
    V -->|是| VF[飞友 AI 开放平台<br/>Aviation MCP]
    V -->|否| AS[API.SH<br/>Trip.com]
    F --> AV[Aviationstack<br/>航班状态]
    H --> TV[Tavily Search]
    D --> TV
    API --> DB[(SQLite<br/>messages / memories)]
    API -.异步抽取.-> DB
```

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Next.js 14（App Router）、React 18、TypeScript、Tailwind CSS |
| 后端 | FastAPI、LangGraph、LangChain、Pydantic v2 |
| 模型 | DeepSeek（`deepseek-chat`，OpenAI 兼容接口） |
| 存储 | SQLite（WAL 模式，`data/travel_agent.db`） |
| 数据源 | 飞友 Aviation MCP、API.SH（Trip.com）、Aviationstack、Tavily |

## 目录结构

```
backend/app/
  main.py                FastAPI 入口（清代理环境变量、CORS、路由注册）
  core/config.py         配置
  api/                   flights / hotels / destinations / team / memory 路由
src/
  agents/                team_agent（Supervisor）、flight/hotels/destination_agent、agent_utils
  tools/                 search_flights、hotels_tools、destination_tools
  prompts/agents_prompts.py  各智能体提示词
  utils/
    api_clients.py        API.SH、VariFlight MCP、Aviationstack 客户端
    domestic.py           中国大陆航线判定与城市码映射
    conversation_store.py SQLite 会话存储
    memory.py             长期记忆抽取与注入
    help.py               ChatDeepSeek、日期注入
frontend/
  app/page.tsx           页面入口
  components/            聊天界面、设置面板、背景层等
  contexts/              agent / background / language 上下文
  lib/                   i18n、thread_id 管理、背景预设
  services/api-service.tsx
```

## 快速开始

**环境要求**：Python 3.10+、Node.js 18+、npm；推荐 [uv](https://github.com/astral-sh/uv)

### 1. 创建 `.env` 配置文件（必做）

**在项目根目录创建名为 `.env` 的文件**（注意：`.env` 是配置文件，`.venv` 是 Python 虚拟环境目录，别写错）。可以直接复制模板：

```bash
cp .env.example .env
```

然后打开 `.env`，**至少填写以下 5 个必填项**（`=` 后面填真实值，不要加引号）：

```bash
DEEPSEEK_API_KEY=
FLIGHT_AGENT_MODEL_ID=deepseek-chat
HOTEL_AGENT_MODEL_ID=deepseek-chat
APISH_API_KEY=
VARIFLIGHT_API_KEY=
```

选填项（留空则对应功能不可用）：

```bash
AVIATIONSTACK_API_KEY=   # 航班状态查询
TAVILY_API_KEY=          # 酒店 / 目的地网络搜索
FLIGHT_CURRENCY=CNY      # 国际机票币种
```

> `.env` 已在 `.gitignore` 中，**永远不会提交**。飞友 key 直接填 `sk-` 开头的原始字符串，不要带引号。

| 变量 | 必需 | 用途 | 获取方式 |
|---|---|---|---|
| `DEEPSEEK_API_KEY` | 是 | 所有智能体使用的模型 | https://platform.deepseek.com |
| `FLIGHT_AGENT_MODEL_ID` | 是 | 航班智能体模型名，如 `deepseek-chat` | — |
| `HOTEL_AGENT_MODEL_ID` | 是 | 酒店（及其他智能体）模型名 | — |
| `APISH_API_KEY` | 是 | 国际/港澳台航班搜索（API.SH） | https://api.sh |
| `VARIFLIGHT_API_KEY` | 是 | 国内航班搜索（飞友 AI 开放平台） | https://ai.variflight.com/keys |
| `AVIATIONSTACK_API_KEY` | 否 | 航班状态查询 | https://aviationstack.com |
| `TAVILY_API_KEY` | 否 | 酒店/目的地网络搜索 | https://tavily.com |
| `FLIGHT_CURRENCY` | 否 | 国际机票币种，默认 `CNY` | — |

### 2. 后端

```bash
# 在项目根目录
uv sync
source .venv/bin/activate

# 启动（端口 8001，与前端默认配置一致）
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8001
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
```

如需修改后端地址，在 `frontend/` 下新建 `.env.local`：

```bash
NEXT_PUBLIC_API_URL=http://localhost:8001
```

## API 文档

所有接口为 `POST`，请求体：`{"query": "...", "thread_id": "可选，缺省自动生成"}`

| 端点 | 说明 |
|---|---|
| `POST /api/v1/team/search` | 团队协调（自动分配专家，适合复杂/多段行程） |
| `POST /api/v1/flights/search` | 航班专家 |
| `POST /api/v1/hotels/search` | 酒店专家 |
| `POST /api/v1/destinations/search` | 目的地专家 |
| `GET /api/v1/memory` | 查看长期记忆 `{"memories": {...}}` |
| `DELETE /api/v1/memory` | 清空长期记忆 |
| `DELETE /api/v1/memory/{key}` | 删除单条记忆 |

请求示例：

```bash
curl -X POST http://localhost:8001/api/v1/flights/search \
  -H "Content-Type: application/json" \
  -d '{"query": "郑州到杭州明天有什么航班？便宜点的", "thread_id": "my-thread-1"}'
```

响应示例：

```json
{
  "response": "明天（2026-12-23）郑州 → 杭州 的航班……",
  "agent_id": "flight",
  "thread_id": "my-thread-1",
  "timestamp": "2026-12-22T02:37:03Z",
  "messages_count": 2
}
```

## 航班数据源说明

`search_flight` / `book_flight_manually` 会根据航线自动选择数据源：

| 航线 | 数据源 | 说明 |
|---|---|---|
| 中国大陆 ↔ 中国大陆 | 飞友（飞常准）`getFlightPriceByCities` | 人民币报价，返回经济舱/公务舱最低价、原价、折扣、余座、**基建费 + 燃油费**（不含在裸票价内） |
| 国际、港澳台 | API.SH（Trip.com 国际站） | 人民币展示，含税价；与国内 OTA 平台价格可能不同 |

判定逻辑在 `src/utils/domestic.py`：出发与到达均在 Mainland 机场/城市集合内才视为国内；`PEK/PKX→BJS`、`PVG/SHA→SHA`、`CTU/TFU→CTU` 等机场→城市码映射也在其中。

## 本地数据

- `data/travel_agent.db`：SQLite，`messages`（会话历史）与 `memories`（长期记忆）两张表
- `data/`、`.env`、`.workbuddy/` 均已在 `.gitignore` 中，不会提交到仓库
- 重置会话：前端点「新对话」，或删除 `data/travel_agent.db`

## License

MIT
