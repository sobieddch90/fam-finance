# Fam-Finance — Architecture

## 1. Overview

Fam-Finance is a local analytical data pipeline designed to consolidate personal and family financial information and transform it into business-ready datasets for Tableau.

The architecture is intentionally simple:

```mermaid
flowchart LR
    A[External Files] --> B[Python]
    C[Managed Inputs] --> B
    B --> D[DuckDB]
    D --> E[dbt Core]
    E --> F[Staging]
    F --> G[Intermediate]
    G --> H[Marts]
    H --> I[Tableau]
    I --> J[Dashboards]
```

The main responsibilities are:

| Component | Responsibility |
|---|---|
| External Files | Raw financial data exported from external sources |
| Managed Inputs | User-maintained financial configuration and reference data |
| Data Contracts | Configuration describing how external and managed input data must be interpreted and validated |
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
- Managed inputs remain local and protected where appropriate.
- Python handles ingestion rather than complex business logic.
- File ingestion is configuration-driven whenever possible.
- Generic readers are used for supported file formats instead of creating a reader for every financial institution.
- Data Contracts define how each source or managed dataset is interpreted and validated.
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
    A[External Raw Files] --> B[Ingestion]
    C[Managed Inputs] --> B
    B --> D[DuckDB]
    D --> E[Staging]
    E --> F[Intermediate]
    F --> G[Marts]

    A -->|Conceptual| A1[Raw / Bronze]
    C -->|Conceptual| C1[Input]
    E -->|Equivalent| A1
    F -->|Equivalent| F1[Silver]
    G -->|Equivalent| G1[Gold]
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
| Raw | Sources / Raw inputs | Original external data |
| Input | Managed inputs | User-maintained financial configuration and reference data |
| Bronze | Staging | Standardized source data |
| Silver | Intermediate | Business transformations |
| Gold | Marts | Analytical outputs |

Raw and managed input files are not dbt transformation layers themselves. They are input assets consumed by the ingestion and modeling pipeline.

---

## 4. Input Architecture

Fam-Finance has two distinct categories of input data:

```mermaid
flowchart TD
    A[Input Data]

    A --> B[External Banking Files]
    A --> C[Managed Inputs]

    B --> B1[BBVA]
    B --> B2[Revolut]
    B --> B3[Future Financial Sources]

    C --> C1[categories.csv]
    C --> C2[expense_types.csv]
    C --> C3[budget.csv]
    C --> C4[income.csv]
    C --> C5[family_members.csv]
    C --> C6[category_rules.csv]
```

### 4.1 External Banking Files

External files are source files exported from financial institutions.

They are stored under:

```text
data/raw/YYYY-MM/
```

Example:

```text
data/raw/
├── 2026-08/
│   ├── bbva_personal.xlsx
│   ├── bbva_joint.xlsx
│   └── revolut.csv
└── 2026-09/
    ├── bbva_personal.xlsx
    └── revolut.csv
```

The raw files must remain unchanged after being placed in the project.

The initial supported sources are:

- BBVA;
- Revolut.

The architecture must allow additional financial institutions to be added through configuration when their file structure can be handled by an existing generic reader.

Future examples may include:

- N26;
- MyInvestor;
- Trade Republic;
- other financial institutions.

### 4.2 Managed Inputs

Managed inputs are user-maintained datasets that represent financial configuration, reference information, and manually maintained financial data.

They are stored directly under:

```text
data/input/
```

The expected structure is:

```text
data/input/
├── categories.csv
├── expense_types.csv
├── budget.csv
├── income.csv
├── family_members.csv
└── category_rules.csv
```

Each dataset has one canonical input file.

Managed inputs are different from external raw files because their structure is controlled by the Fam-Finance project rather than by an external financial institution.

### 4.3 Managed Input Characteristics

Managed inputs may include:

- stable reference data;
- monthly financial planning data;
- manually maintained financial data;
- protected personal information;
- dynamic classification configuration.

The ingestion layer must validate their structure before loading them into DuckDB.

---

## 5. Data Contracts

Data Contracts define how an input dataset must be interpreted and validated.

They are stored separately from personal data:

```text
config/
└── data_contracts/
```

The initial contracts are:

```text
config/data_contracts/
├── bbva.yml
├── revolut.yml
├── categories.yml
├── budget.yml
├── income.yml
├── family_members.yml
└── category_rules.yml
```

The Data Contracts are version-controlled configuration and must not contain actual personal transaction or financial data.

### 5.1 External Source Contracts

External source contracts define how files from a financial institution are interpreted.

For example, a contract may define:

- source identifier;
- supported file format;
- file parsing options;
- worksheet information for Excel files;
- header location;
- source column names;
- canonical field mappings;
- date parsing;
- amount parsing;
- other source-specific parsing requirements.

Conceptually:

```text
BBVA XLSX
    ↓
bbva.yml
    ↓
Excel Reader
    ↓
Canonical Transaction Structure
```

And:

```text
Revolut CSV
    ↓
revolut.yml
    ↓
CSV Reader
    ↓
Canonical Transaction Structure
```

### 5.2 Managed Input Contracts

