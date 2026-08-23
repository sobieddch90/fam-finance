# Fam-Finance — Architecture

**Version:** 1.1  
**Status:** Defined  
**Last updated:** 2026-08-23

---

## Purpose

This document defines the technical architecture of Fam-Finance.

It describes:

- Architecture principles.
- System components.
- Data flow.
- Medallion layers.
- Technology responsibilities.
- Processing boundaries.
- Reprocessing and recovery principles.

The architecture implements the requirements defined in:

```text
business_requirements.md
        ↓
functional_requirements.md
        ↓
architecture.md
        ↓
data_model.md
```

---

## Architecture Principles

Fam-Finance follows these principles:

1. **Local-first** — Financial data remains under the user's control.
2. **Simple by design** — Avoid infrastructure that does not provide immediate value.
3. **Deterministic processing** — The same input and rules should produce the same result.
4. **Reproducibility** — Processing can be repeated without creating duplicates.
5. **Traceability** — Analytical data can be traced to its source.
6. **Separation of concerns** — Ingestion, transformation, and analytics remain distinct.
7. **Traditional Medallion architecture** — Data progresses through Raw, Bronze, Silver, and Gold.
8. **Rule-based classification** — Categorization is deterministic and configurable.
9. **Reprocess instead of override** — Pending transactions are resolved through rules and reprocessing.
10. **Incremental complexity** — New capabilities are introduced only when justified by requirements.

---

## High-Level Architecture

Fam-Finance follows a traditional four-layer Medallion architecture:

```text
Raw
 ↓
Bronze
 ↓
Silver
 ↓
Gold
 ↓
BI
```

The implementation maps the Medallion layers to the dbt project structure:

| Architecture | dbt implementation |
|---|---|
| Raw | Source data |
| Bronze | Staging |
| Silver | Intermediate |
| Gold | Marts |

`Sources` represents the technical input boundary for dbt and is not considered an additional Medallion layer.

```mermaid
flowchart LR
    SOURCES[Financial Sources] --> PYTHON[Python Ingestion]
    PYTHON --> RAW[Raw Files]

    RAW --> SOURCE[dbt Sources]

    SOURCE --> STG[Staging]
    STG --> INT[Intermediate]
    INT --> MARTS[Marts]

    MARTS --> BI[Analytics / BI]
```

---

## Technology Stack

| Area | Technology | Responsibility |
|---|---|---|
| Language | Python | Ingestion and pipeline orchestration |
| Transformation Framework | dbt Core | SQL transformations, testing, documentation, and lineage |
| Analytical Database | DuckDB | Local analytical storage and SQL execution |
| Raw Storage | Local filesystem | Original financial source files |
| Version Control | Git | Source code, configuration, tests, and documentation |
| Documentation | Markdown | Project documentation |
| Analytics | BI tool | Visualization and financial analysis |
| Environment | Python virtual environment | Dependency isolation |

The main technical responsibilities are:

**Python**

```text
Ingestion
Pipeline orchestration
Operational processing
```

**DuckDB**

```text
Local analytical storage
SQL execution
```

**dbt**

```text
Transformation
Data testing
Documentation
Lineage
```

---

## Data Architecture

The data architecture follows:

```text
Raw → Bronze → Silver → Gold
```

The physical implementation is:

```text
data/raw/
    │
    │ Python
    ▼
DuckDB Source Data
    │
    │ dbt
    ▼
staging
    │
    ▼
intermediate
    │
    ▼
marts
```

### Raw

The Raw layer contains the original financial source files.

Examples:

```text
CSV exports
Excel exports
Downloaded financial reports
```

Raw data must:

- Preserve the original source.
- Remain immutable.
- Maintain source file traceability.
- Be re-processable.
- Remain outside Git.

Raw data is stored in:

```text
data/raw/
```

No business transformations are applied to Raw data.

### Bronze — Staging

Bronze represents source data in a structured and queryable form.

Typical responsibilities include:

```text
Source ingestion
Basic structural normalization
Source identification
Technical metadata
```

Bronze data remains close to the original source structure.

In dbt, Bronze is represented primarily by **Staging models**.

### Silver — Intermediate

Silver contains standardized and trusted financial data.

Typical responsibilities include:

```text
Standardization
Normalization
Deduplication
Transaction classification
Business enrichment
```

Silver transformations are implemented primarily using dbt.

In dbt, Silver is represented primarily by **Intermediate models**.

### Gold — Marts

Gold contains business-ready analytical datasets.

Gold datasets are designed for:

