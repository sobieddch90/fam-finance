# Fam-Finance — Architecture

**Version:** 1.0
**Status:** Defined
**Last updated:** 2026-08-23

---

# 1. Purpose

This document defines the technical architecture of Fam-Finance.

It describes:

- System components.
- Data flow.
- Processing layers.
- Technology choices.
- Responsibilities of each component.
- Transaction processing and categorization flow.
- Reprocessing strategy.
- Data storage and access boundaries.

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

# 2. Architecture Principles

Fam-Finance follows these principles:

1. **Local-first** — Financial data remains under the user's control.
2. **Simple by design** — Avoid infrastructure that does not provide immediate value.
3. **Deterministic processing** — The same input and rules should produce the same result.
4. **Reproducibility** — Processing can be repeated without creating duplicates.
5. **Traceability** — Every analytical transaction can be traced to its source.
6. **Separation of concerns** — Ingestion, transformation, classification, and analytics remain distinct.
7. **Traditional Medallion architecture** — Data progresses through Raw, Staging, Intermediate, and Marts.
8. **Rule-based classification** — Categorization is deterministic and configurable.
9. **Reprocess instead of override** — Pending transactions are resolved by improving rules and reprocessing them.
10. **Incremental complexity** — Future capabilities are added only when justified by requirements.

---

# 3. High-Level Architecture

```mermaid
flowchart LR
    SOURCES[Financial Sources] --> PYTHON[Python Ingestion]
    PYTHON --> RAW[Raw]

    RAW --> DUCKDB[DuckDB]

    DBT[dbt Core] --> STG[Staging]
    DBT --> INT[Intermediate]
    DBT --> MARTS[Marts]

    DUCKDB --> STG
    STG --> INT
    INT --> MARTS

    RULES[Classification Rules] --> DBT
    REF[Reference Data] --> DBT

    MARTS --> BI[Analytics / BI]
```

The architecture is pipeline-oriented:

```text
Financial Sources
        ↓
     Python
        ↓
       Raw
        ↓
     DuckDB
        ↓
      dbt
        ↓
    Staging
        ↓
  Intermediate
        ↓
     Marts
        ↓
       BI
```

Python, dbt, and DuckDB have deliberately different responsibilities.

---

# 4. Technology Stack

| Area | Technology | Responsibility |
|---|---|---|
| Language | Python | Ingestion, file handling, pipeline orchestration |
| Transformation Framework | dbt Core | SQL transformations, dependencies, testing, and documentation |
| Analytical Database | DuckDB | Local analytical storage and SQL execution |
| Raw Storage | Local filesystem | Immutable source files |
| Version Control | Git | Source code, SQL, configuration, tests, and documentation |
| Documentation | Markdown | Project documentation |
| Analytics | BI tool | Visualization and financial analysis |
| Environment | Python virtual environment | Dependency isolation |

The architecture combines three main technical components:

### Python

Responsible for:

```text
File discovery
File parsing
Source ingestion
Raw data management
Pipeline orchestration
Operational tasks
```

### dbt

Responsible for:

```text
SQL transformations
Model dependencies
Business transformations
Data tests
Transformation documentation
Model lineage
```

### DuckDB

Responsible for:

```text
Local analytical storage
SQL execution
dbt model execution
Analytical queries
```

The relationship is:

```text
Python
   │
   │ ingestion / orchestration
   ▼
Raw
   │
   ▼
DuckDB
   │
   │ dbt transformations
   ▼
Staging
   │
   ▼
Intermediate
   │
   ▼
Marts
   │
   ▼
BI
```

dbt does not replace Python or DuckDB.

- Python is the ingestion and orchestration layer.
- dbt is the transformation layer.
- DuckDB is the analytical execution and storage engine.

---

# 5. Storage Architecture

The project separates Raw files from processed analytical data.

```text
fam-finance/
│
├── data/
│   └── raw/
│
├── db/
│   └── fam_finance.duckdb
│
├── src/
│   └── ...
│
├── dbt/
│   ├── models/
│   ├── tests/
│   ├── macros/
│   └── ...
│
├── tests/
│   └── ...
│
└── docs/
    └── ...
```

The exact directory structure may evolve, but the separation between source data, transformation logic, and analytical storage must remain.

---

# 6. Medallion Architecture