Managed input contracts define the expected structure of each managed dataset.

They may define:

- dataset identifier;
- file format;
- required columns;
- optional columns;
- data types;
- required fields;
- validation rules;
- other dataset-specific constraints.

Conceptually:

```text
budget.csv
    ↓
budget.yml
    ↓
Generic Reader
    ↓
Schema Validation
    ↓
DuckDB
```

### 5.3 Data Contract Principles

Data Contracts should:

- describe the input rather than contain the input data;
- be deterministic;
- be human-readable;
- use YAML;
- be version-controlled;
- avoid storing confidential financial information;
- allow new compatible sources to be added primarily through configuration.

---

## 6. File Reader Architecture

The ingestion layer uses generic readers based on file format rather than financial institution.

The initial generic readers are:

```text
CsvReader
ExcelReader
```

The conceptual architecture is:

```mermaid
flowchart TD
    A[Input File] --> B{File Format}

    B -->|CSV| C[CsvReader]
    B -->|XLSX| D[ExcelReader]

    C --> E[Data Contract]
    D --> E

    E --> F[Canonical / Validated Data]
```

Readers are responsible for understanding the technical file format.

They should not contain bank-specific business logic.

### 6.1 CSV Reader

The CSV reader is responsible for generic CSV concerns such as:

- opening CSV files;
- encoding;
- delimiter;
- header handling;
- basic parsing;
- returning structured records.

Source-specific behavior is supplied through the corresponding Data Contract.

### 6.2 Excel Reader

The Excel reader is responsible for generic Excel concerns such as:

- opening XLSX files;
- selecting a worksheet;
- locating or using the configured header row;
- reading tabular data;
- returning structured records.

Source-specific behavior is supplied through the corresponding Data Contract.

### 6.3 Source-Specific Adapters

A new financial institution should not require a new reader when its file can be processed by an existing generic reader and configured through a Data Contract.

For example:

```text
N26 CSV
    ↓
CsvReader
    ↓
n26.yml
    ↓
Canonical Transaction Structure
```

A source-specific adapter may only be introduced when a source has behavior that cannot reasonably be expressed through the generic reader and its configuration.

This keeps the ingestion architecture extensible without creating unnecessary reader implementations.

---

## 7. Python Layer

Python is the ingestion and orchestration layer.

It is responsible for:

- discovering external raw files;
- identifying supported file formats;
- resolving the appropriate Data Contract;
- reading heterogeneous formats through generic readers;
- validating input structure;
- performing source-specific parsing defined by configuration;
- applying basic source standardization;
- validating managed inputs;
- loading data into DuckDB;
- orchestrating dbt execution.

The expected execution is:

```mermaid
flowchart LR
    A[Discover] --> B[Resolve Data Contract]
    B --> C[Read]
    C --> D[Validate]
    D --> E[Load DuckDB]
    E --> F[Run dbt]
    F --> G[Run Tests]
```

Python should not become the main location for analytical business logic.

Business transformations such as classification, deduplication, beneficiary assignment, and analytical modeling belong in dbt.

---

## 8. Raw Banking Ingestion

Banking files follow a source-driven ingestion flow:

```mermaid
flowchart LR
    A[data/raw/YYYY-MM] --> B[File Discovery]
    B --> C[Source Identification]
    C --> D[Load Data Contract]
    D --> E[Generic Reader]
    E --> F[Source Validation]
    F --> G[Canonical Transaction Structure]
    G --> H[DuckDB]
```

The ingestion process must preserve source traceability.

Relevant technical metadata may include:

- source;
- source file;
- source period;
- account;
- ingestion metadata where required by the data model.

The exact canonical transaction fields are defined in `data_model.md`.

---

## 9. Managed Input Ingestion

Managed inputs follow a separate logical flow:

```mermaid
flowchart LR
    A[data/input] --> B[Input Registry]
    B --> C[Load Data Contract]
    C --> D[Generic Reader]
    D --> E[Schema Validation]
    E --> F[DuckDB]
```

Unlike external banking files, managed input filenames are known in advance.

The ingestion layer should therefore not rely on period-based discovery for these files.

Expected datasets are:

```text
categories.csv
expense_types.csv
budget.csv
income.csv
family_members.csv
category_rules.csv
```

Each dataset is associated with its corresponding Data Contract.

---

## 10. DuckDB Layer

DuckDB is the local analytical storage engine and integration point between Python and dbt.

The conceptual flow is:

```mermaid
flowchart LR
    A[Python Ingestion] --> B[DuckDB]
    B --> C[dbt Core]
```

The database may contain:

- loaded external raw/input tables;
- managed input tables;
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

## 11. dbt Layer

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
- preserve source traceability;
- expose a consistent structure to downstream models.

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

## 12. Category Architecture

The category taxonomy is represented by:

```text
dim_category
```

It is the version-controlled dbt seed.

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

The seed contains stable taxonomy information only.

Dynamic classification rules remain in the protected `category_rules` managed input.

---

## 13. Classification Architecture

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

## 14. Rule Precedence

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

## 15. Description Normalization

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

## 16. Beneficiary Architecture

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

## 17. Transaction-Level Exceptions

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

