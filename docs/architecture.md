# Fam-Finance — Architecture

## 1. Overview

Fam-Finance is a local analytical data pipeline designed to consolidate personal and family financial information and transform it into business-ready datasets for Tableau.

The architecture is intentionally simple:

```mermaid
flowchart LR
    A[Input Files] --> B[Python]
    B --> C[DuckDB]
    C --> D[dbt Core]
    D --> E[Staging]
    E --> F[Intermediate]
    F --> G[Marts]
    G --> H[Tableau]
    H --> I[Dashboards]
```

The main responsibilities are:

| Component | Responsibility |
|---|---|
| Input Files | Raw financial and configuration data |
| Python | Ingestion, validation and orchestration |
| DuckDB | Local analytical storage |
| dbt Core | Transformations and analytical modeling |
| Staging | Source standardization |
| Intermediate | Business and classification logic |
| Marts | Business-ready datasets |
| Tableau | Visualization |

---

## 2. Architectural Principles

The architecture follows these principles:

- Local-first execution.
- Personal data remains local.
- Raw source files remain immutable.
- Python handles ingestion rather than complex business logic.
- dbt handles analytical transformations.
- Classification is deterministic and explainable.
- Business-ready data is exposed through marts.
- Tableau consumes curated analytical models.
- Complexity should only be introduced when it provides clear value.

---

## 3. Data Layers

The project follows a layered model:

```mermaid
flowchart TD
    A[Raw / Input] --> B[Staging]
    B --> C[Intermediate]
    C --> D[Marts]

    A -->|Conceptual| A1[Bronze]
    B -->|Equivalent| A1

    C -->|Equivalent| C1[Silver]
    D -->|Equivalent| D1[Gold]
```

The official dbt terminology is:

```text
Staging
Intermediate
Marts
```

Conceptually these correspond to:

| Conceptual Layer | dbt Layer | Purpose |
|---|---|---|
| Raw / Input | Sources / Inputs | Original data |
| Bronze | Staging | Standardized source data |
| Silver | Intermediate | Business transformations |
| Gold | Marts | Analytical outputs |

---

## 4. Input Architecture

The system receives:

```mermaid
flowchart TD
    A[Input Data] --> B[Bank Transactions]
    A --> C[Cash Transactions]
    A --> D[Category Rules]
    A --> E[Family Members]
    A --> F[Budget]
    A --> G[Income]
    A --> H[dim_category Seed]
```

The inputs are divided into:

### Transaction Inputs

- BBVA;
- Revolut;
- cash expenses.

### Protected Configuration

- category rules;
- family members;
- budget;
- income;
- cash transaction data.

### Version-Controlled Reference Data

- `dim_category`.

---

## 5. Python Layer

Python is the ingestion and orchestration layer.

It is responsible for:

- discovering input files;
- reading heterogeneous formats;
- validating input structure;
- performing source-specific parsing;
- applying basic source standardization;
- loading data into DuckDB;
- orchestrating dbt execution.

The expected execution is:

```mermaid
flowchart LR
    A[Discover] --> B[Validate]
    B --> C[Load DuckDB]
    C --> D[Run dbt]
    D --> E[Run Tests]
```

Python should not become the main location for analytical business logic.

---

## 6. DuckDB Layer

DuckDB is the local analytical storage engine and integration point between Python and dbt.

The conceptual flow is:

```mermaid
flowchart LR
    A[Python] --> B[DuckDB]
    B --> C[dbt Core]
```

The database may contain:

- loaded input tables;
- protected configuration data;
- dbt seed tables;
- staging models;
- intermediate models;
- marts.

Expected location:

```text
data/database/fam_finance.duckdb
```

The database file must be excluded from Git.

---

## 7. dbt Layer

dbt Core is responsible for all reusable analytical transformations.

The project follows:

```mermaid
flowchart LR
    A[Staging] --> B[Intermediate] --> C[Marts]
```

### Staging

Staging standardizes heterogeneous sources.

Typical responsibilities:

