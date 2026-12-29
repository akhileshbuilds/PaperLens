# PaperLens — Complete Session Context

> **Purpose**: Attach this file when starting a new conversation to provide full project context.
> **Last updated**: June 21, 2026

---

## 1. User Background

- AI/ML developer, 1-2 years professional experience (mostly AI dev, minimal infra)
- Preparing for "AI Integration Engineer" role (JD: 4-7 years, DevSecOps + AI/ML)
- Windows OS, VS Code, Python 3.12, UV package manager, CPU only (no GPU)
- No cloud accounts yet (GCP Free Trial starting Week 9)
- No Kubernetes experience (learning from scratch)
- Available: 3-4 hours/day for 16 weeks (~400 total hours)
- Daily blocks: 1.5-2hrs PaperLens | 1-1.5hrs infra/DevOps skill | 30min review

---

## 2. Guided Discovery Framework (How We Work)

For every new module/concept, follow this 3-zone progression:

**Zone 1 — Assistant explains (user absorbs)**
Concepts, architecture, and the *why*. Things hard to discover by reading code alone.
- Why does this component exist? What problem does it solve?
- Tradeoffs of this approach vs alternatives
- How it connects to the rest of the system
- What would an interviewer ask about this?

**Zone 2 — User designs, assistant reviews**
Assistant frames 2-3 design questions with constraints. User reasons through them, then writes code. Assistant reviews for correctness, patterns, and gaps — not style.

**Zone 3 — User executes alone**
Mechanical/boilerplate work where patterns are already established. Assistant stays out unless asked.

**Rules:**
- User should struggle with the RIGHT things (architecture, design) not the WRONG things (obscure library bugs, Docker networking quirks). If stuck >15 min, ask.
- Assistant never degrades to a step-list generator. Always teach the *why* before the *what*.
- If user doesn't know Zone 2 answers, that's the cue to teach — walk through the reasoning, connect to interviews and real-world consequences.
- Every module starts with Zone 1 — even if it seems simple. User values understanding over speed.
- Goal: user can build any AI project independently after this, not just reproduce PaperLens.
- **Ask, don't assume**: When in doubt about intent, scope, design, or naming — ask the user. Never assume. Wrong assumptions cost more than a clarifying question.
- **Keep SESSION_CONTEXT.md in sync**: This file is the primary context handoff for new conversations and collaborators. Whenever repo memory or project state changes, this file must be updated too.

**Zone classification (learned in practice):**
- Infra files (Dockerfile, compose, entrypoint, Makefile) = Zone 3. Adapt known patterns, move on.
- Application code (services, schemas, agents, DAGs with business logic) = Zone 1 + Zone 2. Design and understand first.
- Rule of thumb: "If the file is about WHAT your app does → write it. If it's about HOW it runs → adapt and move on."

**Question Bank:** `static/PAPERLENS_QUESTION_BANK.html`
- Interactive HTML with Zone 1 + Zone 2 + Interview questions, organized by domain and week
- After each module, assistant adds new questions to the bank
- User uses this for concept revision and interview prep

---

## 3. Projects

### Track A: PaperLens Backend (Primary — 8 backend weeks)

Agentic Literature Review Engine. Given a research question, discovers papers from Semantic Scholar (200M+ papers), parses PDFs via Docling, indexes with hybrid search (BM25 + KNN + RRF via OpenSearch), answers questions with local LLM (RAG), and in Week 8: cross-paper synthesis, contradiction detection, critic loop, persistent memory.

**Stack**: FastAPI (async) · SQLAlchemy 2.0 (asyncpg) · PostgreSQL · OpenSearch · Ollama (llama3.2:1b) · Jina Embeddings (1024d) · LangGraph · Airflow · Redis · Langfuse · Gradio · Telegram bot · Docker Compose · Ruff · pytest

### Track B: PaperLens Frontend (6 frontend weeks)

React frontend for PaperLens. Health dashboard, search interface, chat with SSE streaming, agent mode, synthesis UI, production polish.

**Stack**: React · Vite · Tailwind CSS · React Router · SSE streaming · Vitest

### Track C: Infrastructure & MLOps (4 phases across 16 weeks)

K8s (Minikube → GKE), Helm charts, GitHub Actions CI/CD, Terraform (GCP IaC), Prometheus/Grafana, DevSecOps (Trivy, Snyk, SonarCloud), Paper Classifier (DistilBERT → LoRA → ONNX → BentoML + MLflow), Argo CD/Rollouts. Paper Classifier is a separate repo within this track.

**Goal**: Become a Full Stack AI Engineer with one deep project covering backend + frontend + infrastructure.

---

## 4. Architecture Decisions (Deviations from Reference Course)

| Decision | Course | PaperLens |
|----------|--------|-----------|
| Database driver | Sync psycopg2 | Async asyncpg + async_sessionmaker |
| Config location | `src/config.py` | `src/settings/config.py` + `logging.py` |
| Environment values | development/staging/production | DEV/UAT/PROD |
| Exception naming | `*Error` | `*Exception` |
| Method naming | `teardown()`, `get_db_session()` | `close()`, `get_session()` |
| Data source | arXiv API | Semantic Scholar API |
| ORM style | Legacy Column() | Mapped[] + mapped_column() |
| Base class | `declarative_base()` | `DeclarativeBase` |
| Port | 8000 | 8585 |
| Health endpoint | ping.py | health.py |
| Dependencies type | PostgreSQLDatabase | BaseDatabase (abstract interface) |
| DB credentials | test_user/test_password | paperlens_user/paperlens_password |

---

## 5. 8-Week PaperLens Development Plan

