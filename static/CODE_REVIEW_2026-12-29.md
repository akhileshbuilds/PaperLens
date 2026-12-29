# PaperLens — Validation Review (2026-12-29)

**Snapshot:** `main` @ `e2db142` + uncommitted working tree (same as the 2026-10-01 review).
**Purpose:** confirm whether [CODE_REVIEW_2026-10-01.md](CODE_REVIEW_2026-10-01.md) still holds after ~3 months of no development, and record the restart decision.

## Actual stopping point

Mid-Week 4, not end of Week 3. Embeddings client and text chunker exist; `hybrid_indexer.py` and `indexing/factory.py` are empty. `search_unified()` is still `NotImplementedError`.

## Prior findings — still valid?

| ID | Status | Evidence |
|----|--------|----------|
| F1–F5 | ✅ fixed in working tree (were uncommitted until this snapshot) | `PostgreSQLDatabase.__abstractmethods__ == frozenset()` |
| W1 `httpx-retries` undeclared | 🔴 open | installed in `.venv` (0.5.0) but absent from `pyproject.toml`/`uv.lock` — a clean `uv sync` removes it |
| W2 `RetryTransport` wrong API | 🔴 open | reproduced: `TypeError: RetryTransport.__init__() got an unexpected keyword argument 'retries'` |
| W3 Week 4 inert | 🟠 open | indexer/factory are 0-byte files |
| W4 chunker unnamed-section crash | 🔴 open | reproduced: `TypeError: can only concatenate str (not "NoneType") to str` |
| W5 duplicate tail chunk | ⚪ open | 1,101 words → chunks of 600/600/101; last adds 1 new word |
| W6, W7 | ⚪ open | unchanged |
| F6 no integration tests | 🟠 open | `tests/integration/` empty; 79 unit tests pass |
| F7, F8 Docker | 🟠 open | `--workers 4`; slim final stage installs no system libs |
| M1–M5, M7, L1–L6 | open | all still present in code |
| "No git tags" (§1 of Oct review) | ❌ incorrect | tags `0.1.0`, `0.2.0`, `0.2.1` exist; only `v0.3.0` was missing |

## New findings

- **N1 — `make test` is broken.** `uv run pytest` fails with 22 collection errors from the gitignored `static/evaluate/` repo; no `testpaths` in `pyproject.toml`. Only `uv run pytest tests` passes.
- **N2 — No CI.** `.github/` contains only tool instruction files.
- **N3 — Docs outweigh code ~6:1.** ~25.4k lines of tracked md/html vs ~4.0k lines of Python in `src/` + `airflow/` (+1.5k test lines).

## Assessment

The design is sound and every defect found is a small wiring bug. The gaps are process: no CI, lint/type gates effectively off, no real-service tests, unvalidated containers, long-lived uncommitted work.

## Decision

Restart as a **greenfield** project in a new repository (`C:\Work\PaperLens`), CI on GitHub Actions, with the tech stack to be revisited before implementation. This repository is frozen at tag `v0.3.0` as a reference archive.
