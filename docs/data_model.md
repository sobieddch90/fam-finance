# Fam-Finance — Data Model

## 1. Purpose

This document defines the logical data model for Fam-Finance.

The model is designed to:

- consolidate heterogeneous financial sources;
- validate and standardize source data;
- identify and deduplicate transactions;
- normalize descriptions;
- classify expenses deterministically;
- assign beneficiaries when relevant;
- compare expenses against budgets;
- track income;
- track financial goal contributions;
- provide business-ready datasets for Tableau.

The model follows the project architecture:

```mermaid
flowchart LR
    A[External Raw Files] --> B[Python Ingestion]
    C[Managed Inputs] --> B
    B --> D[DuckDB]
    D --> E[Staging]
    E --> F[Intermediate]
    F --> G[Marts]
```

---

# 2. Data Model Layers

The logical model is divided into four levels:

| Layer | Purpose |
|---|---|
| External Raw | Original financial files exported from external sources |
| Managed Inputs | User-maintained financial and configuration datasets |
| Staging | Standardized source structures |
| Intermediate | Reusable business transformations |
| Marts | Business-ready analytical datasets |

The conceptual mapping is:

```text
External Raw → Raw / Bronze
Managed Inputs → Input
Staging → Bronze
Intermediate → Silver
Marts → Gold
```

The project uses the dbt terminology `staging`, `intermediate`, and `marts` for the implemented analytical layers.

External raw files and managed inputs are ingestion assets rather than dbt analytical layers.

---

# 3. Input Data Model

Fam-Finance has two different types of input data:

```mermaid
flowchart TD
    A[Input Data]

    A --> B[External Raw Files]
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

These inputs have different ownership and lifecycle characteristics.

| Input | Purpose | Location | Git |
|---|---|---|---|
| Bank exports | External financial transactions | `data/raw/YYYY-MM/` | No |
| `categories.csv` | Category reference input | `data/input/` | No |
| `expense_types.csv` | Expense type reference input | `data/input/` | No |
| `budget.csv` | Planned spending | `data/input/` | No |
| `income.csv` | Income information | `data/input/` | No |
| `family_members.csv` | Beneficiary reference data | `data/input/` | No |
| `category_rules.csv` | Classification configuration | `data/input/` | No |

The stable category taxonomy is ultimately represented by the dbt seed `dim_category`.

---

# 4. External Raw Data

External raw data consists of files exported from financial institutions.

The initial sources are:

- BBVA;
- Revolut.

Raw files are stored under:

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

Raw files must remain unchanged after being placed in the project.

The raw layer preserves the original source representation.

The source-specific file structure is not required to be identical between institutions.

Source differences are resolved during ingestion and staging.

---

# 5. Data Contracts

Each input dataset has an associated Data Contract describing how it must be interpreted and validated.

The contracts are stored separately from the data:

```text
config/
└── data_contracts/
    ├── bbva.yml
    ├── revolut.yml
    ├── categories.yml
    ├── budget.yml
    ├── income.yml
    ├── family_members.yml
    └── category_rules.yml
```

Data Contracts contain structural and parsing definitions only.

They must not contain actual personal financial data.

The contracts may define:

- dataset identifier;
- expected file format;
- required columns;
- optional columns;
- data types;
- parsing rules;
- column mappings;
- worksheet configuration;
- header position;
- validation rules;
- other source-specific technical configuration.

Conceptually:

```text
Input File
    ↓
Data Contract
    ↓
Generic Reader
    ↓
Validation
    ↓
