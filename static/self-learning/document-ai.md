# Document AI — Deep Concepts Reference

> Conceptual intuition, mental models, and trade-offs for production-grade document intelligence pipelines.

---

## 1. Document Parsing & Layout Analysis

### The Core Mental Model: Documents Are 2D, Not 1D

Plain text is a sequence. A PDF is a **spatial canvas** — text blocks, tables, images, headers, and footers exist at coordinates. Most failures in document pipelines come from flattening this 2D structure into 1D text naively.

**PDF internals matter:**
- **Native/digital PDFs** have embedded text with exact character positions. No OCR needed — but the reading order is often wrong because PDF spec stores objects in draw order, not reading order.
- **Scanned PDFs** are just image containers. You must OCR them. The text you get is a reconstruction.
- **Hybrid PDFs** are the worst: some pages native, some scanned.

**OCR pipeline stages:**
```
Image → Binarization → Layout Detection → Line/Word Segmentation → Character Recognition → Post-correction
```

Each stage introduces error that compounds. A 98% character accuracy rate sounds great until you have a 500-word paragraph — statistically, ~10 characters are wrong.

**Bounding boxes** are the lingua franca of layout: every word/token gets `(x0, y0, x1, y1)` coordinates normalized to `[0, 1000]` in models like LayoutLM. This lets the model learn that "text at the top-center is probably a header" purely from position.

**Reading order** is the hardest unsolved problem. Columns, sidebars, footnotes, and tables all break simple top-to-bottom, left-to-right heuristics. Tools like `pdfminer`, `pymupdf`, and `pdfplumber` each have different heuristics with different failure modes. No tool is universally correct.

**Trade-offs:**

| Tool | Best for | Weakness |
|---|---|---|
| `pdfplumber` | Tables, native PDFs | Slow, bad on scanned |
| `pymupdf (fitz)` | Speed, native PDFs | Table detection weak |
| `Tesseract` | Scanned, free | Slow, layout-unaware |
| `AWS Textract / Azure DI` | Production, mixed | Cost, latency, privacy |
| `Surya / DocTR` | Open-source layout | Newer, less battle-tested |

---

## 2. Chunking Strategies

### The Core Mental Model: Chunking Is Information Boundary Detection

You're trying to answer: *"What is the smallest unit that is semantically self-contained and fits within a model's context window?"*

**Fixed-size chunking** (e.g., 512 tokens with 50-token overlap) is a blunt instrument. It works when documents are homogeneous prose. It fails when a sentence straddles a chunk boundary, or when a table cell gets split from its header row. The overlap is a band-aid, not a solution.

**Semantic chunking** splits at detected meaning boundaries — sentence endings, paragraph breaks, section headers. Better, but you need a reliable signal for "where does a thought end?" In practice, this means:
- Detect headers via font size / bold heuristics
- Split at double newlines (paragraph breaks)
- Respect sentence boundaries (spaCy sentencizer)

**Hierarchical chunking** is the most powerful mental model: preserve the document tree.

```
Document
├── Section 1 (H1)
│   ├── Subsection 1.1 (H2)
│   │   ├── Paragraph chunk
│   │   └── Table chunk
│   └── Subsection 1.2
└── Section 2
```

Each chunk carries its **ancestry as metadata** (`section: "Risk Factors > Market Risk"`). When you retrieve a chunk, you know its context even if the chunk text doesn't contain it. This is critical for contracts and reports where meaning is deeply hierarchical.

**Late chunking** (a newer paradigm from JinaAI): embed the entire document first, *then* pool embeddings for sub-sections. The embeddings capture global context that token-window chunking loses.

**Key trade-offs:**

- **Smaller chunks** → better retrieval precision, worse answer completeness (retrieved chunk lacks context)
- **Larger chunks** → better context, worse retrieval precision (noisy match, more irrelevant text fed to LLM)
- **The sweet spot** for RAG is typically 200–400 tokens with hierarchical metadata, not just the chunk text

