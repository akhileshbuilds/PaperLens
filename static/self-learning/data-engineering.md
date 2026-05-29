# Data Engineering — Comprehensive Learning Guide

> **Purpose:** End-to-end reference for understanding, building, and delivering data engineering solutions independently.

---

## Table of Contents

1. [What is Data Engineering?](#1-what-is-data-engineering)
2. [Data Pipelines](#2-data-pipelines)
3. [Medallion Architecture (Bronze → Silver → Gold)](#3-medallion-architecture-bronze--silver--gold)
4. [Data Transformations](#4-data-transformations)
5. [ELT vs ETL](#5-elt-vs-etl)
6. [Change Data Capture (CDC)](#6-change-data-capture-cdc)
7. [dbt (Data Build Tool)](#7-dbt-data-build-tool)
8. [Apache Airflow / Orchestration](#8-apache-airflow--orchestration)
9. [Data Modeling](#9-data-modeling)
10. [Data Quality & Observability](#10-data-quality--observability)
11. [Batch vs Streaming](#11-batch-vs-streaming)
12. [Data Lakes, Lakehouses & Warehouses](#12-data-lakes-lakehouses--warehouses)
13. [File Formats & Storage](#13-file-formats--storage)
14. [Schema Management & Evolution](#14-schema-management--evolution)
15. [Partitioning, Bucketing & Clustering](#15-partitioning-bucketing--clustering)
16. [Slowly Changing Dimensions (SCD)](#16-slowly-changing-dimensions-scd)
17. [Idempotency & Exactly-Once Processing](#17-idempotency--exactly-once-processing)
18. [Data Governance & Cataloging](#18-data-governance--cataloging)
19. [Deployment Strategies](#19-deployment-strategies)
20. [CI/CD for Data Pipelines](#20-cicd-for-data-pipelines)
21. [Infrastructure & Cloud Platforms](#21-infrastructure--cloud-platforms)
22. [Performance Tuning & Optimization](#22-performance-tuning--optimization)
23. [Security & Access Control](#23-security--access-control)
24. [Real-World Architecture Patterns](#24-real-world-architecture-patterns)
25. [Key Tools & Technologies Landscape](#25-key-tools--technologies-landscape)
26. [Glossary](#26-glossary)

---

## 1. What is Data Engineering?

Data Engineering is the discipline of designing, building, and maintaining the systems and infrastructure that collect, store, transform, and serve data so that analysts, data scientists, ML engineers, and applications can use it reliably.

### Core Responsibilities

| Responsibility | What It Means |
|---|---|
| **Ingestion** | Moving raw data from source systems (APIs, databases, files, streams) into a centralized store |
| **Transformation** | Cleaning, enriching, aggregating, and reshaping data into usable forms |
| **Orchestration** | Scheduling and coordinating pipeline tasks with dependency management |
| **Storage** | Choosing the right storage layer (data lake, warehouse, lakehouse) for each use case |
| **Serving** | Exposing clean data to consumers — dashboards, ML models, APIs, reports |
| **Monitoring** | Ensuring data quality, freshness, completeness, and pipeline health |
| **Governance** | Enforcing access controls, lineage tracking, cataloging, and compliance |

### Data Engineer vs Related Roles

| Role | Focus |
|---|---|
| **Data Engineer** | Builds and maintains data infrastructure, pipelines, and transformations |
| **Data Analyst** | Queries and visualizes data to answer business questions |
| **Data Scientist** | Builds statistical and ML models on prepared data |
| **Analytics Engineer** | Sits between DE and DA; focuses on dbt models and semantic layers |
| **ML Engineer** | Productionizes ML models; builds feature stores and inference pipelines |

---

## 2. Data Pipelines

### 2.1 What is a Data Pipeline?

A **data pipeline** is an automated sequence of steps that moves data from one or more **sources** through a series of **transformations** to a **destination** (also called a "sink"). Think of it like a factory assembly line for data.

```
Source(s)  →  Ingestion  →  Transformation  →  Validation  →  Load  →  Destination(s)
```

### 2.2 Components of a Pipeline

| Component | Description | Example |
|---|---|---|
| **Source** | Where data originates | Salesforce API, PostgreSQL, CSV files, Kafka topic, S3 bucket |
| **Ingestion** | Extracting data from the source | API calls, database replication, file polling, CDC streams |
| **Staging** | Temporary landing area for raw data | S3 raw bucket, Snowflake `RAW` schema, staging tables |
| **Transformation** | Business logic applied to data | Deduplication, joins, aggregation, type casting, enrichment |
| **Validation** | Data quality checks | Not-null checks, uniqueness, referential integrity, freshness |
| **Sink/Destination** | Where processed data lands | Data warehouse tables, API, dashboard, ML feature store |
| **Orchestrator** | Coordinates execution order and handles failures | Airflow, Prefect, Dagster, dbt Cloud, Azure Data Factory |
| **Monitoring** | Alerting on failures, SLA breaches, data anomalies | PagerDuty, Slack alerts, Monte Carlo, Great Expectations |

### 2.3 Pipeline Patterns

#### Linear Pipeline
```
Source → Transform A → Transform B → Destination
```
Simplest form. Each step feeds into the next.

#### Fan-out Pipeline
```
              ┌→ Transform A → Destination 1
Source → Split┤
              └→ Transform B → Destination 2
```
One source feeds multiple downstream consumers.

#### Fan-in Pipeline
```
Source 1 → Transform A ┐
                       ├→ Join → Destination
Source 2 → Transform B ┘
```
Multiple sources converge into a single output.

#### DAG (Directed Acyclic Graph) Pipeline
```
Source 1 ──→ Transform A ──→ Transform C ──→ Destination
                  ↓
Source 2 ──→ Transform B ──→ Transform D ──→ Destination 2
```
Most real-world pipelines are DAGs — complex graphs with dependencies but no cycles. Airflow and dbt both model pipelines as DAGs.

### 2.4 Pipeline Execution Modes

| Mode | Trigger | Latency | Use Case |
|---|---|---|---|
| **Scheduled (Batch)** | Cron / time-based | Minutes to hours | Daily reports, nightly aggregations |
| **Event-driven** | A new file lands, a webhook fires | Seconds to minutes | Real-time alerts, file-based ingestion |
| **Streaming** | Continuous message consumption | Milliseconds to seconds | Fraud detection, live dashboards |
| **Micro-batch** | Small frequent batches | Seconds to minutes | Spark Structured Streaming, near-real-time |
| **Manual / Ad-hoc** | Human trigger | Varies | Backfills, one-time migrations |

### 2.5 Pipeline Best Practices

1. **Idempotency** — Running a pipeline twice with the same input produces the same result (see [Section 17](#17-idempotency--exactly-once-processing))
2. **Atomicity** — Either all steps succeed or the entire run rolls back / is retried
3. **Observability** — Log every step; emit metrics; alert on failures
4. **Modularity** — Break large pipelines into small, testable, reusable units
5. **Parameterization** — Use variables for dates, environments, table names — never hardcode
6. **Schema contracts** — Validate input/output schemas at pipeline boundaries
7. **Backfill-friendly** — Design pipelines to reprocess historical data easily

---

## 3. Medallion Architecture (Bronze → Silver → Gold)

### 3.1 Overview

The **Medallion Architecture** (popularized by Databricks) organizes data into three progressive quality layers:

```
┌─────────────────────────────────────────────────────────────────┐
│                        DATA LAKEHOUSE                          │
│                                                                 │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐               │
│  │  BRONZE  │ ──→ │  SILVER  │ ──→ │   GOLD   │               │
│  │  (Raw)   │     │ (Clean)  │     │(Business)│               │
│  └──────────┘     └──────────┘     └──────────┘               │
│                                                                 │
│  Also called:     Also called:     Also called:                │
│  Raw / Landing    Curated / Base   Aggregated / Mart / Serving │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Bronze Layer (Raw / Landing)

**Purpose:** Store data exactly as received from source systems.

| Aspect | Detail |
|---|---|
| **Content** | Raw, unprocessed data — JSON blobs, CSV rows, API responses |
| **Schema** | Source-native; may be semi-structured or schema-on-read |
| **Deduplication** | None — duplicates are kept as-is |
| **Retention** | Long-term; serves as the system of record and enables replay |
| **Quality** | No quality enforcement; this is the "truth" of what was received |

**What you do here:**
- Ingest data with metadata columns: `_ingested_at`, `_source_file`, `_batch_id`
- Append-only — never update or delete rows
- Store in a format that preserves the original data (e.g., raw JSON in a variant column)

**Example (Snowflake):**
```sql
CREATE TABLE bronze.salesforce_opportunities (
    raw_data       VARIANT,       -- Original JSON payload
    _ingested_at   TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    _source_file   VARCHAR,
    _batch_id      VARCHAR
);
```

### 3.3 Silver Layer (Cleaned / Curated / Conformed)

**Purpose:** Clean, deduplicate, type-cast, and conform data into a reliable, queryable format.

| Aspect | Detail |
|---|---|
| **Content** | Cleaned, typed, deduplicated, and enriched records |
| **Schema** | Enforced, well-defined column names, types, and constraints |
| **Deduplication** | Applied — using primary keys, row_number(), or merge logic |
| **Joins** | Cross-source joins may happen here (e.g., Salesforce + Gong) |
| **Quality** | Null checks, type validation, referential integrity |

**Transformations applied:**
- Flatten nested JSON into typed columns
- Standardize column names (e.g., `OpportunityId` → `opportunity_id`)
- Cast types (`VARCHAR` dates → `DATE`)
- Deduplicate using primary key + window functions
- Apply business rules for filtering (e.g., remove test accounts)
- Add surrogate keys if needed

**Example (Snowflake):**
```sql
CREATE VIEW silver.opportunities AS
SELECT
    raw_data:Id::VARCHAR             AS opportunity_id,
    raw_data:Name::VARCHAR           AS opportunity_name,
    raw_data:Amount::NUMBER(18,2)    AS amount,
    raw_data:StageName::VARCHAR      AS stage_name,
    raw_data:CloseDate::DATE         AS close_date,
    raw_data:OwnerId::VARCHAR        AS owner_id,
    _ingested_at
FROM bronze.salesforce_opportunities
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY raw_data:Id::VARCHAR
    ORDER BY _ingested_at DESC
) = 1;  -- Deduplicate: keep latest version of each record
```

### 3.4 Gold Layer (Business / Aggregated / Serving)

**Purpose:** Business-level aggregations, metrics, KPIs, and ML-ready datasets.

| Aspect | Detail |
|---|---|
| **Content** | Aggregated facts, derived metrics, denormalized models |
| **Consumers** | Dashboards (Tableau, Power BI), ML models, APIs, reports |
| **Grain** | Often different from Silver — e.g., one row per deal, per day, per user |
| **Performance** | Optimized for query speed — pre-computed, materialized, indexed |

**Examples of Gold tables:**
- `gold.deal_health_scores` — Pre-computed deal health with risk flags
- `gold.pipeline_summary` — Aggregated pipeline metrics by owner/team
- `gold.nba_recommendations` — Ranked next-best-actions per deal
- `gold.monthly_revenue` — Revenue aggregated by month and segment

**Example:**
```sql
CREATE TABLE gold.deal_health_scores AS
SELECT
    o.opportunity_id,
    o.opportunity_name,
    o.amount,
    o.stage_name,
    o.close_date,
    CASE
        WHEN o.close_date < CURRENT_DATE AND o.stage_name != 'Closed Won' THEN 'Critical'
        WHEN DATEDIFF(day, CURRENT_DATE, o.close_date) < 14 THEN 'At Risk'
        ELSE 'On Track'
    END AS health_status,
    g.last_call_date,
    g.sentiment_score
FROM silver.opportunities o
LEFT JOIN silver.gong_calls g ON o.opportunity_id = g.opportunity_id;
```

### 3.5 Optional: Semantic Layer

Some architectures add a **Semantic Layer** on top of Gold:
- AI-ready views for LLM/agent tool calls
- Metric definitions (e.g., "revenue" = SUM of closed-won amounts)
- Business glossary mappings

### 3.6 Why Medallion Architecture?

| Benefit | Explanation |
|---|---|
| **Data quality improves progressively** | Each layer adds more validation |
| **Replayability** | Bronze preserves raw data; you can always reprocess |
| **Separation of concerns** | Ingestion, cleaning, and business logic are decoupled |
| **Multiple consumers** | Different Gold tables serve different audiences |
| **Debugging** | Trace issues from Gold back to Bronze |
| **Governance** | Apply access controls per layer (analysts see Gold only) |

---

## 4. Data Transformations

### 4.1 What Are Transformations?

Transformations are operations that change the shape, content, or structure of data. They are the "T" in ETL/ELT.

### 4.2 Categories of Transformations

#### Structural Transformations
| Operation | Description | Example |
|---|---|---|
| **Flatten** | Unnest nested/hierarchical data | JSON → relational columns |
| **Pivot** | Rows to columns | Monthly sales rows → Jan, Feb, Mar columns |
| **Unpivot** | Columns to rows | Jan, Feb, Mar columns → month + value rows |
| **Rename** | Standardize column names | `OpportunityId` → `opportunity_id` |
| **Reorder** | Change column sequence | Move PK to first column |
| **Add/Drop columns** | Schema changes | Add `_loaded_at`, drop `_raw_json` |

#### Content Transformations
| Operation | Description | Example |
|---|---|---|
| **Type casting** | Convert data types | `"2024-01-15"` → `DATE '2024-01-15'` |
| **Null handling** | Replace or flag nulls | `COALESCE(amount, 0)` |
| **String cleaning** | Trim, case, regex | `UPPER(TRIM(email))` |
| **Date parsing** | Standardize date formats | `'01/15/2024'` → `'2024-01-15'` |
| **Currency conversion** | Normalize monetary values | USD to EUR using exchange rate table |
| **Encoding** | Map codes to labels | `'US'` → `'United States'` |

#### Row-Level Transformations
| Operation | Description | Example |
|---|---|---|
| **Filter** | Remove rows by condition | `WHERE is_deleted = FALSE` |
| **Deduplicate** | Remove duplicate records | `ROW_NUMBER() OVER (PARTITION BY id ORDER BY updated_at DESC)` |
| **Enrich** | Add data from other sources | Join CRM data with call transcripts |
| **Derive** | Compute new columns from existing | `amount * probability = weighted_amount` |
| **Validate** | Flag or reject bad rows | `CASE WHEN email LIKE '%@%' THEN 'valid' ELSE 'invalid' END` |

#### Aggregation Transformations
| Operation | Description | Example |
|---|---|---|
| **SUM / COUNT / AVG** | Basic aggregations | Total revenue by quarter |
| **Window functions** | Row-relative calculations | Running total, rank, lag/lead |
| **Rollup** | Hierarchical aggregations | Revenue by region → country → city |
| **Cube** | Multi-dimensional aggregations | All combinations of dimensions |

#### Set Operations
| Operation | Description |
|---|---|
| **UNION** | Combine rows from multiple tables (removing duplicates) |
| **UNION ALL** | Combine rows (keeping duplicates) |
| **INTERSECT** | Rows present in both tables |
| **EXCEPT / MINUS** | Rows in first table but not second |

### 4.3 Transformation Frameworks

| Tool | Approach | Language |
|---|---|---|
| **dbt** | SQL-based transformations in the warehouse | SQL + Jinja |
| **Spark (PySpark)** | Distributed processing | Python / Scala / SQL |
| **Pandas** | In-memory, single-node | Python |
| **Polars** | Fast in-memory DataFrame | Python / Rust |
| **Snowpark** | Pushdown compute in Snowflake | Python / Java / Scala |
| **Dataflow (Beam)** | Unified batch + stream | Java / Python |
| **SQL** | Direct warehouse transformations | SQL |

---

## 5. ELT vs ETL

### 5.1 ETL (Extract, Transform, Load)

```
Source → Extract → Transform (external) → Load → Warehouse
```

- Data is transformed **before** loading into the warehouse
- Transformation happens in an external engine (Spark, Informatica, SSIS)
- Was dominant when warehouses were expensive and compute-limited

### 5.2 ELT (Extract, Load, Transform)

```
Source → Extract → Load (raw) → Transform (in-warehouse) → Serving tables
```

- Data is loaded **raw** into the warehouse first, then transformed in place
- Leverages the warehouse's compute power (Snowflake, BigQuery, Redshift)
- Dominant modern pattern thanks to cheap cloud storage and elastic compute

### 5.3 Comparison

| Dimension | ETL | ELT |
|---|---|---|
| **Transform location** | External engine | Inside the warehouse |
| **Raw data preserved?** | Often not | Yes (Bronze layer) |
| **Scalability** | Limited by ETL server | Scales with warehouse |
| **Flexibility** | Must re-engineer pipeline for new transforms | Just write new SQL |
| **Cost model** | Pay for ETL server + warehouse | Pay for warehouse compute |
| **Latency** | Higher (extra hop) | Lower (data already loaded) |
| **Tools** | Informatica, Talend, SSIS | dbt, Snowpark, BigQuery SQL |
| **Best for** | Legacy systems, strict compliance | Modern cloud data stacks |

### 5.4 Modern Reality: EL + T

Most modern stacks split ingestion and transformation:
- **EL (Extract + Load):** Fivetran, Airbyte, Stitch, custom scripts
- **T (Transform):** dbt, Snowpark, BigQuery SQL

```
Fivetran (EL)  →  Snowflake (raw)  →  dbt (T)  →  Gold tables
```

---

## 6. Change Data Capture (CDC)

### 6.1 What Is CDC?

**Change Data Capture** is a technique for identifying and capturing changes (inserts, updates, deletes) made to a database so that downstream systems can react to those changes.

Instead of re-extracting the full dataset every time, CDC captures **only what changed** since the last extraction.

### 6.2 Why CDC Matters

| Without CDC (Full Load) | With CDC (Incremental) |
|---|---|
| Extract all 10M rows every run | Extract only 500 changed rows |
| Slow, expensive, wasteful | Fast, efficient, cost-effective |
| Can't detect deletes easily | Captures deletes explicitly |
| No temporal history | Provides change timeline |

### 6.3 CDC Methods

#### a) Timestamp-Based CDC
```sql
-- Extract rows modified since last run
SELECT * FROM orders
WHERE updated_at > '2024-01-15 00:00:00';
```
- **Pros:** Simple, no source changes needed
- **Cons:** Misses deletes; relies on `updated_at` column existing and being accurate; can miss changes if clocks drift

#### b) Log-Based CDC (Transaction Log / WAL)
Reads the database's internal transaction log (Write-Ahead Log in PostgreSQL, binlog in MySQL, redo log in Oracle).

```
Database → Transaction Log → CDC Tool → Downstream
                                  ↓
                         (Debezium, AWS DMS,
                          Snowflake Streams)
```

- **Pros:** Captures all changes (including deletes), no impact on source performance, real-time
- **Cons:** Requires access to DB logs; tool-specific setup; schema changes can break the stream

**Key tools:** Debezium, AWS DMS, Oracle GoldenGate, Snowflake Streams, Fivetran CDC mode

#### c) Trigger-Based CDC
Database triggers fire on INSERT/UPDATE/DELETE and write changes to an audit/shadow table.

```sql
CREATE TRIGGER capture_order_changes
AFTER INSERT OR UPDATE OR DELETE ON orders
FOR EACH ROW
EXECUTE FUNCTION log_change();
```

- **Pros:** Captures all changes; works on any DB
- **Cons:** Performance overhead on source; invasive; complex to maintain

#### d) Diff-Based CDC
Compare current snapshot vs. previous snapshot to detect changes.

```sql
-- Find new/changed records
SELECT current.* FROM current_snapshot current
LEFT JOIN previous_snapshot prev ON current.id = prev.id
WHERE prev.id IS NULL OR current.hash != prev.hash;
```

- **Pros:** Works when you can't access logs or modify the source
- **Cons:** Expensive (full scan); can't detect intermediate changes; need to compute hashes

### 6.4 CDC in Snowflake: Streams

Snowflake has native CDC via **Streams**:

```sql
-- Create a stream on a table
CREATE STREAM my_stream ON TABLE bronze.salesforce_opportunities;

-- Query the stream for changes since last consumption
SELECT * FROM my_stream;
-- Returns: columns + METADATA$ACTION (INSERT/DELETE) + METADATA$ISUPDATE (TRUE/FALSE)

-- Consuming the stream (via DML) advances the offset
INSERT INTO silver.opportunities
SELECT ... FROM my_stream WHERE METADATA$ACTION = 'INSERT';
```

**Stream types:**
| Type | Behavior |
|---|---|
| **Standard** | Tracks inserts, updates, deletes (updates = DELETE + INSERT pair) |
| **Append-only** | Only tracks inserts (no updates/deletes) — more efficient for logs |

### 6.5 CDC-Compatible Pipeline Design

To make your pipeline **CDC-compatible**:

1. **Use MERGE (upsert) instead of INSERT:**
   ```sql
   MERGE INTO silver.opportunities tgt
   USING (SELECT * FROM my_stream) src
   ON tgt.opportunity_id = src.opportunity_id
   WHEN MATCHED AND src.METADATA$ACTION = 'DELETE' THEN DELETE
   WHEN MATCHED THEN UPDATE SET
       tgt.amount = src.amount,
       tgt.stage_name = src.stage_name,
       tgt.updated_at = CURRENT_TIMESTAMP()
   WHEN NOT MATCHED THEN INSERT (opportunity_id, amount, stage_name, updated_at)
       VALUES (src.opportunity_id, src.amount, src.stage_name, CURRENT_TIMESTAMP());
   ```

2. **Track change metadata:** Always store `_action` (I/U/D), `_changed_at`, `_batch_id`

3. **Handle out-of-order events:** Use timestamps to resolve conflicts, not arrival order

4. **Support soft deletes:** Instead of physically deleting, set `is_deleted = TRUE` and `deleted_at = NOW()`

5. **Idempotent processing:** Re-processing the same change set should produce the same result

### 6.6 CDC vs Full Load Decision Matrix

| Criterion | Use CDC | Use Full Load |
|---|---|---|
| Source table size | > 1M rows | < 100K rows |
| Change volume | < 5% of total rows per run | > 50% |
| Delete detection needed | Yes | Not important |
| Real-time requirements | Yes | No (daily is fine) |
| Source supports CDC | Yes (has logs/timestamps) | No |
| Complexity budget | Can invest in CDC infra | Keep it simple |

---

## 7. dbt (Data Build Tool)

### 7.1 What Is dbt?

**dbt** is an open-source tool that enables data analysts and engineers to transform data in their warehouse using SQL `SELECT` statements. You write SQL models, and dbt handles the DDL/DML (creating tables/views, inserting data).

**Key insight:** dbt is the "T" in ELT. It doesn't extract or load — it only transforms data that's already in your warehouse.

### 7.2 Core Concepts

#### Models
A dbt **model** is a SQL `SELECT` statement saved as a `.sql` file. dbt wraps it in `CREATE TABLE AS` or `CREATE VIEW AS` for you.

```sql
-- models/silver/stg_opportunities.sql
SELECT
    id AS opportunity_id,
    name AS opportunity_name,
    amount,
    stage_name,
    close_date,
    owner_id,
    _loaded_at
FROM {{ source('salesforce', 'raw_opportunities') }}
WHERE is_deleted = FALSE
```

#### Materializations
How dbt persists the model result:

| Materialization | SQL Generated | Use Case |
|---|---|---|
| **view** | `CREATE VIEW AS SELECT ...` | Light transformations, always fresh |
| **table** | `CREATE TABLE AS SELECT ...` | Heavy transformations, snapshot in time |
| **incremental** | `MERGE INTO ... / INSERT INTO ...` | Large tables, append/upsert new data only |
| **ephemeral** | CTE (no object created) | Reusable sub-query, no storage cost |

#### Incremental Models
```sql
-- models/silver/fct_orders.sql
{{ config(materialized='incremental', unique_key='order_id') }}

SELECT
    order_id,
    customer_id,
    order_date,
    amount
FROM {{ source('raw', 'orders') }}

{% if is_incremental() %}
WHERE order_date > (SELECT MAX(order_date) FROM {{ this }})
{% endif %}
```

On first run: creates the full table. On subsequent runs: only processes new rows.

#### Sources
Declare raw tables that dbt reads from:
```yaml
# models/sources.yml
sources:
  - name: salesforce
    database: raw_db
    schema: bronze
    tables:
      - name: raw_opportunities
        loaded_at_field: _loaded_at
        freshness:
          warn_after: {count: 12, period: hour}
          error_after: {count: 24, period: hour}
```

#### Refs
Reference other dbt models (builds the DAG):
```sql
-- models/gold/deal_health.sql
SELECT *
FROM {{ ref('stg_opportunities') }}  -- References the silver model
JOIN {{ ref('stg_gong_calls') }} USING (opportunity_id)
```

#### Tests
Built-in and custom data quality tests:
```yaml
# models/schema.yml
models:
  - name: stg_opportunities
    columns:
      - name: opportunity_id
        tests:
          - unique
          - not_null
      - name: amount
        tests:
          - not_null
          - dbt_utils.accepted_range:
              min_value: 0
```

#### Seeds
Static CSV files loaded into the warehouse:
```
seeds/
  country_codes.csv
  sales_regions.csv
```
```bash
dbt seed  # Loads CSVs into tables
```

#### Snapshots
Track historical changes (SCD Type 2):
```sql
-- snapshots/snap_opportunities.sql
{% snapshot snap_opportunities %}
{{ config(
    target_schema='snapshots',
    unique_key='opportunity_id',
    strategy='timestamp',
    updated_at='updated_at'
) }}

SELECT * FROM {{ source('salesforce', 'raw_opportunities') }}

{% endsnippet %}
```
Creates columns: `dbt_valid_from`, `dbt_valid_to`, `dbt_scd_id`.

#### Macros
Reusable Jinja functions:
```sql
-- macros/cents_to_dollars.sql
{% macro cents_to_dollars(column_name) %}
    ({{ column_name }} / 100)::DECIMAL(18,2)
{% endmacro %}

-- Usage in a model:
SELECT {{ cents_to_dollars('amount_cents') }} AS amount_dollars
```

### 7.3 dbt Project Structure

```
dbt_project/
├── dbt_project.yml          # Project config
├── profiles.yml             # Connection config (warehouse credentials)
├── models/
│   ├── sources.yml          # Raw source declarations
│   ├── staging/             # Bronze → Silver transforms
│   │   ├── stg_opportunities.sql
│   │   └── stg_gong_calls.sql
│   ├── intermediate/        # Reusable intermediate logic
│   │   └── int_deal_metrics.sql
│   └── marts/               # Gold layer / business models
│       ├── fct_deal_health.sql
│       └── dim_sales_reps.sql
├── tests/                   # Custom data tests
├── macros/                  # Reusable SQL functions
├── seeds/                   # Static CSV reference data
├── snapshots/               # SCD Type 2 tracking
└── packages.yml             # dbt packages (e.g., dbt-utils)
```

### 7.4 dbt Commands

```bash
dbt run                  # Run all models
dbt run --select staging # Run only staging models
dbt run --select +fct_deal_health  # Run fct_deal_health and all upstream dependencies
dbt test                 # Run all tests
dbt build                # Run models + tests + snapshots + seeds (recommended)
dbt docs generate        # Generate documentation
dbt docs serve           # Serve docs locally
dbt source freshness     # Check source data freshness
dbt compile              # Compile SQL without executing
dbt debug                # Test warehouse connection
```

### 7.5 dbt Core vs dbt Cloud

| Feature | dbt Core | dbt Cloud |
|---|---|---|
| **Cost** | Free (open source) | Paid SaaS |
| **Execution** | CLI, self-managed | Managed scheduler, IDE, CI |
| **Scheduling** | External (Airflow, cron) | Built-in scheduler |
| **CI/CD** | Self-managed | Built-in slim CI (runs changed models only) |
| **IDE** | Your editor | Browser-based IDE |
| **Docs** | Self-hosted | Hosted docs site |

### 7.6 dbt + Snowflake Integration

dbt is the most popular transformation tool for Snowflake:
- Uses Snowflake's compute (virtual warehouses)
- Supports all Snowflake-specific features (VARIANT, TIME TRAVEL, STREAMS)
- `dbt-snowflake` adapter handles connection pooling, session management

---

## 8. Apache Airflow / Orchestration

### 8.1 What Is Orchestration?

**Orchestration** is the process of coordinating, scheduling, and monitoring data pipeline tasks. An orchestrator ensures tasks run in the right order, handles retries on failure, and provides visibility.

### 8.2 Apache Airflow

The most widely-used open-source orchestration tool.

#### Core Concepts

| Concept | Description |
|---|---|
| **DAG** | Directed Acyclic Graph — defines the pipeline's task dependencies |
| **Task** | A single unit of work (run a SQL query, call an API, execute a Python function) |
| **Operator** | Template for a task (PythonOperator, BashOperator, SnowflakeOperator) |
| **Sensor** | A special operator that waits for a condition (file exists, table has data) |
| **XCom** | Cross-communication — pass small data between tasks |
| **Connection** | Stored credentials for external systems |
| **Variable** | Key-value config stored in Airflow's metadata DB |
| **Pool** | Concurrency limiter for resource-constrained tasks |
| **Trigger Rule** | When a task should run (all_success, one_success, all_done, etc.) |

#### Example DAG

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.snowflake.operators.snowflake import SnowflakeOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'data-team',
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'email_on_failure': True,
}

with DAG(
    dag_id='daily_deal_pipeline',
    default_args=default_args,
    schedule_interval='0 6 * * *',  # Daily at 6 AM UTC
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['deals', 'production'],
) as dag:

    extract_salesforce = PythonOperator(
        task_id='extract_salesforce',
        python_callable=extract_sf_data,
    )

    load_bronze = SnowflakeOperator(
        task_id='load_bronze',
        sql='sql/load_bronze_opportunities.sql',
        snowflake_conn_id='snowflake_default',
    )

    transform_silver = SnowflakeOperator(
        task_id='transform_silver',
        sql='sql/transform_silver.sql',
        snowflake_conn_id='snowflake_default',
    )

    build_gold = SnowflakeOperator(
        task_id='build_gold',
        sql='sql/build_gold_deal_health.sql',
        snowflake_conn_id='snowflake_default',
    )

    # Define dependencies
    extract_salesforce >> load_bronze >> transform_silver >> build_gold
```

### 8.3 Orchestration Tools Compared

| Tool | Strengths | Weaknesses |
|---|---|---|
| **Apache Airflow** | Mature, huge ecosystem, extensible | Complex setup, UI can be slow |
| **Prefect** | Pythonic, modern, good error handling | Smaller community |
| **Dagster** | Software-defined assets, great testing | Steeper learning curve |
| **dbt Cloud** | Native dbt scheduling | Only for dbt jobs |
| **Azure Data Factory** | Azure-native, low-code | Vendor lock-in, limited flexibility |
| **AWS Step Functions** | AWS-native, serverless | AWS-only, JSON-based definitions |
| **Google Cloud Composer** | Managed Airflow on GCP | Expensive, slow cold starts |
| **Mage** | Modern, notebook-style | Newer, smaller community |

### 8.4 Key Orchestration Patterns

1. **Task dependency management** — A runs before B, B and C run in parallel, D waits for both
2. **Retry with backoff** — If a task fails, retry 3 times with exponential delay
3. **SLA monitoring** — Alert if a DAG hasn't completed by a deadline
4. **Backfill** — Re-run historical DAG runs for a date range
5. **Dynamic task generation** — Create tasks programmatically based on config
6. **Branching** — Choose different paths based on conditions
7. **Sensors** — Wait for external events (file arrival, API availability)

---

## 9. Data Modeling

### 9.1 What Is Data Modeling?

Data modeling is the process of designing the structure of your data — tables, columns, relationships, and constraints — to serve specific analytical or operational needs.

### 9.2 Modeling Approaches

#### Kimball (Dimensional Modeling)
The most common approach for analytics warehouses.

| Concept | Description |
|---|---|
| **Fact table** | Contains measurable events/transactions (orders, clicks, calls) |
| **Dimension table** | Contains descriptive attributes (customer info, product details, dates) |
| **Star schema** | Fact table at center, dimension tables around it |
| **Snowflake schema** | Star schema but dimensions are normalized into sub-dimensions |
| **Grain** | The level of detail in a fact table (one row = one order line item) |

```
           ┌────────────┐
           │ dim_date   │
           └──────┬─────┘
                  │
┌───────────┐    │    ┌───────────┐
│ dim_rep   ├────┼────┤ fct_deals │
└───────────┘    │    └─────┬─────┘
                  │          │
           ┌──────┴─────┐   │
           │ dim_account│   │
           └────────────┘   │
                       ┌────┴────────┐
                       │ dim_product │
                       └─────────────┘
```

#### Inmon (Enterprise Data Warehouse)
- Normalized 3NF design (Third Normal Form)
- Single source of truth for the enterprise
- Data marts are built from the EDW
- More rigid, better data integrity, harder to query directly

#### Data Vault
- Designed for agility and auditability
- Three entity types: **Hubs** (business keys), **Links** (relationships), **Satellites** (attributes + history)
- Great for environments with frequent source changes
- More complex but highly flexible

#### OBT (One Big Table)
- Denormalize everything into a single wide table
- Simple to query, no joins needed
- Works well for specific use cases (ML features, simple dashboards)
- Doesn't scale well for complex analytics

### 9.3 Key Modeling Concepts

| Concept | Description |
|---|---|
| **Surrogate key** | System-generated unique ID (auto-increment, UUID, hash) |
| **Natural key** | Business-meaningful ID (SSN, email, opportunity_id from Salesforce) |
| **Grain** | The level of detail each row represents |
| **Cardinality** | How many unique values a column has (high = many unique; low = few) |
| **Normalization** | Reducing redundancy by splitting into related tables (1NF → 2NF → 3NF → BCNF) |
| **Denormalization** | Adding redundancy for query performance (pre-joining tables) |
| **Conformed dimensions** | Dimensions shared across fact tables (same `dim_date` used everywhere) |

---

## 10. Data Quality & Observability

### 10.1 Data Quality Dimensions

| Dimension | Description | Example Check |
|---|---|---|
| **Completeness** | Are required fields populated? | `WHERE email IS NOT NULL` |
| **Accuracy** | Does data reflect reality? | Amount matches source system |
| **Consistency** | Is data the same across systems? | CRM amount = warehouse amount |
| **Timeliness** | Is data available when expected? | Source freshness < 12 hours |
| **Uniqueness** | No unintended duplicates? | `COUNT(DISTINCT id) = COUNT(*)` |
| **Validity** | Does data conform to rules? | Email matches regex, age > 0 |
| **Referential integrity** | Do foreign keys resolve? | Every `owner_id` exists in `dim_reps` |

### 10.2 Testing Approaches

| Level | What | Tool |
|---|---|---|
| **Unit tests** | Individual transformation logic | dbt tests, pytest |
| **Contract tests** | Input/output schema validation | dbt contracts, Great Expectations |
| **Integration tests** | End-to-end pipeline correctness | Custom SQL checks, Soda |
| **Anomaly detection** | Statistical outlier detection | Monte Carlo, Anomalo, Lightdash |

### 10.3 Data Quality Tools

| Tool | Type | Description |
|---|---|---|
| **Great Expectations** | Open source | Python-based, rich suite of "expectations" (tests) |
| **dbt Tests** | Built into dbt | YAML-defined column tests |
| **Soda** | Open source + cloud | SQL-based checks, supports many warehouses |
| **Monte Carlo** | SaaS | Automated anomaly detection, lineage |
| **Elementary** | dbt package | Observability built into dbt |
| **Anomalo** | SaaS | ML-powered anomaly detection |

### 10.4 Data Observability

Data observability extends monitoring to include:
- **Freshness** — When was data last updated?
- **Volume** — Did we get the expected number of rows?
- **Schema** — Did the schema change unexpectedly?
- **Distribution** — Are value distributions consistent with history?
- **Lineage** — Where did this data come from? What depends on it?

### 10.5 Implementing Quality in Practice

```sql
-- Example: Post-load quality checks
-- 1. Freshness check
SELECT MAX(_loaded_at) AS last_load,
       DATEDIFF(hour, MAX(_loaded_at), CURRENT_TIMESTAMP()) AS hours_since_load
FROM bronze.opportunities
HAVING hours_since_load > 24;  -- Alert if stale

-- 2. Volume check
SELECT COUNT(*) AS row_count
FROM silver.opportunities
HAVING row_count < 1000;  -- Alert if suspiciously low

-- 3. Uniqueness check
SELECT opportunity_id, COUNT(*) AS cnt
FROM silver.opportunities
GROUP BY opportunity_id
HAVING cnt > 1;  -- Alert if duplicates found

-- 4. Null rate check
SELECT
    COUNT(*) AS total,
    SUM(CASE WHEN amount IS NULL THEN 1 ELSE 0 END) AS null_amounts,
    null_amounts::FLOAT / total AS null_rate
FROM silver.opportunities
HAVING null_rate > 0.05;  -- Alert if >5% nulls
```

---

## 11. Batch vs Streaming

### 11.1 Batch Processing

Process data in large chunks at scheduled intervals.

| Aspect | Detail |
|---|---|
| **Trigger** | Schedule (cron) or manual |
| **Latency** | Minutes to hours |
| **Tools** | Spark, dbt, Snowflake Tasks, Airflow |
| **Use cases** | Daily reports, nightly ETL, weekly aggregations |
| **Pros** | Simple, cost-efficient, easier debugging |
| **Cons** | Stale data between runs, large catch-up on failure |

### 11.2 Stream Processing

Process data record-by-record (or micro-batch) as it arrives.

| Aspect | Detail |
|---|---|
| **Trigger** | Continuous / event-driven |
| **Latency** | Milliseconds to seconds |
| **Tools** | Kafka, Flink, Spark Streaming, Kinesis, Snowpipe |
| **Use cases** | Fraud detection, live dashboards, real-time recommendations |
| **Pros** | Low latency, immediate insights |
| **Cons** | Complex, harder to debug, exactly-once semantics are hard |

### 11.3 Comparison

| Dimension | Batch | Streaming |
|---|---|---|
| **Data arrival** | Collected, then processed | Processed as it arrives |
| **Processing window** | Fixed (hourly, daily) | Continuous or windowed (tumbling, sliding, session) |
| **State management** | Stateless (usually) | Stateful (maintain counts, windows, etc.) |
| **Error handling** | Retry entire batch | Complex — must handle late data, out-of-order events |
| **Cost** | Pay for scheduled runs | Pay for always-on infrastructure |
| **Complexity** | Lower | Higher |

### 11.4 Streaming Concepts

| Concept | Description |
|---|---|
| **Event** | A single data record (e.g., a user click, a sensor reading) |
| **Topic / Stream** | A named channel that events flow through (Kafka topic) |
| **Producer** | Publishes events to a topic |
| **Consumer** | Reads events from a topic |
| **Offset** | Position marker — "I've read up to event #42,567" |
| **Partition** | Subdivision of a topic for parallelism |
| **Consumer group** | Set of consumers that share the work of reading a topic |
| **Windowing** | Grouping events by time for aggregation (tumbling, sliding, session) |
| **Watermark** | "I believe all events before timestamp X have arrived" |
| **Late data** | Events arriving after their window has closed |

### 11.5 Lambda vs Kappa Architecture

**Lambda Architecture:**
```
               ┌→ Batch Layer (Spark)   → Batch View  ──┐
Data Source ──┤                                          ├→ Serving Layer
               └→ Speed Layer (Flink)   → Real-time View┘
```
- Two code paths: batch for accuracy, streaming for speed
- Complex to maintain (duplicate logic)

**Kappa Architecture:**
```
Data Source → Stream Layer (Kafka + Flink) → Serving Layer
```
- Single code path (streaming only)
- Reprocess by replaying the stream from the beginning
- Simpler but requires a replayable stream (like Kafka with long retention)

### 11.6 When to Choose What

| Scenario | Recommendation |
|---|---|
| Daily sales report | Batch |
| Real-time fraud alerts | Streaming |
| Dashboard refreshed every 15 min | Micro-batch |
| IoT sensor monitoring | Streaming |
| Monthly financial close | Batch |
| Live user activity feed | Streaming |
| ML feature store refresh | Depends on freshness needs |

---

## 12. Data Lakes, Lakehouses & Warehouses

### 12.1 Data Warehouse

A **data warehouse** is a centralized repository of structured, cleaned data optimized for analytical queries (OLAP).

| Aspect | Detail |
|---|---|
| **Data** | Structured, schema-enforced |
| **Schema** | Schema-on-write (defined before data enters) |
| **Query** | SQL-based, optimized for analytics |
| **Users** | Analysts, BI tools |
| **Examples** | Snowflake, BigQuery, Redshift, Synapse |

### 12.2 Data Lake

A **data lake** stores raw data in any format (structured, semi-structured, unstructured) at scale.

| Aspect | Detail |
|---|---|
| **Data** | Any format: CSV, JSON, Parquet, images, logs |
| **Schema** | Schema-on-read (defined when data is queried) |
| **Storage** | Object storage (S3, ADLS, GCS) |
| **Users** | Data engineers, data scientists |
| **Risk** | Can become a "data swamp" without governance |

### 12.3 Data Lakehouse

A **data lakehouse** combines the best of both — open file formats on cheap storage with warehouse-like query performance and ACID transactions.

| Aspect | Detail |
|---|---|
| **Data** | Structured + semi-structured on object storage |
| **Format** | Open table formats (Delta Lake, Apache Iceberg, Apache Hudi) |
| **Query** | SQL + DataFrame APIs |
| **Features** | ACID transactions, time travel, schema evolution |
| **Examples** | Databricks (Delta Lake), Snowflake, Apache Iceberg on Trino |

### 12.4 Comparison

| Feature | Warehouse | Lake | Lakehouse |
|---|---|---|---|
| **Storage cost** | High | Low | Low |
| **Query speed** | Fast | Slow (unless optimized) | Fast |
| **Data types** | Structured only | Any | Structured + semi-structured |
| **ACID transactions** | Yes | No | Yes |
| **Schema enforcement** | Strong | None | Flexible |
| **Governance** | Built-in | DIY | Built-in |
| **ML workloads** | Limited | Good | Good |

### 12.5 Open Table Formats

| Format | Creator | Key Features |
|---|---|---|
| **Delta Lake** | Databricks | ACID, time travel, Z-ordering, change data feed |
| **Apache Iceberg** | Netflix/Apache | Hidden partitioning, schema evolution, multi-engine |
| **Apache Hudi** | Uber/Apache | Upserts, incremental processing, record-level changes |

These formats sit on top of Parquet files and add metadata layers for ACID transactions, time travel, and schema evolution.

---

## 13. File Formats & Storage

### 13.1 File Formats Comparison

| Format | Type | Columnar? | Compressed? | Schema? | Best For |
|---|---|---|---|---|---|
| **CSV** | Text | No | No | No | Simple interchange, small datasets |
| **JSON** | Text | No | No | Self-describing | APIs, semi-structured data |
| **Avro** | Binary | No (row) | Yes | Embedded | Kafka, schema evolution |
| **Parquet** | Binary | Yes | Yes | Embedded | Analytics, data lakes |
| **ORC** | Binary | Yes | Yes | Embedded | Hive ecosystem |
| **Arrow** | Binary | Yes | Optional | In-memory | In-memory analytics, data exchange |

### 13.2 Why Columnar Formats Matter

```
Row-oriented (CSV/JSON):         Columnar (Parquet):
┌──────┬───────┬────────┐        ┌──────────────────────┐
│ id   │ name  │ amount │        │ id: [1, 2, 3, 4, 5]  │
├──────┼───────┼────────┤        │ name: [A, B, C, D, E] │
│ 1    │ A     │ 100    │        │ amount: [100,200,...] │
│ 2    │ B     │ 200    │        └──────────────────────┘
│ 3    │ C     │ 300    │
└──────┴───────┴────────┘
```

**Columnar advantages for analytics:**
- Only read columns you need (`SELECT amount` reads 1 column, not all 3)
- Better compression (similar values are adjacent)
- Vectorized processing (operate on arrays of values)
- Column pruning and predicate pushdown

### 13.3 Compression Algorithms

| Algorithm | Speed | Ratio | Use Case |
|---|---|---|---|
| **Snappy** | Fast | Moderate | Default for Parquet, real-time |
| **GZIP** | Slow | High | Archival, bandwidth-limited |
| **ZSTD** | Balanced | High | General purpose, good default |
| **LZ4** | Very fast | Low | Low-latency applications |
| **Brotli** | Slow | Very high | Web content, cold storage |

---

## 14. Schema Management & Evolution

### 14.1 What Is Schema Evolution?

Schema evolution is the ability to change a table's structure (add/remove/rename columns, change types) without breaking existing data or consumers.

### 14.2 Types of Schema Changes

| Change | Safe? | Notes |
|---|---|---|
| **Add column** | ✅ Yes | Backward compatible; old data gets NULL for new column |
| **Drop column** | ⚠️ Risky | Breaks queries that reference the column |
| **Rename column** | ⚠️ Risky | Breaks references; use aliases instead |
| **Widen type** | ✅ Usually | INT → BIGINT, VARCHAR(50) → VARCHAR(200) |
| **Narrow type** | ❌ No | BIGINT → INT can overflow |
| **Change type** | ❌ No | STRING → INT may fail |

### 14.3 Schema Evolution Strategies

1. **Additive-only:** Only allow adding new columns; never remove or rename. Safest approach.

2. **Versioned schemas:** Schema v1, v2, v3 — maintain backward compatibility.

3. **Schema registry:** Central store of schema definitions (e.g., Confluent Schema Registry for Kafka/Avro).

4. **Contract testing:** Validate that upstream schema changes don't break downstream consumers.

5. **dbt contracts (v1.5+):**
   ```yaml
   models:
     - name: fct_orders
       config:
         contract:
           enforced: true
       columns:
         - name: order_id
           data_type: varchar
           constraints:
             - type: not_null
   ```

### 14.4 Schema-on-Read vs Schema-on-Write

| Approach | When Schema Is Defined | Pros | Cons |
|---|---|---|---|
| **Schema-on-write** | At load time (traditional warehouse) | Data quality guaranteed | Rigid, slow to adapt |
| **Schema-on-read** | At query time (data lake) | Flexible, fast ingestion | Quality issues deferred |

---

## 15. Partitioning, Bucketing & Clustering

### 15.1 Partitioning

Divides a table into smaller segments based on column values. Queries that filter on the partition column skip irrelevant partitions (**partition pruning**).

```sql
-- Snowflake: Automatic clustering (no manual partitioning needed)
-- But you can define cluster keys:
ALTER TABLE gold.deal_health
  CLUSTER BY (close_date, region);

-- Hive/Spark: Explicit partitioning
CREATE TABLE events (
    event_id BIGINT,
    event_type STRING,
    payload STRING
)
PARTITIONED BY (event_date DATE);
```

**Common partition columns:** date, region, tenant_id, source_system

**Pitfalls:**
- Too many small partitions = "small file problem" → slow queries
- Too few large partitions = limited pruning benefit
- Rule of thumb: each partition should have at least 100MB–1GB of data

### 15.2 Bucketing (Hashing)

Distributes rows into a fixed number of buckets by hash of a column. Useful for join optimization.

```sql
-- Spark/Hive
CREATE TABLE orders
CLUSTERED BY (customer_id) INTO 64 BUCKETS;
```

### 15.3 Clustering (Snowflake)

Snowflake automatically micro-partitions data. You can add **cluster keys** to control the sort order within micro-partitions:

```sql
ALTER TABLE gold.deal_health
  CLUSTER BY (close_date);
```

Snowflake's **Automatic Clustering** service re-clusters data in the background as new data arrives.

### 15.4 Z-Ordering (Delta Lake)

Colocates related data across multiple dimensions for faster multi-column filters:

```sql
OPTIMIZE delta_table ZORDER BY (date, region);
```

---

## 16. Slowly Changing Dimensions (SCD)

### 16.1 What Are SCDs?

When dimension data changes over time (e.g., a customer changes address), you need a strategy to track those changes. These are called **Slowly Changing Dimensions**.

### 16.2 SCD Types

#### SCD Type 0 — Retain Original
Never update. Keep the original value forever. Used for immutable attributes (e.g., date of birth).

#### SCD Type 1 — Overwrite
Update in place. No history preserved.

```sql
-- Before: customer_id=1, city='New York'
UPDATE dim_customers SET city = 'Boston' WHERE customer_id = 1;
-- After: customer_id=1, city='Boston' (New York is lost)
```

**Use when:** History doesn't matter (e.g., fixing a typo).

#### SCD Type 2 — Add New Row
Create a new row for each change. Preserve full history.

| surrogate_key | customer_id | city | valid_from | valid_to | is_current |
|---|---|---|---|---|---|
| 1001 | 1 | New York | 2020-01-01 | 2024-06-15 | FALSE |
| 1002 | 1 | Boston | 2024-06-15 | 9999-12-31 | TRUE |

**Use when:** You need historical analysis ("What was the customer's city when they placed that order?").

**dbt implementation:** dbt `snapshots` implement SCD Type 2 automatically.

#### SCD Type 3 — Add New Column
Store current and previous values in separate columns.

| customer_id | current_city | previous_city | city_changed_date |
|---|---|---|---|
| 1 | Boston | New York | 2024-06-15 |

**Use when:** You only need one level of history.

#### SCD Type 4 — Separate History Table
Keep a current dimension table and a separate history table.

**Use when:** Performance matters for current queries but history is needed for audit.

#### SCD Type 6 — Hybrid (1+2+3)
Combines Type 1, 2, and 3. The row has current value, historical value, and versioning.

### 16.3 Choosing an SCD Type

| Need | Recommended Type |
|---|---|
| No history needed | Type 1 |
| Full historical analysis | Type 2 |
| Only previous value needed | Type 3 |
| High query performance + audit | Type 4 |
| Complex analytical requirements | Type 6 |

---

## 17. Idempotency & Exactly-Once Processing

### 17.1 What Is Idempotency?

An operation is **idempotent** if running it multiple times produces the same result as running it once. This is critical for data pipelines because failures and retries are inevitable.

### 17.2 Non-Idempotent vs Idempotent

```sql
-- ❌ NOT idempotent — running twice doubles the data
INSERT INTO target SELECT * FROM source WHERE date = '2024-01-15';

-- ✅ Idempotent — running twice produces the same result
-- Option 1: DELETE + INSERT
DELETE FROM target WHERE date = '2024-01-15';
INSERT INTO target SELECT * FROM source WHERE date = '2024-01-15';

-- Option 2: MERGE (upsert)
MERGE INTO target t USING source s ON t.id = s.id
WHEN MATCHED THEN UPDATE SET t.amount = s.amount
WHEN NOT MATCHED THEN INSERT (id, amount) VALUES (s.id, s.amount);

-- Option 3: CREATE OR REPLACE
CREATE OR REPLACE TABLE target AS SELECT * FROM source WHERE date = '2024-01-15';
```

### 17.3 Strategies for Idempotency

| Strategy | How | When |
|---|---|---|
| **DELETE + INSERT** | Delete target partition, then insert | Partitioned tables |
| **MERGE (upsert)** | Insert if new, update if exists | CDC, dimension tables |
| **CREATE OR REPLACE** | Recreate the entire table | Small tables, full refresh |
| **Swap (atomic)** | Build into temp table, swap names | Zero-downtime refresh |
| **Deduplication** | Write with unique constraints or post-dedup | Streaming sinks |

### 17.4 Exactly-Once Semantics

| Guarantee | Meaning | Achievable? |
|---|---|---|
| **At-most-once** | May lose messages, no duplicates | Easy (just don't retry) |
| **At-least-once** | No lost messages, may have duplicates | Common default |
| **Exactly-once** | No lost messages, no duplicates | Hard — requires idempotent consumers |

In practice, most systems achieve exactly-once via **at-least-once delivery + idempotent processing**.

---

## 18. Data Governance & Cataloging

### 18.1 What Is Data Governance?

A framework of policies, processes, and tools that ensures data is managed properly across the organization — covering quality, security, privacy, compliance, and usability.

### 18.2 Key Governance Pillars

| Pillar | Description |
|---|---|
| **Data Catalog** | Searchable inventory of all datasets with metadata |
| **Data Lineage** | Visual map of where data comes from and where it goes |
| **Access Control** | Who can see/modify what data (RBAC, column-level masking) |
| **Data Classification** | Tagging data as PII, PHI, confidential, public, etc. |
| **Data Quality** | Automated checks and SLAs for data reliability |
| **Compliance** | GDPR, CCPA, HIPAA, SOX adherence |
| **Stewardship** | Assigned data owners and stewards per domain |

### 18.3 Data Catalog Tools

| Tool | Type | Description |
|---|---|---|
| **Snowflake Data Catalog** | Built-in | Tags, policies, lineage within Snowflake |
| **dbt Docs** | Built-in | Auto-generated docs with column descriptions, lineage |
| **Atlan** | SaaS | Active metadata platform |
| **DataHub** | Open source | LinkedIn's metadata platform |
| **OpenMetadata** | Open source | Central metadata store with lineage |
| **Alation** | SaaS | Enterprise data catalog |
| **Collibra** | SaaS | Enterprise governance platform |

### 18.4 Data Lineage

```
Salesforce API → Bronze.raw_opps → Silver.stg_opps → Gold.deal_health → Dashboard
                                                    ↗
Gong API → Bronze.raw_calls → Silver.stg_calls ──┘
```

Lineage tells you:
- **Impact analysis:** If I change this table, what breaks downstream?
- **Root cause analysis:** This dashboard metric looks wrong — where did the data come from?
- **Compliance:** Can I trace this PII data back to its source for a GDPR deletion request?

---

## 19. Deployment Strategies

### 19.1 Environments

| Environment | Purpose | Data |
|---|---|---|
| **Development (Dev)** | Individual development and testing | Subset or synthetic data |
| **Staging / QA** | Integration testing, UAT | Production-like data (anonymized) |
| **Production (Prod)** | Live, customer-facing | Real data |

### 19.2 Deployment Strategies for Data Pipelines

#### a) Blue-Green Deployment
- Maintain two identical production environments (Blue and Green)
- Deploy to inactive environment, test, then switch traffic
- Instant rollback by switching back

```
Blue  (v1, active)   ←── traffic
Green (v2, deploying) ←── testing

After validation:
Blue  (v1, standby)
Green (v2, active)   ←── traffic
```

**For data:** Build new tables in a "green" schema, validate, then swap schemas.

#### b) Canary Deployment
- Route a small percentage of data through the new pipeline version
- Compare results with the existing pipeline
- Gradually increase traffic if results match

#### c) Shadow Deployment
- Run new pipeline in parallel with the old one
- Compare outputs but only serve from the old pipeline
- Zero risk to production; useful for validating complex changes

#### d) Rolling Deployment
- Deploy changes incrementally across nodes/services
- If a node fails, stop the rollout and roll back

#### e) Feature Flags
- Deploy code with new features disabled
- Enable features gradually via configuration
- Useful for A/B testing transformations

### 19.3 Database Migration Strategies

| Strategy | Description | Use Case |
|---|---|---|
| **Schema migration tools** | Versioned SQL scripts (Flyway, Alembic, Liquibase) | Application databases |
| **dbt run** | Models rebuild tables/views on each run | Warehouse transforms |
| **Blue-Green schemas** | Build in schema_v2, swap with schema_v1 | Zero-downtime warehouse changes |
| **Dual-write** | Write to old and new tables simultaneously during migration | Cross-system migration |

### 19.4 Rollback Strategies

| Approach | Speed | Data Loss Risk |
|---|---|---|
| **Time travel** (Snowflake) | Instant | None (within retention) |
| **Schema swap** | Instant | None |
| **Re-deploy previous version** | Minutes | Depends on pipeline |
| **Backup restore** | Slow | Depends on backup frequency |

---

## 20. CI/CD for Data Pipelines

### 20.1 What Is CI/CD for Data?

Applying software engineering practices (automated testing, version control, continuous deployment) to data pipelines.

### 20.2 CI Pipeline (Pull Request)

```
PR Opened → Lint SQL → Compile dbt → Run Tests on Dev → Schema Diff → Review → Merge
```

| Step | Tool | Purpose |
|---|---|---|
| Lint SQL | sqlfluff, sqlfmt | Enforce SQL style |
| Compile models | `dbt compile` | Catch syntax errors |
| Run on dev data | `dbt build --target dev` | Validate logic |
| Schema diff | Custom script / dbt artifacts | Detect breaking changes |
| Slim CI | `dbt build --select state:modified+` | Only test changed models and downstream |

### 20.3 CD Pipeline (Deploy to Production)

```
Merge to main → Build dbt models → Run dbt tests → Validate metrics → Deploy → Alert
```

| Step | Tool | Purpose |
|---|---|---|
| Build production models | `dbt run --target prod` | Apply transforms |
| Run tests | `dbt test` | Validate data quality |
| Validate metrics | Custom checks | Ensure KPIs are within bounds |
| Deploy | Airflow, dbt Cloud, GitHub Actions | Execute pipeline |
| Alert | Slack, PagerDuty | Notify on success/failure |

### 20.4 dbt Slim CI

dbt can detect which models changed since the last production run and only test those:

```bash
# Compare current code to production state
dbt build --select state:modified+ --state ./prod-manifest --target ci
```

This dramatically reduces CI run times for large dbt projects.

### 20.5 Version Control Best Practices

1. **Everything in Git** — SQL, dbt models, Airflow DAGs, config files, tests
2. **Branch strategy** — Feature branches → PR → review → merge to main
3. **Meaningful commits** — "Add deal health scoring to Gold layer" not "update"
4. **PR templates** — Include: what changed, why, what was tested, rollback plan
5. **Protected branches** — Require PR approval and passing CI for main/production

---

## 21. Infrastructure & Cloud Platforms

### 21.1 Cloud Data Platform Comparison

| Feature | Snowflake | BigQuery | Redshift | Databricks | Synapse |
|---|---|---|---|---|---|
| **Vendor** | Snowflake | Google | AWS | Databricks | Microsoft |
| **Compute** | Virtual Warehouses | Serverless slots | Clusters | Clusters/Serverless | Dedicated/Serverless |
| **Separation** | Storage + Compute fully separated | Separated | Partially separated | Separated | Partially separated |
| **Pricing** | Credits (compute) + storage | On-demand/flat-rate | Per-node | DBUs + storage | DWUs + storage |
| **Streaming** | Snowpipe, Streams | Streaming inserts | Kinesis integration | Structured Streaming | Stream Analytics |
| **ML** | Snowpark, Cortex | BigQuery ML | Redshift ML | MLflow, Models | Azure ML |
| **Format** | Proprietary | Proprietary (Capacitor) | Proprietary | Delta Lake (open) | Various |

### 21.2 Infrastructure as Code (IaC)

| Tool | Description |
|---|---|
| **Terraform** | Cloud-agnostic IaC; manages Snowflake, AWS, Azure, GCP resources |
| **Pulumi** | IaC using real programming languages (Python, TypeScript) |
| **CloudFormation** | AWS-native IaC |
| **ARM/Bicep** | Azure-native IaC |
| **Snowflake Terraform Provider** | Manage Snowflake objects (warehouses, databases, roles) via Terraform |

### 21.3 Containerization

```dockerfile
# Example: Containerized dbt
FROM python:3.11-slim
RUN pip install dbt-snowflake
COPY dbt_project/ /app/
WORKDIR /app
CMD ["dbt", "run", "--target", "prod"]
```

- **Docker** — Package pipeline code with dependencies
- **Kubernetes** — Orchestrate containerized pipelines at scale
- **SPCS (Snowpark Container Services)** — Run containers inside Snowflake

---

## 22. Performance Tuning & Optimization

### 22.1 Query Optimization

| Technique | Description |
|---|---|
| **Predicate pushdown** | Filter early — push WHERE clauses to the storage layer |
| **Projection pushdown** | Only read needed columns (SELECT specific cols, not `*`) |
| **Partition pruning** | Only scan relevant partitions |
| **Join optimization** | Use the right join type; filter before joining; join on indexed columns |
| **Avoid SELECT *** | Only retrieve columns you need |
| **CTEs vs subqueries** | CTEs are more readable; some engines materialize them differently |
| **Materialized views** | Pre-compute expensive aggregations |
| **Caching** | Result cache (Snowflake), BI cache |

### 22.2 Snowflake-Specific Optimization

| Technique | Description |
|---|---|
| **Warehouse sizing** | Right-size virtual warehouses; scale up for complex queries, out for concurrency |
| **Auto-suspend/resume** | Don't pay for idle warehouses |
| **Cluster keys** | Define for large tables (>1TB) with known filter patterns |
| **Search optimization** | Enable for point lookup queries |
| **Result caching** | 24-hour cache for identical queries |
| **Query profiling** | Use `EXPLAIN` and Query Profile in Snowsight |

### 22.3 Pipeline Optimization

| Technique | Description |
|---|---|
| **Incremental models** | Process only new/changed data |
| **Parallelism** | Run independent tasks concurrently |
| **Data pruning** | Archive or delete old data |
| **Materialization strategy** | Tables for heavy queries, views for light transforms |
| **Batch sizing** | Find optimal batch size (not too small, not too large) |

---

## 23. Security & Access Control

### 23.1 Security Principles

| Principle | Description |
|---|---|
| **Least privilege** | Grant minimum permissions needed |
| **Defense in depth** | Multiple security layers |
| **Encryption at rest** | Data stored encrypted (AES-256) |
| **Encryption in transit** | Data transferred over TLS/SSL |
| **Audit logging** | Track who accessed what data and when |

### 23.2 Access Control Models

#### RBAC (Role-Based Access Control)
```sql
-- Snowflake RBAC example
CREATE ROLE analyst_role;
GRANT USAGE ON WAREHOUSE analytics_wh TO ROLE analyst_role;
GRANT SELECT ON ALL TABLES IN SCHEMA gold TO ROLE analyst_role;
GRANT ROLE analyst_role TO USER john_doe;
```

Role hierarchy:
```
ACCOUNTADMIN
    └── SYSADMIN
         ├── DATA_ENGINEER_ROLE   (Bronze, Silver, Gold: full access)
         ├── ANALYST_ROLE         (Gold: SELECT only)
         └── ML_ENGINEER_ROLE     (Gold + ML schemas: SELECT, CREATE)
```

### 23.3 Data Masking

```sql
-- Dynamic data masking in Snowflake
CREATE MASKING POLICY mask_email AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('ADMIN_ROLE') THEN val
        ELSE '***@***.***'
    END;

ALTER TABLE dim_customers MODIFY COLUMN email
    SET MASKING POLICY mask_email;
```

### 23.4 Row-Level Security

```sql
-- Row access policy in Snowflake
CREATE ROW ACCESS POLICY region_policy AS (region VARCHAR) RETURNS BOOLEAN ->
    CURRENT_ROLE() = 'ADMIN_ROLE'
    OR region = CURRENT_USER_REGION();

ALTER TABLE gold.deal_health ADD ROW ACCESS POLICY region_policy ON (region);
```

---

## 24. Real-World Architecture Patterns

### 24.1 Modern Data Stack (MDS)

```
Sources         →  Ingestion  →  Warehouse  →  Transform  →  BI/Analytics
(Salesforce,       (Fivetran,    (Snowflake,    (dbt)         (Tableau,
 PostgreSQL,        Airbyte)      BigQuery)                    Looker,
 APIs)                                                         Power BI)
                                      ↓
                              Orchestration (Airflow)
                                      ↓
                              Observability (Monte Carlo)
                                      ↓
                              Catalog (Atlan, dbt Docs)
```

### 24.2 Event-Driven Architecture

```
Sources → Event Bus (Kafka) → Stream Processing (Flink) → Data Store
                ↓                                              ↓
         Multiple consumers                             Serving layer
         (notifications, ML, analytics)                (API, dashboard)
```

### 24.3 Data Mesh

- **Domain ownership** — Each business domain owns its data
- **Data as a product** — Teams publish well-documented, reliable data products
- **Self-serve platform** — Central platform provides tools, not central control
- **Federated governance** — Standards are global, execution is local

### 24.4 Data Fabric

- AI-driven metadata integration
- Automated data discovery and governance
- Virtual layer across disparate systems
- Less organizational change than Data Mesh

---

## 25. Key Tools & Technologies Landscape

### 25.1 By Category

| Category | Tools |
|---|---|
| **Ingestion** | Fivetran, Airbyte, Stitch, AWS DMS, Snowpipe, Kafka Connect |
| **Warehouse** | Snowflake, BigQuery, Redshift, Databricks SQL, Synapse |
| **Transformation** | dbt, Spark, Snowpark, Dataform, SQLMesh |
| **Orchestration** | Airflow, Prefect, Dagster, dbt Cloud, Azure Data Factory |
| **Streaming** | Kafka, Flink, Kinesis, Spark Streaming, Pub/Sub |
| **Quality** | Great Expectations, dbt Tests, Soda, Monte Carlo, Elementary |
| **Catalog** | Atlan, DataHub, OpenMetadata, dbt Docs, Alation |
| **BI** | Tableau, Looker, Power BI, Metabase, Preset, Lightdash |
| **Version Control** | Git, GitHub, GitLab, Bitbucket |
| **IaC** | Terraform, Pulumi, CloudFormation |
| **CI/CD** | GitHub Actions, GitLab CI, CircleCI, Jenkins |
| **Containers** | Docker, Kubernetes, SPCS |
| **Languages** | SQL, Python, Scala, Java |

### 25.2 The "Modern Data Stack" (Typical Combo)

```
Fivetran (ingest) + Snowflake (warehouse) + dbt (transform) + Airflow (orchestrate) + Looker (BI)
```

### 25.3 Snowflake Ecosystem (Relevant to This Project)

| Component | Purpose |
|---|---|
| **Snowflake** | Cloud data warehouse |
| **Snowpark** | DataFrames + UDFs in Python/Java/Scala pushed to Snowflake |
| **Snowpipe** | Continuous, serverless data ingestion |
| **Streams** | CDC — track changes to tables |
| **Tasks** | Scheduled SQL execution (lightweight orchestration) |
| **Cortex** | LLM inference inside Snowflake |
| **SPCS** | Container services inside Snowflake |
| **Dynamic Tables** | Declarative pipelines — Snowflake manages refresh automatically |
| **Hybrid Tables** | OLTP + OLAP in one — for low-latency upserts |
| **Time Travel** | Query historical data up to 90 days back |

---

## 26. Glossary

| Term | Definition |
|---|---|
| **ACID** | Atomicity, Consistency, Isolation, Durability — transaction guarantees |
| **Backfill** | Re-processing historical data through a pipeline |
| **CDC** | Change Data Capture — tracking row-level changes |
| **CTE** | Common Table Expression — `WITH` clause in SQL |
| **DAG** | Directed Acyclic Graph — task dependency graph |
| **DDL** | Data Definition Language — CREATE, ALTER, DROP |
| **DML** | Data Manipulation Language — INSERT, UPDATE, DELETE, MERGE |
| **ELT** | Extract, Load, Transform |
| **ETL** | Extract, Transform, Load |
| **Fact table** | Table containing measurable events |
| **Dimension table** | Table containing descriptive attributes |
| **Grain** | The level of detail a table row represents |
| **Idempotent** | Operation that produces same result when run multiple times |
| **Lakehouse** | Architecture combining data lake and warehouse capabilities |
| **Lineage** | The path data takes from source to consumption |
| **Materialization** | How a model is persisted (table, view, incremental) |
| **Medallion** | Bronze → Silver → Gold layered data architecture |
| **MERGE** | SQL statement that combines INSERT, UPDATE, DELETE (upsert) |
| **Micro-partition** | Snowflake's internal data organization unit (~16MB compressed) |
| **OLAP** | Online Analytical Processing — optimized for reads/aggregations |
| **OLTP** | Online Transaction Processing — optimized for writes/transactions |
| **Partition pruning** | Skipping irrelevant partitions during query execution |
| **SCD** | Slowly Changing Dimension — strategy for tracking dimension history |
| **Schema-on-read** | Schema defined at query time |
| **Schema-on-write** | Schema enforced at load time |
| **Semantic layer** | Business-meaning abstraction on top of raw tables |
| **Sink** | Destination where pipeline outputs data |
| **Source** | Origin of data in a pipeline |
| **Surrogate key** | System-generated unique identifier |
| **Time travel** | Querying data as it existed at a past point in time |
| **Virtual warehouse** | Snowflake compute cluster |
| **WAL** | Write-Ahead Log — database transaction journal |

---

## Next Steps / Topics to Explore

This guide covers the foundational topics. Future sessions can deep-dive into:

- [ ] **Snowflake internals** — micro-partitions, query compilation, caching layers
- [ ] **dbt advanced** — packages, custom materializations, hooks, exposures, metrics
- [ ] **Airflow advanced** — custom operators, dynamic DAGs, TaskFlow API, KubernetesPodOperator
- [ ] **Kafka deep dive** — partitioning strategies, consumer groups, exactly-once, schema registry
- [ ] **Data contracts** — API-style contracts between producers and consumers
- [ ] **Cost optimization** — Snowflake credit management, warehouse scheduling, query tagging
- [ ] **MLOps for data** — feature stores, training pipelines, model registries
- [ ] **DataOps** — applying DevOps practices to data (observability, incident response, SLOs)
- [ ] **Reverse ETL** — pushing warehouse data back to operational tools (Census, Hightouch)
- [ ] **Real-time analytics** — materialized views, streaming dashboards, event sourcing
- [ ] **Data privacy engineering** — tokenization, anonymization, differential privacy
- [ ] **Graph databases** — Neo4j, knowledge graphs for lineage and relationships
- [ ] **SQLMesh** — dbt alternative with built-in virtual environments and plan/apply workflow

---

> **Session Note:** This is a living document. Each session will add depth, examples, and hands-on exercises to specific sections. Flag any topic you want to explore further.