| Week | Focus | Status |
|------|-------|--------|
| 1 | Infrastructure & Project Skeleton | ✅ Complete (v0.1.0) |
| 2 | Data Ingestion (Semantic Scholar + Docling + Airflow) | ✅ Complete (v0.2.0) |
| 2.1 | **S2 API Bug Fixes** (fieldsOfStudy wiring, externalIds, openAccessPdf filter, doc fixes) | ✅ Complete (v0.2.1) |
| 3 | Keyword Search (BM25) + **S2 API Expansion** + **Event-Driven Architecture** (in-process EventBus) | ✅ Complete (v0.3.0) |
| 4 | Hybrid Search (Chunking + Embeddings + RRF) | 🔄 In progress (schemas done) |
| 5 | RAG System + **S2 Snippet Text API** (two-tier retrieval fallback) | Not started |
| 6 | Observability & Caching (Langfuse + Redis) + **EDA Graduation** (Redis Streams) | Not started |
| 7 | Agentic RAG (LangGraph) + **S2 Citation/Reference endpoints** (agent tools) & Telegram Bot | Not started |
| 8 | PaperLens Extensions (Synthesis, Contradiction, Critic, Memory) | Not started |

Full plan: `static/PAPERLENS_MASTER_PLAN.md`

---

## 6. 16-Week Calendar (3 Tracks Interleaved)

All three tracks run in parallel. Each calendar week has work from 2-3 tracks.

| CW | Track A (Backend) | Track B (Frontend) | Track C (Infra/MLOps) |
|----|-------------------|--------------------|-----------------------|
| 1 | Backend W1 Part 1 | — | K8s basics |
| 2 | Backend W1 Part 2 | — | Deploy on Minikube |
| 3 | Backend W2 Part 1 | — | GitHub Actions CI |
| 4 | Backend W2 Part 2 | FE W1: React shell | Helm chart |
| 5 | Backend W3: BM25 | FE W2: Health dashboard | MLflow + Paper Classifier |
| 6 | Backend W4: Hybrid search | FE W3: Search interface | DistilBERT + LoRA |
| 7 | Backend W5 Part 1: RAG | FE W3 finish | ONNX + BentoML |
| 8 | Backend W5 Part 2: Gradio | FE W4: Chat + SSE | BentoML deploy + W&B |
| 9 | Backend W6 Part 1: Observability | FE W4 finish | Terraform + GCP setup |
| 10 | Backend W6 Part 2 | FE W5: Routing + Agent UI | GKE cluster via Terraform |
| 11 | Backend polish | FE W5 finish | Prometheus/Grafana + DevSecOps |
| 12 | Integration tests | FE W6: Production polish | OPA Gatekeeper |
| 13 | Backend W7: Agentic RAG | — | Argo CD (GitOps) |
| 14 | Backend W7 Part 2: Telegram | — | Argo Rollouts (canary) |
| 15 | Backend W8: Extensions | — | Ragas eval + AI safety |
| 16 | Backend W8 finish | — | Portfolio polish |

**Source of truth**:
- Visual slides: `static/PAPERLENS_MASTER_STORYBOOK.html`
- Interactive tracker: `static/PAPERLENS_PROGRESS_TRACKER.html`
- File-by-file guide: `static/PAPERLENS_MASTER_PLAN.md`
- Phase docs: `static/learning-plan/PHASE[1-4]_*.md`

---

## 7. Week 1 Progress (as of April 10, 2026)

### Completed:
1. `pyproject.toml` — deps, dev deps, ruff, pytest config
2. `.env` + `.env.example` — Configured with PaperLens env vars
3. `.dockerignore` — Excludes .venv, .git, notebooks, tests, static
4. Full directory structure — all src/, tests/, airflow/ packages with __init__.py
5. `src/settings/config.py` — BaseConfigSettings, OpenSearchSettings, Settings, get_settings()
6. `src/settings/logging.py` — setup_logging() with basicConfig
7. `src/exceptions.py` — Full exception hierarchy (11+ classes)
8. `src/db/interfaces/base.py` — BaseDatabase(ABC), BaseRepository(ABC) — all async
9. `src/db/interfaces/postgresql.py` — Base(DeclarativeBase), PostgreSQLSettings, PostgreSQLDatabase
10. `src/db/factory.py` — async make_database()
11. `src/models/paper.py` — Paper ORM with 25+ fields (S2 + PDF + timestamps)
12. `src/schemas/semantic_scholar/paper.py` — SemanticScholarPaper, PaperBase, PaperCreate, PaperResponse
13. `src/schemas/api/health.py` — ServiceStatus, HealthResponse
14. `src/repositories/paper.py` — async PaperRepository (CRUD, upsert, processing stats)
15. `src/middlewares.py` — log_request(), log_error() helper functions
16. `src/dependencies.py` — get_settings (lru_cache), get_database, get_db_session + Annotated type aliases (SettingsDependency, DatabaseDependency, SessionDependency)
17. `src/routers/health.py` — GET /health with DB health check via text("SELECT 1")
18. `src/main.py` — FastAPI app with lifespan (startup: make_database → app.state, shutdown: close)
19. `Dockerfile` — Multi-stage UV build (base: uv:python3.12-bookworm, final: python:3.12.8-slim), port 8585
20. `compose.yml` — 5 services: api, postgres:17-alpine, opensearch:3, opensearch-dashboards:3, ollama
21. `Makefile` — start, stop, restart, status, logs, health, setup, format, lint, test, cleanup

### Completed (continued):
22. `airflow/Dockerfile` — python:3.12-slim, Airflow 2.10.3, build-from-scratch
23. `airflow/entrypoint.sh` — db init → admin user → webserver daemon → scheduler foreground
24. `airflow/requirements-airflow.txt` — httpx, sqlalchemy<2.0, pydantic, docling, opensearch-py, psycopg2-binary
25. `airflow/dags/health_dag.py` — API health + DB connectivity check
26. `airflow/README.md` — Current-state documentation
27. `compose.yml` — Added airflow service (6 total services)
28. `tests/conftest.py` — mock_db_session (AsyncMock), async_client with dependency_overrides
29. `tests/api/routers/test_health.py` — Healthy + degraded endpoint tests
30. `tests/unit/test_config.py` — Settings defaults, DB URL validation, nested OpenSearch config
31. `.env.test` — Test environment configuration (pytest-dotenv loads via pyproject.toml)

---

## 7b. Week 2 Progress (as of May 30, 2026) — ✅ Complete (v0.2.0) + v0.2.1 patch (June 12, 2026)