**Tables are a special case.** A table chunk should be serialized consistently: either as Markdown, as key-value pairs per row (`Column: Value`), or as a structured JSON string. Never pass raw whitespace-aligned ASCII tables to an LLM — the alignment breaks at non-monospace rendering.

---

## 3. Embedding Models for Documents

### The Core Mental Model: Text Embeddings Are Deaf and Blind to Layout

Standard sentence embeddings (e.g., `all-MiniLM`, `text-embedding-3-small`) treat input as pure token sequences. They're trained on prose. They have no concept of "this number is in the 'Total' column" or "this clause is indented, meaning it's a sub-condition."

**Document-aware embeddings** incorporate spatial/structural signals:

- **LayoutLM / LayoutLMv3**: Input = tokens + bounding box coordinates + (optionally) image patches. The model learns joint representations over text AND position. Critical for form understanding, invoices, receipts.
- **Donut**: Entirely vision-based — reads the document as an image, no OCR preprocessing needed. The model learns to "read" visually. Great for structured forms, brittle for dense prose.
- **ColPali**: Multi-modal late interaction. Embeds document page *images* as patch embeddings, queries as token embeddings, then scores via MaxSim (like ColBERT but visual). Retrieves without any OCR at all.

**Late interaction (ColBERT paradigm)** vs. **single-vector embeddings**:

```
Single-vector: doc → [0.2, 0.8, ...] (one 768-dim vector)
               query → [0.1, 0.9, ...] (one vector)
               score = cosine(doc, query)

Late interaction: doc → [[...], [...], ...] (one vector per token)
                  query → [[...], [...], ...]
                  score = sum over query tokens of max cosine over doc tokens
```

Late interaction is more expensive to store (N vectors per doc vs. 1) but significantly more accurate, especially for long documents where a single vector averages out important details.

**Trade-offs:**

| Model type | Accuracy | Storage | Latency | Layout-aware |
|---|---|---|---|---|
| Sentence transformer | Medium | Low | Fast | No |
| ColBERT | High | High (30-100x) | Medium | No |
| LayoutLMv3 | High (for forms) | Low | Medium | Yes |
| ColPali | High | High | Slow | Yes (visual) |

---

## 4. Retrieval Architectures

### The Core Mental Model: Retrieval Is a Funnel

```
Full corpus (millions of docs)
    ↓ [First-stage retrieval — fast, broad]
Top-K candidates (50–200)
    ↓ [Re-ranking — slow, precise]
Top-k results (3–10)
    ↓ [LLM synthesis]
Answer
```

**Dense retrieval** (vector search): embed query and docs into same vector space, find nearest neighbors via ANN (HNSW, IVF). Fast, semantic, but can miss exact keyword matches. A query for "Article 7.2(b)" will fail if "7.2(b)" wasn't in training data.

**Sparse retrieval** (BM25/TF-IDF): keyword frequency-based scoring. Terrible at semantic similarity ("car" vs. "automobile"), excellent at exact matches, codes, IDs, and rare terms. Every document pipeline should retain BM25 as a fallback.

**Hybrid retrieval** combines both. The standard approach is **Reciprocal Rank Fusion (RRF)**:

$$\text{score}(d) = \sum_{r \in \text{rankers}} \frac{1}{k + \text{rank}_r(d)}$$

Where $k=60$ is the typical constant. This is rank-based, so you don't need to normalize scores across different retrieval systems. Simple, robust, works well in practice.

**Re-ranking** (cross-encoders like `cross-encoder/ms-marco-MiniLM`): Takes (query, doc) pairs and scores them jointly. Far more accurate than bi-encoder similarity because the model sees both texts simultaneously. But O(N) latency — you can't run it over millions of docs, only the top-K from first stage.

**Metadata filtering** is underrated. Before vector search, filter by document type, date range, section, or entity. This reduces the search space and eliminates irrelevant matches that would otherwise pollute top-K.

**The retrieval failure modes to know:**