Standardized Input
```

---

# 6. Managed Inputs

Managed inputs are user-maintained datasets stored directly under:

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

Each file represents one canonical managed dataset.

Unlike external raw files, managed input filenames and structures are controlled by the Fam-Finance project.

Managed inputs are validated using their corresponding Data Contracts before being loaded into DuckDB.

---

# 7. `bank_transaction`

`bank_transaction` represents transactions imported from external financial institutions.

Initial sources include:

- BBVA;
- Revolut.

The original source structure may differ between institutions.

Python is responsible for reading these files and loading their data into the ingestion layer.

The model should preserve relevant source information, including:

- source institution;
- account;
- original transaction description;
- source dates;
- source amount;
- source-specific identifiers when available;
- source file information when useful for traceability.

The exact source schema may differ between files.

Source-specific differences should be resolved before the canonical transaction model is consumed by downstream transformations.

---

# 8. `cash_transaction`

`cash_transaction` represents manually registered cash expenses.

Its purpose is limited to capturing relevant cash spending that would otherwise not appear in bank transactions.

The project does not attempt to maintain a complete cash accounting system.

The model does not attempt to track:

- cash withdrawals;
- cash balances;
- physical cash holdings;
- cash reconciliation.

Cash transactions should eventually be transformed into the same analytical transaction structure as bank expenses.

The expected grain is:

```text
One manually registered cash expense
```

---

# 9. `categories`

`categories.csv` is a managed input representing the user-maintained category reference.

It is stored at:

```text
data/input/categories.csv
```

Its structure is validated through:

```text
config/data_contracts/categories.yml
```

The managed input is used as the source from which the stable category taxonomy can be maintained.

The analytical representation is:

```text
dim_category
```

which is loaded as a dbt seed.

The exact relationship between the managed input and the dbt seed should be finalized during implementation.

---

# 10. `expense_types`

`expense_types.csv` contains the controlled vocabulary for expense types.

It is stored at:

```text
data/input/expense_types.csv
```

Its structure is validated through:

```text
config/data_contracts/expense_types.yml
```

Expense types describe how financial allocations behave analytically.

The expected initial values are:

```text
Fixed
Variable
Savings
```

Expense type should not be independently assigned to every transaction.

It is determined through the transaction's category relationship.

---

# 11. `category_rules`

`category_rules.csv` contains the protected deterministic rules used to classify transactions.

It is stored at:

```text
data/input/category_rules.csv
```

Its structure is validated through:

```text
config/data_contracts/category_rules.yml
```

This is a dynamic personal configuration dataset and must not be committed to Git.

The same rule structure supports:

- description normalization;
- category assignment;
- beneficiary assignment;
- transaction-specific exceptions.

A conceptual rule structure is:

| Field | Purpose |
|---|---|
| `rule_id` | Unique rule identifier |
| `priority` | Rule precedence |
| `match_type` | Type of matching logic |
| `date_from` | Optional start date |
| `date_to` | Optional end date |
| `description_pattern` | Description matching condition |
| `amount_min` | Optional minimum amount |
| `amount_max` | Optional maximum amount |
| `normalized_description` | Normalized description to assign |
| `category_id` | Category to assign |
| `beneficiary_id` | Optional beneficiary to assign |
| `active` | Rule activation status |

The physical schema may evolve during implementation.

The important design principle is that normalization and classification use the same rule framework.

---

# 12. `family_members`

`family_members.csv` contains the possible beneficiaries of transactions.

It is stored at:

```text
data/input/family_members.csv
```

Its structure is validated through:

```text
config/data_contracts/family_members.yml
```

This is protected local data and must not be committed to Git.

The model should support a family-level beneficiary and individual family members.

Conceptually:

```text
Family
Adult 1
Adult 2
Child 1
Child 2
```

The exact member names and identifiers remain local.

The beneficiary dimension is optional from a business perspective.

When a transaction cannot reasonably be attributed to an individual, the default beneficiary is:

```text
Family
```

---

# 13. `budget`

`budget.csv` contains planned spending amounts.

It is stored at:

```text
data/input/budget.csv
```

Its structure is validated through:

```text
config/data_contracts/budget.yml
```

Budget is protected local financial information and must not be committed to Git.

The model should support budgeting by:

- period;
- category;
- amount.

The category provides its analytical attributes through `dim_category`.

The budget model should therefore avoid duplicating:

- category group;
- expense type;
- need/want.

---

# 14. `income`

`income.csv` contains income information separately from expense transactions.

It is stored at:

```text
data/input/income.csv
```

Its structure is validated through:

```text
config/data_contracts/income.yml
```

Income is protected financial information and must not be committed to Git.

Income must not be represented as an expense category.

The model should support analysis by:

- date or period;
- income source;
- amount;
- relevant income attributes.

---

# 15. `dim_category`

`dim_category` is the central category reference table.

It is the stable analytical representation of the category taxonomy.

Expected location:

```text
dbt/seeds/dim_category.csv
```

The table represents the category taxonomy used throughout the project.

A conceptual structure is:

| Field | Description |
|---|---|
| `category_id` | Stable category identifier |
| `category` | Category name |
| `category_group` | Higher-level grouping |
| `expense_type` | Fixed, Variable or Savings |
| `need_want` | Need, Want or Financial Goal |
| `active` | Whether the category is currently active |

Example:

| Category | Group | Expense Type | Need / Want |
|---|---|---|---|
| Rent | Housing | Fixed | Need |
| Groceries | Food | Variable | Need |
| Utilities & Connectivity | Household & Utilities | Fixed | Need |
| Education | Family & Children | Fixed | Need |
| Childcare | Family & Children | Fixed | Need |
| Children Activities | Family & Children | Variable | Need |
| Health Insurance | Health | Fixed | Need |
| Healthcare & Medicine | Health | Variable | Need |
| Car Fixed Costs | Transportation | Fixed | Need |
| Fuel | Transportation | Variable | Need |
| Car Maintenance | Transportation | Variable | Need |
| Public & Other Transport | Transportation | Variable | Need |
| Subscriptions | Lifestyle & Entertainment | Fixed | Want |
| Entertainment | Lifestyle & Entertainment | Variable | Want |
| Shopping | Shopping | Variable | Want |
| Travel | Travel | Variable | Want |
| Gifts | Other Expenses | Variable | Want |
| Administrative & Procedures | Other Expenses | Variable | Need |
| Miscellaneous | Other Expenses | Variable | Unknown |
| Savings | Financial Goals | Savings | Financial Goal |
| Investments | Financial Goals | Savings | Financial Goal |
| Short-Term Goals | Financial Goals | Savings | Financial Goal |

The category taxonomy should remain relatively stable.

Individual transaction exceptions should be handled by `category_rules`, not by creating excessive categories.

---

# 16. Category and Attribute Relationship

The category is the source of truth for its analytical attributes.

```mermaid
flowchart TD
    A[category_id] --> B[Category]
    B --> C[Category Group]
    B --> D[Expense Type]
    B --> E[Need / Want]