### Completed:
1. `src/settings/config.py` — Added SemanticScholarSettings (env_prefix="SEMANTIC_SCHOLAR__"), PDFParserSettings (env_prefix="PDF_PARSER__"), wired into Settings
2. `src/exceptions.py` — Added 4 S2 exceptions: SemanticScholarException, SemanticScholarBadRequest, SemanticScholarPaperNotFound, SemanticScholarRateLimitError, SemanticScholarServerError
3. `src/services/semantic_scholar/client.py` — SemanticScholarClient with search_papers(), get_papers_batch(), download_pdf(), rate limiting (_last_request_time + asyncio.sleep), retry with exponential backoff (429/5xx only), httpx.AsyncClient
4. `src/services/semantic_scholar/factory.py` — make_semantic_scholar_client()
5. `src/schemas/pdf_parser/models.py` — ParserType enum, PaperSection, PaperFigure, PaperTable (with content), PdfContent (with page_count, file_size_bytes, parse_duration_seconds)
6. `src/services/pdf_parser/docling.py` — DoclingParser with _validate_pdf() (empty/size/header/pages), parse_pdf() with section extraction state machine, graceful skip for size/page limits (returns None)
7. `src/services/pdf_parser/parser.py` — PDFParserService thin wrapper, uses asyncio.to_thread() for CPU-bound Docling calls
8. `src/services/pdf_parser/factory.py` — make_pdf_parser_service() with @lru_cache (Docling loads ML models)
9. `.env` — Added SEMANTIC_SCHOLAR__* and PDF_PARSER__* env vars
10. `src/services/metadata_fetcher.py` — MetadataFetcherService orchestrator: fetch_and_process_papers() pipeline (search → download → parse → store), 3-tuple result pattern (paper, is_downloaded, pdf_content), semaphore-based concurrency control, savepoint-based partial batch commits (begin_nested), factory function make_metadata_fetcher_service()

11. `airflow/dags/s2_ingestion/common.py` — Shared factories: `get_metadata_fetcher()`, `@asynccontextmanager get_async_session()` with engine dispose in finally
12. `airflow/dags/s2_ingestion/setup.py` — `setup_environment` task: SELECT 1 DB check, pushes XCom `{db_host, db_connected}` (hostname only, never full credentials URL)
13. `airflow/dags/s2_ingestion/fetching.py` — `fetch_papers` task: loops queries with per-query try/except, raises RuntimeError only if ALL queries fail, returns `{query_results, error_count, total_queries}`
14. `airflow/dags/s2_ingestion/reporting.py` — `generate_report` task: pulls XCom from both upstream tasks, accesses `r["stats"]["papers_fetched"]` (nested under "stats" key), logs JSON summary
15. `airflow/dags/s2_paper_ingestion.py` — DAG definition: schedule `"0 6 * * 1-5"`, task_ids: `setup_environment`, `fetch_papers`, `generate_report`
16. `airflow/requirements-airflow.txt` — Added `sqlalchemy>=2.0.0`, `asyncpg`
17. `tests/unit/conftest.py` — Docling `sys.modules` stubs before any src import; fixtures: `semantic_scholar_settings`, `mock_settings`, `mock_semantic_scholar_client`, `mock_pdf_parser`, `mock_async_session`, `sample_semantic_paper`, `sample_s2_paper_no_pdf`
18. `tests/unit/services/test_semantic_scholar_client.py` — 8 tests: search success/empty, 400 no-retry, 429 exhausts retries, 429 retries-then-succeeds, batch null filtering, PDF cache hit, non-PDF Content-Type
19. `tests/unit/services/test_pdf_parser.py` — 7 tests: file not found, parse success, Docling returns None, to_thread delegation, empty file, missing header, oversized file
20. `tests/unit/services/test_metadata_fetcher.py` — 9 tests: no papers, search fails, full pipeline, paper without PDF, download failure; `_download_and_parse_pdf` (4 direct cases)

**v0.2.1 patch (June 12, 2026)**:
21. `src/settings/config.py` — Added `externalIds` to `paper_fields` list
22. `src/schemas/semantic_scholar/paper.py` — Replaced `doi` field with `external_ids: dict[str, str]` (`alias="externalIds"`); `doi` now lives in `PaperBase`/`PaperCreate` only
23. `src/services/metadata_fetcher.py` — Wired `fields_of_study=self.s2_settings.fields_of_study` and `open_access_only=True` in `search_papers()` call; `doi` extracted via `paper.external_ids.get("DOI")`
24. `src/services/semantic_scholar/client.py` — Fixed `openAccessPdf` param (was `openAccess`; presence-only flag, empty string value)

**27 unit tests, 0 failures, 0 warnings** (Week 1+2 baseline; 79 total after Week 3)

---

## 7c. Week 3 Progress (as of June 21, 2026) — ✅ Complete (v0.3.0, 79 tests)

