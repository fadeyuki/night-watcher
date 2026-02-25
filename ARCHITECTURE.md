# Night-Watcher Architecture

## Overview

Night-Watcher is an intelligent on-call AI agent that automates incident response, debugging, and knowledge management.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Night-Watcher Service                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Slack      │  │    Feishu    │  │    Sentry    │          │
│  │   Hook       │  │    Hook      │  │    Hook      │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                 │                   │
│         └─────────────────┴─────────────────┘                   │
│                           │                                     │
│                  ┌────────▼────────┐                            │
│                  │  Ingestion API  │                            │
│                  │  (FastAPI)      │                            │
│                  └────────┬────────┘                            │
│                           │                                     │
│         ┌─────────────────┼─────────────────┐                   │
│         │                 │                 │                   │
│  ┌──────▼───────┐  ┌──────▼───────┐  ┌──────▼───────┐          │
│  │   Event      │  │   Router     │  │   Response   │          │
│  │   Processor  │  │   Engine     │  │   Generator  │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                 │                   │
│  ┌──────▼─────────────────▼───────┐  ┌──────▼───────┐          │
│  │      Memory Layer              │  │  DAP Client  │          │
│  │  ┌────────┐  ┌────────────┐    │  │  Debugger    │          │
│  │  │ Vector │  │ Structured │    │  │  Engine      │          │
│  │  │   DB   │  │    DB      │    │  └──────────────┘          │
│  │  └────────┘  └────────────┘    │                              │
│  └────────────────────────────────┘                              │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
night-watcher/
├── config/
│   ├── __init__.py
│   ├── settings.py              # Configuration management (Pydantic Settings)
│   └── logging_config.py        # Structured logging setup
│
├── hooks/                       # Webhook Ingestion Layer
│   ├── __init__.py
│   ├── base.py                  # BaseHook abstract class
│   ├── slack_hook.py            # Slack events/mentions
│   ├── feishu_hook.py           # Feishu (Lark) bot events
│   ├── sentry_hook.py           # Sentry alert webhooks
│   └── prometheus_hook.py       # Prometheus Alertmanager webhooks
│
├── memory/                      # Hybrid Memory Layer
│   ├── __init__.py
│   ├── vector_store.py          # ChromaDB/Qdrant operations
│   ├── structured_store.py      # SQLite/PostgreSQL operations
│   ├── document_store.py        # File-based storage for large artifacts
│   └── memory_manager.py        # Unified interface for all storage
│
├── processors/                  # Event Processing Layer
│   ├── __init__.py
│   ├── event_classifier.py      # Classify incoming events
│   ├── context_enricher.py      # Fetch relevant context from memory
│   └── router.py                # Route events to appropriate handlers
│
├── handlers/                    # Business Logic Layer
│   ├── __init__.py
│   ├── base_handler.py          # BaseHandler abstract class
│   ├── query_handler.py         # Handle user questions
│   ├── alert_handler.py         # Handle monitoring alerts
│   └── retro_handler.py         # Handle periodic retrospectives
│
├── debugger/                    # DAP Debug Client
│   ├── __init__.py
│   ├── dap_client.py            # DAP protocol client
│   ├── session_manager.py       # Manage debug sessions
│   └── adapters/
│       ├── __init__.py
│       ├── python_adapter.py    # Python debugging via debugpy
│       └── node_adapter.py      # Node.js debugging
│
├── responses/                   # Response Generation
│   ├── __init__.py
│   ├── templates.py             # Response templates
│   ├── context_assembler.py     # Gather context for LLM
│   └── generator.py             # LLM-powered response generation
│
├── api/                         # FastAPI Application
│   ├── __init__.py
│   ├── app.py                   # FastAPI app initialization
│   └── routes/
│       ├── __init__.py
│       ├── hooks.py             # Webhook endpoints
│       ├── health.py            # Health check endpoints
│       └── admin.py             # Admin/management endpoints
│
├── scheduler/                   # Periodic Tasks
│   ├── __init__.py
│   └── retro_scheduler.py       # Monthly retrospective scheduler
│
├── models/                      # Data Schemas (Pydantic)
│   ├── __init__.py
│   ├── events.py                # Event schemas
│   ├── storage.py               # Storage model schemas
│   └── responses.py             # Response schemas
│
├── tests/
│   ├── conftest.py              # Pytest fixtures
│   ├── hooks/
│   ├── memory/
│   ├── processors/
│   └── handlers/
│
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml       # Service orchestration
│
├── .env.example                 # Environment variable template
├── requirements.txt             # Python dependencies
├── pyproject.toml               # Project metadata & tool config
└── main.py                      # Entry point
```

---

## Core Components

### 1. Hook System (Ingestion Layer)

**Purpose:** Receive and normalize incoming events from external services.

**Design Principles:**
- Each hook extends `BaseHook` abstract class
- Hooks normalize data to common `Event` schema
- Hooks are stateless; all state stored in Memory Layer
- Support signature verification (optional, added later)

**Event Flow:**
```
External Service → Webhook Endpoint → Hook Parser → Normalized Event → Event Queue
```

**Hook Implementations:**

| Hook | Source | Event Types |
|------|--------|-------------|
| SlackHook | Slack Bot | user_mention, user_command, message |
| FeishuHook | Feishu/Lark Bot | user_mention, user_command |
| SentryHook | Sentry Webhook | error_alert, performance_alert |
| PrometheusHook | Alertmanager | alert_fired, alert_resolved |

---

### 2. Memory Layer (Hybrid Storage)

**Purpose:** Store and retrieve project knowledge, conversation history, and debugging context.

**Three-Tier Storage:**

```
┌─────────────────────────────────────────────────────────┐
│                    MemoryManager                         │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │   Vector    │  │ Structured  │  │  Document   │     │
│  │   Store     │  │   Store     │  │   Store     │     │
│  │  (ChromaDB) │  │  (SQLite)   │  │  (JSON/S3)  │     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
│        │                │                │              │
│   Semantic         Relational        Large Artifacts    │
│   Search           Metadata          (logs, traces)     │
└─────────────────────────────────────────────────────────┘
```

**Data Models:**

| Collection/Table | Purpose | Fields |
|-----------------|---------|--------|
| `incidents` | Alert history | id, service, severity, timestamp, resolution, embeddings |
| `conversations` | User interactions | id, user, channel, messages, context |
| `solutions` | Known fixes | id, problem_pattern, solution, code_snippets |
| `codebase_index` | Code context | file_path, content_hash, embeddings, symbols |
| `documents` | Full artifacts | id, type, content, metadata |

---

### 3. Event Processor & Router

**Purpose:** Analyze incoming events and route to appropriate handlers.

**Classification:**

```
Event → Extract Features → Classify Type → Enrich Context → Route
```

**Event Types:**

| Type | Handler | Action |
|------|---------|--------|
| `UserQuery` | QueryHandler | Answer using memory + LLM |
| `AlertIncident` | AlertHandler | Debug + generate fix plan |
| `ScheduledRetro` | RetroHandler | Review + optimization plan |

---

### 4. DAP Client (Debugger)

**Purpose:** Connect to running services for live debugging via Debug Adapter Protocol.

**Architecture:**
```
┌─────────────────┐         ┌─────────────────┐
│  Night-Watcher  │         │  Target Service │
│   DAP Client    │◄───────►│  (DAP Server)   │
│                 │         │                 │
│  - Connect      │         │  debugpy /      │
│  - Set Breaks   │         │  vscode-js      │
│  - Inspect      │         │  lldb           │
│  - Evaluate     │         │                 │
└─────────────────┘         └─────────────────┘
```

**DAP Operations:**
- `initialize()` - Start debug session
- `set_breakpoint(file, line)` - Set breakpoint
- `continue()` - Resume execution
- `stack_trace(thread)` - Get call stack
- `variables(scope)` - Inspect variables
- `evaluate(expression)` - Run expression

**Language Adapters:**

| Language | Adapter | Port |
|----------|---------|------|
| Python | `python_adapter.py` (debugpy) | 5678 |
| Node.js | `node_adapter.py` | 9229 |
| Go | (future) | TBD |

---

### 5. Response Generator

**Purpose:** Generate human-readable responses and action plans.

**Pipeline:**
```
Context Assembler → LLM Prompt → Response Template → Format → Send
```

**Response Types:**
- `QueryResponse` - Answer to user question
- `IncidentPlan` - Debug findings + fix steps
- `RetroReport` - Optimization recommendations

---

## Data Flow Examples

### Example 1: User Question via Slack

```
1. User: "@night-watcher How do we handle rate limiting?"
2. SlackHook → parses message → UserQuery event
3. EventClassifier → identifies as "documentation query"
4. ContextEnricher → searches vector DB for rate limiting docs
5. QueryHandler → assembles context + calls LLM
6. ResponseGenerator → formats answer
7. SlackHook → sends response to channel
```

### Example 2: Sentry Alert

```
1. Sentry → webhook → /hooks/sentry
2. SentryHook → parses alert → AlertIncident event
3. EventClassifier → identifies as "error alert"
4. ContextEnricher → fetches similar incidents + code context
5. AlertHandler → initiates DAP debug session
6. DAPClient → connects to service → inspects state
7. ResponseGenerator → creates fix plan
8. SlackHook → posts incident thread with analysis
```

### Example 3: Monthly Retrospective

```
1. Scheduler → triggers monthly retro
2. RetroHandler → queries all incidents + conversations
3. Analyzes patterns (frequent errors, slow responses)
4. Reviews codebase changes
5. Generates optimization report
6. Posts summary to team channel
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/hooks/slack` | Slack webhook |
| POST | `/hooks/feishu` | Feishu webhook |
| POST | `/hooks/sentry` | Sentry alert webhook |
| POST | `/hooks/prometheus` | Prometheus webhook |
| GET | `/health` | Health check |
| GET | `/health/ready` | Readiness check |
| GET | `/admin/incidents` | List incidents (admin) |
| GET | `/admin/memory` | Inspect memory (admin) |

---

## Configuration

### Environment Variables

```bash
# Service Configuration
SERVICE_HOST=0.0.0.0
SERVICE_PORT=8000
LOG_LEVEL=info

