# PaperLens — Project Context

> Auto-loaded every session. Keep compact (~800 tokens). Details on demand.

## What This Is

Production-grade **Agentic Literature Review Engine**. Given a research question → discovers papers (Semantic Scholar, 200M+) → parses PDFs (Docling) → indexes with hybrid search (BM25 + KNN + RRF via OpenSearch) → answers via local LLM (RAG) → in Week 8: synthesis, contradiction detection, critic loop, memory.

## Stack

**Backend:** FastAPI (async) · SQLAlchemy 2.0 (asyncpg) · PostgreSQL · OpenSearch · Ollama (llama3.2:1b) · Jina Embeddings · LangGraph · Airflow · Redis · Langfuse · Docker Compose (6 services)
**Frontend (planned):** React 19 · Vite · Tailwind CSS · React Router · SSE streaming · Vitest
**Tooling:** Python 3.12 · UV · Ruff · pytest · mypy

## Current Status

**Version:** v0.2.1 (Weeks 1-2 complete) — 27 tests passing, ~3,700 lines, ~40 files

| Week | Focus | Status |
|------|-------|--------|
| 1 | FastAPI scaffold, PostgreSQL, ORM, Docker Compose, Airflow | ✅ v0.1.0 |
| 2 | S2 client, PDF parser (Docling), MetadataFetcher, DAG | ✅ v0.2.0 |
| 2.1 | externalIds, fieldsOfStudy wiring, openAccessPdf filter | ✅ v0.2.1 |
| 3 | BM25 search + S2 API expansion + EventBus | ❌ Next |
| 4-8 | Hybrid search → RAG → Observability → Agentic RAG → Extensions | ❌ |

## Architecture (9 layers)

```
S2 API → Services (fetch/parse/embed) → Repository → PostgreSQL/OpenSearch
                                              ↓
Airflow DAGs ← orchestrate                 Routers → FastAPI → Clients
                                              ↓
                               LangGraph Agent → RAG → Ollama
```

## Key Patterns

- **Config:** `BaseConfigSettings(BaseSettings)` with `env_nested_delimiter="__"`, `frozen=True`
- **DB:** `BaseDatabase(ABC)` → `PostgreSQLDatabase` via `make_database()` factory
- **Schemas:** `SemanticScholarPaper` (raw) → `PaperBase` (flat) → `PaperCreate` → `PaperResponse`
- **Repository:** Async, takes `AsyncSession` in constructor, `upsert()` uses `model_dump(exclude_unset=True)`
- **Dependencies:** `get_settings()` (@lru_cache) → `get_database(request)` → `get_db_session(database)` chain
- **Testing:** pytest-asyncio (`asyncio_mode="auto"`), `sys.modules` stubs for Docling, dependency overrides
- **Services:** Factory functions (`make_*`), semaphore concurrency, `asyncio.to_thread()` for CPU-bound
- **Versioning:** Semantic — v0.1.0 → v0.2.0 → ... → v0.8.0 → v1.0.0

## Detailed Context (read on demand — NOT every session)

| File | What's in it |
|------|-------------|
| `static/PAPERLENS_MASTER_PLAN.md` | 3000-line file-by-file plan, all 8 weeks, 3 tracks |
| `static/contexts/SESSION_CONTEXT.md` | Full technical patterns, S2 API coverage, testing patterns, progress |
| `static/PAPERLENS_QUESTION_BANK.html` | Interview prep questions by domain and week |
| `static/individual-plans/` | Per-track detailed plans (frontend, implementation) |

## How We Work

Follow the **Guided Discovery Framework** (see SESSION_CONTEXT.md §2):
- **Zone 1:** Assistant explains concepts, architecture, *why* before *what*
- **Zone 2:** User designs, assistant reviews — architecture questions with constraints
- **Zone 3:** User executes boilerplate alone (infra files, mechanical work)
- **Ask, don't assume.** Wrong assumptions cost more than a clarifying question.

---

<!-- code-review-graph MCP tools -->
## MCP Tools: code-review-graph

**ALWAYS use graph tools BEFORE Grep/Glob/Read.** The graph is faster, cheaper (fewer tokens), and gives structural context.

| Tool | Use when |
| ------ | ---------- |
| `detect_changes` | Reviewing code changes — risk-scored |
| `get_review_context` | Need source snippets — token-efficient |
| `get_impact_radius` | Blast radius of a change |
| `get_affected_flows` | Which execution paths are impacted |
| `query_graph` | Callers, callees, imports, tests, dependencies |
| `semantic_search_nodes` | Finding functions/classes by name |
| `get_architecture_overview` | High-level codebase structure |

**Workflow:** Graph auto-updates via PostToolUse hooks. Use `detect_changes` → `get_affected_flows` → `query_graph` pattern="tests_for".
