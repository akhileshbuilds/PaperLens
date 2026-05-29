# FOS Agents — Complete Architecture & Codebase Guide

> **Purpose:** This document explains everything the `fos-agents/` codebase does, how it works, and why it was built this way. After reading this, you should be able to understand any file in the project, trace any request through the system, and contribute confidently.

---

## Table of Contents

1. [What Is FOS Agents?](#1-what-is-fos-agents)
2. [Project Overview & Context](#2-project-overview--context)
3. [Technology Stack](#3-technology-stack)
4. [Repository Structure](#4-repository-structure)
5. [Configuration System](#5-configuration-system)
6. [Architecture Deep Dive](#6-architecture-deep-dive)
7. [The Chat Agent — Orchestrator](#7-the-chat-agent--orchestrator)
8. [The NBA Agent — Next Best Actions](#8-the-nba-agent--next-best-actions)
9. [The Playbook Agent — Deal Playbooks](#9-the-playbook-agent--deal-playbooks)
10. [Core Infrastructure](#10-core-infrastructure)
11. [Tools Layer](#11-tools-layer)
12. [LLM Gateway](#12-llm-gateway)
13. [Snowflake Integration](#13-snowflake-integration)
14. [Error Handling & Retry Strategy](#14-error-handling--retry-strategy)
15. [State Management & Checkpointing](#15-state-management--checkpointing)
16. [EY Qualification Model](#16-ey-qualification-model)
17. [Security & Guardrails](#17-security--guardrails)
18. [Deployment Architecture](#18-deployment-architecture)
19. [Testing Strategy](#19-testing-strategy)
20. [Data Flow — End to End](#20-data-flow--end-to-end)
21. [Design Principles & Patterns](#21-design-principles--patterns)
22. [Environment Variables Reference](#22-environment-variables-reference)
23. [Glossary](#23-glossary)

---

## 1. What Is FOS Agents?

**FOS (Future of Sales)** is an AI-powered sales intelligence platform built by EY for Canva's sales team. The `fos-agents/` codebase is the **AI brain** of the platform — a collection of LangGraph-based agents that:

- **Monitor deals** across Salesforce and Gong data stored in Snowflake
- **Classify user intent** from natural language questions about deals
- **Generate ranked Next Best Action (NBA) recommendations** for at-risk deals
- **Create 11-section deal playbooks** with parallel LLM generation
- **Answer deal health, pipeline, and risk questions** using Snowflake Cortex Analyst
- **Persist all outputs** to Snowflake Hybrid Tables with full audit trails

The agents are served via a LangGraph Server on port 8123, consumed by a Next.js web dashboard (via CopilotKit) and a Slack bot.

---

## 2. Project Overview & Context

### Where FOS Agents Fits in the Platform

```
┌─────────────────────────────────────────────────────────────┐
│                     FOS Platform                            │
│                                                             │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐    │
│  │  Web Dashboard│   │  Slack Bot   │   │  REST API    │    │
│  │  (Next.js)   │   │              │   │  (FastAPI)   │    │
│  │  Port 3000   │   │              │   │  Port 8000   │    │
│  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘    │
│         │                  │                   │            │
│         │ CopilotKit       │                   │            │
│         ▼                  │                   │            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │          FOS Agents (LangGraph Server)               │   │
│  │          Port 8123                                   │   │
│  │  ┌────────────────────────────────────────────────┐  │   │
│  │  │              ChatAgent (Orchestrator)           │  │   │
│  │  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐ │  │   │
│  │  │  │ NBAAgent │  │ Playbook │  │Cortex Analyst│ │  │   │
│  │  │  │          │  │ Agent    │  │              │ │  │   │
│  │  │  └──────────┘  └──────────┘  └──────────────┘ │  │   │
│  │  └────────────────────────────────────────────────┘  │   │
│  └──────────────────────────┬───────────────────────────┘   │
│                             │                               │
│  ┌──────────────────────────▼───────────────────────────┐   │
│  │              Snowflake                               │   │
│  │  Cortex LLM │ Cortex Analyst │ Hybrid Tables │ Views │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Key Consumers

| Consumer | Protocol | What It Does |
|----------|----------|-------------|
| **Web Dashboard** | CopilotKit → LangGraph | Interactive chat for Account Executives (AEs) and Managers |
| **Slack Bot** | REST → FastAPI → LangGraph | Proactive DMs, slash commands, feedback buttons |
| **FastAPI REST API** | Direct LangGraph invocation | Programmatic access to agent capabilities |

---

## 3. Technology Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.13 | Runtime |
| **uv** | Latest | Package manager (replaces pip/poetry) |
| **LangGraph** | ≥0.6.11 | Graph-based agent orchestration framework |
| **LangChain** | ≥0.3.27 | LLM framework, message types, tool abstractions |
| **langchain-openai** | ≥0.3.0 | OpenAI-compatible LLM client (used for Cortex) |
| **Snowflake Cortex** | — | LLM inference (claude-sonnet-4-6) |
| **Snowflake Cortex Analyst** | — | Natural language to SQL |
| **Snowflake Snowpark** | ≥1.14.0 | Python data access to Snowflake |
| **langgraph-checkpoint-snowflake** | ≥0.1.0 | Checkpoint persistence in Snowflake |
| **pydantic-settings** | ≥2.13.1 | Typed configuration from environment |
| **httpx** | ≥0.28.0 | Async HTTP client (LLM Gateway) |
| **requests** | ≥2.32.0 | HTTP client (Cortex Analyst) |
| **LangSmith** | ≥0.4.49 | Tracing and observability |
| **Docker** | — | Containerization for SPCS |
| **Snowpark Container Services (SPCS)** | — | Deployment target in Snowflake |

---

## 4. Repository Structure

```
fos-agents/
│
├── config.py                    # Centralized settings (30+ config fields via pydantic-settings)
├── langgraph.json               # LangGraph server config — registers chat_agent graph
├── pyproject.toml               # Dependencies, build config, wheel packaging
├── Dockerfile                   # Container build for SPCS deployment
├── deploy.ps1                   # Full deployment: build → push → deploy to SPCS
├── deploy.sql                   # First-time SPCS setup: grants + service creation
├── redeploy.ps1                 # Quick redeployment (SQL only, no Docker build)
├── redeploy.sql                 # Routine service recreation (no ACCOUNTADMIN)
├── _check.py                    # Syntax checker — compiles all .py files
├── .env.example                 # Template of all FOS_ environment variables
├── .gitignore                   # Excludes .env, _*.py scripts, stories/, *.ps1
│
├── graph/                       # All agent logic
│   ├── __init__.py
│   │
│   ├── core/                    # Shared infrastructure
│   │   ├── base.py              # BaseFOSAgent — abstract base for all agents
│   │   ├── state.py             # BaseAgentState + AgentStatus enum (15 states)
│   │   ├── errors.py            # Exception hierarchy (retryable vs permanent)
│   │   ├── node_wrapper.py      # Node wrapper: retry + status tracking + tracing
│   │   ├── checkpoint_saver.py  # Snowflake-native checkpoint backend
│   │   └── tracing.py           # LangSmith env-var configuration
│   │
│   ├── agents/                  # Agent implementations
│   │   ├── chat/                # ChatAgent — the orchestrator
│   │   │   ├── agent.py         # ChatAgent class (classify → route → format)
│   │   │   ├── state.py         # ChatAgentState + INTENT_BACKEND_MAP (8 intents)
│   │   │   ├── prompts.py       # System prompt + classification prompt
│   │   │   ├── helpers.py       # Pure functions: message extraction, JSON parsing
│   │   │   └── llm.py           # Cortex LLM connection (deprecated, see gateway)
│   │   │
│   │   ├── nba/                 # NBAAgent — Next Best Action recommendations
│   │   │   ├── agent.py         # NBAAgent class (fetch → generate → persist)
│   │   │   ├── state.py         # NBAAgentState + 12 EY dimension maps
│   │   │   ├── prompts.py       # NBA system prompt + prompt builder
│   │   │   └── nodes.py         # Node logic: fetch_context, generate, persist
│   │   │
│   │   └── playbook/            # PlaybookAgent — 11-section deal playbooks
│   │       ├── agent.py         # PlaybookAgent class (fan-out/fan-in pattern)
│   │       ├── state.py         # PlaybookAgentState + section definitions
│   │       ├── prompts.py       # 11 prompt builders (one per section)
│   │       └── nodes.py         # Node logic: fetch, 11 generators, write
│   │
│   ├── tools/                   # Tool implementations
│   │   ├── protocols.py         # 5 Protocol interfaces + SQL guardrail
│   │   ├── snowflake.py         # SnowflakeQueryTool + CortexLLMTool (deprecated)
│   │   ├── cortex_analyst.py    # CortexAnalystTool — NL-to-SQL via Cortex API
│   │   ├── hybrid_writer.py     # HybridTableWriter — typed writes to 7 tables
│   │   └── toolkit.py           # AgentToolkit — bundles all tools, factory methods
│   │
│   ├── gateway/                 # LLM Gateway (auth, retry, rate limit, guardrails)
│   │   ├── auth.py              # TokenManager — centralized auth token management
│   │   ├── gateway.py           # LLMGateway — production Cortex LLM client
│   │   ├── guardrails.py        # Prompt validation (empty, length)
│   │   ├── rate_limiter.py      # Token-bucket rate limiter (thread-safe)
│   │   └── retry.py             # RetryPolicy — exponential backoff for HTTP
│   │
│   └── entrypoints/             # LangGraph Server entry points
│       └── run_chat_agent.py    # Bootstraps ChatAgent → exports compiled graph
│
└── tests/                       # Test suite (137 total tests)
    ├── test_chat_gateway.py     # ChatAgent ↔ Gateway integration (11 tests)
    ├── test_checkpoint_saver.py # Snowflake checkpoint saver (2 tests)
    ├── test_gateway.py          # TokenManager + LLMGateway (22 tests)
    ├── test_gateway_guardrails.py # Prompt validation (10 tests)
    ├── test_gateway_rate_limiter.py # Rate limiter (9 tests)
    ├── test_gateway_retry.py    # Retry policy (18 tests)
    ├── test_hybrid_table_writer.py # Hybrid table writes (25 tests)
    ├── test_playbook_agent.py   # Full playbook pipeline (32 tests)
    ├── test_e2e_checkpoint.py   # Live checkpoint test (manual script)
    ├── test_e2e_cortex.py       # Live Cortex LLM test (manual script)
    ├── test_e2e_query_tool.py   # Live query tool test (manual script)
    └── test_snowflake_connection.py # Live connectivity check (manual script)
```

---

## 5. Configuration System

All configuration lives in `config.py` using **pydantic-settings**. Every setting is read from environment variables with the `FOS_` prefix.

### How It Works

```python
from config import get_agent_settings

settings = get_agent_settings()  # Singleton via @lru_cache
print(settings.cortex_model)     # "claude-sonnet-4-6"
print(settings.snowflake_account) # From FOS_SNOWFLAKE_ACCOUNT env var
```

### Configuration Groups

#### Snowflake Connection
| Setting | Env Var | Default |
|---------|---------|---------|
| `snowflake_account` | `FOS_SNOWFLAKE_ACCOUNT` | `""` |
| `snowflake_warehouse` | `FOS_SNOWFLAKE_WAREHOUSE` | `FOS_AGENT_WH` |
| `snowflake_database` | `FOS_SNOWFLAKE_DATABASE` | `FOS_DEMO_DB` |
| `snowflake_schema` | `FOS_SNOWFLAKE_SCHEMA` | `SEMANTIC` |
| `snowflake_bronze_schema` | `FOS_SNOWFLAKE_BRONZE_SCHEMA` | `BRONZE` |
| `snowflake_checkpoint_table` | `FOS_SNOWFLAKE_CHECKPOINT_TABLE` | `FOS_CHECKPOINTS` |
| `snowflake_role` | `FOS_SNOWFLAKE_ROLE` | `FOS_AGENT_ROLE` |
| `snowflake_authenticator` | `FOS_SNOWFLAKE_AUTHENTICATOR` | `""` |
| `snowflake_pat_token` | `FOS_SNOWFLAKE_PAT_TOKEN` | `""` |

#### Cortex LLM
| Setting | Env Var | Default |
|---------|---------|---------|
| `cortex_model` | `FOS_CORTEX_MODEL` | `claude-sonnet-4-6` |
| `cortex_default_temperature` | `FOS_CORTEX_DEFAULT_TEMPERATURE` | `0.5` |
| `cortex_default_max_tokens` | `FOS_CORTEX_DEFAULT_MAX_TOKENS` | `4096` |
| `cortex_timeout_seconds` | `FOS_CORTEX_TIMEOUT_SECONDS` | `120` |

#### LLM Gateway
| Setting | Env Var | Default |
|---------|---------|---------|
| `gateway_enabled` | `FOS_GATEWAY_ENABLED` | `True` |
| `gateway_max_retries` | `FOS_GATEWAY_MAX_RETRIES` | `2` |
| `gateway_retry_base_delay` | `FOS_GATEWAY_RETRY_BASE_DELAY` | `1.0` |
| `gateway_retry_max_delay` | `FOS_GATEWAY_RETRY_MAX_DELAY` | `8.0` |
| `gateway_rate_limit_rps` | `FOS_GATEWAY_RATE_LIMIT_RPS` | `1.0` |
| `gateway_rate_limit_burst` | `FOS_GATEWAY_RATE_LIMIT_BURST` | `15` |
| `gateway_max_prompt_length` | `FOS_GATEWAY_MAX_PROMPT_LENGTH` | `32000` |

#### Chat Agent
| Setting | Env Var | Default | Purpose |
|---------|---------|---------|---------|
| `classifier_temperature` | `FOS_CLASSIFIER_TEMPERATURE` | `0.1` | Low temp for deterministic JSON classification |
| `classifier_max_tokens` | `FOS_CLASSIFIER_MAX_TOKENS` | `256` | Classifier output is small JSON |
| `chat_llm_temperature` | `FOS_CHAT_LLM_TEMPERATURE` | `0.7` | Higher temp for natural conversation |
| `chat_llm_max_tokens` | `FOS_CHAT_LLM_MAX_TOKENS` | `4096` | Response can be lengthy |
| `intent_confidence_threshold` | `FOS_INTENT_CONFIDENCE_THRESHOLD` | `0.7` | Below this → fallback to conversational |

#### Cortex Analyst
| Setting | Env Var | Default |
|---------|---------|---------|
| `cortex_analyst_semantic_model` | `FOS_CORTEX_ANALYST_SEMANTIC_MODEL` | `FOS_DEMO_DB.SEMANTIC.SV_OPPORTUNITY_HEALTH` |
| `cortex_analyst_max_rows` | `FOS_CORTEX_ANALYST_MAX_ROWS` | `50` |

#### LangSmith Tracing
| Setting | Env Var | Default |
|---------|---------|---------|
| `langsmith_api_key` | `FOS_LANGSMITH_API_KEY` | `""` |
| `langsmith_project` | `FOS_LANGSMITH_PROJECT` | `fos-agents` |
| `langsmith_tracing_enabled` | `FOS_LANGSMITH_TRACING_ENABLED` | `False` |

#### Retry Policy
| Setting | Env Var | Default |
|---------|---------|---------|
| `max_retries` | `FOS_MAX_RETRIES` | `3` |
| `retry_base_delay_seconds` | `FOS_RETRY_BASE_DELAY_SECONDS` | `2.0` |
| `retry_max_delay_seconds` | `FOS_RETRY_MAX_DELAY_SECONDS` | `30.0` |

### Derived Properties

| Property | Logic |
|----------|-------|
| `has_langsmith_config` | True if API key AND tracing flag are both set |
| `has_snowflake_config` | True if SPCS token file exists OR (account + PAT token set) |
| `snowflake_connection_params` | Builds Snowpark connection dict (PAT token auth only) |

---

## 6. Architecture Deep Dive

### The Agent Hierarchy

FOS Agents follows a **hierarchical agent architecture** where one orchestrator delegates to specialist agents:

```
                    ┌─────────────────┐
                    │    ChatAgent    │  ← Every user message enters here
                    │  (Orchestrator) │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
    ┌─────────▼──────┐ ┌────▼─────┐ ┌──────▼──────────┐
    │  Cortex Analyst │ │ NBAAgent │ │ PlaybookAgent   │
    │  (NL-to-SQL)   │ │          │ │ (11 sections)   │
    └────────────────┘ └──────────┘ └─────────────────┘
```

- **ChatAgent** is the only registered LangGraph graph (exposed to consumers)
- **NBAAgent** and **PlaybookAgent** are internal sub-agents, invoked programmatically
- **Cortex Analyst** is a tool (Snowflake REST API), not a LangGraph agent

### The Request Lifecycle

Every user message goes through exactly this pipeline:

```
User Message
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│  ChatAgent                                                     │
│                                                                │
│  1. classify_intent                                            │
│     • Send message + recent history to Classifier LLM          │
│     • Output: JSON {intent, confidence, deal_reference,        │
│               opportunity_id}                                  │
│     • Validate against INTENT_BACKEND_MAP                      │
│     • If confidence < 0.7 → fallback to "conversational"       │
│                                                                │
│  2. route_to_backend (skipped for "conversational")            │
│     • cortex_analyst → Call Cortex Analyst REST API             │
│     • langgraph_agent:nba → Invoke NBAAgent.invoke()           │
│     • langgraph_agent:playbook → Invoke PlaybookAgent.invoke() │
│                                                                │
│  3. format_response                                            │
│     • Playbooks: Assemble markdown directly (no LLM)           │
│     • Everything else: Chat LLM with context injection         │
│                                                                │
└─────────────────────────────────────────────────────────────────┘
    │
    ▼
AI Response (natural language + data)
```

### Key Architectural Decisions

1. **Single entry point**: Only `chat_agent` is registered in `langgraph.json`. NBA and Playbook agents are not standalone services.
2. **Two LLMs per request**: A **classifier LLM** (low temperature=0.1, deterministic JSON) and a **chat LLM** (higher temperature=0.7, natural language).
3. **Playbooks bypass the chat LLM**: At ~22K tokens, playbooks are assembled directly from pre-formatted sections to avoid truncation.
4. **Protocol-based dependency injection**: Agents depend on abstract protocols, not concrete classes. This enables stub/real tool swapping.
5. **Snowflake as the single source of truth**: All data reads come from Snowflake SEMANTIC views. All writes go to Snowflake Hybrid Tables.

---

## 7. The Chat Agent — Orchestrator

The ChatAgent (`graph/agents/chat/agent.py`) is the entry point for every user interaction.

### Graph Topology

```
START → classify_intent ──┬──→ route_to_backend → format_response → END
                          │
                          └──→ format_response → END
                               (if intent == "conversational")
```

### Intent Classification

The classifier is configured with a detailed system prompt that defines 8 intents:

| Intent | Backend | Target Agent | When to Use |
|--------|---------|-------------|-------------|
| `deal_health` | `cortex_analyst` | — | "How is the Acme deal doing?" |
| `pipeline_stats` | `cortex_analyst` | — | "Show pipeline for Q3" |
| `alert_lookup` | `cortex_analyst` | — | "Any stale deals this week?" |
| `meeting_prep` | `cortex_analyst` | — | "Prep me for the Acme call" |
| `deal_risk` | `cortex_analyst` | — | "What risks does this deal have?" |
| `next_best_action` | `langgraph_agent` | `nba` | "What should I do next on Acme?" |
| `generate_playbook` | `langgraph_agent` | `playbook` | "Build a playbook for Acme" |
| `conversational` | `conversational` | — | "Hi" / "Thanks" / general chat |

The classifier outputs strict JSON:
```json
{
  "intent": "deal_health",
  "confidence": 0.92,
  "deal_reference": "Acme Corp Enterprise",
  "opportunity_id": "OPP-0041"
}
```

### Disambiguation Flow

When a deal reference is ambiguous (e.g., multiple "Acme" deals), the system returns a disambiguation list. The classifier is trained to:
1. Carry forward the original intent when the user picks from the list
2. Extract the `opportunity_id` from the assistant's prior message
3. Handle positional references like "the second one"

### SPCS Token Rotation

Inside Snowpark Container Services, OAuth tokens rotate every few hours. The ChatAgent handles this by:
- Setting `self.llm = None` and `self.chat_llm = None` at init
- Creating fresh `ChatOpenAI` instances per request via `_get_llm()` / `_get_chat_llm()`
- Reading the token from disk each time via `TokenManager.build_openai_kwargs()`

### State Schema — `ChatAgentState`

```python
class ChatAgentState(BaseAgentState, total=False):
    messages: Annotated[List[Any], add_messages]  # Conversation history (LangGraph reducer)
    conversation_id: str
    user_message: str
    intent: str                    # Classified intent
    backend: str                   # "cortex_analyst" | "langgraph_agent" | "conversational"
    target_agent: str              # "nba" | "playbook" | ""
    confidence: float              # 0.0–1.0
    deal_reference: str            # Fuzzy deal/account name
    opportunity_id: str            # Exact Salesforce ID
    backend_response: dict         # Structured response from backend
    formatted_response: str        # Final natural language reply
```

---

## 8. The NBA Agent — Next Best Actions

The NBAAgent (`graph/agents/nba/agent.py`) generates ranked sales recommendations based on deal qualification scores.

### Graph Topology

```
START → fetch_context ──┬──→ generate_recommendations → persist_and_respond → END
                        │
                        └──→ END  (if no_match or multiple_matches)
```

### How It Works

#### Step 1: Fetch Context
- Queries `SEMANTIC.V_OPPORTUNITY_QUALIFICATION_CONTEXT` to find the deal
- Supports exact match by `opportunity_id` or fuzzy match by `deal_reference` (ILIKE)
- Handles disambiguation: 0 results → `no_match`, multiple results → `multiple_matches`
- On single match: computes the **3 weakest EY qualification dimensions** (lowest scores)

#### Step 2: Generate Recommendations
- Builds a detailed prompt with deal context and weak dimensions
- Calls Cortex LLM (temperature=0.4, max_tokens=2048)
- Parses JSON response, retries up to 3 times on parse failures
- Normalizes each recommendation: validates `action_type`, clamps scores, defaults urgency

#### Step 3: Persist and Respond
- Writes each recommendation to `BRONZE.fos_next_best_actions` Hybrid Table
- Generates unique IDs, sets `status=PENDING`, `prompt_version=nba_v2`
- Returns structured response with all recommendations and `persisted_count`

### Recommendation Schema

Each generated recommendation includes:

| Field | Type | Values |
|-------|------|--------|
| `rank` | int | 1, 2, 3, 4 |
| `action_type` | string | `call_exec`, `schedule_meeting`, `send_content`, `update_crm`, `internal_review` |
| `action_text` | string | Specific action description |
| `justification` | string | Starts with `[DIMENSION_CODE]` |
| `impact_score` | int | 0–100 |
| `confidence_score` | float | 0.0–1.0 |
| `urgency_level` | string | `low`, `medium`, `high`, `critical` |

### State Schema — `NBAAgentState`

```python
class NBAAgentState(BaseAgentState, total=False):
    deal_reference: str
    opportunity_id: str
    user_message: str
    deal_context: dict              # Full row from qualification view
    weakest_dimensions: list[WeakDimension]  # 3 weakest EY dimensions
    matching_deals: list[dict]      # Disambiguation candidates
    recommendations: list[dict]     # Parsed LLM recommendations
    backend_response: dict          # Final structured response
```

---

## 9. The Playbook Agent — Deal Playbooks

The PlaybookAgent (`graph/agents/playbook/agent.py`) generates comprehensive deal playbooks with 11 sections using a **fan-out/fan-in** pattern for parallel execution.

### Graph Topology

```
                    ┌─── gen_deal_summary ──────┐
                    ├─── gen_stakeholder_map ────┤
                    ├─── gen_key_needs ──────────┤
                    ├─── gen_buying_triggers ────┤
START → fetch_context─── gen_competitive_analysis─── write_playbook → END
                    ├─── gen_objection_handling ─┤
                    ├─── gen_talk_tracks ────────┤
                    ├─── gen_proposal_guidance ──┤
                    ├─── gen_redline_insights ───┤
                    ├─── gen_meeting_prep ───────┤
                    └─── gen_micro_strategies ───┘

Early exit: fetch_context → write_playbook → END (on no_match/error)
```

### The 11 Playbook Sections

| # | Section | Word Limit | LLM Temp | Key Data Sources |
|---|---------|-----------|----------|-----------------|
| 1 | Deal Summary | 80 | 0.3 | Deal context, health score |
| 2 | Stakeholder Map | 120 | 0.3 | Contact recommendations |
| 3 | Key Needs | 150 | 0.3 | EY qualification gaps |
| 4 | Buying Triggers | 100 | 0.5 | Deal stage, close date, landscape |
| 5 | Competitive Analysis | 150 | 0.4 | Gong intelligence, competitors |
| 6 | Objection Handling | 120 | 0.4 | Risk factors, competitors |
| 7 | Talk Tracks | 120 | 0.5 | Deal stage, next steps |
| 8 | Proposal Guidance | 150 | 0.4 | Full deal info, health score |
| 9 | Redline Insights | 120 | 0.4 | Risk indicators, health |
| 10 | Meeting Prep | 120 | 0.4 | Stakeholders, Gong calls, activities |
| 11 | Micro-strategies | 100 | 0.5 | Deal velocity benchmarks |

### Why Fan-Out / Fan-In?

Each section requires its own LLM call (~5-10 seconds). Running 11 sections sequentially would take ~60-110 seconds. By running them **in parallel**, total latency equals the **slowest single section** — typically under 15 seconds.

LangGraph's built-in fan-out executes all 11 generator nodes concurrently using threads. The `_merge_dicts` reducer on `draft_sections` and `section_times_ms` safely combines results from parallel writers.

### Error Isolation

If any section generator fails (LLM timeout, parse error, etc.), the error is **isolated** — it produces an error placeholder text instead of crashing the entire playbook. The `write_playbook` node detects partial generation and flags it in the response.

### Persistence

The playbook is persisted in two places:
1. **`BRONZE.fos_playbooks`** — Structured VARIANT JSON with all 11 sections, metadata, and timing
2. **`BRONZE.fos_generated_content`** — Consolidated text for audit trail

### Context Views

The PlaybookAgent fetches data from multiple Snowflake semantic views:

| View | State Field | Data Type |
|------|------------|-----------|
| `v_opportunity_qualification_context` | `playbook_deal_context` | Single row — deal details |
| `v_opportunity_health_current` | `playbook_deal_health` | Single row — health scores |
| `v_next_contact_recommendation` | `playbook_stakeholders` | Multiple rows — contacts |
| (Future) | `playbook_meddpicc` | MEDDPICC framework data |
| (Future) | `playbook_risk_indicators` | Risk scoring |
| (Future) | `playbook_gong_intelligence` | Gong call intelligence |
| (Future) | `playbook_activities` | Activity cadence |
| (Future) | `playbook_benchmarks` | Deal velocity benchmarks |

Future views are handled gracefully — sections that depend on missing data use empty placeholders.

### State Schema — `PlaybookAgentState`

Key differences from BaseAgentState:
- **`current_node`** and **`status`** use `_last_value` reducer (last-writer-wins, needed for parallel updates)
- **`draft_sections`** and **`section_times_ms`** use `_merge_dicts` reducer (merges parallel results)

---

## 10. Core Infrastructure

### BaseFOSAgent (`graph/core/base.py`)

The abstract base class that all agents extend. Provides:

| Capability | Method | What It Does |
|------------|--------|-------------|
| **Graph lifecycle** | `build_graph()` | Abstract — subclass adds nodes/edges |
| **Compilation** | `_compile()` | Creates StateGraph, calls build_graph(), compiles with checkpointer |
| **Invocation** | `invoke(input_state)` | Synchronous graph execution with lifecycle tracking |
| **Async invocation** | `ainvoke(input_state)` | Async variant |
| **Node creation** | `make_node(name, func)` | Wraps function with retry/status/tracing |
| **Error safety** | (in invoke) | All exceptions caught → structured error dict |
| **Thread IDs** | `_generate_thread_id()` | Format: `{agent}_{opp_id}_{timestamp}` |
| **State prep** | `_prepare_initial_state()` | Merges input with lifecycle fields |
| **State history** | `get_state(thread_id)` | Retrieves checkpointed state |

### BaseAgentState (`graph/core/state.py`)

Shared state schema for all agents:

```python
class BaseAgentState(TypedDict, total=False):
    opportunity_id: str           # Salesforce opportunity being processed
    agent_name: str               # Which agent is running
    thread_id: str                # Unique invocation ID for checkpointing
    status: str                   # Current AgentStatus value
    current_node: str             # Currently executing node name
    started_at: str               # ISO timestamp
    completed_at: str             # ISO timestamp
    deal_context: dict            # Fetched deal data
    error: dict                   # Structured error info
    retry_count: int              # Retry attempts
    node_trace: Annotated[list[str], operator.add]  # Append-only execution trace
```

The `node_trace` field uses LangGraph's **reducer annotation** — each node update appends to the list rather than replacing it, creating a full execution trace automatically.

### AgentStatus Enum (`graph/core/state.py`)

All lifecycle phases an agent can be in:

```
PENDING → FETCHING_CONTEXT → CHECKING_HISTORY → GENERATING → RANKING
    → WRITING → PUBLISHING → COMPLETE

Additional statuses: WORKING, APPLYING_TOOLS, EVALUATING, CLASSIFYING,
                     ROUTING, FORMATTING, FAILED
```

### Node Wrapper (`graph/core/node_wrapper.py`)

Every graph node is wrapped with cross-cutting concerns via `create_node()`:

```python
def create_node(agent_name, settings, node_name, func, *, status=None):
    """Returns a wrapped function that:
    1. Sets state["current_node"] and optional status
    2. Appends node_name to state["node_trace"]
    3. Executes func(state)
    4. On RetryableError: retries with exponential backoff + jitter
    5. On PermanentError: fails immediately (no retry)
    """
```

**Retry formula:** `delay = min(base * 2^attempt, max_delay) + random(0, 1)`

---

## 11. Tools Layer

### Tool Protocols (`graph/tools/protocols.py`)

All tools are defined as **Python Protocols** — abstract interfaces that implementations must conform to. Agents depend only on protocols, never on concrete classes.

| Protocol | Signature | Used By |
|----------|-----------|---------|
| `SemanticQueryFunction` | `(sql: str) → list[dict]` | NBA, Playbook (fetch_context) |
| `CortexLLMFunction` | `(prompt, *, temperature, max_tokens) → str` | NBA, Playbook (generate) |
| `HybridTableWriteFunction` | `(table_name, row_data) → None` | NBA, Playbook (persist) |
| `EventPublishFunction` | `(topic, message) → None` | Detection Agent (future) |
| `CortexAnalystFunction` | `(question) → dict` | ChatAgent (data queries) |

### AgentToolkit (`graph/tools/toolkit.py`)

A **frozen dataclass** that bundles all tool dependencies into a single injectable object:

```python
@dataclass(frozen=True)
class AgentToolkit:
    query_semantic: SemanticQueryFunction
    call_llm: CortexLLMFunction
    call_cortex_analyst: CortexAnalystFunction = stub_cortex_analyst
    write_hybrid_table: HybridTableWriteFunction = stub_hybrid_write
    publish_event: EventPublishFunction = stub_event_publish
    gateway: LLMGateway | None = None
```

**Two factory methods:**
- `AgentToolkit.with_stubs()` — All stubs, no external dependencies. Used for testing.
- `AgentToolkit.with_snowflake(settings)` — Full production wiring with real Snowflake connections.

### Concrete Implementations

#### SnowflakeQueryTool
- Conforms to `SemanticQueryFunction`
- Validates SQL via `validate_semantic_query()` before execution
- Creates fresh Snowpark session per query in SPCS (token rotation)
- Closes sessions in `finally` blocks

#### CortexAnalystTool
- Conforms to `CortexAnalystFunction`
- Full pipeline: `call_api()` → `parse_response()` → `validate_sql()` → `execute_sql()`
- Returns `{status, sql, explanation, data}`
- Handles `no_sql` case when Cortex Analyst can't generate SQL

#### HybridTableWriter
- Conforms to `HybridTableWriteFunction`
- **7 allowed tables**: `fos_next_best_actions`, `fos_playbooks`, `fos_generated_content`, `fos_agent_events`, `fos_feedback_log`, `fos_deal_health_history`, `fos_audit_log`
- Typed write methods: `write_nba()`, `write_playbook()`, `write_agent_event()`, etc.
- **Automatic audit logging**: Every write generates a `fos_audit_log` record
- **VARIANT auto-casting**: Detects JSON strings and casts to Snowflake VARIANT columns
- **Schema validation**: Required fields enforced per table

---

## 12. LLM Gateway

The LLM Gateway (`graph/gateway/`) is the production-grade client for Snowflake Cortex LLM calls. It replaces the deprecated `CortexLLMTool` with a comprehensive middleware stack.

### Gateway Pipeline

```
LLMGateway.__call__(prompt)
    │
    ├─ 1. validate_prompt()        ← Guardrails: reject empty/oversized prompts
    │
    ├─ 2. RetryPolicy.execute()    ← Retry: exponential backoff for transient errors
    │      │
    │      └─ _do_http_call()
    │           │
    │           ├─ 3. rate_limiter.acquire()  ← Rate Limit: token-bucket throttling
    │           │
    │           ├─ 4. token_manager.get_auth_header()  ← Auth: fresh token per call
    │           │
    │           └─ 5. httpx.post()            ← HTTP: actual Cortex API call
    │
    └─ Return response text
```

### Components

#### TokenManager (`graph/gateway/auth.py`)
- **Centralized auth** — eliminates duplicated token logic across tools
- **SPCS detection**: checks for `/snowflake/session/token` file
- **Token rotation safety**: re-reads token from disk on every call (never cached)
- Provides `build_openai_kwargs()` for ChatOpenAI constructor

#### Guardrails (`graph/gateway/guardrails.py`)
- Rejects empty/whitespace-only prompts
- Rejects prompts exceeding `max_length` (default 32,000 chars)
- Raises `PromptGuardrailError` (permanent, no retry)

#### Rate Limiter (`graph/gateway/rate_limiter.py`)
- **Token-bucket algorithm**: refills at `rate` tokens/second, max `capacity` burst
- **Thread-safe**: uses `threading.Lock` (LangGraph fan-out uses threads)
- **Blocking acquire**: callers wait until a token is available
- **Default**: 1.0 rps with burst of 15 (handles Playbook Agent's 11 parallel calls)

#### Retry Policy (`graph/gateway/retry.py`)
- **Exponential backoff**: `base × 2^attempt` with ±25% jitter
- **Retries on**: 429, 500, 502, 503, 504, timeout, connection errors
- **Does NOT retry**: 400, 401, 403 (client errors)
- **Respects `Retry-After` header** from server responses
- **Default**: 2 retries, 1s base delay, 8s max delay

### Two-Tier Retry Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Node Wrapper (outer retry)                             │
│  max_retries=3, base_delay=2s, max_delay=30s            │
│  Retries: any RetryableError (CortexLLMError, etc.)     │
│                                                         │
│  ┌───────────────────────────────────────────────────┐  │
│  │  LLM Gateway (inner retry)                       │  │
│  │  max_retries=2, base_delay=1s, max_delay=8s      │  │
│  │  Retries: HTTP 429/5xx, timeouts, connection errs │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

- **Inner retry** (gateway): Fast, handles transient HTTP issues within a single LLM call
- **Outer retry** (node wrapper): Broader, retries the entire node operation

---

## 13. Snowflake Integration

### Semantic Views (Read Layer)

All agent data reads come from the `SEMANTIC` schema:

| View | Used By | Purpose |
|------|---------|---------|
| `V_OPPORTUNITY_QUALIFICATION_CONTEXT` | NBA, Playbook | Full deal details + 12 qualification scores |
| `V_OPPORTUNITY_HEALTH_CURRENT` | Playbook | Health scores, risk indicators |
| `V_NEXT_CONTACT_RECOMMENDATION` | Playbook | Stakeholder contacts |
| `SV_OPPORTUNITY_HEALTH` | Cortex Analyst | Semantic model for NL-to-SQL |

### Hybrid Tables (Write Layer)

All agent writes go to the `BRONZE` schema via HybridTableWriter:

| Table | Written By | Data |
|-------|-----------|------|
| `fos_next_best_actions` | NBAAgent | Ranked recommendations |
| `fos_playbooks` | PlaybookAgent | 11-section playbooks (VARIANT JSON) |
| `fos_generated_content` | PlaybookAgent | Consolidated text audit trail |
| `fos_agent_events` | Detection Agent | Stale deal events |
| `fos_feedback_log` | Feedback system | User thumbs up/down |
| `fos_deal_health_history` | Detection Agent | Historical health scores |
| `fos_audit_log` | All agents (auto) | Audit trail for every write |

### Cortex LLM

- **Model**: `claude-sonnet-4-6` (configurable)
- **API**: OpenAI-compatible endpoint at `/api/v2/cortex/v1/chat/completions`
- **Client**: `LLMGateway` (production) or `CortexLLMTool` (deprecated fallback)
- **Auth**: OAuth token (SPCS) or PAT token (local dev)

### Cortex Analyst

- **Purpose**: Natural language to SQL translation
- **API**: POST to `/api/v2/cortex/analyst/message`
- **Semantic model**: `FOS_DEMO_DB.SEMANTIC.SV_OPPORTUNITY_HEALTH`
- **Pipeline**: NL question → SQL → validate guard → execute → return results
- **Max rows**: 50 (configurable)

### Connection Patterns

| Environment | Auth Method | Session Lifecycle |
|-------------|------------|-------------------|
| **SPCS (production)** | OAuth token from `/snowflake/session/token` | Fresh session per query (token rotates) |
| **Local dev** | PAT token from `.env` | Reuse session across queries |

---

## 14. Error Handling & Retry Strategy

### Exception Hierarchy

```
FOSAgentError (base)
├── RetryableError — transient, will retry with exponential backoff
│   ├── CortexLLMError — Cortex LLM call failed
│   │   └── CortexTimeoutError — Cortex LLM timed out
│   └── CortexAnalystError — Cortex Analyst REST API failed
│       └── CortexAnalystTimeoutError — Cortex Analyst timed out
│
└── PermanentError — non-retryable, fails immediately
    ├── AgentConfigError — misconfigured agent (e.g., empty agent_name)
    ├── PromptGuardrailError — prompt validation failure (empty, too long)
    ├── SemanticGuardError — SQL violates SEMANTIC-only access rules
    └── HybridTableWriteError — Hybrid Table write failed
```

### Retry Classification by Inheritance

The retry decision is determined by the exception's class hierarchy:
- **`RetryableError` subclass** → node wrapper retries with backoff
- **`PermanentError` subclass** → node wrapper fails immediately
- **Any other `Exception`** → treated as non-retryable by BaseFOSAgent

### Fail-Safe Invocation

`BaseFOSAgent.invoke()` catches ALL exceptions and converts them to structured error dicts:

```python
{
    "status": "FAILED",
    "error": {
        "type": "retryable" | "permanent",
        "message": "...",
        "exception_class": "CortexTimeoutError"
    },
    "backend_response": {
        "status": "error",
        "error": "..."
    }
}
```

This ensures callers (ChatAgent, API) never receive raw exceptions.

---

## 15. State Management & Checkpointing

### SnowflakeCheckpointSaver (`graph/core/checkpoint_saver.py`)

A custom LangGraph checkpoint backend that stores state in Snowflake instead of PostgreSQL/SQLite.

**Two tables:**
- `{database}.BRONZE.FOS_CHECKPOINTS` — Main checkpoint data
- `{database}.BRONZE.FOS_CHECKPOINTS_WRITES` — Intermediate channel writes

**Operations:**
| Method | SQL | Purpose |
|--------|-----|---------|
| `put()` | `MERGE INTO` | Upsert checkpoint (thread_id + namespace + checkpoint_id) |
| `get_tuple()` | `SELECT ... ORDER BY checkpoint_ts DESC LIMIT 1` | Get latest checkpoint |
| `list()` | `SELECT ... ORDER BY checkpoint_ts DESC` | List all checkpoints for thread |
| `put_writes()` | `MERGE INTO` | Store intermediate channel writes |

**Serialization:** Messages (HumanMessage, AIMessage, etc.) are converted to plain dicts before JSON storage. Deserialization is a simple `json.loads` without reconstituting message objects.

### Entrypoint: `run_chat_agent.py`

The graph is compiled **without a checkpointer** at the entrypoint level because LangGraph Server manages its own persistence layer. The `SnowflakeCheckpointSaver` is used when agents are invoked programmatically (e.g., via the API).

---

## 16. EY Qualification Model

The EY Qualification Model is the scoring engine that drives NBA recommendations and playbook gap analysis.

### 12 Canonical Dimensions

| Code | Display Name | What It Measures |
|------|-------------|-----------------|
| `OUTCOME_METRICS` | Outcome Metrics | Customer's measurable business outcomes |
| `PAIN_URGENCY` | Pain & Urgency | Pain point severity and urgency to act |
| `BUYING_GROUP` | Buying Group | Mapped stakeholders in buying process |
| `ECON_OWNERSHIP` | Economic Ownership | Identified economic buyer with budget |
| `DECISION_CRITERIA` | Decision Criteria | Understanding of evaluation criteria |
| `DECISION_PROCESS` | Decision Process | Known decision-making process |
| `PAPER_PROCESS` | Paper Process | Legal/procurement process clarity |
| `CHAMPION` | Champion Strength | Internal champion engagement |
| `COMPETITION` | Competition | Competitive landscape awareness |
| `COMMERCIALS` | Commercials | Commercial terms & pricing |
| `TIMELINE` | Timeline | Close date confidence |
| `EVIDENCE` | Evidence | Proof points and validation |

### Scoring

Each dimension gets:
- **Score** (0–100): `ey_{code}_score_0_100` column in Snowflake
- **Confidence** (0–100): `ey_{code}_confidence_0_100` column

### Status Bands

| Score Range | Status | Color |
|-------------|--------|-------|
| 80–100 | GREEN | 🟢 |
| 50–79 | AMBER | 🟡 |
| 0–49 | RED | 🔴 |

### Framework-Neutral Design

The 12 dimensions are **framework-neutral** — MEDDPICC and SPICED are **mapping views** on top of these canonical dimensions. This allows the system to support any qualification methodology without changing the scoring engine.

---

## 17. Security & Guardrails

### Semantic Query Guardrail

All SQL queries executed against Snowflake are validated by `validate_semantic_query()`:

1. **Non-empty**: SQL cannot be empty or whitespace
2. **SELECT/WITH only**: Must start with `SELECT` or `WITH`
3. **No DML/DDL**: Blocks `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `RENAME`, `TRUNCATE`, `MERGE`, `GRANT`, `REVOKE`, `COPY`, `PUT`, `EXEC`, `EXECUTE`, `CALL`
4. **SEMANTIC only**: Blocks references to `BRONZE.`, `SILVER.`, `GOLD.` schemas

Violations raise `SemanticGuardError` (permanent, non-retryable).

### Prompt Guardrails

`validate_prompt()` in the LLM Gateway rejects:
- Empty or whitespace-only prompts
- Prompts exceeding 32,000 characters (configurable)

### Table Allowlist

The HybridTableWriter restricts writes to exactly 7 known tables via `ALLOWED_TABLES` frozenset. Attempts to write to any other table raise `HybridTableWriteError`.

### Required Field Validation

Each allowed table has a defined set of required fields (`TABLE_REQUIRED_FIELDS`). Missing fields raise `HybridTableWriteError` before any SQL is executed.

### Container Security

The Dockerfile runs the application as a non-root user (`appuser`, UID 1001) inside the SPCS container.

---

## 18. Deployment Architecture

### Deployment Target: Snowpark Container Services (SPCS)

The agents run as a Docker container inside Snowflake's managed container service.

### Container Build

```dockerfile
FROM python:3.13-slim
# Install uv (pinned SHA for reproducibility)
# Install production dependencies only (--no-dev)
# Copy: langgraph.json, config.py, graph/
# Run as non-root user (appuser, UID 1001)
# Health check: GET /ok every 30s
# CMD: langgraph dev --host 0.0.0.0 --port 8123 --no-browser
```

### Deployment Pipeline

```
deploy.ps1 (full deployment)
    │
    ├─ 1. Docker build
    ├─ 2. Docker tag → Snowflake image registry
    ├─ 3. Docker login (SPCS token auth) with retry
    ├─ 4. Docker push with retry
    └─ 5. Execute redeploy.sql via SnowCLI

redeploy.ps1 (quick redeployment)
    └─ Execute redeploy.sql via SnowCLI
```

### SPCS Service Specification

| Property | Value |
|----------|-------|
| **Image** | `fos-agents-new:v3.2` |
| **Compute Pool** | `SPCS_DEV_EASTUS_POOL` |
| **Command** | `langgraph dev --host 0.0.0.0 --port 8123 --no-browser --allow-blocking` |
| **Resources** | 1 CPU / 2Gi request, 4 CPU / 8Gi limit |
| **Endpoint** | `agents-langgraph` on port 8123 |
| **Service Name** | `FOS_DEMO_DB.SEMANTIC.FOS_AGENTS_SERVICE_V3` |

### Two SQL Files

| File | When to Use | Requires |
|------|------------|----------|
| `deploy.sql` | First-time setup (grants + service) | ACCOUNTADMIN (Step 1) + FOS_AGENT_ROLE (Step 2) |
| `redeploy.sql` | Routine redeployments (service only) | FOS_AGENT_ROLE only |

### Grants (deploy.sql Step 1)

- `USAGE` on `FOS_DEMO_DB` and all 4 schemas
- `CREATE SERVICE` on `SEMANTIC`
- Full CRUD on `SEMANTIC` and `BRONZE` tables
- Read-only on `SILVER` and `GOLD` tables/views
- `SNOWFLAKE.CORTEX_USER` database role
- `CREATE EXTERNAL AGENT`, `CREATE TASK`, `EXECUTE TASK`

---

## 19. Testing Strategy

### Test Suite Overview

The test suite has **137 total tests** across 12 files:

| Category | Files | Tests | Approach |
|----------|-------|-------|----------|
| **Unit tests (pytest)** | 8 files | 129 | Fully mocked, no external deps |
| **E2E scripts** | 3 files | 7 | Live Snowflake, run manually |
| **Connectivity check** | 1 file | 1 | Live Snowflake, run manually |

### Unit Test Coverage

| Test File | Component | Tests | What's Verified |
|-----------|-----------|-------|----------------|
| `test_playbook_agent.py` | PlaybookAgent full pipeline | 32 | All 11 sections, error isolation, write logic, e2e |
| `test_hybrid_table_writer.py` | HybridTableWriter | 25 | 5 table types, allowlist, validation, audit |
| `test_gateway.py` | TokenManager + LLMGateway | 22 | Auth, URL construction, HTTP, errors, protocol |
| `test_gateway_retry.py` | RetryPolicy | 18 | Backoff, status codes, Retry-After, exhaustion |
| `test_chat_gateway.py` | ChatAgent ↔ Gateway | 11 | SPCS detection, token routing, fallback |
| `test_gateway_guardrails.py` | validate_prompt() | 10 | Empty, length, unicode, error types |
| `test_gateway_rate_limiter.py` | TokenBucketRateLimiter | 9 | Burst, refill, thread safety, validation |
| `test_checkpoint_saver.py` | SnowflakeCheckpointSaver | 2 | Table name, init verification |

### Key Testing Patterns

1. **Protocol-based mocking**: Tools conform to protocols → easy to mock with stubs
2. **Factory helpers**: `_make_settings()`, `_make_deal_context()`, etc. for consistent test data
3. **Routing query functions**: `_make_routing_query_fn()` routes SQL to mock data by view name
4. **Error isolation testing**: Verifies individual section failures don't crash the pipeline
5. **Timing assertions**: Rate limiter tests use `time.monotonic()` for burst/delay verification
6. **Thread safety tests**: Rate limiter uses `threading.Barrier` for concurrent scenarios

### Running Tests

```bash
cd fos-agents
uv sync          # Install deps
pytest           # Run all unit tests
pytest -v        # Verbose output
pytest tests/test_playbook_agent.py  # Run specific file
```

---

## 20. Data Flow — End to End

### Example: "What should I do next on Acme?"

```
User → CopilotKit → LangGraph Server
                         │
                    ┌────▼────────────────────────────────────────────┐
                    │ ChatAgent.classify_intent                      │
                    │   Classifier LLM (temp=0.1):                   │
                    │   "Classify this user message..."              │
                    │   → {intent: "next_best_action",               │
                    │      confidence: 0.95,                         │
                    │      deal_reference: "Acme"}                   │
                    ├────────────────────────────────────────────────┤
                    │ ChatAgent.route_to_backend                     │
                    │   backend=langgraph_agent, target_agent=nba    │
                    │   → Invoke NBAAgent                            │
                    │                                                │
                    │   ┌──────────────────────────────────────────┐ │
                    │   │ NBAAgent.fetch_context                  │ │
                    │   │   SQL: SELECT * FROM                    │ │
                    │   │     V_OPPORTUNITY_QUALIFICATION_CONTEXT  │ │
                    │   │   WHERE OPPORTUNITY_NAME ILIKE '%Acme%' │ │
                    │   │   → 1 row found                         │ │
                    │   │   → Compute 3 weakest EY dimensions:    │ │
                    │   │     CHAMPION (35), TIMELINE (42),        │ │
                    │   │     COMPETITION (48)                     │ │
                    │   ├──────────────────────────────────────────┤ │
                    │   │ NBAAgent.generate_recommendations       │ │
                    │   │   LLM (temp=0.4): "Generate 4 ranked    │ │
                    │   │   NBAs for Acme Corp focusing on weak   │ │
                    │   │   dimensions..."                        │ │
                    │   │   → JSON: 4 recommendations             │ │
                    │   ├──────────────────────────────────────────┤ │
                    │   │ NBAAgent.persist_and_respond             │ │
                    │   │   Write 4 rows to                       │ │
                    │   │     BRONZE.fos_next_best_actions         │ │
                    │   │   + 4 audit log entries                  │ │
                    │   │   → {status: "success",                  │ │
                    │   │      recommendations: [...]}             │ │
                    │   └──────────────────────────────────────────┘ │
                    │                                                │
                    ├────────────────────────────────────────────────┤
                    │ ChatAgent.format_response                      │
                    │   Chat LLM (temp=0.7):                         │
                    │   SystemPrompt + "Here are NBA results for     │
                    │   Acme Corp: [1] Call exec champion..."        │
                    │   → Natural language formatted response        │
                    └────────────────────────────────────────────────┘
                         │
                    Response → CopilotKit → User
```

### Example: "Build a playbook for OPP-0041"

```
User → CopilotKit → LangGraph Server
                         │
                    ChatAgent.classify_intent
                    → {intent: "generate_playbook", opportunity_id: "OPP-0041"}
                         │
                    ChatAgent.route_to_backend → PlaybookAgent.invoke()
                         │
                    ┌────▼────────────────────────────────────────────┐
                    │ PlaybookAgent.fetch_context                     │
                    │   Query 3 views:                                │
                    │   - v_opportunity_qualification_context (deal)   │
                    │   - v_opportunity_health_current (health)        │
                    │   - v_next_contact_recommendation (contacts)     │
                    ├────────────────────────────────────────────────┤
                    │ 11 PARALLEL section generators (fan-out)        │
                    │                                                 │
                    │   Thread 1:  gen_deal_summary      (temp=0.3)  │
                    │   Thread 2:  gen_stakeholder_map    (temp=0.3)  │
                    │   Thread 3:  gen_key_needs          (temp=0.3)  │
                    │   Thread 4:  gen_buying_triggers     (temp=0.5)  │
                    │   Thread 5:  gen_competitive_analysis(temp=0.4)  │
                    │   Thread 6:  gen_objection_handling  (temp=0.4)  │
                    │   Thread 7:  gen_talk_tracks         (temp=0.5)  │
                    │   Thread 8:  gen_proposal_guidance   (temp=0.4)  │
                    │   Thread 9:  gen_redline_insights    (temp=0.4)  │
                    │   Thread 10: gen_meeting_prep        (temp=0.4)  │
                    │   Thread 11: gen_micro_strategies    (temp=0.5)  │
                    │                                                 │
                    │   All sections merge via _merge_dicts reducer    │
                    ├────────────────────────────────────────────────┤
                    │ PlaybookAgent.write_playbook (fan-in)           │
                    │   Write to BRONZE.fos_playbooks (VARIANT JSON)  │
                    │   Write to BRONZE.fos_generated_content (text)  │
                    │   Detect partial generation, compute timing     │
                    └────────────────────────────────────────────────┘
                         │
                    ChatAgent.format_response
                    → Assemble playbook markdown directly (no LLM)
                    → Canonical section order (1-11)
                         │
                    Response → CopilotKit → User
```

---

## 21. Design Principles & Patterns

### 1. Template Method Pattern
`BaseFOSAgent` defines the skeleton (`_compile()`, `invoke()`, error handling). Subclasses only implement `build_graph()` to add nodes and edges.

### 2. Protocol-Based Dependency Injection
Agents depend on `SemanticQueryFunction`, `CortexLLMFunction`, etc. — never on `SnowflakeQueryTool` directly. The `AgentToolkit` wires stubs or real implementations.

### 3. Error Classification by Inheritance
New errors just extend `RetryableError` or `PermanentError` to get the correct retry behavior automatically.

### 4. Fail-Safe Invocation
`BaseFOSAgent.invoke()` catches all exceptions and returns structured error dicts. Callers never handle raw exceptions.

### 5. Fan-Out / Fan-In
The PlaybookAgent executes 11 LLM calls in parallel using LangGraph's built-in fan-out, reducing latency from minutes to seconds.

### 6. Two-Tier Retry
Fast inner retry (gateway: HTTP transients) + slow outer retry (node wrapper: broader failures).

### 7. Token Rotation Safety
In SPCS, tokens are never cached — always re-read from the mounted file. Fresh Snowpark sessions created per query.

### 8. Reducer-Annotated State
LangGraph reducers (`operator.add` for traces, `_merge_dicts` for parallel sections) handle concurrent state updates automatically.

### 9. Table Allowlist + Required Fields
All database writes pass through allowlist and schema validation before executing SQL.

### 10. Graceful Degradation
Missing views, empty data, failed sections — all handled with fallback behavior rather than crashes.

---

## 22. Environment Variables Reference

Complete list of all `FOS_` prefixed environment variables:

| Variable | Default | Required | Purpose |
|----------|---------|----------|---------|
| `FOS_SNOWFLAKE_ACCOUNT` | `""` | Yes (production) | Snowflake account identifier |
| `FOS_SNOWFLAKE_WAREHOUSE` | `FOS_AGENT_WH` | No | Compute warehouse |
| `FOS_SNOWFLAKE_DATABASE` | `FOS_DEMO_DB` | No | Database name |
| `FOS_SNOWFLAKE_SCHEMA` | `SEMANTIC` | No | Default schema |
| `FOS_SNOWFLAKE_BRONZE_SCHEMA` | `BRONZE` | No | Schema for Hybrid Table writes |
| `FOS_SNOWFLAKE_CHECKPOINT_TABLE` | `FOS_CHECKPOINTS` | No | Checkpoint table name |
| `FOS_SNOWFLAKE_ROLE` | `FOS_AGENT_ROLE` | No | Snowflake role |
| `FOS_SNOWFLAKE_AUTHENTICATOR` | `""` | No | Auth method (e.g., `pat-token`) |
| `FOS_SNOWFLAKE_PAT_TOKEN` | `""` | Yes (local) | Programmatic Access Token |
| `FOS_CORTEX_MODEL` | `claude-sonnet-4-6` | No | Cortex LLM model |
| `FOS_CORTEX_DEFAULT_TEMPERATURE` | `0.5` | No | Default LLM temperature |
| `FOS_CORTEX_DEFAULT_MAX_TOKENS` | `4096` | No | Default max response tokens |
| `FOS_CORTEX_TIMEOUT_SECONDS` | `120` | No | LLM call timeout |
| `FOS_GATEWAY_ENABLED` | `true` | No | Use LLM Gateway vs deprecated CortexLLMTool |
| `FOS_GATEWAY_MAX_RETRIES` | `2` | No | Gateway-level retries |
| `FOS_GATEWAY_RETRY_BASE_DELAY` | `1.0` | No | Retry base delay (seconds) |
| `FOS_GATEWAY_RETRY_MAX_DELAY` | `8.0` | No | Retry max delay (seconds) |
| `FOS_GATEWAY_RATE_LIMIT_RPS` | `1.0` | No | Requests per second |
| `FOS_GATEWAY_RATE_LIMIT_BURST` | `15` | No | Burst capacity |
| `FOS_GATEWAY_MAX_PROMPT_LENGTH` | `32000` | No | Max prompt chars |
| `FOS_CLASSIFIER_TEMPERATURE` | `0.1` | No | Intent classifier temperature |
| `FOS_CLASSIFIER_MAX_TOKENS` | `256` | No | Classifier max tokens |
| `FOS_CHAT_LLM_TEMPERATURE` | `0.7` | No | Chat response temperature |
| `FOS_CHAT_LLM_MAX_TOKENS` | `4096` | No | Chat response max tokens |
| `FOS_INTENT_CONFIDENCE_THRESHOLD` | `0.7` | No | Minimum confidence for non-conversational routing |
| `FOS_CORTEX_ANALYST_SEMANTIC_MODEL` | `FOS_DEMO_DB.SEMANTIC.SV_OPPORTUNITY_HEALTH` | No | Cortex Analyst semantic view |
| `FOS_CORTEX_ANALYST_MAX_ROWS` | `50` | No | Max rows from Cortex Analyst |
| `FOS_LANGSMITH_API_KEY` | `""` | No | LangSmith API key |
| `FOS_LANGSMITH_PROJECT` | `fos-agents` | No | LangSmith project name |
| `FOS_LANGSMITH_TRACING_ENABLED` | `false` | No | Enable LangSmith tracing |
| `FOS_MAX_RETRIES` | `3` | No | Node-level max retries |
| `FOS_RETRY_BASE_DELAY_SECONDS` | `2.0` | No | Node-level retry base delay |
| `FOS_RETRY_MAX_DELAY_SECONDS` | `30.0` | No | Node-level retry max delay |

---

## 23. Glossary

| Term | Definition |
|------|-----------|
| **AE** | Account Executive — primary user of the FOS dashboard |
| **Cortex** | Snowflake's AI/ML service for LLM inference and NL-to-SQL |
| **Cortex Analyst** | Snowflake feature that translates natural language questions to SQL |
| **CopilotKit** | Open-source framework connecting React frontends to AI agents |
| **EY Qualification** | Framework-neutral deal scoring model with 12 dimensions |
| **Fan-out/Fan-in** | Parallel execution pattern: one node triggers many, all converge |
| **FOS** | Future of Sales — the platform name |
| **Hybrid Table** | Snowflake table type optimized for transactional writes |
| **LangGraph** | Framework for building stateful, graph-based AI agents |
| **LangSmith** | Observability platform for LangChain/LangGraph agents |
| **MEDDPICC** | Sales qualification methodology (Metrics, Economic Buyer, Decision Criteria, etc.) |
| **NBA** | Next Best Action — ranked recommendations for deal progression |
| **Playbook** | 11-section deal strategy document generated by AI |
| **Reducer** | LangGraph concept — function that merges state updates (e.g., `operator.add` appends to lists) |
| **Semantic View** | Snowflake view in the SEMANTIC schema, AI-ready data access |
| **Snowpark** | Snowflake's Python API for data access |
| **SPCS** | Snowpark Container Services — Snowflake's managed Docker runtime |
| **SPICED** | Sales qualification methodology (Situation, Pain, Impact, Critical Event, Decision) |
| **VARIANT** | Snowflake semi-structured data type (stores JSON natively) |

---

*This document was generated by scanning every source file in the `fos-agents/` codebase. Last updated: June 2025.*