# LLM Configuration
ANTHROPIC_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-4-6

# Vector Database
VECTOR_DB_TYPE=chromadb  # or qdrant
VECTOR_DB_PATH=./data/vectors
# Or for Qdrant:
# QDRANT_URL=http://localhost:6333

# Structured Database
DATABASE_URL=sqlite+aiosqlite:///./data/night-watcher.db
# Or for PostgreSQL:
# DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/night-watcher

# Slack Integration
SLACK_BOT_TOKEN=xoxb-...
SLACK_SIGNING_SECRET=...

# Feishu Integration
FEISHU_APP_ID=...
FEISHU_APP_SECRET=...

# Sentry Integration
SENTRY_WEBHOOK_SECRET=...

# DAP Configuration
DAP_TIMEOUT=30
```

---

## Technology Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Web Framework | FastAPI | Async, auto-docs, Pydantic |
| Config | Pydantic Settings | Type-safe, env-based |
| Vector DB | ChromaDB | Simple, embeddable, good Python client |
| Structured DB | SQLite (dev) / PostgreSQL (prod) | Simple start, scalable |
| Logging | structlog | Structured, async-friendly |
| HTTP Client | httpx | Async, modern API |
| LLM | Anthropic API | High-quality reasoning |
| DAP | `dap` library | Native Python DAP client |
| Scheduling | APScheduler | Simple, reliable |

---

## Security Considerations

1. **Webhook Verification**: Validate signatures (Slack, Sentry)
2. **Token Storage**: Use environment variables or secrets manager
3. **Access Control**: Admin endpoints require authentication
4. **Data Encryption**: Encrypt sensitive data at rest
5. **Audit Logging**: Log all incidents and responses

---

## Deployment

### Docker Compose (Development)

```yaml
services:
  night-watcher:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    environment:
      - DATABASE_URL=sqlite+aiosqlite:///./data/night-watcher.db
      - VECTOR_DB_PATH=./data/vectors

  qdrant:  # Optional, if using Qdrant
    image: qdrant/qdrant
    ports:
      - "6333:6333"
    volumes:
      - ./data/qdrant:/qdrant/storage
```

### Production Considerations

- Use PostgreSQL for structured storage
- Use Qdrant (separate service) for vector storage
- Add Redis for caching and task queue
- Use gunicorn + uvicorn workers
- Add Prometheus metrics endpoint
- Configure structured logging to stdout