### Completed:
1. `src/schemas/api/search.py` — `SearchFilters` (year_from, year_to, min_citations, fields_of_study, venue, publication_types, publication_date_or_year, open_access_only), `HybridSearchRequest` (query min_length/max_length, size ge/le, from_, nested filters), `SearchHit` (paper_id, title, abstract, authors, year, citation_count, fields_of_study, url, tldr, venue, publication_date, score, highlights dict[str,list[str]]), `SearchResponse` (hits, total, took_ms, query)
2. `src/services/opensearch/index_config_hybrid.py` — `_INDEX_SETTINGS` (shards=1, replicas=0, knn=True, english_analyzer), `PAPER_INDEX_MAPPING` (text fields: title/abstract/tldr with english_analyzer; keyword: paper_id/fields_of_study/venue; integer: year/citation_count/reference_count; date: publication_date with multi-format; knn_vector: 1024d HNSW cosinesimil), `CHUNK_INDEX_MAPPING` (chunk_text, paper_id, section_name, title, chunk_index, embedding), `RRF_PIPELINE_ID`, `RRF_PIPELINE` (normalization-processor with rrf technique)
3. `src/services/opensearch/query_builder.py` — `OpenSearchQueryBuilder` (@staticmethod class, no instance state). `SEARCH_FIELDS = ["title^3", "abstract^2", "tldr^1.5"]`, `HIGHLIGHT_FIELDS`. `build_bm25_query(query, filters, size, from_)`: multi_match (best_fields, fuzziness=AUTO) → filter_clauses list → highlight block → `_parse_date_range(value)` for date range filter.
4. `src/services/opensearch/client.py` — `OpenSearchClient(settings: OpenSearchSettings)`. `AsyncOpenSearch(hosts=[{host, port}], verify_certs=False, use_ssl=False)`. Properties: `paper_index_name`, `chunk_index_name`. Methods: `health_check()` → `cluster.health()["status"]`; `setup_indices()` → create paper+chunk indices (resource_already_exists ignored) + `ingest.put_pipeline(RRF_PIPELINE_ID)` (idempotent PUT); `index_paper(doc)` → `client.index(id=doc["paper_id"])`; `search_papers(request)` → returns `{"hits": [...], "total": response["hits"]["total"]["value"], "took_ms": response["took"]}`; `search_unified()` → `NotImplementedError`; `close()` → `client.close()`. `_map_hits()` is `@staticmethod`.
5. `src/services/opensearch/factory.py` — `make_opensearch_client() -> OpenSearchClient`: plain sync factory (no `@lru_cache`), passes `settings.opensearch` to constructor.
6. `src/routers/hybrid_search.py` — `POST /hybrid-search`: takes `HybridSearchRequest` body, injects `OpenSearchClientDependency`, calls `opensearch.search_papers(request)`, builds `SearchResponse(hits=[SearchHit(**h) for h in result["hits"]], total=result["total"], took_ms=result["took_ms"], query=request.query)`.

### Supporting changes (not separate files, but necessary):
- `src/settings/config.py` — `OpenSearchSettings`: split `host: str = "localhost"` + `port: int = 9200` (was `host: str = "http://localhost:9200"`)
- `src/dependencies.py` — added `get_opensearch_client(request)` reads `app.state.opensearch_client`; `OpenSearchClientDependency` typed alias
- `src/main.py` — lifespan wires OpenSearch: `opensearch_client = make_opensearch_client()` (sync, no await) → `await opensearch_client.setup_indices()` → `app.state.opensearch_client = opensearch_client`; shutdown: `await app.state.opensearch_client.close()`
- `.env` + `.env.test` — `OPENSEARCH__HOST=localhost`, `OPENSEARCH__PORT=9200` (split from full URL)
- `tests/unit/test_config.py` — updated assertions for new split fields

### Completed (continued):
7. `src/events/base.py` — `BaseEvent(BaseModel)`: `event_id` (UUID4 default), `timestamp` (UTC now default), `event_type: str`
8. `src/events/types.py` — `PaperIngested(BaseEvent)`: `paper_id: UUID` (PostgreSQL row UUID), `s2_paper_id: str`, `has_pdf: bool`, `chunk_count: int = 0`, plus 9 optional content fields (title, abstract, tldr, year, citation_count, reference_count, venue, fields_of_study, publication_date). Self-contained events (Option A) — carry full paper data for distributed Week 6 context.
9. `src/events/bus.py` — `EventBus(ABC)` interface (`publish`, `subscribe`, `start`, `stop`). `InProcessEventBus`: `_subscribers: dict[type, list[Callable]]`, `publish` dispatches with `asyncio.gather` (concurrent handlers), `start`/`stop` are no-ops.
10. `src/events/handlers.py` — `OpenSearchIndexHandler(opensearch_client)` with `handle_paper_ingested(event)` → builds doc (uses `s2_paper_id` as OpenSearch `_id`, NOT Postgres UUID) → `await self._opensearch_client.index_paper(doc)`.
11. `src/events/factory.py` — `make_event_bus() -> InProcessEventBus`: plain sync factory.

### Metadata Fetcher & Airflow refactoring:
12. `src/services/metadata_fetcher.py` — EventBus injected: `event_bus: EventBus | None = None` parameter, stored as `self._event_bus`. After `session.commit()` (not before — data must be durable): publishes `PaperIngested` for each stored paper. Guard: `if self._event_bus is not None`. `make_metadata_fetcher_service()` adds `event_bus` parameter.
13. `airflow/dags/s2_ingestion/common.py` — `get_metadata_fetcher()` wires: `make_opensearch_client()` → `make_event_bus()` → `OpenSearchIndexHandler(opensearch_client)` → `event_bus.subscribe(PaperIngested, handler.handle_paper_ingested)` → passes `event_bus=event_bus` to factory.

### Tests (79 total, all passing):
14. `tests/unit/services/test_opensearch_query_builder.py` — 16 tests: basic query structure (5), filter clauses (8: fields_of_study, min_citations, year_from, year_range, venue, open_access, publication_date, empty/multiple filters), `_parse_date_range` (3: full, start-only, end-only)
15. `tests/unit/services/test_event_bus.py` — 6 tests: subscribe+publish, multiple subscribers, no-subscriber safety, correct event data, start/stop no-ops
16. `tests/unit/services/test_handlers.py` — 4 tests: index_paper called once, doc uses s2_paper_id (not Postgres UUID), all 9 content fields present, None optional fields included
17. `tests/unit/schemas/test_search_schema.py` — 13 tests: HybridSearchRequest validation (8: valid/empty/too-long/boundary/size-0/size-51/from-negative/nested-filters), SearchFilters (4: empty/zero-citations/negative-rejected/full), SearchResponse + SearchHit optional Nones
18. `tests/api/routers/test_hybrid_search.py` — 7 tests: 200 response, correct shape (hits/total/took_ms/query), hit fields (title/year/score), empty query → 422, missing query → 422, GET → 405, filters flow through to search_papers()

### Remaining (Week 3 — deferred):
- `src/services/semantic_scholar/client.py` — add `get_paper()`, `search_papers_bulk()` (token pagination), wire filter params. Tests: `test_s2_client_expansion.py`

