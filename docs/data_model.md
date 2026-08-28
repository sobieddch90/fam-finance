# Fam-Finance — Data Model

## 1. Purpose

This document defines the logical data model for Fam-Finance.

The model is designed to:

- consolidate heterogeneous financial sources;
- standardize transactions;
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
    A[Inputs] --> B[Staging]
    B --> C[Intermediate]
    C --> D[Marts]
```

---

# 2. Data Model Layers

The logical model is divided into four levels:

| Layer | Purpose |
|---|---|
| Inputs | External and protected source data |
| Staging | Standardized source structures |
| Intermediate | Reusable business transformations |
| Marts | Business-ready analytical datasets |

The conceptual mapping is:

```text
Inputs       → Raw / Bronze
Staging      → Bronze
Intermediate → Silver
Marts        → Gold
```

The project uses the dbt terminology `staging`, `intermediate`, and `marts` for the implemented analytical layers.

---

# 3. Input Data Model

The main input datasets are:

```mermaid
flowchart TD
    A[Inputs]

    A --> B[bank_transaction]
    A --> C[cash_transaction]
    A --> D[category_rules]
    A --> E[family_members]
    A --> F[budget]
    A --> G[income]
```

These inputs have different purposes.

| Input | Purpose | Git |
|---|---|---|
| `bank_transaction` | Raw bank transactions | No |
| `cash_transaction` | Manually registered cash expenses | No |
| `category_rules` | Classification and normalization rules | No |
| `family_members` | Beneficiary reference data | No |
| `budget` | Planned spending | No |
| `income` | Income information | No |
| `dim_category` | Stable category taxonomy | Yes, as dbt seed |

---

# 4. `bank_transaction`

`bank_transaction` contains transactions imported from financial institutions.

Initial sources include:

- BBVA;
- Revolut.

The source-specific structure may differ between institutions.

Python is responsible for reading and loading these sources.

The input model should preserve relevant source information, including:

- source institution;
- account;
- original transaction description;
- source dates;
- source amount;
- source-specific identifiers when available.

The exact source schema may differ between files.

Source-specific differences should be resolved in the staging layer.

---

# 5. `cash_transaction`

`cash_transaction` contains manually registered cash expenses.

The purpose of this dataset is to capture relevant cash spending that would otherwise not appear in bank transactions.

The model does not attempt to represent:

- cash withdrawals;
- cash balances;
- physical cash holdings;
- cash reconciliation.

Cash transactions must eventually be transformed into the same analytical structure as bank expenses.

---

# 6. `category_rules`

`category_rules` contains the protected deterministic rules used to classify transactions.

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

# 7. `family_members`

`family_members` contains the possible beneficiaries of transactions.

This is protected local data and must not be committed to Git.

The model should support:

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

# 8. `budget`

`budget` contains planned spending amounts.

Budget is protected local financial information and must not be committed to Git.

The model should support budgeting by:

- period;
- category;
- amount.

The category provides its group and analytical attributes through `dim_category`.

The budget model should therefore avoid duplicating:

- category group;
- expense type;
- need/want.

---

# 9. `income`

`income` contains income information separately from expense transactions.

Income is protected financial information and must not be committed to Git.

Income must not be represented as an expense category.

The model should support analysis by period and relevant income attributes.

---

# 10. `dim_category`

`dim_category` is the central category reference table.

It is the only dbt seed in the initial architecture.

Expected location:

```text
dbt/seeds/dim_category.csv
```

The table represents the stable category taxonomy used throughout the project.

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

# 11. Category and Attribute Relationship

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

# 12. Staging Models

The staging layer standardizes the heterogeneous inputs.

Expected staging models may include:

```text
stg_bbva_transactions
stg_revolut_transactions
stg_cash_transactions
stg_budget
stg_income
```

The exact model names may evolve during implementation.

Staging models should focus on:

- column standardization;
- data types;
- source identification;
- source-specific cleanup;
- source traceability.

Complex classification logic should not be implemented in staging.

---

# 13. Canonical Transaction Model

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

# 14. Transaction Identity and Deduplication

A deterministic transaction identity must be established before final analytical classification.

When the source does not provide a reliable unique identifier, a fingerprint may be generated from fields such as:

```text
date
description
amount
account/source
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

---

# 15. Intermediate Transaction Model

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

# 16. `normalized_description`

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

# 17. Classification Model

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

# 18. Beneficiary Model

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

# 19. Mixed and Ambiguous Purchases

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

# 20. Review Status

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

# 21. Financial Goal Transactions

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

# 22. Non-Expense Transactions

Transactions that do not represent household expenses must be excluded from expense analysis.

Examples include:

- transfers between own accounts;
- internal movements;
- debt principal repayments.

The data model should allow these transactions to be identified before they reach the expense mart.

The project does not attempt to provide complete accounting or cash-flow tracking.

---

# 23. Expense Mart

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

# 24. Budget Mart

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

---

# 25. Income Mart

`mart_income` provides business-ready income information.

The expected grain depends on the input structure but should preserve:

- income date or period;
- income source;
- amount;
- relevant income attributes.

Income remains logically independent from expense classification.

---

# 26. Monthly Financial Mart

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

# 27. Logical Relationships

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

# 28. Data Model Flow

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

# 29. Data Ownership and Persistence

| Dataset | Layer | Persistence | Protected |
|---|---|---|---|
| `bank_transaction` | Input | Local files / DuckDB | Yes |
| `cash_transaction` | Input | Local input | Yes |
| `category_rules` | Input | Local input | Yes |
| `family_members` | Input | Local input | Yes |
| `budget` | Input | Local input | Yes |
| `income` | Input | Local input | Yes |
| `dim_category` | Seed | dbt seed | No |
| Staging models | Staging | DuckDB | No |
| Intermediate models | Intermediate | DuckDB | No |
| `mart_expenses` | Mart | DuckDB | No |
| `mart_income` | Mart | DuckDB | No |
| `mart_budget` | Mart | DuckDB | No |
| `mart_monthly_financials` | Mart | DuckDB | No |

---

# 30. Data Model Principles

The data model should follow these principles:

1. Keep the category taxonomy small and meaningful.
2. Do not create categories for individual transactions.
3. Use `dim_category` as the single source of truth for category attributes.
4. Keep `category_rules` protected and independent from Git.
5. Use one unified rule structure for normalization and classification.
6. Keep `normalized_description` as a transaction attribute.
7. Keep beneficiary independent from category.
8. Default unspecified beneficiary to Family.
9. Keep the transaction as the default analytical grain.
10. Do not automatically split mixed purchases.
11. Keep financial goal contributions visible but distinguish them from consumption expenses.
12. Keep income separate from expenses.
13. Exclude non-expense financial movements from expense analysis.
14. Preserve source traceability.
15. Keep business logic in dbt rather than Tableau.
16. Prefer simple structures that are easy to maintain and test.

---

# 31. Expected Final Analytical Model

The resulting analytical structure can be summarized as:

```mermaid
flowchart TD
    A[Inputs]

    A --> B[Staging]

    B --> C[Intermediate]

    C --> D[Transaction Classification]

    D --> E[Category]
    D --> F[Beneficiary]
    D --> G[Review Status]

    E --> H[dim_category]
    F --> I[family_members]

    D --> J[mart_expenses]
    K[budget] --> L[mart_budget]
    M[income] --> N[mart_income]

    J --> O[mart_monthly_financials]
    L --> O
    N --> O

    H --> O
```

The model is intentionally designed to provide enough dimensionality for useful family financial analysis without turning the project into a full accounting system.