Fam-Finance uses a traditional Medallion-style architecture adapted to a local analytical pipeline.

```text
┌──────────────────────────────────────┐
│ RAW                                  │
│ Original financial source files      │
└──────────────────┬───────────────────┘
                   ↓
┌──────────────────────────────────────┐
│ STAGING                              │
│ Standardized source transactions     │
└──────────────────┬───────────────────┘
                   ↓
┌──────────────────────────────────────┐
│ INTERMEDIATE                         │
│ Business transformations             │
│ Deduplication + classification       │
└──────────────────┬───────────────────┘
                   ↓
┌──────────────────────────────────────┐
│ MARTS                                │
│ Analytical business-ready datasets   │
└──────────────────────────────────────┘
```

The layers are sequential.

dbt is responsible for transformations from Staging through Marts.

---

# 7. Raw Layer

## Responsibility

The Raw layer stores original source data without business transformations.

Examples:

```text
CSV exports
Excel exports
Downloaded financial reports
```

## Rules

Raw data must:

- Preserve the original source.
- Remain immutable.
- Maintain source file traceability.
- Be re-processable.

No categorization or business rules are applied in Raw.

Raw files are managed by Python and stored outside the analytical transformation models.

---

# 8. Staging Layer

## Responsibility

Staging converts heterogeneous source structures into a common transaction structure.

Typical operations include:

```text
Source-specific columns
        ↓
Standardized columns
        ↓
Normalized data types
        ↓
Canonical transaction structure
```

Examples:

- Date normalization.
- Amount normalization.
- Currency normalization.
- Column naming.
- Source/account attribution.
- Source file lineage.

Staging transformations are implemented primarily as dbt models.

Staging does not determine the final business Category or Expense Type.

---

# 9. Intermediate Layer

The Intermediate layer contains the core business transformations.

Responsibilities include:

- Transaction identity.
- Deduplication.
- Transaction normalization.
- Financial type classification.
- Category assignment.
- Expense Type assignment.
- Family Member assignment.
- Review status.
- Business enrichment.

Conceptually:

```text
Staging
   ↓
Normalize
   ↓
Deduplicate
   ↓
Classify
   ↓
Intermediate Transaction
```

These transformations are implemented primarily using dbt models.

This is the main business-logic layer of the data pipeline.

---

# 10. Marts Layer

Marts expose data in structures optimized for analysis.

Main datasets:

```text
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

Marts should be:

- Business-oriented.
- Easy to query.
- Stable for BI consumption.
- Independent from source-specific formats.

Marts are implemented using dbt models.

The BI layer should consume Marts rather than Raw or Staging data.

---

# 11. Ingestion Architecture

Python is responsible for discovering and loading financial source files.

```mermaid
flowchart TD
    FILE[Financial Export] --> DISCOVER[Discover File]
    DISCOVER --> VALIDATE[Validate Source]
    VALIDATE --> COPY[Store in Raw]
    COPY --> REGISTER[Register Processing Metadata]
```

Ingestion must not modify the original financial content.

The ingestion layer prepares source data for downstream dbt processing.

---

# 12. Transformation Architecture

After ingestion, dbt transforms the data stored in DuckDB.

```mermaid
flowchart LR
    RAW[Raw Data] --> STG[dbt Staging Models]
    STG --> INT[dbt Intermediate Models]
    INT --> MART[dbt Mart Models]
```

The transformation flow is:

```text
Raw
 ↓
dbt Staging
 ↓
dbt Intermediate
 ↓
dbt Marts
```

dbt manages:

- Model dependencies.
- Transformation SQL.
- Data tests.
- Documentation.
- Model lineage.

DuckDB executes the resulting SQL transformations.

---

# 13. Transaction Processing Pipeline

The complete transaction pipeline is:

```mermaid
flowchart TD
    RAW[Raw Source File]
        --> STG[dbt Staging]

    STG --> NORMALIZE[Normalize]
    NORMALIZE --> DEDUP[Deduplicate]
    DEDUP --> CLASSIFY[Apply Classification Rules]

    CLASSIFY --> RESULT{Classified?}

    RESULT -->|Yes| FINAL[Classified Transaction]
    RESULT -->|No| REVIEW[Other Expenses / Needs Review]

    FINAL --> MART[mart_expenses]
    REVIEW --> MART