### Key Week 3 Patterns (discovered so far):
- **index mapping boost**: Never put `boost` in index mapping (index-time, bakes into stats). Always apply boosts at query time via `multi_match` field weights (`title^3`). Index-time + query-time = double-boosting.
- **knn_vector declared early**: OpenSearch does not allow adding `knn_vector` to an existing index. Declare in Week 3, populate in Week 4 — no re-indexing needed.
- **`"knn": True` in settings**: Required to enable KNN plugin on the index. Without it, field declaration is accepted but KNN queries fail at runtime.
- **`text` vs `keyword`**: `text` → tokenized, stemmed, stopwords removed (English analyzer), BM25 scored. `keyword` → exact match, filtering, aggregations.
- **`@staticmethod` QueryBuilder**: No instance state — class provides a namespace + co-locates constants used by multiple methods.
- **filter_clauses conditional**: Build filter list first, only add to `bool_query["filter"]` if non-empty.
- **`AsyncOpenSearch` in `app.state`**: Has a connection pool — must live for the app lifetime, not be recreated per request. Store in `app.state.opensearch_client` via lifespan; read via `get_opensearch_client(request)` dependency.
- **`make_opensearch_client()` is sync**: `AsyncOpenSearch.__init__` is synchronous (lazy connection). The factory needs no `await`. What IS awaited: `setup_indices()` (network calls to create indices/pipeline).
- **`search_papers()` returns `dict`**: `SearchResponse` requires `total` (total matching docs, not page size) and `took_ms`. These come from `response["hits"]["total"]["value"]` and `response["took"]`. Return `{"hits": [...], "total": N, "took_ms": M}` — not `list[dict]`.
- **POST not GET for search**: Search endpoints that accept a request body must be `POST`. `GET` in HTTP has no defined body — FastAPI won't bind `HybridSearchRequest` on a GET route.
- **`resource_already_exists_exception`**: The exact OpenSearch error type raised by `indices.create()` when an index exists. Re-raise anything else; silently pass this one. Pipelines use idempotent PUT — no existence check needed.
- **settings host/port split**: `OpenSearchSettings` has separate `host: str = "localhost"` and `port: int = 9200` instead of a combined URL. `opensearch-py` takes `[{"host": ..., "port": ...}]` — no URL parsing needed.

---

## 7d. Week 4 Progress (as of July 18, 2026) — 🔄 In progress (Hybrid Search)

> **Goal**: Section-aware chunking → Jina embeddings → BM25 + vector hybrid via Reciprocal Rank Fusion (RRF). `knn_vector` (1024d, HNSW, cosine) was declared in the Week 3 `chunk` index — Week 4 populates it.

### Decisions
- **Embedding model = `jina-embeddings-v4`** (1024d). `jina-embeddings-v3` is deprecated in the Jina API reference — master plan references corrected from v3 → v4.
- **Asymmetric embeddings**: `task="retrieval.passage"` when indexing chunks, `task="retrieval.query"` when embedding user queries. Must be passed explicitly (do not rely on a default) — wrong task silently degrades recall.
- **Jina client uses persistent `httpx.AsyncClient`** (not per-request like S2 client). Reasoning: embed_passages makes many sequential API calls in a single indexing run; connection pooling avoids repeated TLS handshakes. Explicit `close()` for cleanup.
- **No retry inside client for 401** — `JinaAuthenticationError` is non-retryable (config error). Transport-level retries via `httpx_retries.RetryTransport` handle 429/5xx with exponential backoff.
- **Two exceptions, not four** — `JinaEmbeddingsException` (base, retryable) + `JinaAuthenticationError` (subclass, non-retryable). Simpler than S2 because fewer distinct failure modes.
- **TextChunker is a plain class (not @staticmethod)** — config in `__init__`, no async IO, no external deps. Internal methods use `_Section` dataclass (name + text) — only the public `chunk_text()` builds final `TextChunk` objects.

### Completed
1. `src/schemas/indexing/models.py` — `ChunkMetadata` (chunk_index, section_name, word_count, overlap_words), `TextChunk` (chunk_id `{paper_id}_chunk_{index}`, paper_id, text, title, year, citation_count, fields_of_study, metadata).
2. `src/schemas/embeddings/jina.py` — `EmbeddingRequest` (input, model default `jina-embeddings-v4`, embedding_type, dimensions=1024, task, truncate), `EmbeddingResponse` (data, model, usage).
3. `src/services/embeddings/jina_client.py` — `JinaEmbeddingsClient`: persistent `httpx.AsyncClient` with Bearer auth, `RetryTransport(retries=3, backoff_factor=0.5, status_forcelist=[429,500,502,503,504])`, `Timeout(30.0, connect=10.0)`. Methods: `embed_passages(texts)` (batched, task=retrieval.passage), `embed_query(query)` (single, task=retrieval.query), `close()`.
4. `src/services/embeddings/factory.py` — `make_embeddings_client()` plain sync factory (same pattern as OpenSearch).
5. `src/exceptions.py` — Added `JinaEmbeddingsException` + `JinaAuthenticationError`.
6. `src/settings/config.py` — Added `ChunkerSettings` (chunk_size=600, chunk_overlap=100, chunk_min_size=100, chunk_max_size=800) wired into `Settings.chunker`.
7. `src/services/indexing/text_chunker.py` — `TextChunker`: `chunk_text()` → `_merge_small_sections()` → `_split_section()` → `_sliding_window_chunking()`. Internal `_Section` dataclass. Section-aware: <100w → merge forward, >800w → sliding window split (600w, 100w overlap). Global `chunk_index` counter across sections.

### Remaining
8. `src/services/indexing/hybrid_indexer.py` — `HybridIndexingService`: chunk → embed (batch_size=50) → bulk index to OpenSearch `chunk` index.
9. `src/services/indexing/factory.py` — `make_hybrid_indexing_service()`.
- **Also update**: OpenSearch client (RRF pipeline, vector/hybrid search), search router (embed query + BM25 fallback), Airflow indexing task (real implementation).
- **Wiring (no fetcher change)**: `EmbeddingHandler.on(PaperIngested)` → `embed_chunks()` registers as a new subscriber — `MetadataFetcherService` stays untouched (Week 3 EDA payoff).
- **Tests**: none yet for Week 4 — service files ship with tests in the same change.