- rename columns;
- normalize data types;
- standardize source-specific structures;
- preserve source traceability.

### Intermediate

Intermediate contains the core business logic.

Typical responsibilities:

- transaction identity;
- deduplication;
- amount normalization;
- normalized description;
- classification;
- beneficiary assignment;
- review status.

### Marts

Marts provide business-ready analytical datasets.

Expected models:

```text
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

---

## 8. Category Architecture

The category taxonomy is represented by:

```text
dim_category
```

It is the only dbt seed.

Expected location:

```text
dbt/seeds/dim_category.csv
```

The seed contains the stable category definition and analytical attributes:

```text
category
category_group
expense_type
need_want
active
```

Category metadata is therefore centralized instead of being independently classified for every transaction.

---

## 9. Classification Architecture

Classification uses a unified protected rule structure:

```text
category_rules
```

The same rule framework can support:

- normalized description;
- category;
- beneficiary;
- transaction-specific exceptions.

The conceptual flow is:

```mermaid
flowchart TD
    A[Staged Transaction] --> B[Transaction Identity]
    B --> C[Deduplication]
    C --> D[Normalized Description]
    D --> E[Classification Rules]
    E --> F[Category]
    E --> G[Beneficiary]
    F --> H[dim_category]
    H --> I[Classified Transaction]
    G --> I
```

No separate `normalized_description` dimension is required.

---

## 10. Rule Precedence

Classification rules must support different levels of specificity.

```mermaid
flowchart TD
    A[Transaction] --> B{Specific Rule?}
    B -->|Yes| C[Apply Specific Rule]
    B -->|No| D{General Rule?}
    D -->|Yes| E[Apply General Rule]
    D -->|No| F[Default Classification]

    C --> G[Final Classification]
    E --> G
    F --> G
```

Specific rules may combine:

- date;
- description;
- normalized description;
- amount;
- account;
- source.

This allows the same merchant to produce different classifications.

For example:

```text
Amazon
├── Child purchase → Shopping + Child
├── Adult personal purchase → Shopping + Adult
└── Household purchase → appropriate Family category
```

The rule system therefore supports both recurring merchant rules and exceptional transaction-level rules.

---

## 11. Description Normalization

`normalized_description` is generated before classification.

For example:

```text
MERCADONA GIRONA
MERCADONA BARCELONA
MERCADONA ES
```

may become:

```text
Mercadona
```

The normalization is driven by the same protected rule structure used for classification.

Conceptually:

```mermaid
flowchart LR
    A[Original Description] --> B[category_rules]
    B --> C[Normalized Description]
    C --> D[Classification]
```

This avoids maintaining a second merchant-normalization system.

---

## 12. Beneficiary Architecture

Beneficiary is an optional analytical dimension independent from category.

```mermaid
flowchart LR
    A[Transaction] --> B[Category]
    A --> C[Beneficiary]

    B --> D[Category Group]
    B --> E[Expense Type]
    B --> F[Need / Want]
```

The default beneficiary is:

```text
Family
```

when no specific member is identified.

Beneficiary assignment uses the same protected classification rules rather than requiring a separate rule engine.

---

## 13. Transaction-Level Exceptions

The architecture supports specific transaction classification without requiring the category taxonomy to become excessively granular.

For example:

```text
Date + Description + Amount
        ↓
Specific Rule
        ↓
Category + Beneficiary
```

This is particularly useful for merchants such as Amazon, where the merchant alone does not reliably determine the category.

The system remains transaction-level by default.

Splitting a single bank transaction into multiple analytical transactions is not part of the initial architecture.

---

## 14. Default Classification

Transactions without a matching rule receive:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

This ensures that unmatched transactions remain visible and can be used to improve the rule set over time.

---

## 15. Protected Data and Git

The repository must distinguish between project assets and personal data.

```mermaid
flowchart TD
    A[Fam-Finance]

    A --> B[Git]
    A --> C[Protected / Local]

    B --> B1[Source Code]
    B --> B2[Tests]
    B --> B3[Documentation]
    B --> B4[dbt Models]
    B --> B5[dbt Tests]
    B --> B6[dim_category Seed]

    C --> C1[Raw Bank Files]
    C --> C2[Cash Transactions]
    C --> C3[category_rules]
    C --> C4[family_members]
    C --> C5[budget]
    C --> C6[income]
    C --> C7[DuckDB Database]
