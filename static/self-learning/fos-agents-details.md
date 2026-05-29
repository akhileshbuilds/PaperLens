# FOS Agents — Deep-Dive Implementation Details

> **Purpose:** This document goes beyond the architectural overview and explains *how* and *why* every piece of the `fos-agents/` codebase is implemented the way it is. Each section contains critical code blocks, implementation rationale, and interview-style Q&A to prepare you for any deep technical discussion.

---

## Table of Contents

1. [BaseFOSAgent — The Template Method Engine](#1-basefosagent--the-template-method-engine)
2. [State Schemas — Reducers & Type Contracts](#2-state-schemas--reducers--type-contracts)
3. [Node Wrapper — How Every Node Gets Superpowers](#3-node-wrapper--how-every-node-gets-superpowers)
4. [Error Hierarchy — Classification-Driven Retry](#4-error-hierarchy--classification-driven-retry)
5. [ChatAgent — The Orchestrator Internals](#5-chatagent--the-orchestrator-internals)
6. [Intent Classification — Two-LLM Strategy](#6-intent-classification--two-llm-strategy)
7. [Disambiguation — Multi-Turn Deal Resolution](#7-disambiguation--multi-turn-deal-resolution)
8. [Response Formatting — Why Playbooks Bypass the LLM](#8-response-formatting--why-playbooks-bypass-the-llm)
9. [NBAAgent — Weak Dimension Computation](#9-nbaagent--weak-dimension-computation)
10. [NBA Recommendation Parsing & Normalization](#10-nba-recommendation-parsing--normalization)
11. [PlaybookAgent — Fan-Out / Fan-In Mechanics](#11-playbookagent--fan-out--fan-in-mechanics)
12. [The _merge_dicts Reducer — Parallel State Merging](#12-the-_merge_dicts-reducer--parallel-state-merging)
13. [Section Error Isolation — Partial Playbook Recovery](#13-section-error-isolation--partial-playbook-recovery)
14. [Dynamic Prompt Construction](#14-dynamic-prompt-construction)
15. [Protocol-Based Dependency Injection](#15-protocol-based-dependency-injection)
16. [AgentToolkit — The Factory Pattern](#16-agenttoolkit--the-factory-pattern)
17. [SQL Guardrail — validate_semantic_query()](#17-sql-guardrail--validate_semantic_query)
18. [Cortex Analyst Pipeline — 5-Step Flow](#18-cortex-analyst-pipeline--5-step-flow)
19. [HybridTableWriter — Allowlist & Auto-Audit](#19-hybridtablewriter--allowlist--auto-audit)
20. [TokenManager — SPCS Token Rotation](#20-tokenmanager--spcs-token-rotation)
21. [LLM Gateway — The Full Pipeline](#21-llm-gateway--the-full-pipeline)
22. [Token Bucket Rate Limiter — Thread-Safe Design](#22-token-bucket-rate-limiter--thread-safe-design)
23. [RetryPolicy — Exponential Backoff with Jitter](#23-retrypolicy--exponential-backoff-with-jitter)
24. [Prompt Guardrails — Fail-Fast Validation](#24-prompt-guardrails--fail-fast-validation)
25. [Two-Tier Retry — Inner vs Outer](#25-two-tier-retry--inner-vs-outer)
26. [Snowflake Session Management — SPCS vs Local](#26-snowflake-session-management--spcs-vs-local)
27. [Checkpoint Saver — Message Serialization](#27-checkpoint-saver--message-serialization)
28. [LangSmith Tracing — Environment-Driven Config](#28-langsmith-tracing--environment-driven-config)
29. [VARIANT Auto-Casting in Writes](#29-variant-auto-casting-in-writes)
30. [Configuration System — Derived Properties](#30-configuration-system--derived-properties)

---

## 1. BaseFOSAgent — The Template Method Engine

### How It Works

`BaseFOSAgent` is an abstract class that every agent (ChatAgent, NBAAgent, PlaybookAgent) extends. It implements the **Template Method Pattern** — it defines the full lifecycle skeleton (compile → invoke → error handling) while forcing subclasses to only implement one method: `build_graph()`.

```python
class BaseFOSAgent:
    agent_name: str               # Subclass MUST set this (e.g., "nba", "chat_agent")
    state_schema: type = BaseAgentState  # Subclass can override with extended state

    def __init__(self, settings, toolkit, checkpointer=None):
        if not getattr(self, "agent_name", None):
            raise AgentConfigError("Subclass must define agent_name")
        self.settings = settings
        self.toolkit = toolkit
        self.checkpointer = checkpointer or MemorySaver()
        configure_tracing(self.agent_name, settings)
        self._compiled_graph = self._compile()

    def _compile(self):
        builder = StateGraph(self.state_schema)
        builder = self.build_graph(builder)           # ← Subclass hook
        return builder.compile(checkpointer=self.checkpointer)

    def build_graph(self, builder):  # ABSTRACT — subclass MUST implement
        raise NotImplementedError

    def invoke(self, input_state, thread_id=None):
        thread_id = thread_id or self._generate_thread_id(input_state)
        initial = self._prepare_initial_state(input_state, thread_id)
        try:
            result = self._compiled_graph.invoke(
                initial, config={"configurable": {"thread_id": thread_id}}
            )
            result["status"] = AgentStatus.COMPLETE.value
            result["completed_at"] = datetime.now(timezone.utc).isoformat()
            return result
        except FOSAgentError as exc:
            return self._build_error_state(thread_id, input_state, exc)
```

### Why This Design?

The key insight is that **every agent follows the same lifecycle**: initialize → compile graph → invoke → handle errors → return state. By centralizing this in `BaseFOSAgent`, subclasses are freed from boilerplate and can't accidentally skip error handling or forget to set lifecycle timestamps.

### The Error Safety Net

`invoke()` wraps the entire graph execution in a try/except for `FOSAgentError`. This means **no raw exception ever reaches the caller** — they always get a structured dict:

```python
def _build_error_state(self, thread_id, input_state, error):
    return {
        "status": AgentStatus.FAILED.value,
        "error": {
            "type": "retryable" if isinstance(error, RetryableError) else "permanent",
            "message": str(error),
            "exception_class": type(error).__name__,
        },
        "backend_response": {"status": "error", "error": str(error)},
        "opportunity_id": input_state.get("opportunity_id", ""),
        "thread_id": thread_id,
    }
```

### Thread ID Generation

```python
def _generate_thread_id(self, input_state):
    opp_id = input_state.get("opportunity_id", "unknown")
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    return f"{self.agent_name}_{opp_id}_{ts}"
```

Format: `nba_OPP-0041_20250615T143022` — human-readable for debugging, unique enough to avoid collisions.

### 🎤 Interview Q&A

**Q: Why use MemorySaver as default instead of always requiring a Snowflake checkpointer?**
A: MemorySaver is an in-memory LangGraph checkpointer that requires zero infrastructure. It lets developers run agents locally without Snowflake credentials. In production, the caller passes a `SnowflakeCheckpointSaver`. The entrypoint (`run_chat_agent.py`) actually compiles with NO checkpointer at all because LangGraph Server manages its own persistence layer.

**Q: Why does invoke() catch FOSAgentError but not all exceptions?**
A: It actually catches `FOSAgentError` explicitly for structured error responses. Any other exception (e.g., `RuntimeError`, `KeyError`) would propagate up as an unhandled error — this is intentional because those represent bugs in agent logic, not expected operational failures. The error hierarchy is designed so all known failure modes are subclasses of `FOSAgentError`.

**Q: Why compile the graph in __init__ instead of lazily?**
A: Graph compilation is done once because it's expensive (type-checks edges, validates node connections, creates the execution plan). Re-compiling per request would add unnecessary latency. The compiled graph is stateless — state is injected per `invoke()` call.

---

## 2. State Schemas — Reducers & Type Contracts

### How BaseAgentState Works

State in LangGraph is a `TypedDict` — a standard Python dict with type hints. `BaseAgentState` is defined with `total=False`, meaning **all fields are optional**. This is critical because:

1. Different agents need different subsets of fields
2. Nodes return partial updates (only the fields they changed)
3. LangGraph merges partial updates into the full state automatically

```python
class BaseAgentState(TypedDict, total=False):
    opportunity_id: str
    agent_name: str
    thread_id: str
    status: str
    current_node: str
    started_at: str
    completed_at: str
    deal_context: dict
    error: dict
    retry_count: int
    node_trace: Annotated[list[str], operator.add]  # ← REDUCER
```

### The node_trace Reducer

The `Annotated[list[str], operator.add]` annotation tells LangGraph: **"when updating this field, concatenate the new list to the existing list instead of overwriting."**

Without the reducer:
```python
# Node A returns {"node_trace": ["fetch_context"]}
# Node B returns {"node_trace": ["generate"]}
# Final state: {"node_trace": ["generate"]}  ← Node A's trace is LOST
```

With `operator.add` reducer:
```python
# Node A returns {"node_trace": ["fetch_context"]}
# Node B returns {"node_trace": ["generate"]}
# Final state: {"node_trace": ["fetch_context", "generate"]}  ← Both preserved
```

### AgentStatus Enum

```python
class AgentStatus(str, Enum):
    PENDING = "PENDING"
    FETCHING_CONTEXT = "FETCHING_CONTEXT"
    CHECKING_HISTORY = "CHECKING_HISTORY"
    GENERATING = "GENERATING"
    RANKING = "RANKING"
    WRITING = "WRITING"
    PUBLISHING = "PUBLISHING"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"
    WORKING = "WORKING"
    APPLYING_TOOLS = "APPLYING_TOOLS"
    EVALUATING = "EVALUATING"
    CLASSIFYING = "CLASSIFYING"
    ROUTING = "ROUTING"
    FORMATTING = "FORMATTING"
```

Status flows through the pipeline: `PENDING → FETCHING_CONTEXT → GENERATING → WRITING → COMPLETE`. Each node sets its own status via `make_node(name, func, status=AgentStatus.GENERATING)`.

### PlaybookAgentState — Custom Reducers for Parallelism

```python
def _merge_dicts(a: dict | None, b: dict) -> dict:
    if a is None:
        return b
    return {**a, **b}

def _last_value(a, b):
    return b

class PlaybookAgentState(BaseAgentState, total=False):
    # These use _last_value because 11 parallel nodes all try to update them
    current_node: Annotated[str, _last_value]
    status: Annotated[str, _last_value]

    # These use _merge_dicts to combine results from 11 parallel generators
    draft_sections: Annotated[dict[str, str], _merge_dicts]
    section_times_ms: Annotated[dict[str, float], _merge_dicts]
```

### 🎤 Interview Q&A

**Q: Why does PlaybookAgentState override `current_node` and `status` with `_last_value` instead of the default behavior?**
A: In LangGraph, when multiple nodes run in parallel (fan-out), they all try to update the same state fields. Default behavior for `str` fields would cause a conflict error. The `_last_value` reducer tells LangGraph: "just use whichever value arrives last — it doesn't matter." Since these parallel nodes are all section generators, the actual node name doesn't matter during fan-out; only the final `write_playbook` node's status matters.

**Q: Why is BaseAgentState total=False?**
A: Because different agents use different subsets. NBAAgent needs `weakest_dimensions` and `recommendations` (defined in NBAAgentState), PlaybookAgent needs `draft_sections` (defined in PlaybookAgentState). If `total=True`, every agent would need to provide every field, which breaks the composability pattern.

---

## 3. Node Wrapper — How Every Node Gets Superpowers

### How create_node() Works

Every graph node function is wrapped by `create_node()` before being added to the graph. The wrapper injects three concerns automatically:

1. **Status tracking** — Sets `state["status"]` and `state["current_node"]`
2. **Execution trace** — Appends the node name to `state["node_trace"]`
3. **Retry with backoff** — Retries `RetryableError`, fails fast on `PermanentError`

```python
def create_node(agent_name, settings, node_name, func, *, status=None):
    def wrapped(state):
        updates = {"current_node": node_name, "node_trace": [node_name]}
        if status is not None:
            updates["status"] = status.value

        last_error = None
        for attempt in range(1, settings.max_retries + 1):
            try:
                result = func(state)
                if isinstance(result, dict):
                    updates.update(result)
                return updates
            except RetryableError as exc:
                last_error = exc
                if attempt >= settings.max_retries:
                    break
                delay = min(
                    settings.retry_base_delay_seconds * (2 ** (attempt - 1)),
                    settings.retry_max_delay_seconds
                )
                delay += random.uniform(0, 1)  # Jitter
                logger.warning(f"[{agent_name}] {node_name} retry {attempt}: {exc}")
                time.sleep(delay)
            except PermanentError:
                raise  # No retry — immediate failure

        raise last_error  # All retries exhausted

    wrapped.__name__ = f"{node_name}_wrapped"
    wrapped.__qualname__ = f"{agent_name}.{node_name}"
    return wrapped
```

### The Retry Formula

```
delay = min(base_delay × 2^(attempt-1), max_delay) + random.uniform(0, 1)
```

With defaults `base=2.0s, max=30.0s`:

| Attempt | Base Delay | After Jitter | Cumulative |
|---------|-----------|-------------|------------|
| 1 | 2.0s | 2.0–3.0s | ~2.5s |
| 2 | 4.0s | 4.0–5.0s | ~7.0s |
| 3 | 8.0s | 8.0–9.0s | ~15.5s |

### Why Jitter Matters

Without jitter, if 11 parallel Playbook sections all fail at the same time (e.g., Cortex rate limit), they'd all retry at the **exact same moment** — causing another rate limit. Jitter spreads retries over a 1-second window, preventing the "thundering herd" effect.

### How make_node() Delegates

In `BaseFOSAgent`:

```python
def make_node(self, node_name, func, status=None):
    return create_node(
        self.agent_name, self.settings, node_name, func, status=status
    )
```

Usage in NBAAgent's `build_graph()`:

```python
def build_graph(self, builder):
    builder.add_node("fetch_context",
        self.make_node("fetch_context", self._fetch_context, status=AgentStatus.FETCHING_CONTEXT))
    builder.add_node("generate_recommendations",
        self.make_node("generate_recommendations", self._generate, status=AgentStatus.GENERATING))
    builder.add_node("persist_and_respond",
        self.make_node("persist_and_respond", self._persist, status=AgentStatus.WRITING))
```

### 🎤 Interview Q&A

**Q: Why set `__name__` and `__qualname__` on the wrapped function?**
A: LangGraph uses function names for node identification and stack trace reporting. Without these, all nodes would appear as `<lambda>` or `wrapped` in error traces, making debugging impossible. By setting `__qualname__ = "nba.fetch_context"`, stack traces clearly show which agent and which node failed.

**Q: Why is the jitter only `random.uniform(0, 1)` and not a percentage of the delay?**
A: The comment `# noqa: S311` tells us this is deliberately using Python's non-cryptographic random. Since this is for load distribution (not security), 0–1 second is sufficient to spread retries without adding unpredictable latency. The LLM Gateway's retry policy uses ±25% jitter for its own retries, creating a complementary spread.

**Q: Why does the wrapper return a merged dict instead of modifying state in place?**
A: LangGraph uses an **immutable state update model** — nodes return dicts of changed fields, and LangGraph applies them using reducers. Modifying state in-place would bypass reducers and break parallel execution (where multiple nodes modify state simultaneously).

---

## 4. Error Hierarchy — Classification-Driven Retry

### The Full Exception Tree

```python
class FOSAgentError(Exception): pass

class RetryableError(FOSAgentError): pass
class CortexLLMError(RetryableError): pass
class CortexTimeoutError(CortexLLMError): pass
class CortexAnalystError(RetryableError): pass
class CortexAnalystTimeoutError(CortexAnalystError): pass

class PermanentError(FOSAgentError): pass
class AgentConfigError(PermanentError): pass
class PromptGuardrailError(PermanentError): pass
class SemanticGuardError(PermanentError): pass
class HybridTableWriteError(PermanentError): pass
```

### Why Inheritance Drives Retry Decisions

The node wrapper doesn't need a lookup table or switch statement — it just checks `isinstance`:

```python
except RetryableError as exc:   # → retry with backoff
    ...
except PermanentError as exc:   # → raise immediately
    ...
```

To add a new error type (e.g., `SnowparkConnectionError`), you just extend the right base class:

```python
class SnowparkConnectionError(RetryableError): pass  # Auto-retries!
```

Zero changes to the node wrapper, gateway, or base agent. This is the **Open/Closed Principle** in action.

### Why Specific Errors Are Classified This Way

| Error | Parent | Why? |
|-------|--------|------|
| `CortexLLMError` | Retryable | Cortex may be temporarily overloaded |
| `CortexTimeoutError` | CortexLLMError (Retryable) | Network timeout — try again |
| `PromptGuardrailError` | Permanent | Empty prompt won't become non-empty on retry |
| `SemanticGuardError` | Permanent | DML/DDL attempt is a logic bug, not transient |
| `HybridTableWriteError` | Permanent | Missing required fields won't appear on retry |
| `AgentConfigError` | Permanent | Missing agent_name is a code error |

### 🎤 Interview Q&A

**Q: Why not use a simple boolean `is_retryable` flag on each exception?**
A: Inheritance gives you **hierarchical classification for free**. `CortexTimeoutError` is automatically retryable because it inherits from `CortexLLMError → RetryableError`. With a boolean flag, every new exception would need to explicitly set it, and you'd lose the ability to catch all Cortex errors with `except CortexLLMError` regardless of the specific subtype.

**Q: What happens if someone raises a plain `Exception` inside a node?**
A: The node wrapper doesn't catch it — it propagates up to `BaseFOSAgent.invoke()`, which only catches `FOSAgentError`. A plain `Exception` would crash the agent, which is correct behavior because it represents an **unexpected bug** that should be surfaced, not silently retried.

---

## 5. ChatAgent — The Orchestrator Internals

### Graph Wiring

```python
def build_graph(self, builder):
    builder.add_node("classify_intent",
        self.make_node("classify_intent", self._classify_intent, status=AgentStatus.CLASSIFYING))
    builder.add_node("route_to_backend",
        self.make_node("route_to_backend", self._route_to_backend, status=AgentStatus.ROUTING))
    builder.add_node("format_response",
        self.make_node("format_response", self._format_response, status=AgentStatus.FORMATTING))

    builder.set_entry_point("classify_intent")
    builder.add_conditional_edges("classify_intent", self._route_after_classify, {
        "route_to_backend": "route_to_backend",
        "format_response": "format_response",
    })
    builder.add_edge("route_to_backend", "format_response")
    builder.add_edge("format_response", END)
    return builder
```

### The Conditional Edge

```python
def _route_after_classify(self, state):
    if state.get("backend") == "conversational":
        return "format_response"    # Skip routing — go straight to LLM response
    return "route_to_backend"       # Route to specialist agent or Cortex Analyst
```

This is a **conditional edge** in LangGraph — it inspects the current state and returns the name of the next node to execute. The dict `{"route_to_backend": "route_to_backend", ...}` maps return values to actual node names.

### SPCS Token Rotation in ChatAgent

The ChatAgent creates **two separate LLM instances** (classifier and chat), each needing fresh tokens:

```python
def __init__(self, settings, toolkit, checkpointer=None):
    super().__init__(settings, toolkit, checkpointer)
    self._is_spcs = (
        toolkit.gateway.token_manager.is_spcs
        if toolkit.gateway
        else SPCS_TOKEN_PATH.exists()
    )

    if self._is_spcs:
        # Defer LLM creation — token will be read fresh per request
        self.llm = None
        self.chat_llm = None
    else:
        # Local dev — create once, reuse
        kwargs = build_cortex_llm_kwargs(settings)
        self.llm = ChatOpenAI(**kwargs, temperature=settings.classifier_temperature,
                              max_tokens=settings.classifier_max_tokens)
        self.chat_llm = ChatOpenAI(**kwargs, temperature=settings.chat_llm_temperature,
                                   max_tokens=settings.chat_llm_max_tokens)
```

Per-request LLM creation inside SPCS:

```python
def _get_llm(self):
    if not self._is_spcs:
        return self.llm
    # Fresh token read → fresh ChatOpenAI instance
    kwargs = (self.toolkit.gateway.token_manager.build_openai_kwargs()
              if self.toolkit.gateway
              else build_cortex_llm_kwargs(self.settings))
    return ChatOpenAI(**kwargs, temperature=self.settings.classifier_temperature,
                      max_tokens=self.settings.classifier_max_tokens)
```

### Why Two LLMs?

| Concern | Classifier LLM | Chat LLM |
|---------|---------------|----------|
| Temperature | 0.1 (deterministic) | 0.7 (creative) |
| Max tokens | 256 (small JSON) | 4096 (long prose) |
| Purpose | Extract `{intent, confidence, deal_reference}` | Generate natural language response |
| Output | Strict JSON | Free-form text |

Low temperature for the classifier ensures consistent, parseable JSON. High temperature for the chat LLM produces more natural, varied responses.

### 🎤 Interview Q&A

**Q: Why not use a single LLM with different system prompts?**
A: Temperature and max_tokens are set at instantiation in `ChatOpenAI`, not per-call. Using one LLM would force a compromise — either too creative for classification (leading to malformed JSON) or too rigid for conversation (robotic responses). Inside SPCS, creating fresh instances per request is cheap since the model runs server-side on Cortex.

**Q: Why does the ChatAgent not use the LLMGateway for its classifier/chat LLMs?**
A: The Gateway is designed for the `CortexLLMFunction` protocol (prompt → string). The ChatAgent uses `ChatOpenAI` from LangChain which needs the OpenAI-compatible endpoint format. The Gateway handles raw HTTP calls to Cortex, while `ChatOpenAI` manages message formatting, chat history, and streaming. They serve different roles in the architecture.

**Q: What happens if SPCS token rotation happens mid-request?**
A: Each LLM call reads a fresh token. If the token rotates between the classify and format steps, the format step gets the new token automatically. There's no stale-token risk because tokens are never cached.

---

## 6. Intent Classification — Two-LLM Strategy

### How Classification Works

```python
def _classify_intent(self, state):
    user_message = extract_user_message(state.get("messages", []))
    messages = state.get("messages", [])

    # Build recent conversation context (up to 4 prior messages + current)
    classification_messages = build_classification_messages(messages)

    llm = self._get_llm()  # Fresh classifier LLM (temp=0.1)
    response = llm.invoke([
        SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
        *classification_messages,
    ])

    try:
        parsed = parse_classification_json(response.content)
    except json.JSONDecodeError:
        # LLM returned non-JSON → fallback to conversational
        return {"intent": "conversational", "backend": "conversational",
                "confidence": 0.0, "user_message": user_message}

    intent = parsed.get("intent", "conversational")
    confidence = float(parsed.get("confidence", 0.0))

    # Below threshold → treat as conversational
    if confidence < self.settings.intent_confidence_threshold:
        intent = "conversational"

    # Normalize null-like values
    deal_ref = parsed.get("deal_reference")
    if deal_ref and deal_ref.lower() in ("none", "null", "n/a", ""):
        deal_ref = None

    opp_id = parsed.get("opportunity_id")
    if opp_id and opp_id.lower() in ("none", "null", "n/a", ""):
        opp_id = None

    # Look up backend from INTENT_BACKEND_MAP
    backend_info = INTENT_BACKEND_MAP.get(intent, {"backend": "conversational"})
    backend = backend_info["backend"]
    target_agent = backend_info.get("target_agent", "")

    return {
        "intent": intent, "backend": backend, "target_agent": target_agent,
        "confidence": confidence, "deal_reference": deal_ref or "",
        "opportunity_id": opp_id or "", "user_message": user_message,
    }
```

### The INTENT_BACKEND_MAP

```python
INTENT_BACKEND_MAP = {
    "deal_health":       {"backend": "cortex_analyst"},
    "pipeline_stats":    {"backend": "cortex_analyst"},
    "alert_lookup":      {"backend": "cortex_analyst"},
    "meeting_prep":      {"backend": "cortex_analyst"},
    "deal_risk":         {"backend": "cortex_analyst"},
    "next_best_action":  {"backend": "langgraph_agent", "target_agent": "nba"},
    "generate_playbook": {"backend": "langgraph_agent", "target_agent": "playbook"},
    "conversational":    {"backend": "conversational"},
}
```

### 🎤 Interview Q&A

**Q: Why filter null-like strings from deal_reference/opportunity_id?**
A: LLMs sometimes output `"null"` or `"none"` as string literals instead of omitting the field. Without this cleanup, the NBA agent would try to search for a deal literally named "null" in Snowflake, returning no results.

**Q: Why include conversation history in classification instead of just the current message?**
A: For disambiguation. If the user says "the second one" after being shown a list of deals, the classifier needs to see the prior assistant message (which contains the list) to map "the second one" to a specific `opportunity_id`. Without history, it would classify "the second one" as `conversational`.

---

## 7. Disambiguation — Multi-Turn Deal Resolution

### How It Works End-to-End

**Turn 1: User says "How is Acme doing?"**
1. Classifier: `{intent: "deal_health", deal_reference: "Acme"}`
2. Route to Cortex Analyst (or NBAAgent)
3. Query finds 3 "Acme" deals → returns `{status: "multiple_matches", matches: [...]}`
4. `build_context_note()` formats a numbered list
5. Chat LLM asks: "I found multiple Acme deals. Which one? 1) Acme Corp Enterprise (OPP-0041)..."

**Turn 2: User says "the second one"**
1. Classifier sees recent history (the list from Turn 1)
2. Trained to extract: `{intent: "deal_health", opportunity_id: "OPP-0042"}` (from the list)
3. Route to Cortex Analyst with exact opportunity_id
4. Single match → return data → format response

### build_classification_messages()

```python
def build_classification_messages(messages, max_history=4):
    if len(messages) <= 1:
        return [HumanMessage(content=extract_user_message(messages))]

    # Include recent context for disambiguation
    recent = messages[-(max_history + 1):-1]  # Prior messages (not current)
    current = messages[-1]                     # Current user message

    result = []
    for msg in recent:
        if isinstance(msg, dict):
            role = msg.get("role", "user")
            content = msg.get("content", "")
        else:
            role = "assistant" if isinstance(msg, AIMessage) else "user"
            content = msg.content
        result.append(HumanMessage(content=content) if role == "user"
                      else AIMessage(content=content))

    result.append(HumanMessage(content=extract_user_message([current])))
    return result
```

### 🎤 Interview Q&A

**Q: Why only 4 messages of history instead of the full conversation?**
A: Token economy. The classifier uses a small max_tokens (256), and each additional history message consumes input tokens. 4 messages is enough to cover the most recent disambiguation exchange (user question → assistant list → user selection → current). More history would increase latency and cost without improving accuracy.

**Q: What if the classifier fails to extract the opportunity_id from the list?**
A: It falls back to returning `{intent: "conversational", confidence: <low>}`, and the chat LLM asks the user to clarify. This is a graceful degradation — the worst case is an extra turn of conversation, not an error.

---

## 8. Response Formatting — Why Playbooks Bypass the LLM

### The Playbook Bypass

```python
def _format_response(self, state):
    intent = state.get("intent", "")
    backend_response = state.get("backend_response", {})

    # SPECIAL CASE: Playbook success → assemble directly, no LLM
    if (intent == "generate_playbook"
        and backend_response.get("status") == "success"
        and backend_response.get("sections")):
        reply = self._build_playbook_reply(backend_response)
        return {"formatted_response": reply, "messages": [AIMessage(content=reply)]}

    # ALL OTHER CASES: Use chat LLM
    context_note = build_context_note(state)
    chat_llm = self._get_chat_llm()
    response = chat_llm.invoke([
        SystemMessage(content=CHAT_SYSTEM_PROMPT),
        *build_context_messages(state, context_note),
    ])
    reply = response.content
    return {"formatted_response": reply, "messages": [AIMessage(content=reply)]}
```

### _build_playbook_reply()

```python
def _build_playbook_reply(self, backend_response):
    sections = backend_response.get("sections", {})
    partial = backend_response.get("partial", False)

    lines = ["## Deal Playbook\n"]
    if partial:
        lines.append("⚠️ *Some sections could not be generated.*\n")

    for i in range(1, 12):
        title = PLAYBOOK_SECTIONS.get(i, f"Section {i}")
        content = sections.get(title, "*[Section not generated]*")
        lines.append(f"### {i}. {title}\n\n{content}\n")

    return "\n".join(lines)
```

### Why Not Use the LLM?

A playbook has 11 sections, each ~2,000 characters. Total: ~22,000 characters (~5,500 tokens). If you feed this into a chat LLM with a 4,096 max_tokens limit:

1. The LLM would **truncate** the output to fit within max_tokens
2. It might **rephrase** carefully crafted section content
3. It adds **unnecessary latency** (another 5-10s LLM call)
4. It wastes **compute cost** for no added value

Direct assembly preserves the full content, is instantaneous, and maintains canonical section ordering (1→11).

### 🎤 Interview Q&A

**Q: Why not just increase max_tokens for the chat LLM?**
A: Even with higher max_tokens, the LLM might rearrange, summarize, or add commentary to the sections. The playbook sections are already LLM-generated with specific temperatures and word limits per section. Re-processing them through another LLM is a lossy operation that degrades quality.

**Q: What does build_context_note() produce for NBA results?**
A: It formats recommendations into a structured block that the chat LLM uses as context:

```
Here are the NBA recommendations for Acme Corp:

1. **[HIGH] Call Executive Champion** (call_exec)
   Impact: 85/100 | Confidence: 0.92
   [CHAMPION] The champion score is critically low at 35/100...

2. **[MEDIUM] Schedule Discovery Meeting** (schedule_meeting)
   Impact: 72/100 | Confidence: 0.78
   [TIMELINE] Timeline score indicates...
```

The chat LLM then converts this into natural language.

---

## 9. NBAAgent — Weak Dimension Computation

### How the 3 Weakest Dimensions Are Found

```python
DIMENSION_SCORE_COLUMNS = {
    "OUTCOME_METRICS":  ("ey_outcome_metrics_score_0_100",  "ey_outcome_metrics_confidence_0_100"),
    "PAIN_URGENCY":     ("ey_pain_urgency_score_0_100",     "ey_pain_urgency_confidence_0_100"),
    "BUYING_GROUP":     ("ey_buying_group_score_0_100",     "ey_buying_group_confidence_0_100"),
    "ECON_OWNERSHIP":   ("ey_econ_ownership_score_0_100",   "ey_econ_ownership_confidence_0_100"),
    "DECISION_CRITERIA":("ey_decision_criteria_score_0_100","ey_decision_criteria_confidence_0_100"),
    "DECISION_PROCESS": ("ey_decision_process_score_0_100", "ey_decision_process_confidence_0_100"),
    "PAPER_PROCESS":    ("ey_paper_process_score_0_100",    "ey_paper_process_confidence_0_100"),
    "CHAMPION":         ("ey_champion_score_0_100",         "ey_champion_confidence_0_100"),
    "COMPETITION":      ("ey_competition_score_0_100",      "ey_competition_confidence_0_100"),
    "COMMERCIALS":      ("ey_commercials_score_0_100",      "ey_commercials_confidence_0_100"),
    "TIMELINE":         ("ey_timeline_score_0_100",         "ey_timeline_confidence_0_100"),
    "EVIDENCE":         ("ey_evidence_score_0_100",         "ey_evidence_confidence_0_100"),
}

def _compute_weakest_dimensions(deal_row, n=3):
    scored = []
    for code, (score_col, conf_col) in DIMENSION_SCORE_COLUMNS.items():
        raw_score = _get_row_value(deal_row, score_col)
        if raw_score is None:
            continue  # Skip dimensions with no data

        score = int(raw_score)
        confidence = int(_get_row_value(deal_row, conf_col) or 0)

        if score >= 80:
            status = "GREEN"
        elif score >= 50:
            status = "AMBER"
        else:
            status = "RED"

        scored.append({
            "code": code,
            "name": DIMENSION_DISPLAY_NAMES[code],
            "score": score,
            "confidence": confidence,
            "status": status,
        })

    scored.sort(key=lambda d: (d["score"], d["confidence"]))
    return scored[:n]
```

### Why Sort by (score, confidence)?

A tuple sort `(score, confidence)` creates a **two-level ranking**:
1. **Primary sort by score** — dimensions with lower scores come first (most urgent)
2. **Tiebreaker by confidence** — among dimensions with the same score, those with lower confidence are ranked first (less certain about the dimension's state = more risk)

Example: CHAMPION (score=35, confidence=60) ranks before TIMELINE (score=35, confidence=80) because lower confidence means the situation might be even worse than the score suggests.

### _get_row_value() — Case-Insensitive Column Access

```python
def _get_row_value(row, column_name):
    """Get a value from a Snowflake row dict, case-insensitive."""
    # Try exact match first (fast path)
    if column_name in row:
        return row[column_name]
    # Case-insensitive fallback (Snowflake sometimes returns UPPER columns)
    upper = column_name.upper()
    for key, value in row.items():
        if key.upper() == upper:
            return value
    return None
```

This exists because Snowflake returns column names in **UPPERCASE** by default (e.g., `EY_CHAMPION_SCORE_0_100`), but the code references them in lowercase. The function handles both cases without forcing a convention.

### 🎤 Interview Q&A

**Q: Why compute weak dimensions in Python instead of a SQL window function?**
A: The 12 dimensions are spread across 24 columns in a single row. SQL window functions work across rows, not columns. You'd need an UNPIVOT + ORDER BY, which is more complex and harder to maintain than the Python sort. Additionally, the status derivation (GREEN/AMBER/RED) and confidence tiebreaking are business logic that belongs in the agent, not the database.

**Q: What if all 12 dimensions have the same score?**
A: The function still works — it returns the 3 with the lowest confidence values (since score ties are broken by confidence). This makes sense: equal scores with low confidence are riskier than equal scores with high confidence.

---

## 10. NBA Recommendation Parsing & Normalization

### The Parse → Validate → Normalize Pipeline

```python
MAX_LLM_PARSE_RETRIES = 3

def _generate_recommendations(self, state):
    prompt = build_nba_prompt(state["deal_context"], state["weakest_dimensions"])
    call_llm = self.toolkit.call_llm

    last_error = None
    for attempt in range(1, MAX_LLM_PARSE_RETRIES + 1):
        try:
            raw_response = call_llm(prompt, temperature=0.4, max_tokens=2048)
            raw_recs = _parse_llm_json(raw_response)
            recommendations = [
                _normalize_recommendation(rec, rank=i)
                for i, rec in enumerate(raw_recs, 1)
            ]
            return {"recommendations": recommendations}
        except (json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
            last_error = exc
            logger.warning(f"[nba] Parse failed (attempt {attempt}): {exc}")

    raise RetryableError(f"Failed after {MAX_LLM_PARSE_RETRIES} attempts: {last_error}")
```

### _parse_llm_json() — Handling LLM Output Variability

```python
def _parse_llm_json(raw):
    text = raw.strip()
    # Strip markdown code fences (```json ... ```)
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    data = json.loads(text)

    # Handle both formats: {"recommendations": [...]} or just [...]
    if isinstance(data, dict):
        recs = data.get("recommendations", data.get("actions", []))
    elif isinstance(data, list):
        recs = data
    else:
        raise ValueError(f"Unexpected JSON type: {type(data)}")

    if not recs:
        raise ValueError("Empty recommendations array")
    return recs
```

### _normalize_recommendation() — Defensive Defaults

```python
VALID_ACTION_TYPES = {"call_exec", "schedule_meeting", "send_content", "update_crm", "internal_review"}
VALID_URGENCY_LEVELS = {"low", "medium", "high", "critical"}

def _normalize_recommendation(rec, rank):
    action_type = str(rec.get("action_type", "call_exec")).lower()
    if action_type not in VALID_ACTION_TYPES:
        action_type = "call_exec"

    urgency = str(rec.get("urgency_level", "medium")).lower()
    if urgency not in VALID_URGENCY_LEVELS:
        urgency = "medium"

    impact = rec.get("impact_score", 50)
    try:
        impact = max(0, min(100, int(impact)))
    except (ValueError, TypeError):
        impact = 50

    confidence = rec.get("confidence_score", 0.5)
    try:
        confidence = max(0.0, min(1.0, round(float(confidence), 2)))
    except (ValueError, TypeError):
        confidence = 0.5

    return {
        "rank": rank,
        "action_type": action_type,
        "action_text": str(rec.get("action_text", "")),
        "justification": str(rec.get("justification", "")),
        "impact_score": impact,
        "confidence_score": confidence,
        "urgency_level": urgency,
    }
```

### 🎤 Interview Q&A

**Q: Why 3 internal parse retries before raising RetryableError?**
A: LLMs are non-deterministic. The same prompt might produce valid JSON 90% of the time and malformed JSON 10% of the time. 3 retries within the same node execution are cheap (same prompt, same LLM call) compared to the node wrapper's outer retry which restarts the entire node. If all 3 fail, `RetryableError` triggers the outer retry which re-runs `fetch_context` too — a heavier operation.

**Q: Why default to `"call_exec"` for invalid action types?**
A: It's the safest default action — making a phone call is a universal sales activity that applies to any deal. `"internal_review"` or `"update_crm"` might be inappropriate for certain intents, but "call the customer" is always reasonable.

**Q: Why clamp impact_score to 0-100 instead of rejecting it?**
A: LLMs sometimes output 105 or -10. Clamping is more resilient than failing — the downstream systems (dashboard, Slack) expect 0-100, so clamping ensures compatibility while preserving the LLM's relative ranking intent.

---

## 11. PlaybookAgent — Fan-Out / Fan-In Mechanics

### How LangGraph Fan-Out Works

When a conditional edge returns a **list of node names** (instead of a single string), LangGraph executes all of them **in parallel** using Python threads:

```python
def _should_continue_after_fetch(self, state):
    backend_response = state.get("backend_response", {})
    status = backend_response.get("status", "")

    if status in ("no_match", "multiple_matches", "error"):
        return ["write_playbook"]  # Skip generation, go to write (with error info)

    return [node_name for node_name, _ in self._section_nodes]
    # Returns: ["gen_deal_summary", "gen_stakeholder_map", ..., "gen_micro_strategies"]
```

LangGraph schedules all 11 generators on a thread pool. Each generator:
1. Runs its `_accumulate_section()` call
2. Returns `{"draft_sections": {"Section Title": "content"}, "section_times_ms": {"key": 1234.5}}`
3. LangGraph applies `_merge_dicts` reducer to combine all 11 partial dicts

### Edge Wiring for Fan-In

```python
def build_graph(self, builder):
    # ... add all nodes ...
    builder.add_conditional_edges("fetch_context", self._should_continue_after_fetch)

    # CRITICAL: Every section generator has an edge to write_playbook
    for node_name, _ in self._section_nodes:
        builder.add_edge(node_name, "write_playbook")

    builder.add_edge("write_playbook", END)
```

The `add_edge(node_name, "write_playbook")` tells LangGraph: "after this node completes, feed into write_playbook." Since all 11 nodes have this edge, LangGraph **waits for all 11 to complete** before executing `write_playbook`. This is the fan-in.

### Why Is This Fast?

Sequential: 11 × 5-10s = 55-110 seconds
Parallel: max(5-10s) = 5-10 seconds

The bottleneck is the **slowest single LLM call**, not the sum. In practice, playbooks generate in ~12-15 seconds.

### 🎤 Interview Q&A

**Q: How does LangGraph handle thread safety for state updates?**
A: Each parallel node returns a partial state dict. LangGraph collects all partial dicts and applies reducers sequentially after all threads complete. The threads never modify shared state directly — they return new data, and LangGraph merges it. This is why reducers are essential for parallel execution.

**Q: What happens if the thread pool size is less than 11?**
A: LangGraph uses Python's `ThreadPoolExecutor` with a configurable pool size. If there are only 4 threads, sections execute in batches (4 + 4 + 3). Latency would be ~3× a single call instead of 11×. The default pool size is typically large enough for 11 threads.

**Q: Why use threads instead of asyncio for parallelism?**
A: LangGraph uses threads because Snowflake's Snowpark SDK and `httpx.post()` are blocking I/O calls. Asyncio would require async-compatible libraries throughout the stack. Threads handle blocking I/O naturally with the GIL releasing during I/O waits.

---

## 12. The _merge_dicts Reducer — Parallel State Merging

### Implementation

```python
def _merge_dicts(a: dict | None, b: dict) -> dict:
    if a is None:
        return b
    return {**a, **b}
```

### Why Handle None?

Before the first parallel node completes, `draft_sections` hasn't been set yet — it's `None`. Without the `None` check, the first update would crash with `TypeError: argument of type 'NoneType' is not iterable`.

### Shallow vs Deep Merge

`{**a, **b}` is a **shallow merge** — if both dicts have the same key, `b` wins. This is safe because:
- Each section generator writes a **unique key** (the section title)
- Two generators never write the same section title
- If they did (bug), the last-to-complete would win, which is acceptable

### 🎤 Interview Q&A

**Q: What if you needed a deep merge (nested dicts)?**
A: You'd replace `{**a, **b}` with a recursive merge function. But playbook sections are flat string values (not nested dicts), so shallow merge is sufficient and faster.

**Q: Why not use `operator.or` (the `|` operator for dicts) instead?**
A: `operator.or` was introduced for dicts in Python 3.9 (`a | b`), but `{**a, **b}` has been available since Python 3.5 and is more readable in this context. They're functionally identical for this use case.

---

## 13. Section Error Isolation — Partial Playbook Recovery

### _accumulate_section() — The Safety Net

```python
_MAX_SECTION_LENGTH = 2_000

def _accumulate_section(state, section_number, timing_key, content_fn):
    title = PLAYBOOK_SECTIONS[section_number]
    start = time.time()

    try:
        content = content_fn()
    except Exception as exc:
        logger.error(f"[playbook] Section '{title}' failed: {exc}", exc_info=True)
        content = f"*[Section unavailable — generation failed: {type(exc).__name__}]*"

    # Truncate oversized LLM output
    if content and len(content) > _MAX_SECTION_LENGTH:
        content = content[:_MAX_SECTION_LENGTH] + "\n\n*[Content truncated]*"

    elapsed_ms = (time.time() - start) * 1000
    return {
        "draft_sections": {title: content},
        "section_times_ms": {timing_key: elapsed_ms},
    }
```

### Partial Detection in write_playbook()

```python
_FAIL_MARKER = "[Section unavailable"

def _write_playbook(self, state):
    sections = state.get("draft_sections", {})

    failed_titles = [t for t, c in sections.items() if _FAIL_MARKER in c]
    missing_titles = [
        PLAYBOOK_SECTIONS[i]
        for i in range(1, 12)
        if PLAYBOOK_SECTIONS[i] not in sections
    ]
    all_missing = failed_titles + missing_titles
    is_partial = len(all_missing) > 0

    response = {
        "status": "success",
        "sections": sections,
        "partial": is_partial,
        "missing_sections": all_missing,
        "section_count": len(sections),
        "timing": state.get("section_times_ms", {}),
    }
    # ... persist to Snowflake ...
    return {"backend_response": response}
```

### 🎤 Interview Q&A

**Q: Why catch all exceptions (bare `except Exception`) instead of specific ones?**
A: Section generators call the LLM gateway which can raise `CortexLLMError`, `CortexTimeoutError`, `httpx.TimeoutException`, `json.JSONDecodeError`, and more. Enumerating all possible exceptions would be fragile and incomplete. The goal is to **never let one section's failure crash the other 10 sections**.

**Q: Why 2,000 char max per section?**
A: The prompt asks for 80-150 word sections. At ~5 chars/word, that's 400-750 chars. A 2,000 char limit provides 2-3× headroom while preventing runaway LLM outputs (which occasionally produce 10,000+ char sections) from bloating the playbook VARIANT column in Snowflake.

---

## 14. Dynamic Prompt Construction

### NBA Prompt Building

```python
def build_nba_prompt(deal_context, weakest_dimensions, num_actions=4):
    system = NBA_SYSTEM_PROMPT.format(num_actions=num_actions)

    deal_lines = [
        f"- **Deal:** {deal_context.get('opportunity_name', 'Unknown')}",
        f"- **Account:** {deal_context.get('account_name', 'Unknown')}",
        f"- **Stage:** {deal_context.get('stage_name', 'Unknown')}",
        f"- **Amount:** ${deal_context.get('amount', 0):,.0f}",
        f"- **Close Date:** {deal_context.get('close_date', 'Unknown')}",
        f"- **Health Score:** {deal_context.get('health_score', 'N/A')}/100",
    ]

    # Conditional fields — only include if data exists
    risk = deal_context.get("risk_reasons")
    if risk:
        deal_lines.append(f"- **Risk Factors:** {risk}")
    competitors = deal_context.get("competitors")
    if competitors:
        deal_lines.append(f"- **Competitors:** {competitors}")

    dim_lines = ["### Weakest Qualification Dimensions"]
    for i, dim in enumerate(weakest_dimensions, 1):
        dim_lines.append(
            f"{i}. **{dim['code']}** ({dim['name']}) — "
            f"Score: {dim['score']}/100 ({dim['status']}), "
            f"Confidence: {dim['confidence']}/100"
        )

    return system + "\n" + "\n".join(deal_lines) + "\n\n" + "\n".join(dim_lines)
```

### Playbook Prompt — Multi-Level Fallbacks

```python
def build_deal_summary_prompt(context, health):
    # Fallback chain: health table → deal context → hard default
    health_score = health.get("overall_health_score",
                    context.get("health_score", "N/A"))
    amount_str = safe_format_amount(context.get("amount"))

    # Three-state boolean → human-readable label
    is_at_risk = health.get("is_at_risk")
    risk_label = ("At Risk" if is_at_risk
                  else ("Healthy" if is_at_risk is not None else "Unknown"))
```

### Why Fallback Chains?

Snowflake views may have different column availability depending on data completeness. A deal might have `health_score` in the deal context table but not in the health table (or vice versa). The chain `health.get(..., context.get(..., "N/A"))` ensures the prompt always has a value, even if it's "N/A" — preventing the LLM from receiving empty placeholders.

### 🎤 Interview Q&A

**Q: Why include the dimension code (e.g., `[CHAMPION]`) in the justification?**
A: The NBA prompt instructs the LLM to start each justification with the dimension code in brackets. This creates a machine-parseable link between the recommendation and the qualifying dimension, which the dashboard uses to highlight the relevant dimension card when a user clicks an NBA recommendation.

**Q: Why different temperatures per playbook section?**
A: Creative sections (Talk Tracks, Micro-strategies) use temp=0.5 for more inventive suggestions. Factual sections (Deal Summary, Stakeholder Map) use temp=0.3 for accuracy. Analytical sections (Competitive Analysis, Proposal Guidance) use temp=0.4 as a balance.

---

## 15. Protocol-Based Dependency Injection

### The Five Protocols

```python
@runtime_checkable
class SemanticQueryFunction(Protocol):
    def __call__(self, sql: str) -> list[dict[str, Any]]: ...

@runtime_checkable
class CortexLLMFunction(Protocol):
    def __call__(self, prompt: str, *, temperature: float | None = None,
                 max_tokens: int | None = None) -> str: ...

@runtime_checkable
class CortexAnalystFunction(Protocol):
    def __call__(self, question: str) -> dict[str, Any]: ...

@runtime_checkable
class HybridTableWriteFunction(Protocol):
    def __call__(self, table_name: str, row_data: dict[str, Any]) -> None: ...

@runtime_checkable
class EventPublishFunction(Protocol):
    def __call__(self, topic: str, message: dict[str, Any]) -> None: ...
```

### Why Protocols Instead of ABC?

| Feature | Protocol | ABC |
|---------|----------|-----|
| Structural typing | ✅ Duck typing — any callable with matching signature works | ❌ Must explicitly inherit |
| Import dependency | ✅ Zero — implementations don't import the protocol | ❌ Must import and inherit |
| Runtime checking | ✅ `isinstance(obj, Protocol)` with `@runtime_checkable` | ✅ Same |
| Testability | ✅ Any lambda/MagicMock works if signature matches | ❌ Must create subclass |

With protocols, a test can use a plain function:
```python
def mock_query(sql: str) -> list[dict]:
    return [{"deal": "Acme"}]

# This satisfies SemanticQueryFunction without importing it!
toolkit = AgentToolkit(query_semantic=mock_query, ...)
```

### 🎤 Interview Q&A

**Q: Why `@runtime_checkable`?**
A: Without it, `isinstance(obj, SemanticQueryFunction)` would fail at runtime. The decorator enables runtime type-checking, which the toolkit uses to validate that tools conform to their expected interfaces.

**Q: What if someone passes a function with wrong argument names?**
A: Python's Protocol checking at runtime only validates the callable signature at a basic level. A function with `def query(statement: str)` instead of `def query(sql: str)` would still pass `isinstance` checks but would fail at call time with a `TypeError`. This is a tradeoff of structural typing — it's caught at first use rather than at registration.

---

## 16. AgentToolkit — The Factory Pattern

### Two Factory Methods

```python
@dataclass(frozen=True)
class AgentToolkit:
    query_semantic: SemanticQueryFunction
    call_llm: CortexLLMFunction
    call_cortex_analyst: CortexAnalystFunction = stub_cortex_analyst
    write_hybrid_table: HybridTableWriteFunction = stub_hybrid_write
    publish_event: EventPublishFunction = stub_event_publish
    gateway: LLMGateway | None = None

    @classmethod
    def with_stubs(cls):
        """All stubs — no external dependencies needed."""
        return cls(query_semantic=stub_semantic_query, call_llm=stub_cortex_llm)

    @classmethod
    def with_snowflake(cls, settings):
        """Real Snowflake-connected tools."""
        session = create_snowpark_session(settings)
        writer = HybridTableWriter(session, settings)

        if settings.gateway_enabled:
            llm_client = LLMGateway(settings)
        else:
            llm_client = CortexLLMTool(session, settings)

        return cls(
            query_semantic=SnowflakeQueryTool(session, settings),
            call_llm=llm_client,
            call_cortex_analyst=CortexAnalystTool(session, settings),
            write_hybrid_table=writer,
            gateway=llm_client if settings.gateway_enabled else None,
        )
```

### Why frozen=True?

The `frozen=True` on the dataclass makes the toolkit **immutable after creation**. This prevents accidental reassignment of tools during request processing:

```python
toolkit.call_llm = some_other_function  # ← FrozenInstanceError!
```

### Why Default Stubs?

Optional tools (`write_hybrid_table`, `publish_event`, `call_cortex_analyst`) default to stub implementations. This means you only need to provide the two required tools (`query_semantic`, `call_llm`) to create a working toolkit. The stubs log calls but don't execute real operations.

### 🎤 Interview Q&A

**Q: Why does with_snowflake() conditionally use LLMGateway vs CortexLLMTool?**
A: The Gateway is the production-grade client with retry, rate limiting, and guardrails. CortexLLMTool is the legacy client with no middleware. The `gateway_enabled` flag allows operators to disable the gateway if it causes issues, falling back to direct HTTP calls. This is a **feature flag pattern** for gradual rollout.

**Q: Why store `gateway` separately in the toolkit?**
A: The ChatAgent needs access to the TokenManager inside the Gateway for `build_openai_kwargs()`. Since `call_llm` is typed as `CortexLLMFunction` (a simple callable), it doesn't expose the TokenManager. The `gateway` field provides typed access to the full `LLMGateway` object with its additional methods.

---

## 17. SQL Guardrail — validate_semantic_query()

### Three-Layer Defense

```python
_FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|RENAME|TRUNCATE|MERGE|"
    r"GRANT|REVOKE|COPY|PUT|EXEC|EXECUTE|CALL)\b",
    re.IGNORECASE,
)

_NON_SEMANTIC_SCHEMA = re.compile(r"\b(BRONZE|SILVER|GOLD)\s*\.", re.IGNORECASE)

def validate_semantic_query(sql: str) -> None:
    stripped = sql.strip().rstrip(";").strip()

    # Layer 1: Non-empty
    if not stripped:
        raise SemanticGuardError("Empty SQL query")

    # Layer 2: Must start with SELECT or WITH
    first_keyword = stripped.split()[0].upper()
    if first_keyword not in ("SELECT", "WITH"):
        raise SemanticGuardError(f"Only SELECT queries allowed. Got: {first_keyword}")

    # Layer 3: No forbidden DML/DDL keywords anywhere
    match = _FORBIDDEN_KEYWORDS.search(stripped)
    if match:
        raise SemanticGuardError(f"Forbidden keyword: {match.group()}")

    # Layer 4: No references to non-SEMANTIC schemas
    schema_match = _NON_SEMANTIC_SCHEMA.search(stripped)
    if schema_match:
        raise SemanticGuardError(f"Non-SEMANTIC schema: {schema_match.group()}")
```

### Who Calls It?

1. **SnowflakeQueryTool.__call__()** — before executing any semantic query
2. **CortexAnalystTool.__call__()** — after Cortex Analyst generates SQL, before executing it
3. **Stub tools** — even stubs validate SQL to catch issues during development

### 🎤 Interview Q&A

**Q: Could an attacker bypass this with SQL comments or string concatenation?**
A: The regex uses `\b` word boundaries, which handles most evasion attempts. However, this is a **defense-in-depth** measure, not the sole security control. The Snowflake role (`FOS_AGENT_ROLE`) has READ-ONLY grants on SEMANTIC views and no DML permissions on SEMANTIC schema. Even if SQL injection bypassed the regex, the database permissions would block the operation.

**Q: Why block BRONZE/SILVER/GOLD schema references?**
A: Agents should only read from the SEMANTIC layer (AI-ready, curated views). Raw Bronze data might contain PII or inconsistent schemas. Silver and Gold layers have their own access patterns. Restricting to SEMANTIC enforces the data architecture's separation of concerns.

---

## 18. Cortex Analyst Pipeline — 5-Step Flow

### Complete Pipeline

```
Question → REST API → Parse Response → Validate SQL → Fresh Session → Execute → Return
```

**Step 1 — Auth Header:** Read fresh SPCS token or use PAT token
**Step 2 — REST API Call:** POST to `/api/v2/cortex/analyst/message` with question + semantic_model
**Step 3 — Parse Response:** Extract SQL statement and explanation from response content array
**Step 4 — Validate SQL:** Run through `validate_semantic_query()` guard
**Step 5 — Execute SQL:** Create fresh Snowpark session (SPCS) → collect rows → cap at max_rows

### The no_sql Case

Cortex Analyst sometimes can't generate SQL (ambiguous question, unsupported query type). It returns only a text explanation with no SQL statement. The tool detects this:

```python
if not sql_statement:
    return {"status": "no_sql", "explanation": explanation, "data": []}
```

The ChatAgent's `build_context_note()` handles this gracefully:
```python
if status == "no_sql":
    return f"Cortex Analyst couldn't generate SQL for this question: {explanation}"
```

### Why Separate Snowpark Sessions?

The Cortex Analyst tool uses `requests` for the REST API call but `snowpark` for SQL execution. These need different auth:
- **REST API**: Bearer token in HTTP header (read fresh per call)
- **Snowpark**: Token baked into the Session at creation time

In SPCS, a fresh Snowpark session is created per query to pick up rotated tokens.

### 🎤 Interview Q&A

**Q: Why use `requests` for Cortex Analyst instead of `httpx` like the Gateway?**
A: Historical choice. The Cortex Analyst tool was built before the Gateway existed. `requests` is synchronous and sufficient for the single REST call. The Gateway uses `httpx` because it was designed for production use with timeout control and connection pooling. Migrating the Analyst to `httpx` is a future improvement.

**Q: What's the X-Snowflake-Role header for?**
A: It tells the Cortex Analyst API which Snowflake role to assume for the query. The semantic model's access is scoped to this role. Without it, Cortex might use a default role that lacks permissions on the semantic view.

---

## 19. HybridTableWriter — Allowlist & Auto-Audit

### The Write Pipeline

```
validate_table() → validate_required_fields() → get_table_columns() →
pad_missing_columns() → create_dataframe() → VARIANT_auto_cast() →
restore_column_order() → write.mode("append") → log_audit()
```

### Why Table Allowlist?

```python
ALLOWED_TABLES: frozenset[str] = frozenset({
    "fos_next_best_actions",
    "fos_playbooks",
    "fos_generated_content",
    "fos_agent_events",
    "fos_feedback_log",
    "fos_deal_health_history",
    "fos_audit_log",
})
```

If an LLM hallucination or prompt injection tried to write to `users` or `system_config`, the allowlist blocks it immediately with `HybridTableWriteError` (permanent, non-retryable). The `frozenset` is immutable — it can't be modified at runtime.

### Auto-Audit Logging

Every write method (e.g., `write_nba()`) automatically logs to `fos_audit_log`:

```python
def write_nba(self, row_data, *, agent_name="nba"):
    table = "fos_next_best_actions"
    self._validate_required_fields(table, row_data)
    self._write_row(table, row_data)
    self._log_audit(agent_name, "INSERT", table, row_data["id"],
                    row_data.get("opportunity_id", ""))
```

The audit log captures WHO (agent_name), WHAT (table + operation), WHICH (record_id), and WHEN (timestamp). This creates a complete audit trail without agents needing to implement logging themselves.

### ID Generation for Audit Records

```python
audit_id = abs(uuid.uuid4().int) % (10**18)
```

Snowflake's `fos_audit_log.id` is a `NUMBER(38,0)` column. UUID4's 128-bit integer is too large, so it's modded to fit within 18 digits. The `abs()` ensures positive values.

### 🎤 Interview Q&A

**Q: Why pad missing columns with None instead of only inserting provided columns?**
A: Snowpark's `save_as_table` requires the DataFrame schema to match the table schema exactly. If you only provide 5 of 12 columns, the write fails with a schema mismatch. Padding ensures all columns are present, with missing ones set to NULL.

**Q: Why does audit logging silently catch exceptions?**
A: An audit log failure shouldn't prevent the primary write from succeeding. If the NBA recommendation was written successfully but the audit log failed (e.g., timeout), losing the audit record is less critical than losing the recommendation. The error is still logged for investigation.

---

## 20. TokenManager — SPCS Token Rotation

### How Token Rotation Works in SPCS

Snowpark Container Services mounts an OAuth token at `/snowflake/session/token`. This token:
- Is written by the SPCS runtime
- Rotates **every few hours** (exact interval is Snowflake-managed)
- Is a short-lived OAuth access token
- Is valid for the service's assigned role

### The "Never Cache" Pattern

```python
def get_token(self) -> str:
    if self._is_spcs:
        token = _SPCS_TOKEN_PATH.read_text().strip()  # ALWAYS re-read from disk
        return token

    if self._settings.snowflake_pat_token:
        return self._settings.snowflake_pat_token

    raise RuntimeError("No auth token available")
```

Reading from disk on every call (~0.1ms) is negligible compared to LLM call latency (~5s). The alternative — caching the token — risks using a stale token after rotation, which would cause 401 errors.

### Host Resolution

```python
if self._is_spcs:
    self._host = os.environ.get("SNOWFLAKE_HOST",
                f"{settings.snowflake_account}.snowflakecomputing.com")
else:
    self._host = f"{settings.snowflake_account}.snowflakecomputing.com"
```

Inside SPCS, `SNOWFLAKE_HOST` is auto-injected by the runtime and points to an internal endpoint (lower latency). Outside SPCS, the standard public endpoint is used.

### 🎤 Interview Q&A

**Q: Why resolve the host once at init but read the token on every call?**
A: The host never changes during the container's lifetime — it's a DNS name that resolves to the same Snowflake instance. The token, however, rotates periodically. This optimizes for the common case (avoid DNS lookup per call) while handling the critical case (token freshness).

**Q: What happens if the token file doesn't exist in SPCS?**
A: `_SPCS_TOKEN_PATH.exists()` returns False, so `is_spcs` is False, and the code falls back to PAT token auth. This would happen if running the container locally (not in SPCS). The initialization log message `is_spcs=False` helps diagnose this.

---

## 21. LLM Gateway — The Full Pipeline

### Pipeline Order

```
LLMGateway.__call__(prompt)
  │
  ├─ ① validate_prompt(prompt, max_length)      ← Guardrails
  │     Fails fast on empty/oversized prompts
  │
  ├─ ② retry_policy.execute(_do_http_call, payload)  ← Retry wrapper
  │     │
  │     └─ _do_http_call(payload)
  │          │
  │          ├─ ③ rate_limiter.acquire()           ← Token bucket
  │          │     Blocks until a token is available
  │          │
  │          ├─ ④ token_manager.get_auth_header()  ← Fresh auth
  │          │     Reads SPCS token from disk
  │          │
  │          └─ ⑤ httpx.post(cortex_url, payload)  ← HTTP call
  │                Parse response → return content
  │
  └─ Return response text (or raise CortexLLMError / CortexTimeoutError)
```

### Why This Order Matters

1. **Guardrails first** — Don't waste rate limiter tokens or retries on invalid prompts
2. **Retry wraps the whole HTTP call** — If rate_limiter.acquire() succeeds but HTTP fails, we retry both (acquire + HTTP)
3. **Rate limiter inside the retried function** — Each retry attempt acquires a fresh rate limit token, preventing retry storms from overwhelming Cortex
4. **Auth inside the retried function** — If a token rotated between retries, the new attempt picks up the fresh token

### The _do_http_call() Method

```python
def _do_http_call(self, payload):
    self._rate_limiter.acquire()  # Block until rate limit allows

    headers = {
        "Authorization": self._token_manager.get_auth_header(),
        "Content-Type": "application/json",
    }

    resp = httpx.post(self._base_url, json=payload, headers=headers,
                      timeout=self._settings.cortex_timeout_seconds)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]
```

### 🎤 Interview Q&A

**Q: Why does the Gateway implement `CortexLLMFunction` protocol?**
A: So it can be used as a drop-in replacement for `CortexLLMTool`. The toolkit just stores `call_llm: CortexLLMFunction` — it doesn't know or care whether it's calling the Gateway or the legacy tool. This is the **Liskov Substitution Principle** in action.

**Q: Why use httpx instead of requests?**
A: `httpx` provides better timeout control (connect timeout vs read timeout), connection pooling, and HTTP/2 support. For a production LLM gateway making many calls, these features reduce latency and improve reliability.

---

## 22. Token Bucket Rate Limiter — Thread-Safe Design

### The Algorithm

```python
class TokenBucketRateLimiter:
    def __init__(self, rate: float, capacity: int):
        self._rate = rate           # Tokens per second (refill rate)
        self._capacity = capacity   # Max burst size
        self._tokens = float(capacity)  # Start full
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self):
        with self._lock:
            self._refill()
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return

            # Not enough tokens — calculate wait time
            deficit = 1.0 - self._tokens
            wait_time = deficit / self._rate

        # Sleep OUTSIDE the lock
        time.sleep(wait_time)

        with self._lock:
            self._refill()
            self._tokens = max(self._tokens - 1.0, 0.0)

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self._tokens + elapsed * self._rate, float(self._capacity))
        self._last_refill = now
```

### Why Sleep Outside the Lock?

If we sleep inside `with self._lock:`, all other threads would be blocked for the entire sleep duration. By sleeping outside, other threads can:
1. Acquire the lock
2. Check their own token availability
3. Either consume a token (if available) or calculate their own wait time

This maximizes concurrency.

### Why time.monotonic()?

`time.monotonic()` is a clock that **cannot go backwards** (unlike `time.time()` which adjusts for NTP corrections). This prevents a scenario where a clock adjustment makes `elapsed` negative, which would cause negative token refills.

### Playbook Example: 11 Parallel Calls

With `rate=1.0, capacity=15`:
- Bucket starts at 15 tokens
- 11 section generators call `acquire()` simultaneously
- All 11 get tokens immediately (15 - 11 = 4 remaining)
- If a 12th call comes within 1 second, it gets a token too (4 remaining)
- After 4 more calls, bucket is empty → next call waits ~1 second for refill

### 🎤 Interview Q&A

**Q: Why capacity=15 when there are only 11 playbook sections?**
A: The ChatAgent also makes 2 LLM calls (classifier + formatter) that go through the same Gateway. 11 + 2 = 13 concurrent calls. Capacity=15 provides headroom for retries without triggering rate limiting under normal conditions.

**Q: What if the rate limiter's sleep is longer than the Cortex timeout?**
A: The rate limiter controls when to *start* the HTTP call, not how long it takes. If the limiter makes a request wait 5 seconds, and the Cortex timeout is 120 seconds, the total time is 5 + (up to 120) = 125 seconds max. This is acceptable for a batch operation like playbook generation.

---

## 23. RetryPolicy — Exponential Backoff with Jitter

### Retry Decision Logic

```python
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})

def execute(self, fn, *args, **kwargs):
    last_exc = None
    for attempt in range(1 + self.max_retries):
        try:
            return fn(*args, **kwargs)

        except httpx.TimeoutException as exc:
            last_exc = exc
            self._maybe_retry(attempt, exc, reason="timeout")

        except httpx.ConnectError as exc:
            last_exc = exc
            self._maybe_retry(attempt, exc, reason="connection_error")

        except httpx.HTTPStatusError as exc:
            if exc.response.status_code not in _RETRYABLE_STATUS_CODES:
                raise  # 400, 401, 403 → immediate failure
            last_exc = exc
            self._maybe_retry(attempt, exc,
                reason=f"HTTP {exc.response.status_code}",
                retry_after=self._parse_retry_after(exc.response))

    raise last_exc  # All retries exhausted
```

### Backoff Formula

```python
def _compute_delay(self, attempt, retry_after=None):
    if retry_after is not None and retry_after > 0:
        return min(retry_after, self.max_delay)  # Respect server's hint

    raw = self.base_delay * (2 ** attempt)        # Exponential: 1, 2, 4, 8...
    jitter = raw * random.uniform(-0.25, 0.25)    # ±25% spread
    return min(raw + jitter, self.max_delay)       # Cap at max
```

### Why ±25% Jitter (Not 0-100%)?

Full jitter (0–100%) can produce very short delays (near 0), which provides little backoff benefit. ±25% keeps the delay centered around the exponential value while preventing synchronized retries. For example, with base=1.0, attempt=2:
- Raw delay: 4.0s
- With jitter: 3.0–5.0s (±25%)
- Not 0.0–4.0s (which would often be too short)

### Retry-After Header

```python
def _parse_retry_after(self, response):
    header = response.headers.get("retry-after")
    if header is None:
        return None
    try:
        return float(header)
    except (ValueError, TypeError):
        return None
```

If Cortex returns `Retry-After: 5`, the policy waits 5 seconds instead of computing exponential backoff. This respects the server's knowledge of its own recovery time.

### 🎤 Interview Q&A

**Q: Why not retry 400 errors?**
A: HTTP 400 means "bad request" — the payload is malformed. Retrying with the same payload will always produce 400. Same for 401 (authentication) and 403 (authorization). Only 429 (rate limited) and 5xx (server error) are genuinely transient.

**Q: What's the maximum total wait time for gateway retries?**
A: With `max_retries=2, base=1.0, max=8.0`: attempt 0 (no wait) + attempt 1 (1.0±25%) + attempt 2 (2.0±25%) = ~3.25s max wait. Plus 3 HTTP call durations (~120s each timeout). Worst case: ~363s, but in practice, successful retries happen within ~5s.

---

## 24. Prompt Guardrails — Fail-Fast Validation

### Implementation

```python
def validate_prompt(prompt, *, max_length):
    if not prompt or not prompt.strip():
        raise PromptGuardrailError("Prompt is empty or whitespace-only")
    if len(prompt) > max_length:
        raise PromptGuardrailError(
            f"Prompt exceeds max length: {len(prompt):,} chars (limit: {max_length:,})"
        )
```

### Why Guardrails Before Retry?

The guardrail is called in `LLMGateway.__call__()` **before** `retry_policy.execute()`. This means:
1. An empty prompt fails **once**, immediately, with no retries
2. No rate limiter tokens are consumed
3. No HTTP calls are made
4. `PromptGuardrailError` is a `PermanentError` — the node wrapper also won't retry

Without this ordering, an invalid prompt would trigger 2 retries × 1 rate limit acquisition = 3 wasted operations.

### 🎤 Interview Q&A

**Q: Why 32,000 chars max instead of a token count?**
A: Token counting requires a tokenizer (e.g., `tiktoken`), which adds a dependency and ~100ms per call. Characters are a good approximation (1 token ≈ 4 chars), and 32,000 chars ≈ 8,000 tokens, well within Cortex's context window. The guardrail is a safety net, not a precise limit.

---

## 25. Two-Tier Retry — Inner vs Outer

### Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ OUTER RETRY: Node Wrapper (create_node)                     │
│   max_retries=3 · base_delay=2s · max_delay=30s             │
│   Retries: RetryableError (CortexLLMError, etc.)            │
│   Scope: Entire node function (fetch + generate + persist)  │
│                                                             │
│   ┌──────────────────────────────────────────────────────┐  │
│   │ INNER RETRY: LLM Gateway (RetryPolicy)              │  │
│   │   max_retries=2 · base_delay=1s · max_delay=8s      │  │
│   │   Retries: HTTP 429/5xx, timeouts, connection errors │  │
│   │   Scope: Single HTTP POST to Cortex                  │  │
│   └──────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

### Why Two Tiers?

The **inner retry** handles transient HTTP issues quickly (1–8s delays). Most failures (429, 503) resolve within 1-2 retries.

The **outer retry** handles broader failures that survive the inner retry:
- All inner retries exhausted → `CortexLLMError` propagates up → outer retry catches it
- Non-HTTP errors (JSON parse, missing fields) → outer retry catches them too
- Outer retry restarts the entire node, which may re-fetch context (if the node does both fetch + generate)

### Worst-Case Timeline

```
Outer attempt 1:
  Inner attempt 0: HTTP 503 → fail
  Inner attempt 1: wait 1s → HTTP 503 → fail
  Inner attempt 2: wait 2s → HTTP 503 → fail → CortexLLMError
  → Outer catches RetryableError → wait 2s

Outer attempt 2:
  Inner attempt 0: HTTP 200 → success!

Total elapsed: ~5s + 2s = ~7s
```

### 🎤 Interview Q&A

**Q: Can the inner and outer retry interfere with each other?**
A: No. The inner retry is fully encapsulated within the Gateway's `execute()` method. The outer retry sees only the final result (success or exception). They have independent delay calculations and counters. The worst case is `3 outer × 3 inner = 9 total HTTP attempts`, which is acceptable for an LLM-powered system.

---

## 26. Snowflake Session Management — SPCS vs Local

### The Dual Pattern

```python
SPCS_TOKEN_PATH = "/snowflake/session/token"

def create_snowpark_session(settings):
    if os.path.exists(SPCS_TOKEN_PATH):
        # SPCS: OAuth token from mounted file
        token = open(SPCS_TOKEN_PATH).read().strip()
        host = os.environ.get("SNOWFLAKE_HOST",
                              f"{settings.snowflake_account}.snowflakecomputing.com")
        params = {
            "account": os.environ.get("SNOWFLAKE_ACCOUNT", settings.snowflake_account),
            "host": host,
            "authenticator": "oauth",
            "token": token,
            ...
        }
    else:
        # Local: PAT token from .env
        params = settings.snowflake_connection_params
    return Session.builder.configs(params).create()
```

### Per-Query vs Reused Sessions

| Environment | Session Lifecycle | Why |
|-------------|------------------|-----|
| **SPCS** | Fresh session per query | Token baked at creation rotates every few hours |
| **Local dev** | Reuse across queries | PAT token doesn't expire during dev session |

```python
class SnowflakeQueryTool:
    def _get_session(self):
        if self._is_spcs:
            return create_snowpark_session(self._settings)  # Fresh!
        return self._session  # Reuse

    def __call__(self, sql):
        session = self._get_session()
        try:
            rows = session.sql(sql).collect()
        finally:
            if self._is_spcs:
                session.close()  # Prevent connection leaks
        return [row.as_dict() for row in rows]
```

### 🎤 Interview Q&A

**Q: Why not just create a fresh session for every query regardless of environment?**
A: Session creation involves a full authentication handshake with Snowflake (~200-500ms). In local dev, this adds unnecessary latency to every query. Reusing the session reduces query latency from ~700ms to ~200ms.

**Q: What happens if the session.close() fails in the finally block?**
A: The `finally` block still executes even if `collect()` throws. If `close()` itself fails, the exception propagates but the original query result/error is lost. In practice, `close()` is reliable because it just sends a logout command. If it fails, the session would eventually be cleaned up by Snowflake's idle session timeout.

---

## 27. Checkpoint Saver — Message Serialization

### Why Custom Message Conversion?

LangChain messages (`HumanMessage`, `AIMessage`, etc.) are Python objects with custom serialization. Snowflake stores data as JSON via VARIANT columns. The bridge is `convert_messages()`:

```python
def convert_messages(obj):
    if isinstance(obj, (HumanMessage, AIMessage, ToolMessage, SystemMessage)):
        return {
            "type": obj.__class__.__name__,
            "content": obj.content,
            **{k: v for k, v in obj.__dict__.items() if k != "content"},
        }
    if isinstance(obj, dict):
        return {k: convert_messages(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [convert_messages(item) for item in obj]
    return obj
```

### The MERGE Pattern

```sql
MERGE INTO {table} AS target
USING (SELECT
    '{thread_id}' AS thread_id,
    '{checkpoint_ns}' AS checkpoint_ns,
    '{checkpoint_id}' AS checkpoint_id,
    PARSE_JSON('{checkpoint_json}') AS checkpoint_data,
    PARSE_JSON('{metadata_json}') AS metadata,
    CURRENT_TIMESTAMP() AS checkpoint_ts
) AS source
ON target.thread_id = source.thread_id
   AND target.checkpoint_ns = source.checkpoint_ns
   AND target.checkpoint_id = source.checkpoint_id
WHEN MATCHED THEN UPDATE SET
    checkpoint_data = source.checkpoint_data,
    metadata = source.metadata,
    checkpoint_ts = source.checkpoint_ts
WHEN NOT MATCHED THEN INSERT (...)
VALUES (...);
```

### Why MERGE Instead of INSERT?

LangGraph may checkpoint the same state multiple times (e.g., during retries or interrupts). MERGE ensures **idempotent writes** — the same checkpoint_id always produces the same result regardless of how many times `put()` is called.

### 🎤 Interview Q&A

**Q: Why not use LangGraph's built-in PostgreSQL/SQLite checkpointer?**
A: The platform uses Snowflake as the single source of truth. Using a separate PostgreSQL database would require additional infrastructure, add a data consistency risk (agent state in Postgres, business data in Snowflake), and complicate SPCS deployment. The custom saver keeps everything in one place.

**Q: Why isn't the checkpoint saver used at the entrypoint?**
A: `run_chat_agent.py` compiles the graph **without a checkpointer** because LangGraph Server manages its own persistence layer. The custom saver is used when agents are invoked programmatically (e.g., `NBAAgent.invoke()` called by ChatAgent), where LangGraph Server's persistence doesn't apply.

---

## 28. LangSmith Tracing — Environment-Driven Config

### How It Works

```python
def configure_tracing(agent_name, settings):
    if not settings.has_langsmith_config:
        os.environ.pop("LANGCHAIN_TRACING_V2", None)
        return

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
```

### Why Environment Variables?

LangGraph's tracing is activated by checking `LANGCHAIN_TRACING_V2` at graph compilation time. There's no API to pass tracing config programmatically — it must be via environment variables. `configure_tracing()` is called in `BaseFOSAgent.__init__()` **before** `_compile()` to ensure tracing is active when the graph is built.

### 🎤 Interview Q&A

**Q: Is this thread-safe for multiple agents?**
A: No — `os.environ` is a global dict. If two agents initialize simultaneously with different LangSmith projects, the last one wins. In practice, all agents in the same process use the same LangSmith project, so this isn't an issue. A thread-safe alternative would be LangGraph's `RunnableConfig` tracing, but that requires changes throughout the codebase.

---

## 29. VARIANT Auto-Casting in Writes

### The Problem

Snowflake VARIANT columns store JSON natively, but Snowpark's DataFrame API treats string values as strings. If you insert `'{"key": "value"}'` into a VARIANT column, Snowflake stores the raw string (with escaped quotes), not the parsed JSON.

### The Solution

```python
def _write_row(self, table_name, row_data):
    table_columns = self._get_table_columns(table_name)
    col_types = self._type_cache.get(table_name, {})

    # Create DataFrame with all columns
    df = self._session.create_dataframe([full_row])

    # Auto-cast JSON strings to VARIANT
    for col_name in table_columns:
        if "VARIANT" in col_types.get(col_name, "").upper():
            if full_row.get(col_name) is not None:
                df = df.with_column(f'"{col_name}"', parse_json(sf_col(f'"{col_name}"')))

    # Restore column order (with_column appends to end)
    df = df.select([sf_col(f'"{c}"') for c in table_columns])
    df.write.mode("append").save_as_table(qualified_name)
```

### Why Restore Column Order?

Snowpark's `with_column()` appends the new column to the end of the DataFrame. If you have columns `[id, data, created_at]` and cast `data` to VARIANT, the resulting column order becomes `[id, created_at, data]`. The `select()` call at the end reorders them to match the table schema, preventing column-mismatch errors.

### 🎤 Interview Q&A

**Q: How does _get_table_columns() work?**
A: It queries `INFORMATION_SCHEMA.COLUMNS` for the table and caches the result. The cache (`_type_cache`) maps table names to column type dicts, avoiding repeated schema queries. This is populated once per table per writer instance lifetime.

---

## 30. Configuration System — Derived Properties

### has_snowflake_config — SPCS Auto-Detection

```python
@property
def has_snowflake_config(self) -> bool:
    """True if we can connect to Snowflake (either SPCS or PAT token)."""
    spcs_token = Path("/snowflake/session/token")
    if spcs_token.exists():
        return True
    return bool(self.snowflake_account and self.snowflake_pat_token)
```

This property is used by the entrypoint to decide whether to wire real Snowflake tools or stubs:

```python
if settings.has_snowflake_config:
    toolkit = AgentToolkit.with_snowflake(settings)
else:
    toolkit = AgentToolkit.with_stubs()
```

### snowflake_connection_params — PAT Token Auth

```python
@property
def snowflake_connection_params(self) -> dict:
    return {
        "account": self.snowflake_account,
        "authenticator": "snowflake_jwt" if self.snowflake_authenticator else None,
        "token": self.snowflake_pat_token,
        "warehouse": self.snowflake_warehouse,
        "database": self.snowflake_database,
        "schema": self.snowflake_schema,
        "role": self.snowflake_role,
    }
```

### @lru_cache Singleton

```python
@lru_cache
def get_agent_settings() -> AgentSettings:
    return AgentSettings()
```

The `@lru_cache` decorator ensures settings are parsed from environment variables **once** per process. Subsequent calls return the cached instance. This is important because:
1. Environment parsing involves file I/O (`.env` file)
2. Multiple agents share the same settings object
3. Settings are immutable (pydantic BaseSettings is frozen by default)

### 🎤 Interview Q&A

**Q: Why pydantic-settings instead of a plain dict or dataclass?**
A: Pydantic-settings provides: (1) automatic environment variable binding with prefix (`FOS_`), (2) type coercion (strings → int, float, bool), (3) validation (e.g., `temperature` must be a float), (4) `.env` file loading, (5) default values. A plain dict would require manual parsing and validation for 30+ settings.

**Q: What's the `env_prefix = "FOS_"` doing?**
A: It means `FOS_CORTEX_MODEL` maps to `settings.cortex_model`, `FOS_MAX_RETRIES` maps to `settings.max_retries`, etc. The prefix namespaces all FOS settings in the environment, preventing collisions with other services running in the same container or CI environment.

---

*This document was created by deep-scanning every source file in `fos-agents/` and analyzing implementation patterns, design decisions, and edge cases. Last updated: June 2025.*