---

## 8. Technical Patterns

### Config
- `BaseConfigSettings(BaseSettings)` with `env_nested_delimiter="__"`, `frozen=True`, `extra="ignore"`
- Top-level fields: single underscore env vars (`POSTGRES_DATABASE_URL`)
- Nested classes: double underscore env vars (`OPENSEARCH__HOST`)
- Validator ensures postgresql:// or postgresql+asyncpg:// prefix

### Database (Async)
- `BaseDatabase(ABC)` → `PostgreSQLDatabase` via `make_database()` factory
- `create_async_engine` + `async_sessionmaker` + `AsyncSession`
- Table creation: `await conn.run_sync(Base.metadata.create_all)`
- Session: `@asynccontextmanager` yielding session, rollback on exception

### Schemas
- `SemanticScholarPaper` — raw S2 API shape with `alias="paperId"`, `populate_by_name=True`
- `PaperBase` — flattened snake_case matching ORM columns
- `PaperCreate(PaperBase)` — adds PDF processing fields, all Optional
- `PaperResponse(PaperCreate)` — adds id, timestamps, `from_attributes=True`

### Repository
- Takes `AsyncSession` in constructor
- `select()` + `session.execute()` + `scalar_one_or_none()` / `scalars().all()`
- `upsert()` uses `model_dump(exclude_unset=True)` to avoid overwriting with None

### Dependencies
- `get_settings()` with `@lru_cache` returns `Settings()`
- `get_database(request)` reads from `request.app.state.database`
- `get_db_session(database)` chains via `Depends(get_database)`, yields session
- `get_opensearch_client(request)` reads from `request.app.state.opensearch_client`
- Typed aliases: `SettingsDependency`, `DatabaseDependency`, `SessionDependency`, `OpenSearchClientDependency`
- Long-lived connections (DB, OpenSearch) stored in `app.state` via lifespan; never instantiated per-request

### Testing (Async)
- **pytest-asyncio** with `asyncio_mode = "auto"` — all async tests/fixtures run automatically
- **pytest-dotenv** loads `.env.test` via `env_files` in pyproject.toml (do NOT also install pytest-env — they conflict)
- **Mock pattern**: `AsyncMock()` creates a mock session where `await mock.execute()` succeeds by default
- **Dependency override**: `app.dependency_overrides[get_db_session] = async_generator_that_yields_mock` — FastAPI swaps real DB for mock
- **Override must be async generator** (uses `yield`, not `return`) because `get_db_session` is itself an async generator
- **Cleanup**: `app.dependency_overrides.clear()` after each test to prevent leaking
- **httpx.AsyncClient**: uses `ASGITransport(app=app)` — NOT the deprecated `app=` parameter
- **Simulating failure**: `mock_db_session.execute.side_effect = Exception(...)` makes the mock raise on next call

### Semantic Scholar Client
- `SemanticScholarClient` takes `SemanticScholarSettings` via constructor
- Rate limiting: timestamp tracking (`_last_request_time` + `asyncio.sleep(delta)`) — sufficient for single-caller pipeline
- **Rate limit reality**: 1 req/s regardless of API key (S2 docs previously cited as "10 req/s with key" — this was wrong)
- Retry: only 429 + 5xx, max 3 retries, exponential backoff (`2 ** attempt`). 400/404 fail immediately.
- `_make_request()`: central HTTP method with retry loop. Creates fresh `httpx.AsyncClient` per call via `async with`.
- `search_papers()`: `GET /paper/search` → parses `response["data"]` into `list[SemanticScholarPaper]`
- `get_papers_batch()`: `POST /paper/batch` → response is a JSON array directly (not `{"data": [...]}`) — filter `None` entries for missing papers
- `download_pdf()`: direct GET to PDF URL (not S2 API), `follow_redirects=True`, idempotent (checks file exists first), no rate limiting
- `fields` param: comma-joined list sent as query param (not body), defaults from settings, overridable per call
- S2 API: `fields=` must use camelCase API names (`fieldsOfStudy`, `isOpenAccess`, `openAccessPdf`, `publicationDate`), NOT snake_case

### S2 API Coverage & Gaps (discovered June 2026)

**Current coverage**: 2 of 14 S2 API endpoints used.

| Endpoint | Method | Status | When |
|----------|--------|--------|------|
| `GET /paper/search` | `search_papers()` | ✅ Used | W2 |
| `POST /paper/batch` | `get_papers_batch()` | ✅ Used | W2 |
| `GET /paper/{paper_id}` | — | 🟡 Planned | W3 |
| `GET /paper/search/bulk` | — | 🟡 Planned | W3 |
| `GET /snippet/search` | — | 🟡 Planned | W5 |
| `GET /paper/{id}/citations` | — | 🟡 Planned | W7 |
| `GET /paper/{id}/references` | — | 🟡 Planned | W7 |
| `POST /paper/batch` (fields) | — | 🟡 Planned | W3 |
| Author endpoints (4) | — | ⏳ Deferred | Post-W8 |

**Bugs fixed in v0.2.1 (June 12, 2026)** ✅:
1. `fieldsOfStudy` — now wired from settings through `MetadataFetcherService` to `search_papers(fields_of_study=...)`
2. `externalIds` — added to `paper_fields`; `SemanticScholarPaper.external_ids` captures the dict; `doi` extracted via `.get("DOI")` in `_build_paper_create()`
3. `openAccessPdf` pre-filter — `params["openAccessPdf"] = ""` (presence-only flag); `open_access_only=True` always passed from fetcher
4. MASTER_PLAN corrected — rate limit (1 req/s), endpoint inventory, unbuilt method references removed