```

`category_rules` must remain protected because they contain merchant-specific information and evolve with actual spending behavior.

`family_members` must also remain protected.

---

## 16. Tableau Layer

Tableau consumes the final marts:

```mermaid
flowchart LR
    A[mart_expenses] --> E[Tableau]
    B[mart_income] --> E
    C[mart_budget] --> E
    D[mart_monthly_financials] --> E

    E --> F[Dashboards]
```

Tableau should not be responsible for reproducing core business logic already implemented in dbt.

---

## 17. End-to-End Architecture

The complete pipeline is:

```mermaid
flowchart LR
    A[Input Files] --> B[Python]
    B --> C[DuckDB]

    C --> D[dbt]

    D --> E[Staging]
    E --> F[Intermediate]

    F --> F1[Identity]
    F --> F2[Deduplication]
    F --> F3[Description Normalization]
    F --> F4[Classification]
    F --> F5[Beneficiary Assignment]

    F1 --> G[Marts]
    F2 --> G
    F3 --> G
    F4 --> G
    F5 --> G

    G --> H[Tableau]
    H --> I[Dashboards]
```

---

## 18. Repository Structure

The expected project structure is:

```text
fam-finance/
│
├── .env.example
├── .gitignore
├── README.md
├── pyproject.toml
│
├── docs/
│   ├── business_requirements.md
│   ├── functional_requirements.md
│   ├── architecture.md
│   ├── data_model.md
│   └── ...
│
├── src/
│   └── fam_finance/
│       ├── __init__.py
│       └── ...
│
├── tests/
│   └── ...
│
├── dbt/
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── seeds/
│   │   └── dim_category.csv
│   └── tests/
│
└── data/
    ├── raw/
    │   └── YYYY-MM/
    ├── input/
    └── database/
        └── fam_finance.duckdb
```

---

## 19. Architectural Boundaries

| Component | Must Do | Must Not Become |
|---|---|---|
| Python | Ingestion and orchestration | Main business-logic layer |
| DuckDB | Local analytical storage | Application/business-logic layer |
| dbt | Transformations and modeling | File-format ingestion layer |
| Tableau | Visualization and analysis | Primary transformation layer |
| `dim_category` | Stable category reference | Personal classification rules |
| `category_rules` | Dynamic classification configuration | Version-controlled project data |

The architecture should preserve these boundaries as the project evolves.

---

## 20. Execution Model

The intended execution sequence is:

```mermaid
sequenceDiagram
    participant User
    participant Python
    participant DuckDB
    participant dbt
    participant Tableau

    User->>Python: Update input files
    Python->>Python: Discover and validate
    Python->>DuckDB: Load inputs
    Python->>dbt: Execute pipeline
    dbt->>DuckDB: Read inputs and seed
    dbt->>DuckDB: Build Staging
    dbt->>DuckDB: Build Intermediate
    dbt->>DuckDB: Build Marts
    dbt->>dbt: Run tests
    Tableau->>DuckDB: Query marts
    Tableau->>User: Display dashboards
```

---

## 21. Architectural Evolution

The architecture should remain extensible without introducing unnecessary components.

Future changes may include:

- additional financial institutions;
- additional source formats;
- improved orchestration;
- additional data quality checks;
- additional analytical marts;
- additional Tableau dashboards.

New technologies or layers should only be introduced when they provide clear value.

The core architecture remains:

```text
Python
    ↓
DuckDB
    ↓
dbt Core
    ↓
Staging
    ↓
Intermediate
    ↓
Marts
    ↓
Tableau
```

The project should prioritize maintainability, privacy, deterministic behavior, and practical financial analysis over unnecessary architectural complexity.