```

A transaction therefore does not need independent classification rules for:

- category group;
- expense type;
- need/want.

Instead:

```text
Transaction
    ↓
category_id
    ↓
dim_category
    ├── category
    ├── category_group
    ├── expense_type
    └── need_want
```

This prevents contradictory classifications.

---

# 17. Staging Models

The staging layer standardizes heterogeneous inputs.

Expected staging models may include:

```text
stg_bbva_transactions
stg_revolut_transactions
stg_cash_transactions
stg_budget
stg_income
stg_categories
stg_expense_types
stg_family_members
stg_category_rules
```

The exact model names may evolve during implementation.

Staging models should focus on:

- column standardization;
- data types;
- source identification;
- source-specific cleanup;
- source traceability;
- basic structural validation.

Complex classification logic should not be implemented in staging.

---

# 18. Canonical Transaction Model

The ingestion canonical transaction structure is defined by `data/data_contracts/canonical_transaction.yml`. That YAML contract is the source of truth for canonical field names, types, nullability, and deterministic `transaction_id` identity fields. Classification attributes (normalized description, category, beneficiary, review status) are applied later in dbt and are not part of this ingestion layer.

After source standardization, bank and cash transactions should be represented using a common transaction structure.

Conceptually:

```mermaid
flowchart LR
    A[BBVA] --> C[Canonical Transaction]
    B[Revolut] --> C
    D[Cash] --> C
