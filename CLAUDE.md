# Night-Watcher Project

## GitHub Repository

**URL:** https://github.com/fadeyuki/night-watcher.git

## Quick Commands

```bash
# Run locally
python main.py

# Run with uvicorn
uvicorn main:app --reload

# Run tests
pytest

# Build Docker image
cd docker && docker-compose up -d
```

## Project Status

- [x] Project scaffolding
- [x] Configuration management
- [x] Memory layer (vector + structured + document)
- [x] Hook system (Slack, Feishu, Sentry, Prometheus)
- [x] FastAPI application with routes
- [x] Basic tests
- [ ] Event processor & router
- [ ] Query/Alert/Retro handlers
- [ ] LLM response generation
- [ ] DAP debugger client
- [ ] Periodic retrospective scheduler

## Next Steps

1. Implement event classifier and router (`processors/`)
2. Implement handlers (`handlers/`)
3. Add LLM integration for responses
4. Implement DAP client for debugging
5. Add scheduler for periodic tasks

See `ARCHITECTURE.md` for full design documentation.
