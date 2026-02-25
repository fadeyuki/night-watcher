# Getting Started with Night-Watcher

## Prerequisites

- Python 3.11 or higher
- pip or uv for package management

## Installation

### 1. Install Dependencies

```bash
cd /home/fadeashe/project/night-watcher
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your configuration
# Required for development:
# - ANTHROPIC_API_KEY (for LLM features)
# - SLACK_BOT_TOKEN (for Slack integration)
# - SLACK_SIGNING_SECRET (for Slack verification)
```

### 3. Run the Service

```bash
# Development mode with auto-reload
python main.py

# Or using uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Verify Installation

Open your browser and navigate to:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Testing Webhooks

### Test Slack Hook

```bash
curl -X POST http://localhost:8000/hooks/slack \
  -H "Content-Type: application/json" \
  -d '{
    "event": {
      "type": "message",
      "text": "@night-watcher Hello!",
      "user": "U123",
      "channel": "C123"
    }
  }'
```

### Test Sentry Hook

```bash
curl -X POST http://localhost:8000/hooks/sentry \
  -H "Content-Type: application/json" \
  -d '{
    "id": "123456",
    "project": {"name": "test-service"},
    "level": "error",
    "message": "Test error"
  }'
```

## Running Tests

```bash
pytest
```

## Docker Deployment

```bash
cd docker
docker-compose up -d
```

## Project Structure

```
night-watcher/
├── config/              # Configuration and logging
├── hooks/               # Webhook handlers (Slack, Feishu, Sentry, Prometheus)
├── memory/              # Memory layer (vector + structured + document)
├── models/              # Pydantic schemas
├── api/                 # FastAPI application and routes
├── processors/          # Event processing (to be implemented)
├── handlers/            # Business logic handlers (to be implemented)
├── debugger/            # DAP client (to be implemented)
├── responses/           # Response generation (to be implemented)
├── scheduler/           # Periodic tasks (to be implemented)
└── tests/               # Test suite
```

## Next Steps

The core scaffolding is complete. To continue development:

1. **Implement Event Processor** (`processors/`) - Classify and route events
2. **Implement Handlers** (`handlers/`) - Query, alert, and retro handlers
3. **Add LLM Integration** (`responses/generator.py`) - Claude API integration
4. **Implement DAP Client** (`debugger/`) - Debug Adapter Protocol client
5. **Add Scheduler** (`scheduler/`) - Periodic retrospective triggers

See `ARCHITECTURE.md` for detailed design documentation.