```text
Financial analysis
Reporting
BI consumption
```

They should be:

- Business-oriented.
- Stable.
- Easy to query.
- Independent from source-specific formats.

In dbt, Gold is represented by **Mart models**.

The BI layer consumes Gold datasets rather than Raw, Bronze, or Silver data.

---

## Processing Architecture

### Ingestion

Python is responsible for the ingestion process:

```mermaid
flowchart TD
    FILE[Financial File]
        --> DISCOVER[Discover]
        --> VALIDATE[Validate]
        --> RAW[Store in Raw]
        --> LOAD[Load Source Data]
```

The ingestion process preserves the original file while making its contents available for downstream dbt transformations.

Python is responsible for:

```text
File discovery
Source validation
File parsing
Raw file management
Source data loading
Pipeline orchestration
Operational error handling
```

Python should not duplicate transformation logic that belongs in dbt.

### Transformation

dbt transforms source data through the Medallion layers:

```mermaid
flowchart LR
    SOURCE[dbt Sources]
        --> STG[Staging]

    STG
        --> INT[Intermediate]

    INT
        --> MARTS[Marts]
```

The transformation responsibilities are:

```text
Staging
    ↓
Source standardization

Intermediate
    ↓
Business transformations

Marts
    ↓
Analytical datasets
```

DuckDB executes the SQL transformations generated by dbt.

### dbt Sources

dbt Sources represent the input data made available to dbt by the ingestion process.

They provide:

- Explicit source definitions.
- Source-level documentation.
- Source-level testing.
- Dependency tracking.
- Data lineage.

Sources are an implementation boundary rather than a Medallion layer.

### Classification

Transaction classification is rule-based and deterministic.

```text
Transaction
    ↓
Classification Rules
    ↓
Business Attributes
    ↓
Analytical Dataset
```

Classification rules are maintained separately from transaction data.

The architecture intentionally avoids machine-learning-based classification and transaction-specific manual overrides.

Unclassified transactions remain available for analysis and can be resolved through rule improvements and reprocessing.

### Reprocessing

Reprocessing is an explicit pipeline operation:

```text
Pending Data
     ↓
Current Rules
     ↓
dbt Transformation
     ↓
Updated Classification
     ↓
Updated Analytical Data
```

Reprocessing must be deterministic and must not create duplicate financial events.

Changes to classification rules should affect derived attributes without changing the identity of the underlying transaction.

---

## Data Quality & Reliability

### Idempotency

Pipeline operations must be idempotent.

Repeated execution with the same input and rules should not create:

```text
Duplicate transactions
Duplicate source records
Duplicate analytical results
```

The desired behavior is:

```text
Same Input
   +
Same Rules
   ↓
Same Result
```

Both ingestion and transformation processes must respect this principle.

### Data Lineage

Data lineage must be preserved from source files through analytical datasets.

```mermaid
flowchart LR
    RAW[Raw File]
        --> SOURCE[Source Data]
        --> STG[Staging]
        --> INT[Intermediate]
        --> MART[Marts]
```

Lineage is supported through:

```text
Source metadata
Transaction identifiers
dbt model dependencies
dbt documentation
```

This allows analytical data to be traced back to its source.

### Testing

Testing covers the main pipeline components:

```text
Python Unit Tests
        ↓
dbt Data Tests
        ↓
Transformation Tests
        ↓
End-to-End Pipeline Tests
```

Important scenarios include:

- Duplicate source files.
- Overlapping exports.
- Invalid source data.
- Unclassified transactions.
- Rule changes.
- Reprocessing.
- Income and expense separation.
- Transfer handling.
- Budget calculations.
- Transaction identity preservation.

Python tests focus primarily on ingestion and operational behavior.

dbt tests focus primarily on data quality and transformation assumptions.

### Error Handling

The pipeline distinguishes between:

**Data Error**

The source data is invalid or malformed.

**Processing Error**

The pipeline cannot complete a technical operation.

**Classification Gap**

The transaction is valid but cannot currently be classified.

Classification gaps should not cause the entire pipeline to fail.

Technical errors should be logged and surfaced appropriately.

### Observability

The initial implementation uses lightweight pipeline logging.

At minimum, an execution should make it possible to determine:

```text
Files discovered
Files processed
Records loaded
Records classified
Records pending
dbt models executed
dbt tests executed
Errors
Execution duration
```

A dedicated observability platform is not required for the current scope.

---

## Analytics Architecture

The BI layer consumes Gold / Mart datasets.