```

The canonical transaction structure should contain, at minimum:

| Field | Purpose |
|---|---|
| `transaction_id` | Unique analytical transaction identifier |
| `source` | Originating financial source |
| `account` | Originating account |
| `transaction_date` | Date used for financial analysis |
| `created_date` | Source creation date when available |
| `completed_date` | Source completion date when available |
| `description` | Original source description |
| `normalized_description` | Standardized description |
| `amount` | Normalized expense amount |
| `category_id` | Assigned category |
| `beneficiary_id` | Assigned beneficiary |
| `review_status` | Classification review state |

Additional source-specific attributes may be preserved where useful for traceability.

---

# 19. Transaction Identity and Deduplication

A deterministic transaction identity must be established before final analytical classification.

When the source does not provide a reliable unique identifier, a fingerprint may be generated from fields such as:

```text
date
description
amount
account
source
```

The conceptual flow is:

```mermaid
flowchart LR
    A[Source Transaction] --> B[Transaction Fingerprint]
    B --> C{Duplicate?}
    C -->|No| D[Retain]
    C -->|Yes| E[Deduplicate]
```

Deduplication must occur before the transaction reaches the final expense mart.

The deduplication strategy must avoid incorrectly removing legitimate recurring transactions.

---

# 20. Intermediate Transaction Model

The intermediate transaction model is the main reusable business layer.

The conceptual flow is:

```mermaid
flowchart TD
    A[Canonical Transaction] --> B[Identity]
    B --> C[Deduplication]
    C --> D[Amount Normalization]
    D --> E[Description Normalization]
    E --> F[Classification]
    F --> G[Beneficiary Assignment]
    G --> H[Review Status]
    H --> I[Classified Transaction]
```

The resulting model should contain a clean and consistently classified transaction record.

---

# 21. `normalized_description`

`normalized_description` is an attribute of the transaction rather than a separate dimension.

It is generated during the intermediate transformation process.

Example:

```text
MERCADONA GIRONA
MERCADONA BARCELONA
MERCADONA ES
```

may become:

```text
Mercadona
```

The normalization is performed using `category_rules`.

Conceptually:

```mermaid
flowchart LR
    A[Original Description] --> B[category_rules]
    B --> C[normalized_description]
    C --> D[Classification]
```

A separate `normalized_description` table is therefore unnecessary.

---

# 22. Classification Model

Classification is deterministic and rule-based.

The rule engine can use:

- description;
- normalized description;
- date;
- amount;
- account;
- source.

Rules may be general or transaction-specific.

The expected precedence is:

```mermaid
flowchart TD
    A[Transaction] --> B{Specific Rule}
    B -->|Match| C[Specific Classification]
    B -->|No Match| D{General Rule}
    D -->|Match| E[General Classification]
    D -->|No Match| F[Default Classification]

    C --> G[Final Classification]
    E --> G
    F --> G
```

This supports merchants such as Amazon where the merchant alone is insufficient to determine the category.

---

# 23. Beneficiary Model

Beneficiary is represented independently from category.

The relationship is:

```mermaid
flowchart LR
    A[Transaction] --> B[category_id]
    A --> C[beneficiary_id]

    B --> D[dim_category]
    C --> E[family_members]