- **Semantic drift**: query "what is the penalty?" retrieves "penalty kick in football" because embedding space conflates domains
- **Context mismatch**: chunk retrieved correctly but lacks surrounding context needed to answer
- **Multi-hop miss**: answer requires joining information from two separate chunks that were never near each other

---

## 5. Extraction Pipelines

### The Core Mental Model: Extraction = Guided Generation with Constraints

There are two paradigms, and choosing wrong is a major source of production pain:

**Discriminative extraction** (traditional NLP: NER, span extraction): Model classifies each token as `B-ENTITY`, `I-ENTITY`, `O`. Fast, deterministic, low hallucination risk. But requires labeled training data per entity type, struggles with complex nested entities, and can't handle "extract the governing law clause and its exceptions."

**Generative extraction** (LLMs with structured output): Prompt the LLM to output JSON. Much more flexible, handles complex instructions, requires zero labeled data for new entity types. But hallucinates, invents fields, ignores instructions intermittently.

**The production solution is constrained generation:**

- **JSON schema enforcement**: Tools like `instructor`, `outlines`, or OpenAI's `response_format={"type": "json_schema"}` constrain the LLM's token sampling to only produce valid JSON matching your schema. This eliminates structural hallucination (wrong JSON shape) while keeping semantic flexibility.
- **Pydantic models as contracts**: Define your extraction schema as a Pydantic model. `instructor` wraps any LLM to retry with validation errors fed back until the output validates.

```python
class InvoiceExtraction(BaseModel):
    vendor_name: str
    invoice_date: date
    line_items: list[LineItem]
    total_amount: Annotated[float, Field(gt=0)]
```

**For relation extraction** (e.g., "Company A acquired Company B for $X on date Y"), the mental model is: extract entities first, then classify relations between entity pairs. In practice with LLMs, just ask for the full structured relation directly — the two-stage approach is from the pre-LLM era.

**Confidence scoring**: LLMs don't give calibrated probabilities for their extracted values. Common workarounds:
1. Ask the LLM to self-score each field (`"confidence": 0.9`)
2. Run extraction twice, check consistency
3. Use logprobs of key tokens (available in OpenAI/Anthropic APIs) as a proxy

---

## 6. Evaluation & Benchmarking

### The Core Mental Model: You Have Three Things to Evaluate, and They Require Different Metrics

```
Retrieval quality → Did we get the right chunks?
Extraction quality → Did we extract the right values?
Generation quality → Is the final answer correct and grounded?
```

**Retrieval metrics:**
- **Recall@K**: Of all relevant docs, what fraction appear in top-K? More important than precision for RAG — missing the right doc is fatal.
- **MRR (Mean Reciprocal Rank)**: How high is the first relevant result? $\frac{1}{\text{rank of first hit}}$
- **NDCG**: Considers graded relevance and position. Use when some docs are "more relevant" than others.

**Extraction metrics:**
- **Exact match (EM)**: Strict, useful for IDs, dates, codes.
- **Token-level F1**: Partial credit — overlap between predicted and gold tokens. Standard for span extraction.
- **Semantic similarity**: For free-text fields where paraphrase is acceptable.

**Generation/hallucination metrics:**
- **Faithfulness** (is every claim in the answer supported by the retrieved context?): Best measured by asking another LLM to verify each sentence against sources. `ragas` library automates this.
- **Answer relevance** (does the answer address the question?): Also LLM-as-judge.
- **Citation accuracy**: Does the cited chunk actually contain the claim?

**The LLM-as-judge trap**: When you use GPT-4 to evaluate GPT-4 outputs, you get sycophantic scores. Use a different, independent model for evaluation. Also, LLM judges have positional bias (prefer first answer in A/B comparisons) — randomize order.

**Ground truth creation** is the hardest part. For production systems:
1. Sample 200–500 documents across edge cases
2. Human-annotate expected outputs
3. Run your pipeline, compute metrics
4. Track metrics on every pipeline change

Without this, you're flying blind.

---

## 7. Production Concerns

### The Core Mental Model: Document Pipelines Have Three Latency Budgets