**Key S2 API facts for future implementation**:
- `GET /paper/{paper_id}`: Supports multiple ID formats: S2 SHA, `DOI:...`, `ARXIV:...`, `PMID:...`, `CorpusId:...`, `URL:...`
- `GET /paper/search/bulk`: Token-based pagination (up to 10M results), boolean query syntax (`+`/`|`/`-`/`""`/`~N`), sort by `citationCount:desc` or `publicationDate:asc`
- `GET /snippet/search`: Body-text passages from S2 corpus. Returns `{snippets: [{snippet, paper, score}]}`. Use as RAG retrieval fallback when local chunks are insufficient.
- `GET /paper/{id}/citations` and `/references`: Paginated (`offset`/`limit`). Returns `contexts` (verbatim citation sentences), `intents` (methodology/background/etc.), `isInfluential`. **On-demand via agent tools, not bulk ingestion** (rate limit constraint).
- All search endpoints support filters: `year`, `venue`, `fieldsOfStudy`, `minCitationCount`, `publicationTypes`, `publicationDateOrYear`, `openAccessPdf` (presence-only flag)

### PDF Parser
- `DoclingParser` (sync): `_validate_pdf()` checks empty/size/header/pages via pypdfium2. `parse_pdf()` is sync (CPU-bound).
- `PDFParserService` (async wrapper): calls `await asyncio.to_thread(docling.parse_pdf, path)` — offloads CPU work to thread pool, keeps event loop free.
- Section extraction: state machine over `doc.texts` — accumulates text under current section, creates new PaperSection on header labels (`title`, `section_header`). Default section title "Content" for pre-header text.
- Graceful degradation: PDF too big/too many pages → returns `None` (not an error). Corrupted/invalid → raises `PDFValidationError`. Parse failure → raises `PDFParsingException`.
- Factory uses `@lru_cache(maxsize=1)` — Docling loads ML models on first init, expensive to recreate.

### Airflow DAGs (Week 2 pattern)
- Tasks are split across modules: `common.py` (factories), `setup.py`, `fetching.py`, `reporting.py`, `dag.py`
- No `provide_context=True` in Airflow 2.x — `**context` or `ti = kwargs['ti']` instead
- `schedule=` not `schedule_interval=` (Airflow 2.4+)
- `start_date` on DAG directly, not on operators
- `asyncio.run()` bridge in task functions: the sync task wrapper calls `asyncio.run(_async_task())` — can't `await` in a regular Python function
- XCom security: never push DB URLs or credentials. Use `urlparse(url).hostname` and push only the hostname.
- `get_async_session()` in Airflow: creates one-off engine (`create_async_engine`), yields session, `finally: await engine.dispose()` — no shared connection pool between tasks
- Reporting task: XCom values accessed as `r["stats"]["papers_fetched"]` (dict nested under "stats" key)

### Unit Testing (Week 2 patterns)

**Blocking ML models at import time:**
```python
# In conftest.py — BEFORE any src.* imports
import sys
from unittest.mock import MagicMock
for mod in ["docling", "docling.document_converter", "docling.datamodel.base_models", ...]:
    if mod not in sys.modules:
        sys.modules[mod] = MagicMock()
```
`@patch` activates at test execution time — too late. Docling loads models when the module is imported. `sys.modules` injection runs at conftest import time, before any `src.*` code runs.

**`MagicMock` vs `AsyncMock`:**
- `MagicMock` — for regular sync calls. Attribute access, property reads, sync method calls.
- `AsyncMock` — for `await`-able calls. Any method you call with `await` must be `AsyncMock`, otherwise pytest raises "object is not awaitable."
- `spec=ClassName` on either — restricts the mock to only have attributes the real class has. Prevents silent typos.

**Mocking `async with` context managers:**
```python
mock_client = AsyncMock()
mock_client.__aenter__ = AsyncMock(return_value=mock_client)
mock_client.__aexit__ = AsyncMock(return_value=False)
```
`async with obj:` calls `obj.__aenter__()` (async) to get the context value, and `obj.__aexit__()` (async) on exit. Both must be `AsyncMock`. `return_value=mock_client` gives back the same object inside the `async with` block.

**`@patch` path rule:** Always patch where the name is *used*, not where it's defined.
```python
@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
# NOT: @patch("httpx.AsyncClient")
```
The production code does `import httpx` at the top of `client.py`. That binds the name `httpx` inside the `client` module. You must replace it there.

**`return_value` vs `side_effect`:**
- `mock.method.return_value = X` — always returns X
- `mock.method.side_effect = Exception("msg")` — always raises
- `mock.method.side_effect = [response1, response2]` — returns values in order across successive calls (for retry testing)

**`begin_nested()` gotcha — sync call, async CM:**
```python
# WRONG — AsyncMock makes begin_nested() return a coroutine
mock_session = AsyncMock()
# mock_session.begin_nested() returns a coroutine, not a CM → async with fails

# CORRECT
mock_nested_cm = AsyncMock()
mock_nested_cm.__aenter__ = AsyncMock(return_value=mock_nested_cm)
mock_nested_cm.__aexit__ = AsyncMock(return_value=False)
mock_session.begin_nested = MagicMock(return_value=mock_nested_cm)
# begin_nested() is called synchronously → returns mock_nested_cm
# async with mock_nested_cm: → works
```
SQLAlchemy's `begin_nested()` is a regular method (sync call) that returns an async context manager. `AsyncMock` would make it a coroutine — wrong.

**Unit test boundary — patch the layer you're not testing:**
When testing `MetadataFetcherService`, patch `PaperRepository` entirely:
```python
with patch("src.services.metadata_fetcher.PaperRepository", return_value=mock_repo):
    stats = await service.fetch_and_process_papers(...)
```
`PaperRepository` has its own tests. If it has a bug, it should fail *its own* tests — not the MetadataFetcher tests. Patching the boundary prevents cascading failures and deep mock chains.

**`asyncio_mode = "auto"` (pyproject.toml):** All `async def test_*` functions run automatically on the event loop. No `@pytest.mark.asyncio` decorator needed.

**`model_copy(update={...})` for frozen Pydantic models:**
```python
settings = semantic_scholar_settings.model_copy(update={"pdf_cache_dir": str(tmp_path)})
```
Pydantic's `frozen=True` makes instances immutable. `model_copy` creates a new instance with one field changed. Do NOT do `settings.field = value` — it raises `ValidationError`.