```

This allows combinations such as:

```text
Shopping + Child 1
Shopping + Adult 1
Healthcare & Medicine + Family
Education + Child 2
```

Beneficiary assignment is optional.

When no specific member can be determined:

```text
beneficiary_id = FAMILY
```

---

# 24. Mixed and Ambiguous Purchases

The analytical grain is normally one bank or cash transaction.

A single payment may represent several conceptual purchases.

Examples:

```text
Retailer payment
├── Adult clothing
└── Child clothing
```

or:

```text
Amazon payment
├── Child game
└── Kitchen utensil
```

The initial model does not automatically split one bank transaction into multiple analytical transactions.

When sufficient transaction-level information exists, `category_rules` may identify the most appropriate category and beneficiary using combinations of:

- date;
- description;
- amount;
- account;
- source.

If the available information is insufficient, the transaction remains at transaction level and may be assigned to `Miscellaneous` with `Needs Review`.

Manual transaction splitting is outside the initial scope.

---

# 25. Review Status

Transactions must have a review status to distinguish automatically classified transactions from transactions requiring attention.

At minimum, the model should support:

```text
Classified
Needs Review
```

The exact status vocabulary may evolve.

The default for an unmatched transaction is:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

Transactions requiring review must remain visible in analytical outputs.

---

# 26. Financial Goal Transactions

Savings, investments, and short-term goals are represented as categories within `dim_category`.

They are treated differently from ordinary consumption expenses through their category attributes:

```text
Expense Type = Savings
Need / Want = Financial Goal
```

This allows the analytical model to distinguish:

```mermaid
flowchart TD
    A[Financial Allocation] --> B[Consumption Expense]
    A --> C[Financial Goal]

    C --> D[Savings]
    C --> E[Investments]
    C --> F[Short-Term Goals]
