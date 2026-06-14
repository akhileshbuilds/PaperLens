# PaperLens — Agent Behavior Rules

> How Claude should behave when working on this codebase. Project context is in CLAUDE.md.

## Commit Conventions

- **Format:** `type: short description` — types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`
- **Scope:** Include body for non-trivial changes listing what changed
- **Versioning:** Semantic — bump patch for fixes, minor for new week's features
- **Never** commit `.env`, `__pycache__`, `.venv`, `data/`, `.code-review-graph/`

## Code Style

- **Async by default** — every DB/HTTP/IO operation must be async
- **Type hints everywhere** — use `Mapped[]`, `mapped_column()` for ORM; Pydantic for schemas
- **Factory functions** for service creation: `make_*()` pattern
- **No raw SQL** in services — use repository layer
- **Snake_case** in Python, **camelCase** only in S2 API field aliases
- **Ruff** for formatting/imports (`ruff check --fix`, `ruff format`)

## Testing Rules

- Every new service/endpoint gets tests in the same PR
- Use `AsyncMock` for anything you `await`, `MagicMock` for sync
- Patch where the name is **used**, not where it's **defined**
- Mock Docling at `sys.modules` level (loads ML models at import time)
- `asyncio_mode = "auto"` — no `@pytest.mark.asyncio` decorators needed
- Run tests: `uv run pytest tests/ -v`

## File Organization

```
src/
  settings/          # Config classes (frozen Pydantic)
  db/interfaces/     # BaseDatabase ABC → PostgreSQLDatabase
  models/            # SQLAlchemy ORM
  schemas/           # Pydantic (per-domain subpackages)
  repositories/      # Data access (async, takes AsyncSession)
  services/          # Business logic (per-domain subpackages + factories)
  routers/           # FastAPI endpoints
  dependencies.py    # DI chain: settings → database → session
  exceptions.py      # Exception hierarchy
  main.py            # FastAPI app with lifespan
tests/
  unit/              # Isolated tests with mocks
  api/               # FastAPI TestClient tests
  integration/       # Full-stack tests (future)
airflow/dags/        # Task modules + DAG definitions
```

## Before Making Changes

1. Use `detect_changes` to understand what's already modified
2. Use `query_graph` pattern="tests_for" to find existing tests
3. Use `get_impact_radius` before refactoring to see blast radius
4. Read `static/contexts/SESSION_CONTEXT.md` for detailed patterns **only when needed**

## Don'ts

- Don't create new service classes without a factory function
- Don't use sync database calls (no `psycopg2` in src/ — only in Airflow)
- Don't add dependencies to `pyproject.toml` without asking first
- Don't modify `compose.yml` services without asking first
- Don't skip tests — if you write code, write the test