```
Ingestion latency (offline): hours are fine
Indexing latency (offline/near-line): minutes acceptable
Query latency (online): < 2 seconds or users abandon
```

**Parsing is the bottleneck at ingestion.** OCR on a 100-page scanned PDF can take 30–120 seconds. Solutions:
- Process asynchronously, never in the request path
- Cache parsed results aggressively (content-hash the PDF, cache the parse)
- Use page-level parallelism (parse pages concurrently)

**Caching architecture:**
```
Query → [Semantic cache] → hit? return cached answer
             ↓ miss
       [Vector search] → [Re-ranker] → [LLM] → cache result
```

Semantic cache (e.g., `GPTCache`) embeds the query and checks if a semantically similar query was answered recently. Hit rate of 20–40% is typical for enterprise document Q&A where users ask similar questions.

**Throughput scaling:**
- Embedding generation: GPU-bound, batch aggressively. Sending 1 doc at a time to an embedding API is 10–50x slower than batching 64 docs.
- LLM calls: I/O-bound, use async clients (`httpx`, `aiohttp`). You can run dozens concurrently.
- Vector DB: Use approximate search (HNSW) not exact search. The accuracy loss is negligible (>99% recall at 10x speedup).

**Observability — the three signals:**
1. **Traces**: Every query gets a trace ID. Log: input query, retrieved chunks (with scores), LLM prompt, output, latency at each stage. Use `LangSmith`, `Phoenix`, or `OpenTelemetry`.
2. **Metrics**: Retrieval score distribution, LLM token usage, cache hit rate, error rate per document type. Expose via Prometheus.
3. **Feedback loops**: Log user thumbs-up/down, corrections, or re-queries. A re-query within 30 seconds on the same topic is a signal the first answer failed.

**Failure modes to handle explicitly:**
- PDF that can't be parsed → return error with document ID, don't silently return empty
- LLM returns invalid JSON → retry with error message in context (`instructor` handles this)
- Retrieval returns 0 results → return "not found" explicitly, don't hallucinate
- Context window exceeded → truncate retrieved chunks by score, don't fail silently

---

## 8. Fine-tuning Document Models

### The Core Mental Model: Fine-tune the Bottleneck, Not Everything

Before fine-tuning, identify *which stage* is actually failing:
- If OCR is wrong → fine-tuning LayoutLM won't help, fix upstream
- If retrieval misses relevant docs → fine-tune embeddings or improve chunking
- If extraction is wrong → fine-tune the extractor or improve the prompt

**When to fine-tune vs. prompt-engineer:**
- Prompt engineering first. Always. It's free and fast.
- Fine-tune when: you have >500 labeled examples, the task is highly domain-specific (legal jargon, medical codes, proprietary formats), or latency/cost requires a smaller model.

**LayoutLM fine-tuning** requires bounding boxes at training time. Your data pipeline must produce `(token, bbox, label)` triples. The model learns spatial patterns — "the number after the bold label 'Invoice No:' in the top-right is the invoice ID." You need 200–1000 labeled forms per document layout type.

**Donut fine-tuning** requires (image, expected JSON output) pairs. No OCR pipeline needed, but you need rendered document images. Better for form-like structured documents, worse for dense prose.

**Embedding fine-tuning** (for retrieval): Use contrastive learning. Create (query, positive_chunk, negative_chunk) triplets from your domain. A "positive" is a chunk that answers the query; "negatives" are hard negatives — chunks that look relevant but don't answer it. Hard negatives from BM25 or ANN top results that aren't the answer are most effective.

**The data flywheel**: In production, every query + user feedback is a training signal. Log (query, retrieved chunks, was it helpful?) and periodically fine-tune retrieval on this data. This compounds over time.

---

## 9. Agentic / Multi-Step Reasoning Over Documents

### The Core Mental Model: Agents Are Necessary When One Retrieval Step Is Insufficient