```mermaid
flowchart LR
    MARTS[dbt Marts] --> BI[BI / Dashboard]
```

The BI layer is responsible primarily for:

```text
Visualization
Filtering
Exploration
Presentation
```

Core financial business logic belongs in the transformation layer rather than the BI tool.

---

## DuckDB Architecture

DuckDB provides local analytical storage and SQL execution.

The database stores the structured data produced and consumed by the pipeline.

Conceptually:

```text
DuckDB
   │
   ├── Source Data
   ├── Staging
   ├── Intermediate
   └── Marts
```

Raw source files remain in the local filesystem rather than being maintained as a Raw schema in DuckDB.

DuckDB is appropriate for the current scope because:

- The workload is analytical.
- Data volume is expected to remain manageable.
- Local execution is desirable.
- SQL is useful for transformations and validation.
- Distributed processing is unnecessary at this stage.

---

## Configuration

Configuration is separated from application logic.

Examples include:

```text
Sources
Accounts
Categories
Expense Types
Family Members
Classification Rules
Pipeline settings
```

Environment-specific configuration should not be hard-coded into processing logic.

Secrets must never be committed to Git.

---

## Security & Version Control

Financial data is sensitive.

The architecture therefore follows:

- Local-first storage.
- No unnecessary external transmission.
- Secrets stored outside source code.
- `.env` files excluded from Git.
- Raw financial files excluded from Git.
- Local analytical database files excluded from Git.
- Personal financial data excluded from the repository.

Git manages:

```text
Python source code
dbt SQL models
dbt configuration
dbt tests
Macros
Configuration templates
Documentation
```

Git must not contain:

```text
Raw financial files
DuckDB database files
Secrets
Personal credentials
Personal financial data
```

---

## Recovery & Rebuild

The pipeline must support rebuilding downstream data from preserved Raw files.

```text
Raw
 ↓
Source Data
 ↓
Staging
 ↓
Intermediate
 ↓
Marts
```

Python is responsible for preparing the source data.

dbt is responsible for rebuilding the transformation layers.

A controlled full rebuild must be possible without requiring the original financial files to be downloaded again.

---

## Project Boundaries

The current architecture intentionally excludes:

```text
Cloud-native data platform
Distributed processing
Spark / PySpark
Real-time streaming
ML-based categorization
External production database
Multi-user application backend
Complex workflow orchestration
Manual transaction overrides
```

These capabilities may be introduced later if requirements justify them.

---

## Architecture Decisions

| Decision | Choice |
|---|---|
| Architecture pattern | Traditional Medallion |
| Medallion layers | Raw → Bronze → Silver → Gold |
| Raw storage | Local filesystem |
| Bronze implementation | dbt Staging |
| Silver implementation | dbt Intermediate |
| Gold implementation | dbt Marts |
| Ingestion | Python |
| Transformation framework | dbt Core |
| Analytical database | DuckDB |
| SQL execution | DuckDB |
| Classification | Deterministic rules |
| ML classification | Not used |
| Transaction overrides | Not used |
| Pending resolution | Improve rules + reprocess |
| BI access | Gold / Marts |
| Distributed processing | Not required |
| Source of truth | Raw financial data + controlled rules |

---

## Component Responsibilities

| Component | Primary Responsibility |
|---|---|
| Raw Files | Preserve original source data |
| Python | Ingestion and orchestration |
| dbt Sources | Define and document transformation inputs |
| DuckDB | Local analytical storage and SQL execution |
| dbt Staging | Bronze transformations |
| dbt Intermediate | Silver transformations |
| dbt Marts | Gold analytical datasets |
| BI | Visualization and exploration |
| Git | Version control |

The intended separation is:

```text
                Python
                   │
                   ▼
              Raw Files
                   │
                   ▼
            dbt Sources
                   │
                   ▼
              Staging
              (Bronze)
                   │
                   ▼
            Intermediate
              (Silver)
                   │
                   ▼
               Marts
               (Gold)
                   │
                   ▼
                  BI
```

---

## Summary

Fam-Finance follows a local, SQL-driven Medallion architecture:

```text
Financial Sources
        ↓
Python Ingestion
        ↓
Raw Files
        ↓
dbt Sources
        ↓
Staging
   (Bronze)
        ↓
Intermediate
   (Silver)
        ↓
Marts
   (Gold)
        ↓
BI
```

The architecture is:

```text
Local
Deterministic
Reproducible
Traceable
Rule-based
Medallion-oriented
SQL-driven
Intentionally simple
```

while remaining open for future evolution.