```

The transaction remains available for analysis even when classification is incomplete.

---

# 14. Deduplication

Financial exports may overlap.

For example:

```text
January export
January–February export
February export
```

may contain the same transactions.

The Intermediate layer must therefore identify the same logical transaction across repeated source records.

The key principle is:

> Reprocessing or importing overlapping files must not create duplicate logical transactions.

The strongest available source identifier should be preferred.

When no reliable source identifier exists, a deterministic transaction fingerprint may be derived from relevant source attributes.

The exact fingerprint implementation belongs to the transformation layer.

---

# 15. Classification Architecture

Classification is rule-based and deterministic.

```text
Transaction
    ↓
Categorization Rules
    ↓
Category
Expense Type
Family Member
    ↓
Review Status
```

Rules may evaluate fields such as:

```text
description
normalized_description
amount
source
account
transaction type
```

Rules are configuration rather than hard-coded business logic whenever practical.

Classification transformations are implemented in dbt.

---

# 16. Classification Configuration

Reference and rule data are maintained separately from transactions.

```text
Reference Data
──────────────
Categories
Expense Types
Family Members
Sources
Accounts

Classification
──────────────
Categorization Rules
Category Defaults
```

This allows classification behavior to change without modifying the transaction structure.

The dbt models consume these configuration datasets when building classified transactions.

---

# 17. Pending Transaction Strategy

Transactions that cannot be classified are assigned:

```text
Category = Other Expenses
Review Status = Needs Review
```

The architecture intentionally does **not** include a manual override subsystem.

The resolution workflow is:

```mermaid
flowchart LR
    PENDING[Pending Transactions]
        --> REVIEW[Review Patterns]
        --> RULES[Improve / Add Rules]
        --> REPROCESS[Reprocess Pending]
        --> CLASSIFIED[Classified Transactions]
```

The rule system remains the source of truth.

No transaction-specific classification override is stored.

---

# 18. Reprocessing Architecture

Reprocessing is an explicit pipeline operation.

```text
Pending Transactions
        ↓
Load current rules
        ↓
Apply rules
        ↓
Update classification
        ↓
Update review status
        ↓
Rebuild affected models
        ↓
Publish updated Marts
```

Reprocessing must preserve:

- `transaction_id`
- Transaction date.
- Amount.
- Source.
- Account.
- Source lineage.

Only derived business attributes should change.

The same transaction must not be inserted as a new financial event.

---

# 19. Incremental Processing

The pipeline should avoid unnecessary full historical processing where practical.

Normal processing should focus on:

```text
New source files
        +
Pending transactions requiring reclassification
```

rather than blindly rebuilding every historical record on every execution.

dbt incremental models may be introduced where they provide clear value.

A full rebuild must remain possible for:

- Development.
- Recovery.
- Controlled model changes.
- Data correction.
- Reproducibility.

The exact use of incremental materializations is an implementation decision and should not compromise correctness.

---

# 20. Idempotency

Pipeline operations should be idempotent.

Running the same operation multiple times should not create:

```text
duplicate transactions
duplicate source records
duplicate analytical results
```

The desired behavior is:

```text
Same Input
   +
Same Rules
   ↓
Same Result
```

dbt model execution and Python ingestion must both respect this principle.

---

# 21. Data Lineage

Lineage must be preserved throughout the pipeline.

```mermaid
flowchart LR
    FILE[Raw File]
        --> STG[dbt Staging]
        --> INT[dbt Intermediate]
        --> MART[dbt Mart]
```

Minimum transaction lineage should include:

```text
transaction_id
source_transaction_id
source_id
account_id
source_file
```

dbt provides model-level lineage while transaction-level lineage is preserved through the data model.

This allows an analytical result to be traced back to the original source.

---

# 22. Income Architecture

Income is processed independently from expense classification.

```text
Income Source
      ↓
Raw
      ↓
Staging
      ↓
Intermediate
      ↓
mart_income
```

Income does not require:

```text
Category
Expense Type
```

This prevents income from being incorrectly incorporated into expense categorization.

---

# 23. Transfer Architecture

Transfers are represented using:

```text
financial_type = TRANSFER
```

They must be excluded from:

```text
Income totals
Expense totals
Available Funds calculations
```

The initial architecture does not require complex automatic transfer matching.

Future transfer matching can be introduced if supported by a new requirement.

---

# 24. Budget Architecture

Budget data is independent from actual transactions.

```text
Budget Configuration
        ↓