Single-turn RAG fails when:
- The question requires **multiple hops** ("What was the revenue growth rate, and how does that compare to the industry average mentioned in section 3?")
- The question requires **aggregation** ("List all parties mentioned in Schedule A")
- The question is **ambiguous** and needs clarification before retrieval
- The answer requires **computation** (summing line items, date arithmetic)

**Agentic patterns for documents:**

**1. ReAct (Reason + Act)**: The LLM interleaves reasoning traces with tool calls. It decides *what to search for*, calls the retrieval tool, reads the result, reasons again, calls another tool if needed. Works well but is expensive (many LLM calls) and can loop.

**2. Plan-then-Execute**: A planning LLM decomposes the query into sub-questions first, then dispatches them in parallel. Faster than sequential ReAct, but the plan can be wrong and there's no recovery mid-execution.

**3. Self-RAG**: The LLM decides *whether* to retrieve at all (some questions are answerable from parametric knowledge), retrieves selectively, then critiques its own answer for faithfulness. More efficient, better calibrated, but requires fine-tuning or careful prompting.

**4. Hierarchical agents**: A router agent dispatches to specialized sub-agents ("clause extractor", "financial data agent", "timeline builder"). Each sub-agent has its own retrieval index and prompt. Better modularity, easier to evaluate piece by piece.

**Tool design matters more than agent architecture.** A well-designed retrieval tool with clear docstrings, explicit parameters, and reliable output beats a clever agent architecture with a mediocre tool. Design tools like APIs: defined inputs, defined outputs, explicit error conditions.

**The reliability problem**: Agents fail unpredictably. Mitigations:
- **Max steps limit**: Never let an agent loop indefinitely
- **Deterministic fallback**: If the agent fails after N steps, fall back to single-turn RAG
- **Structured intermediate outputs**: Have the agent produce a structured plan (Pydantic model) before executing — this catches hallucinated tool calls early
- **Observability is non-negotiable**: Every agent trace must be logged end-to-end. You cannot debug agent failures without full traces.

---

## Mental Model Summary

```
PDF
 │
 ├─[Parse]──────── Layout detection → OCR → Reading order reconstruction
 │                 ⚠ Where most silent failures start
 │
 ├─[Chunk]──────── Hierarchical > Semantic > Fixed
 │                 Carry ancestry as metadata, not just text
 │
 ├─[Embed]──────── Layout-aware if form data; late interaction for precision
 │                 Single-vector is a simplification, not a ceiling
 │
 ├─[Index]──────── Hybrid (dense + sparse) + metadata filters
 │                 Re-rank the top-K, never rank once and stop
 │
 ├─[Extract]────── Constrained generation (JSON schema) > free-form prompting
 │                 Pydantic = your contract with the LLM
 │
 ├─[Evaluate]───── Three separate metrics: retrieval, extraction, generation
 │                 Ground truth first, metrics second
 │
 ├─[Serve]──────── Async ingestion, semantic cache, structured error handling
 │                 Observability at every stage
 │
 └─[Agent]──────── Only when single-hop fails; tool design > agent design
                   Always have a deterministic fallback
```

---

## 10. Application Architecture: Multi-Document Summarization App

> Architecture-level walkthrough for building a production app where users upload 10–50 documents (any format, ~15–20 pages each), receive per-document summaries + a cross-document synthesis, and can chat with the documents afterward.

---

### Big Picture

The system has two distinct pipelines that run in sequence:

```
Upload → [Async Processing Pipeline] → Summaries ready → [Chat Pipeline] → Q&A
```

