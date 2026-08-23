# Fam-Finance

Fam-Finance is a local-first personal and family finance data pipeline for consolidating, classifying, and analyzing financial data from multiple sources.

The project is designed around reproducible and deterministic processing while keeping financial data under the user's control.

---

## Architecture

Fam-Finance follows a traditional Medallion architecture:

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

### Main Components

| Component | Responsibility |
|---|---|
| Python | Data ingestion and pipeline orchestration |
| DuckDB | Local analytical storage and SQL execution |
| dbt Core | Data transformations, tests, and lineage |
| Marts | Business-ready analytical datasets |
| BI | Financial analysis and visualization |

---

## Technology Stack

```text
Python
dbt Core
DuckDB
Git
BI
```

---

## Key Features

Fam-Finance supports:

- Financial data ingestion from multiple sources.
- Standardization of heterogeneous source formats.
- Transaction deduplication.
- Rule-based expense classification.
- Independent Category, Expense Type, and Family Member dimensions.
- Identification of transactions requiring review.
- Reprocessing of pending transactions after classification rules are improved.
- Independent income and budget management.
- Transfer exclusion from income and expense calculations.
- Monthly financial analysis.
- Source-level transaction traceability.
- Reproducible and deterministic data processing.

Pending transactions are resolved through:

```text
Needs Review
      ↓
Improve Classification Rules
      ↓
Reprocess
      ↓
Classified Transaction
```

The system does not use transaction-specific manual overrides.

---

## Project Structure

```text
fam-finance/
├── data/
│   └── raw/
│
├── db/
│
├── src/
│   ├── ingestion/
│   └── pipeline/
│
├── dbt/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── seeds/
│   ├── macros/
│   └── tests/
│
├── tests/
│
├── docs/
│   ├── business_requirements.md
│   ├── functional_requirements.md
│   ├── architecture.md
│   └── data_model.md
│
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

---

## Documentation

The project documentation is organized by level of abstraction:

| Document | Purpose |
|---|---|
| `business_requirements.md` | Business goals and requirements |
| `functional_requirements.md` | System capabilities and behavior |
| `architecture.md` | Technical architecture and design decisions |
| `data_model.md` | Data structures and relationships |

Recommended reading order:

```text
Business Requirements
        ↓
Functional Requirements
        ↓
Architecture
        ↓
Data Model
```

---

## Design Principles

Fam-Finance follows these principles:

- **Local-first** — Financial data remains under the user's control.
- **Simple by design** — Technical complexity is introduced only when justified.
- **Deterministic** — The same inputs and rules produce the same results.
- **Idempotent** — Reprocessing data does not create duplicates.
- **Reproducible** — Analytical data can be rebuilt from preserved source data.
- **Traceable** — Transactions remain linked to their original source.
- **Rule-based** — Expense classification is driven by explicit business rules.
- **Separation of concerns** — Ingestion, transformation, classification, and analytics have distinct responsibilities.

---

## Data Privacy

Financial data is sensitive.

The project follows a local-first approach:

- Raw financial files remain local.
- The DuckDB database remains local.
- Secrets are kept outside version control.
- Personal financial data is excluded from Git.
- `.env` files are excluded from Git.

The repository contains source code, configuration templates, tests, and documentation rather than personal financial data.