dbt Models
        ↓
mart_budget
        ↓
Budget vs Actual
```

Actual spending is derived from classified expense transactions.

```text
Expenses
   ↓
Actual
   ↓
Compare with Budget
```

Budget configuration does not modify historical transactions.

---

# 25. Monthly Financial Model

The monthly analytical model combines:

```text
mart_income
mart_expenses
mart_budget
```

to produce:

```text
mart_monthly_financials
```

Core calculations:

```text
Available Funds
    = Income - Expenses

Variance
    = Actual - Budget

Remaining Budget
    = Budget - Actual
```

Transfers do not participate in these calculations.

These calculations belong in the analytical transformation layer rather than the BI tool.

---

# 26. Analytics Architecture

The BI layer consumes analytical Marts.

```mermaid
flowchart LR
    EXP[mart_expenses] --> BI[BI / Dashboard]
    INC[mart_income] --> BI
    BUD[mart_budget] --> BI
    MONTH[mart_monthly_financials] --> BI
```

The BI layer should not contain core financial business logic.

Business calculations belong in dbt models and Marts.

The BI layer is responsible primarily for:

```text
Visualization
Filtering
Exploration
Presentation
```

---

# 27. DuckDB Architecture

DuckDB provides the local analytical storage and execution layer.

```text
Python Pipeline
       │
       ▼
    Raw Files
       │
       ▼
     DuckDB
       │
       │ dbt Core
       ▼
   ┌───────────┐
   │  Staging  │
   └─────┬─────┘
         ↓
   ┌───────────┐
   │Intermediate│
   └─────┬─────┘
         ↓
   ┌───────────┐
   │   Marts   │
   └─────┬─────┘
         ↓
        BI
```

DuckDB is appropriate for the current scope because:

- The workload is analytical.
- Data volume is expected to remain manageable.
- Local execution is desirable.
- SQL is useful for transformations and validation.
- A distributed database is unnecessary at this stage.

---

# 28. Python Responsibilities

Python is the main ingestion and orchestration layer.

Responsibilities include:

```text
File discovery
Source validation
File parsing
Raw data ingestion
Pipeline orchestration
Execution of dbt
Operational logging
Error handling
```

Python should not duplicate transformation logic that belongs in dbt.

Where a transformation is naturally expressed as SQL, it should generally be implemented in dbt.

---

# 29. dbt Responsibilities

dbt is the main transformation framework.

Responsibilities include:

```text
Staging models
Intermediate models
Mart models
Model dependencies
Business transformations
Classification logic
Data tests
Documentation
Lineage
```

dbt should contain the transformations that define how source data becomes business-ready financial data.

The dbt project should remain independent of the ingestion mechanism where practical.

---

# 30. dbt Project Structure

The initial structure may follow:

```text
dbt/
│
├── models/
│   ├── staging/
│   ├── intermediate/
│   └── marts/
│
├── tests/
│
├── macros/
│
├── seeds/
│
└── dbt_project.yml
```

Reference data that is stable and configuration-oriented may be managed through dbt seeds or equivalent controlled datasets.

The exact implementation may evolve without changing the architectural responsibilities.

---

# 31. Configuration

Configuration should be separated from application logic.

Examples:

```text
Sources
Accounts
Categories
Expense Types
Family Members
Categorization Rules
Pipeline settings
```

Environment-specific configuration should not be hard-coded into processing logic.

Secrets must never be committed to Git.

---

# 32. Project Boundaries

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

These technologies or capabilities may be introduced later if requirements justify them.

---

# 33. Testing Architecture

Testing should cover the pipeline at multiple levels.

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
- Pending transaction reprocessing.
- Income/expense separation.
- Transfer exclusion.
- Budget calculations.
- Transaction identity preservation.

dbt tests should validate data contracts and transformation assumptions.

Python tests should focus on ingestion, orchestration, and operational behavior.

---

# 34. Error Handling

The pipeline should distinguish between:

```text
Data Error
Processing Error
Classification Gap
```

### Data Error

The source data is invalid or malformed.

### Processing Error

The pipeline cannot complete a technical operation.

### Classification Gap

The transaction is valid but no rule can classify it.

Classification gaps should not cause the entire pipeline to fail.

They should produce:

```text
Other Expenses
Needs Review
```

Technical errors should be logged and surfaced appropriately.

---

# 35. Observability

The initial implementation should provide lightweight pipeline logging.

At minimum, each execution should make it possible to determine:

```text
Files discovered
Files processed
Records read
Records inserted
Transactions ignored as duplicates
Transactions classified
Transactions pending
dbt models executed
dbt tests executed
Errors
Execution duration
```

A sophisticated observability platform is not required for the current scope.

---

# 36. Security and Privacy

Financial data is sensitive.

The architecture therefore follows:

- Local-first storage.
- No unnecessary external transmission.
- Secrets stored outside source code.
- `.env` files excluded from Git.
- Raw financial files excluded from Git.
- Controlled access to analytical data.

The repository should contain configuration templates rather than secrets or personal financial data.

---

# 37. Version Control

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
DuckDB production data
Secrets
Personal credentials
```