## 18. Default Classification

Transactions without a matching rule receive:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

This ensures that unmatched transactions remain visible and can be used to improve the rule set over time.

---

## 19. Protected Data and Git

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
    B --> B6[Data Contracts]
    B --> B7[dim_category Seed]

    C --> C1[Raw Bank Files]
    C --> C2[Managed Input Data]
    C --> C3[category_rules]
    C --> C4[family_members]
    C --> C5[budget]
    C --> C6[income]
    C --> C7[DuckDB Database]
```

The `data/` directory contains personal or financial data and must remain local.

`category_rules` must remain protected because they contain merchant-specific information and evolve with actual spending behavior.

`family_members` must also remain protected.

Managed inputs such as `budget` and `income` contain personal financial information and therefore remain local as well.

Data Contracts contain only structural and parsing definitions and may be version-controlled.

---

## 20. Tableau Layer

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

## 21. End-to-End Architecture

The complete pipeline is:

```mermaid
flowchart TD
    A[External Raw Files] --> C[Python Ingestion]
    B[Managed Inputs] --> C

    C --> D[Data Contracts]
    D --> E[Generic Readers]
    E --> F[Validation]
    F --> G[DuckDB]

    G --> H[dbt]

    H --> I[Staging]
    I --> J[Intermediate]

    J --> J1[Identity]
    J --> J2[Deduplication]
    J --> J3[Description Normalization]
    J --> J4[Classification]
    J --> J5[Beneficiary Assignment]

    J1 --> K[Marts]
    J2 --> K
    J3 --> K
    J4 --> K
    J5 --> K

    K --> L[Tableau]
    L --> M[Dashboards]
```

The architecture separates the concerns as follows:

```text
External Files
    ↓
Data Contracts
    ↓
Generic Readers
    ↓
Python Ingestion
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
Tableau
```

---

## 22. Repository Structure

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
├── config/
│   └── data_contracts/
│       ├── bbva.yml
│       ├── revolut.yml
│       ├── categories.yml
│       ├── budget.yml
│       ├── income.yml
│       ├── family_members.yml
│       └── category_rules.yml
│
├── src/
│   └── fam_finance/
│       ├── __init__.py
│       ├── ingestion/
│       │   ├── ...
│       │   └── ...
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
    │   ├── categories.csv
    │   ├── expense_types.csv
    │   ├── budget.csv
    │   ├── income.csv
    │   ├── family_members.csv
    │   └── category_rules.csv
    └── database/
        └── fam_finance.duckdb
```

---

## 23. Architectural Boundaries

| Component | Must Do | Must Not Become |
|---|---|---|
| Python | Ingestion, validation and orchestration | Main business-logic layer |
| Data Contracts | Define source/input structure and parsing configuration | Store actual personal data |
| Generic Readers | Read supported file formats | Contain bank-specific business logic |
| DuckDB | Local analytical storage | Application/business-logic layer |
| dbt | Transformations and modeling | File-format ingestion layer |
| Tableau | Visualization and analysis | Primary transformation layer |
| `dim_category` | Stable category reference | Personal classification rules |
| `category_rules` | Dynamic classification configuration | Version-controlled project data |
| `data/raw` | Preserve original external files | Store managed financial configuration |
| `data/input` | Store managed financial inputs | Store external bank exports |

The architecture should preserve these boundaries as the project evolves.

---

## 24. Execution Model

The intended execution sequence is:

```mermaid
sequenceDiagram
    participant User
    participant Raw as Raw Files
    participant Input as Managed Inputs
    participant Python
    participant Contracts as Data Contracts
    participant DuckDB
    participant dbt
    participant Tableau

    User->>Raw: Add bank export files
    User->>Input: Update managed inputs

    Python->>Raw: Discover raw files
    Python->>Contracts: Resolve source contracts
    Python->>Raw: Read through generic readers
    Python->>Input: Read managed inputs
    Python->>Contracts: Validate against contracts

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

## 25. Adding New Financial Sources

The architecture is designed to support additional financial institutions without necessarily requiring new reader implementations.

When a new source uses an already supported file format and its structure can be expressed through the Data Contract system, the expected process is:

```text
1. Add source file to data/raw/YYYY-MM/
2. Create source Data Contract
3. Configure source-specific parsing and column mappings
4. Use existing generic reader
5. Validate canonical output
6. Load into DuckDB
```

For example:

```text
N26 CSV
    ↓
config/data_contracts/n26.yml
    ↓
CsvReader
    ↓
Canonical Transaction Structure
```

A new reader or adapter should only be introduced when the source cannot reasonably be represented through the existing generic readers and configuration.

This keeps the architecture extensible while avoiding unnecessary source-specific code.

---

## 26. Architectural Evolution

The architecture should remain extensible without introducing unnecessary components.

Future changes may include:

- additional financial institutions;
- additional source formats;
- additional Data Contracts;
- improved orchestration;
- additional data quality checks;
- additional analytical marts;
- additional Tableau dashboards.

New technologies or layers should only be introduced when they provide clear value.

The core architecture remains:

```text
External Files / Managed Inputs
            ↓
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