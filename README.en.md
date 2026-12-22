# TravelMate AI 🌍✈️

<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/Language-简体中文-red" alt="简体中文"></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-blue" alt="English"></a>
</p>

A multi-agent travel assistant built with FastAPI + LangGraph and a Next.js 14 frontend. Search flights, discover hotels, and explore destinations in natural language, with long-term memory and persistent conversations.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-blue.svg)](https://www.typescriptlang.org/)

## Features

- **Multi-agent orchestration**: A supervisor delegates to flight, hotel, and destination specialists, with a 3-hop limit to avoid loops
- **Chinese hotel specialist**: Input language is detected automatically — Chinese queries go to a dedicated Chinese hotel agent (CNY default, Chinese-language web sources prioritized for RMB price figures), English queries go to the English hotel agent. Currency follows the user's input, and prices are clearly labeled as web-search reference rates rather than live quotes
- **Region-aware flight sources**: Mainland China routes use VariFlight (飞常准) Aviation MCP; international and HK/Macao/Taiwan routes use API.SH (Trip.com). Quotes include tax breakdowns and source notes
- **Persistent conversations**: SQLite-backed chat history with an independent `thread_id` per agent; conversations survive refreshes and backend restarts
- **Long-term memory**: Automatically extracts durable facts (name, home city, travel preferences) across sessions, with view/clear APIs
- **Date awareness**: Injects the current Asia/Shanghai date into the system context so relative dates like "tomorrow" or "next Friday" resolve correctly
- **Frontend UX**: Chinese/English UI, customizable chat backgrounds, memory management panel, one-click new chat

## Architecture

```mermaid
flowchart LR
    U[Next.js Frontend] -->|POST /api/v1/*/search| API[FastAPI]
    API --> S[Supervisor<br/>team_agent.py]
    S -->|Flights| F[flight_agent]
    S -->|Hotels| H[hotels_agent]
    S -->|Destinations| D[destination_agent]
    S -->|Simple answers| S
    F --> V{Domestic route?}
    V -->|Yes| VF[VariFlight AI<br/>Aviation MCP]
    V -->|No| AS[API.SH<br/>Trip.com]
    F --> AV[Aviationstack<br/>flight status]
    H --> TV[Tavily Search]
    D --> TV
    API --> DB[(SQLite<br/>messages / memories)]
    API -.async extract.-> DB
```

## Tech Stack

| Layer | Choice |
|---|---|
| Frontend | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS |
| Backend | FastAPI, LangGraph, LangChain, Pydantic v2 |
| LLM | DeepSeek (`deepseek-chat`, OpenAI-compatible API) |
| Storage | SQLite (WAL mode, `data/travel_agent.db`) |
| Data providers | VariFlight Aviation MCP, API.SH (Trip.com), Aviationstack, Tavily |

## Directory Structure

```
backend/app/
  main.py                FastAPI entry (clears proxy env vars, CORS, routers)
  core/config.py         settings
  api/                   flights / hotels / destinations / team / memory routers
src/
  agents/                team_agent (supervisor), flight/hotels/destination_agent, agent_utils
  tools/                 search_flights, hotels_tools, destination_tools
  prompts/agents_prompts.py  system prompts
  utils/
    api_clients.py       API.SH, VariFlight MCP, Aviationstack clients
    domestic.py          mainland-China route detection and city-code mapping
    conversation_store.py  SQLite conversation store
    memory.py            long-term memory extraction and injection
    help.py              ChatDeepSeek, date/time injection
frontend/
  app/page.tsx           entry page
  components/            chat interface, settings panel, background layer, etc.
  contexts/              agent / background / language contexts
  lib/                   i18n, thread_id management, background presets
  services/api-service.tsx
```

## Quick Start

**Requirements**: Python 3.10+, Node.js 18+, npm; [uv](https://github.com/astral-sh/uv) recommended

### 1. Create `.env` (required)

**Create a file named `.env` in the repository root** (`.env` is the config file; `.venv` is the Python virtual environment — do not confuse them). You can copy the template:

```bash
cp .env.example .env
```

Then open `.env` and **fill in at least these 5 required entries** (put the real value after `=`, without quotes):

```bash
DEEPSEEK_API_KEY=
FLIGHT_AGENT_MODEL_ID=deepseek-chat
HOTEL_AGENT_MODEL_ID=deepseek-chat
APISH_API_KEY=
VARIFLIGHT_API_KEY=
```

Optional entries (leave empty to disable the corresponding feature):

```bash
AVIATIONSTACK_API_KEY=   # flight status lookup
TAVILY_API_KEY=          # hotel / destination web search
FLIGHT_CURRENCY=CNY      # international fare currency
```

> `.env` is listed in `.gitignore` and is **never committed**. Enter the VariFlight key as the raw `sk-...` string without quotes.

| Variable | Required | Purpose | Where to get it |
|---|---|---|---|
| `DEEPSEEK_API_KEY` | Yes | LLM key for all agents | https://platform.deepseek.com |
| `FLIGHT_AGENT_MODEL_ID` | Yes | Flight agent model, e.g. `deepseek-chat` | — |
| `HOTEL_AGENT_MODEL_ID` | Yes | Hotel (and other agents) model | — |
| `APISH_API_KEY` | Yes | International / HK-Macao-Taiwan flights (API.SH) | https://api.sh |
| `VARIFLIGHT_API_KEY` | Yes | Mainland China domestic flights (VariFlight AI) | https://ai.variflight.com/keys |
| `AVIATIONSTACK_API_KEY` | No | Flight status lookup | https://aviationstack.com |
| `TAVILY_API_KEY` | No | Hotel / destination web search | https://tavily.com |
| `FLIGHT_CURRENCY` | No | International fare currency, defaults to `CNY` | — |

### 2. Backend

```bash
# From the repository root
uv sync
source .venv/bin/activate

# Start (port 8001, matching the frontend default)
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8001
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
```

To override the backend URL, create `frontend/.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8001
```

## API Documentation

All endpoints accept `POST` with `{"query": "...", "thread_id": "optional, auto-generated if omitted"}`.

| Endpoint | Description |
|---|---|
| `POST /api/v1/team/search` | Supervisor coordination (best for complex / multi-leg trips) |
| `POST /api/v1/flights/search` | Flight specialist |
| `POST /api/v1/hotels/search` | Hotel specialist |
| `POST /api/v1/destinations/search` | Destination specialist |
| `GET /api/v1/memory` | List long-term memories `{"memories": {...}}` |
| `DELETE /api/v1/memory` | Clear all memories |
| `DELETE /api/v1/memory/{key}` | Delete a single memory |

Example request:

```bash
curl -X POST http://localhost:8001/api/v1/flights/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Cheapest flights from Zhengzhou to Hangzhou tomorrow", "thread_id": "my-thread-1"}'
```

Example response:

```json
{
  "response": "Here are the flights from Zhengzhou to Hangzhou tomorrow...",
  "agent_id": "flight",
  "thread_id": "my-thread-1",
  "timestamp": "2026-12-22T02:37:03Z",
  "messages_count": 2
}
```

## Flight Data Source Routing

`search_flight` and `book_flight_manually` choose the provider automatically:

| Route | Provider | Notes |
|---|---|---|
| Mainland China ↔ Mainland China | VariFlight `getFlightPriceByCities` | CNY fares, economy/business lowest price, list price, discount, seats left, plus **airport construction fee + fuel surcharge** (excluded from base fare) |
| International / HK-Macao-Taiwan | API.SH (Trip.com international site) | CNY display, taxes included; may differ from mainland China OTAs |

Detection lives in `src/utils/domestic.py`: a route is domestic only when both endpoints are in the Mainland airport/city set; airport-to-city mappings such as `PEK/PKX → BJS`, `PVG/SHA → SHA`, `CTU/TFU → CTU` are included.

## Local Data

- `data/travel_agent.db`: SQLite with `messages` (conversation history) and `memories` (long-term memory)
- `data/`, `.env`, `.workbuddy/` are all in `.gitignore` and never committed
- Reset conversations: click "New Chat" in the UI, or delete `data/travel_agent.db`

## License

MIT