---

# 38. Recovery and Rebuild

Because Raw data is preserved, downstream layers should be rebuildable.

Conceptually:

```text
Raw
 ↓
Rebuild Staging
 ↓
Rebuild Intermediate
 ↓
Rebuild Marts
```

The rebuild is performed through the dbt project.

Python remains responsible for preparing the source environment and orchestrating the execution.

A controlled full rebuild should therefore be possible without requiring the original source files to be downloaded again.

---

# 39. Architecture Decisions

The current architecture makes the following decisions explicit:

| Decision | Choice |
|---|---|
| Architecture pattern | Traditional Medallion |
| Raw storage | Local files |
| Ingestion | Python |
| Transformation framework | dbt Core |
| Analytical database | DuckDB |
| SQL execution | DuckDB |
| Classification | Deterministic rules |
| ML classification | Not used |
| Transaction overrides | Not used |
| Pending resolution | Improve rules + reprocess |
| Analytical layer | Marts |
| BI access | Marts |
| Distributed processing | Not required |
| Source of truth | Raw financial data + controlled rules |

---

# 40. Component Responsibilities

The architecture can be summarized by responsibility:

| Component | Primary Responsibility |
|---|---|
| Raw Files | Preserve source data |
| Python | Ingestion and orchestration |
| DuckDB | Local analytical storage and execution |
| dbt | Transformation and data quality |
| Reference Data | Controlled business configuration |
| Marts | Business-ready analytical datasets |
| BI | Visualization and exploration |
| Git | Version control |

The intended separation is:

```text
Python
  │
  ├── Ingest
  ├── Validate
  └── Orchestrate
          │
          ▼
       DuckDB
          │
          ▼
        dbt
  ┌───────┼────────┐
  ↓       ↓        ↓
Staging Intermediate Marts
                    │
                    ▼
                   BI
```

---

# 41. Architecture Summary

The complete system can be summarized as:

```mermaid
flowchart TD
    SOURCES[Financial Sources]
        --> PYTHON[Python Ingestion]

    PYTHON
        --> RAW[Raw Files]

    RAW
        --> DUCKDB[DuckDB]

    DUCKDB
        --> STG[dbt Staging]

    STG
        --> INT[dbt Intermediate]

    RULES[Classification Rules]
        --> INT

    REF[Reference Data]
        --> INT

    INT
        --> EXP[mart_expenses]

    INCOME[Income]
        --> INC[mart_income]

    BUDGET[Budget]
        --> BUD[mart_budget]

    EXP --> MONTH[mart_monthly_financials]
    INC --> MONTH
    BUD --> MONTH

    EXP --> BI[BI / Dashboard]
    INC --> BI
    BUD --> BI
    MONTH --> BI

    INT --> REVIEW[Needs Review]
    REVIEW --> RULES
```

The architectural principle is:

```text
Source
  ↓
Python Ingestion
  ↓
Raw
  ↓
DuckDB
  ↓
dbt
  ↓
Staging
  ↓
Intermediate
  ↓
Marts
  ↓
BI
```

When classification is incomplete:

```text
Needs Review
  ↓
Improve Rules
  ↓
Reprocess Pending
  ↓
dbt
  ↓
Updated Marts
```

Fam-Finance therefore remains:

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

while keeping the architecture open for future evolution.