The processing pipeline is **offline and async** (user doesn't wait). The chat pipeline is **online and real-time** (user expects fast responses). These two pipelines have completely different design requirements and should never be conflated.

---

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                          Frontend (Web App)                      │
│   Upload UI │ Status Polling │ Summary Viewer │ Chat Interface   │
└───────────────────────┬─────────────────────────────────────────┘
                        │ HTTPS
┌───────────────────────▼─────────────────────────────────────────┐
│                    API Gateway / Backend API                     │
│   Auth (JWT) │ Upload Handler │ Status API │ Chat API            │
└──────┬───────────────┬───────────────────────────┬──────────────┘
       │               │                           │
       ▼               ▼                           ▼
  Blob Storage     Job Queue               Vector Store + DB
  (raw files)   (async workers)         (embeddings + metadata)
```

**1. Frontend**
- Upload interface (drag & drop, progress bar per file)
- A **batch status dashboard**: each upload session is a "batch" with a progress tracker (`8/10 docs processed`)
- Summary viewer: per-doc tabs + a "synthesis" tab for the cross-document summary
- Chat panel anchored to the current batch (the Q&A context = the docs you uploaded)
- Notification: email link + in-app badge when batch completes

**2. Backend API**
- Thin orchestration layer. Its only jobs are: authenticate, accept uploads, enqueue jobs, serve status, and proxy chat.
- Does **no heavy processing itself** — everything CPU/token-intensive goes to workers.
- Issues a `batch_id` per upload session. Frontend polls `/batches/{batch_id}/status`.

**3. Blob Storage** (S3, Azure Blob, GCS)
- Raw uploaded files stored here, immutable, keyed by `user_id/batch_id/doc_id`
- Workers read from here; they never receive the file over the network again
- Retention policy: files live as long as the user's session/subscription

**4. Job Queue** (Redis + Celery, AWS SQS, Azure Service Bus)
- Each document becomes an independent job → enables parallelism across 50 docs
- Cross-document synthesis is a **dependent job** — it waits for all per-doc jobs in a batch to succeed
- Jobs have explicit states: `queued → parsing → summarizing → indexing → done | failed`
- Failed jobs must be retryable without reprocessing the whole batch

**5. Relational Database**
- Users, batches, documents, job states, summary text, metadata
- Source of truth for status queries

**6. Vector Store** (Pinecone, Qdrant, Weaviate, pgvector)
- Stores document chunk embeddings, namespaced by `user_id`
- Used exclusively by the chat pipeline, not the summarization pipeline
- Each chunk's metadata carries: `doc_id`, `batch_id`, `page_number`, `section_heading`

---

### The Processing Pipeline (Core)

Each document goes through this pipeline independently, in parallel.

```
Raw File
   │
   ▼
[Stage 1: Format Detection & Parsing]
   │  → Detect MIME type (PDF, DOCX, XLSX, image, etc.)
   │  → Route to the appropriate parser:
   │       PDF (native)  → pymupdf / pdfplumber
   │       PDF (scanned) → OCR (Azure Document Intelligence, AWS Textract)
   │       DOCX          → python-docx
   │       XLSX/CSV      → tabular-to-text serialization
   │       Image         → OCR or GPT-4V
   │  → Output: raw text + structural metadata (headings, page numbers, tables)
   │
   ▼
[Stage 2: Intelligent Chunking]
   │  → Split into hierarchical chunks preserving section ancestry
   │  → Tables serialized separately as structured text (not raw ASCII)
   │  → Each chunk tagged with: page, section path, chunk index
   │  → Output: list of chunks with metadata
   │
   ▼
[Stage 3: Map — Chunk-Level Summarization]
   │  → Send each chunk to LLM: "Summarize this section concisely"
   │  → Run chunk summarizations concurrently (async LLM calls)
   │  → Output: list of chunk summaries (much shorter than originals)
   │
   ▼
[Stage 4: Reduce — Document-Level Summary]
   │  → Combine all chunk summaries for this document
   │  → If combined summaries still exceed context → recurse (reduce again)
   │  → Final LLM call: "Given these section summaries, write a cohesive document summary"
   │  → Output: per-document summary (stored in DB, shown in UI)
   │
   ▼
[Stage 5: Embedding & Indexing]
   │  → Embed original chunks (not summaries) for Q&A accuracy
   │  → Upsert into vector store under user's namespace
   │  → Output: chunks indexed and queryable
   │
   ▼
   Job marked DONE
```

**Why Map-Reduce for summarization?**

A 20-page document ≈ 10,000–15,000 tokens. With 50 documents, that's 500,000–750,000 tokens total. You cannot stuff all of that into a single LLM call even with large context windows — and even if you could, quality degrades significantly on very long inputs ("lost in the middle" problem). Map-reduce solves this by keeping each LLM call within a manageable, high-quality window.

---

### Cross-Document Synthesis (Dependent Job)

Once **all** per-document jobs in a batch complete, a synthesis job triggers:

```
All per-doc summaries (already in DB)
   │
   ▼
[Concatenate summaries with doc titles/labels]
   │
   ▼
[LLM Call: "Given summaries of N documents, produce a unified synthesis
            covering: key themes, agreements, contradictions, and conclusions"]
   │
   ▼
Cross-document synthesis stored in DB → shown in "Synthesis" tab
```

If there are 50 documents and the combined per-doc summaries exceed context, apply the same map-reduce pattern recursively — group summaries into batches, summarize the groups, then synthesize the group summaries.

---

### The Chat Pipeline (Post-Summarization)

Once processing is done, the user can chat. This is a standard RAG pipeline scoped to the batch:

```
User query
   │
   ▼
[Query embedding]
   │
   ▼
[Vector search] — filtered by user_id + batch_id
   │  → Returns top-K most relevant chunks from their uploaded docs
   │
   ▼
[Re-ranking] — cross-encoder reranker on top-K
   │
   ▼
[LLM with context]
   │  → System prompt: user query + retrieved chunks + citation instructions
   │  → LLM answers with references to source document + page number
   │
   ▼
Answer with citations → displayed in chat UI
```

**Key design decision**: The chat retrieves from **original chunks**, not summaries. Summaries lose detail. When a user asks "what was the exact penalty clause in document 3?", they need the original text, not a compressed version.

---

### Status & Notification Flow

```
User uploads 10 docs
   │
   ├── API creates batch_id, stores in DB (state: IN_PROGRESS)
   ├── Enqueues 10 independent jobs
   │
   ├── [Every ~5s] Frontend polls GET /batches/{batch_id}/status
   │       → Response: { total: 10, done: 3, failed: 0, state: "IN_PROGRESS" }
   │       → UI shows live progress bar
   │
   ├── [Job 10 completes] → synthesis job enqueued
   ├── [Synthesis completes] → batch state = COMPLETED
   │       → Email sent to user with link
   │       → Next frontend poll returns COMPLETED → UI unlocks summary view + chat
   │
   └── [Any job fails] → batch state = PARTIAL_FAILURE
           → UI shows which docs failed with retry option
```

---

### Data Isolation (Multi-User)

Every data access is scoped by `user_id`:

- Blob storage path includes `user_id` as a prefix
- DB rows have `user_id` foreign key; all queries filter by it
- Vector store uses **namespaces** per user (or a `user_id` metadata filter on every query)
- API enforces: you can only access batches/docs belonging to your `user_id` — verified on every request, not just at login

---

### Key Architectural Trade-offs

| Decision | Trade-off |
|---|---|
| Map-reduce summarization | Quality vs. cost — more LLM calls, but better quality than one giant call |
| Embed original chunks, not summaries | Q&A accuracy vs. index size — larger but retrieves precise answers |
| Async processing | Better UX for large batches vs. added complexity (queue, workers, polling) |
| Per-user vector namespace | Strong isolation vs. higher storage cost than a shared index with filters |
| Dependent synthesis job | Clean dependency modeling vs. partial-failure handling when some docs fail |

---

### What to Plan For (Beyond v1)

- **Versioning**: If a user re-uploads an updated document, detect via content hash and re-process only that doc, not the whole batch.
- **Caching**: If two users upload the same public PDF, a content-hash cache at the parsing stage avoids redundant OCR + summarization.
- **Cost controls**: 50 docs × 15 pages = significant LLM token spend. Set per-batch token budgets and fail gracefully if exceeded.
- **PII / data residency**: If documents contain sensitive data, your cloud LLM API choice may have compliance implications — consider Azure OpenAI (data stays in-region) or a self-hosted model.