### Releases
- Semantic versioning: v0.1.0 (Week 1), v0.2.0 (Week 2), ... v0.8.0 (Week 8) → v1.0.0 (complete)
- Full releases (not pre-releases), created on GitHub after each week's commits
- Release notes: `static/releases/v{version}.md`

---

## 9. Environment Vars (Week 1)

```
DEBUG=true
ENVIRONMENT=DEV
APP_VERSION=0.1.0
SERVICE_NAME=paperlens-api
POSTGRES_DATABASE_URL=postgresql+asyncpg://paperlens_user:paperlens_password@localhost:5432/paperlens_db
POSTGRES_ECHO_SQL=false
POSTGRES_POOL_SIZE=20
POSTGRES_MAX_OVERFLOW=0
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.2:1b
OLLAMA_TIMEOUT=300
OPENSEARCH__HOST=localhost
  OPENSEARCH__PORT=9200
OPENSEARCH__INDEX_NAME=paperlens-papers

# Added in Week 2
SEMANTIC_SCHOLAR__API_KEY=
SEMANTIC_SCHOLAR__BASE_URL=https://api.semanticscholar.org/graph/v1
SEMANTIC_SCHOLAR__MAX_RESULTS=100
SEMANTIC_SCHOLAR__MAX_RETRIES=3
SEMANTIC_SCHOLAR__RATE_LIMIT_DELAY=1.0
PDF_PARSER__MAX_PAGES=100
PDF_PARSER__MAX_FILE_SIZE_MB=50
PDF_PARSER__DO_OCR=false
PDF_PARSER__DO_TABLE_STRUCTURE=true
```

---

## 10. Design Patterns
- Pydantic Settings with nested config + frozen instances
- Abstract DB interface → concrete implementation (Strategy)
- Repository pattern for data access
- Factory pattern for service creation
- Dependency injection via FastAPI (Annotated + Depends)
- Event-driven architecture (publish/subscribe) for ingestion → indexing decoupling

## 11. Event-Driven Architecture (EDA)

### Why EDA?
`MetadataFetcherService` orchestrates search → download → parse → store. Without events, every new downstream consumer (OpenSearch indexing, embedding generation, cache warming) would be another direct call added to the orchestrator — turning it into a god object. EDA decouples producers from consumers: the fetcher publishes `PaperIngested`, and subscribers react independently.

### Graduated Approach
- **Week 3 — In-process EventBus**: `asyncio.Queue`-backed. `EventBus(ABC)` with `publish()` / `subscribe()`. Pydantic event models (`BaseEvent` → `PaperIngested`, `PaperIndexed`). Handlers are async callables. Airflow creates the bus, registers handlers, runs pipeline — events are consumed within the same `asyncio.run()`. Zero infrastructure overhead.
- **Week 6 — Redis Streams graduation**: Redis arrives for caching → reuse for event streaming. `RedisStreamEventBus(EventBus)` uses `XADD` / `XREADGROUP` / `XACK`. Same interface — publishers and subscribers don't change. Adds: event persistence, cross-process communication, consumer groups, dead-letter queue.

### Key Decisions
- **Not Kafka/RabbitMQ**: Scale doesn't justify it (hundreds of papers/day, not millions of events/second)
- **Events are Pydantic models**: Consistent with codebase, clean JSON serialization for Redis Streams
- **Event code lives in `src/events/`**: Infrastructure-level (like `src/db/`), not a service
- **Request-response stays for API endpoints**: `POST /ask`, `POST /hybrid-search`, agent tool calls — user needs a response now, events don't fit
- **Eventual consistency accepted**: Paper appears in Postgres before OpenSearch. API handles this gracefully.

### Event Flow (Week 3)
```
MetadataFetcherService:
  search → download → parse → PaperRepository.upsert()
  → event_bus.publish(PaperIngested(paper_id, s2_id, has_pdf, chunk_count))

OpenSearchIndexHandler.on(PaperIngested) → index_paper()   # W3
EmbeddingHandler.on(PaperIngested) → embed_chunks()        # W4 (no fetcher change)
SnippetWarmer.on(PaperIngested) → warm_cache()              # W5 (no fetcher change)
```

## 12. Skills Deferred (Conceptual Awareness for Interviews)
KServe, Seldon Core, NVIDIA Triton, Ray Serve, Kubeflow, Kafka/RabbitMQ, Istio/Envoy, Vault, CUDA, Sigstore, Feast, Great Expectations

## 13. S2 API Expansion Roadmap

### v0.2.1 Patch ✅ Complete (June 12, 2026)
Bug fixes only — no new features:
- Fixed `fieldsOfStudy` not passed through pipeline (`metadata_fetcher.py`)
- Added `externalIds` to requested fields → `doi` column now populated
- Added `openAccessPdf` search pre-filter (presence-only flag)
- Documentation corrections (rate limit, endpoint inventory)
- 27 unit tests passing (up from 24)

### Week 3 Additions
- `get_paper(paper_id)` — universal paper resolver (supports DOI, ArXiv, PMID, URL, etc.)
- `search_papers_bulk(query)` — token-based pagination for large result sets (10M cap)
- Wire all S2 search filter params (year, venue, publicationTypes, minCitationCount, etc.)

### Week 5 Additions
- `search_snippets(query)` — S2 Snippet Text API as two-tier RAG retrieval fallback
- When OpenSearch returns < top_k chunks, backfill from Snippet API for broader coverage

### Week 7 Additions
- `get_paper_citations(paper_id)` and `get_paper_references(paper_id)` — as LangGraph agent tools
- Citation ORM model with `contexts`, `intents`, `is_influential`
- On-demand fetching (agent decides when), not bulk ingestion (rate limit constraint)

### Deferred (Post-Week 8)
- Author endpoints (4 total): search, details, papers, batch

## 14. Key References
- Implementation plan: `static/PAPERLENS_MASTER_PLAN.md`
- Learning plan overview: `static/learning-plan/LEARNING_PLAN_OVERVIEW.md`
- Phase plans: `static/learning-plan/PHASE[1-4]_*.md`
- Reference course (patterns only): `production-agentic-rag-course/`