```

The model therefore allows monthly contributions to these goals to remain visible without classifying them as ordinary household consumption.

---

# 27. Non-Expense Transactions

Transactions that do not represent household expenses must be excluded from expense analysis.

Examples include:

- transfers between own accounts;
- internal movements;
- debt principal repayments.

The data model should allow these transactions to be identified before they reach the expense mart.

The project does not attempt to provide complete accounting or cash-flow tracking.

---

# 28. Expense Mart

`mart_expenses` is the primary analytical model for household expenses.

The expected grain is:

```text
One classified expense transaction
```

The mart should expose:

| Attribute | Purpose |
|---|---|
| Transaction Date | Time analysis |
| Category | Expense classification |
| Category Group | High-level analysis |
| Expense Type | Fixed / Variable / Savings |
| Need / Want | Need / Want / Financial Goal |
| Beneficiary | Family/member analysis |
| Amount | Expense amount |
| Account | Account analysis |
| Source | Source analysis |
| Normalized Description | Merchant-level analysis |
| Review Status | Review monitoring |

Category attributes should be obtained through the category relationship rather than duplicated independently in the transaction logic.

---

# 29. Budget Mart

`mart_budget` provides business-ready budget information.

The expected grain is:

```text
One budget allocation for a category and period
```

The mart should support:

- period;
- category;
- category group;
- budget amount.

Actual spending should be joined to budget at the appropriate analytical grain rather than duplicated inside the budget input.

Budget variance should be calculated from the analytical outputs rather than stored as manually maintained input data.

---

# 30. Income Mart

`mart_income` provides business-ready income information.

The expected grain depends on the input structure but should preserve:

- income date or period;
- income source;
- amount;
- relevant income attributes.

Income remains logically independent from expense classification.

---

# 31. Monthly Financial Mart

`mart_monthly_financials` provides a consolidated monthly analytical view.

It may expose measures such as:

- income;
- consumption expenses;
- savings contributions;
- investment contributions;
- short-term goal contributions;
- budget;
- budget variance.

The model should avoid double-counting by maintaining clear analytical grains between expenses, budget, and income.

---

# 32. Logical Relationships

The principal logical relationships are:

```mermaid
erDiagram
    BANK_TRANSACTION ||--o{ STG_TRANSACTION : becomes
    CASH_TRANSACTION ||--o{ STG_TRANSACTION : becomes

    STG_TRANSACTION ||--o{ INT_TRANSACTION : transforms_into

    CATEGORY_RULES }o--o{ INT_TRANSACTION : classifies
    FAMILY_MEMBERS ||--o{ INT_TRANSACTION : identifies

    DIM_CATEGORY ||--o{ INT_TRANSACTION : classifies

    INT_TRANSACTION ||--o{ MART_EXPENSES : produces

    DIM_CATEGORY ||--o{ BUDGET : defines
    BUDGET ||--o{ MART_BUDGET : produces

    INCOME ||--o{ MART_INCOME : produces
```

The diagram represents logical relationships rather than strict physical foreign-key implementation.

---

# 33. Data Model Flow

The complete transaction flow is:

```mermaid
flowchart TD
    A[Bank Transactions] --> D[Staging]
    B[Cash Transactions] --> D

    D --> E[Canonical Transactions]
    E --> F[Transaction Identity]
    F --> G[Deduplication]
    G --> H[Normalized Description]
    H --> I[Classification Rules]

    J[dim_category] --> I
    K[family_members] --> I
    L[category_rules] --> I

    I --> M[Classified Transactions]
    M --> N[mart_expenses]

    O[budget] --> P[mart_budget]
    Q[income] --> R[mart_income]

    N --> S[mart_monthly_financials]
    P --> S
    R --> S
```

---

# 34. Data Ownership and Persistence

| Dataset | Layer | Persistence | Protected |
|---|---|---|---|
| External bank files | External Raw | Local files | Yes |
| `cash_transaction` | Managed Input | Local input | Yes |
| `categories` | Managed Input | Local input | Yes |
| `expense_types` | Managed Input | Local input | Yes |
| `category_rules` | Managed Input | Local input | Yes |
| `family_members` | Managed Input | Local input | Yes |
| `budget` | Managed Input | Local input | Yes |
| `income` | Managed Input | Local input | Yes |
| `dim_category` | Seed | dbt seed | No |
| Staging models | Staging | DuckDB | No |
| Intermediate models | Intermediate | DuckDB | No |
| `mart_expenses` | Mart | DuckDB | No |
| `mart_income` | Mart | DuckDB | No |
| `mart_budget` | Mart | DuckDB | No |
| `mart_monthly_financials` | Mart | DuckDB | No |

---

# 35. Data Model Principles

The data model should follow these principles:

1. Keep external raw files immutable.
2. Keep managed inputs separate from external raw files.
3. Keep Data Contracts separate from personal data.
4. Use generic readers for supported file formats.
5. Keep the category taxonomy small and meaningful.
6. Do not create categories for individual transactions.
7. Use `dim_category` as the single source of truth for category attributes.
8. Keep `category_rules` protected and independent from Git.
9. Use one unified rule structure for normalization and classification.
10. Keep `normalized_description` as a transaction attribute.
11. Keep beneficiary independent from category.
12. Default unspecified beneficiary to Family.
13. Keep the transaction as the default analytical grain.
14. Do not automatically split mixed purchases.
15. Keep financial goal contributions visible but distinguish them from consumption expenses.
16. Keep income separate from expenses.
17. Exclude non-expense financial movements from expense analysis.
18. Preserve source traceability.
19. Keep business logic in dbt rather than Tableau.
20. Prefer simple structures that are easy to maintain and test.

---

# 36. Expected Final Analytical Model

The resulting analytical structure can be summarized as:

```mermaid
flowchart TD
    A[External Raw Files] --> B[Python Ingestion]
    C[Managed Inputs] --> B

    B --> D[DuckDB]

    D --> E[Staging]

    E --> F[Intermediate]

    F --> G[Transaction Classification]

    G --> H[Category]
    G --> I[Beneficiary]
    G --> J[Review Status]

    H --> K[dim_category]
    I --> L[family_members]

    G --> M[mart_expenses]

    N[budget] --> O[mart_budget]
    P[income] --> Q[mart_income]

    M --> R[mart_monthly_financials]
    O --> R
    Q --> R
```

The model is intentionally designed to provide enough dimensionality for useful family financial analysis without turning the project into a full accounting system.