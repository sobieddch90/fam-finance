# Fam-Finance — Functional Requirements

## 1. Purpose

This document defines the functional behavior required by Fam-Finance.

The system must implement the following logical flow:

    Input Files
        ↓
    Python
        ↓
    DuckDB
        ↓
    dbt Core
        ├── Staging
        ├── Intermediate
        └── Marts
        ↓
    Tableau
        ↓
    Dashboards

---

## 2. Input Management

### 2.1 Bank Transactions

The system must ingest transactions from supported financial institutions.

Initial sources:

- BBVA;
- Revolut.

The system must support heterogeneous source formats, including XLSX and CSV files.

Source-specific parsing must be handled during ingestion while downstream analytical models use a common structure.

The ingestion architecture must be extensible so that additional financial institutions can be supported without creating a new reader for every bank when an existing file-format reader can be reused.

Supported readers should be configurable through source-specific schemas and metadata.

### 2.2 Cash Transactions

The system must support manually registered cash expenses.

Cash management is intentionally limited to relevant expenses.

The system does not need to track:

- cash withdrawals;
- cash balances;
- physical cash;
- withdrawal reconciliation.

Cash expenses must enter the same canonical transaction structure used by bank transactions.

### 2.3 Configuration Inputs

The system must support protected local input datasets for:

- `budget`;
- `income`;
- `family_members`;
- `category_rules`.

These datasets are user-managed configuration or financial data and must remain outside Git.

The expected input structure is:

    data/
    ├── raw/
    │   └── YYYY-MM/
    ├── input/
    │   ├── budget.csv
    │   ├── income.csv
    │   ├── family_members.csv
    │   └── category_rules.csv
    └── database/
        └── fam_finance.duckdb

These files are conceptually different from bank transaction files stored under `data/raw/`.

### 2.4 Category Reference

The category taxonomy is maintained separately as the `dim_category` dbt seed.

Expected location:

    dbt/seeds/dim_category.csv

`dim_category` is version-controlled because it represents stable project reference data rather than personal transaction-level configuration.

---

## 3. Data Contracts

The system must use explicit data contracts to define the expected structure of supported input files.

Data contracts must be stored separately from raw and input data.

Expected location:

    data_contracts/

The initial contracts are:

    data_contracts/
    ├── bbva.yaml
    ├── revolut.yaml
    ├── categories.yaml
    ├── budget.yaml
    ├── income.yaml
    ├── family_members.yaml
    └── category_rules.yaml

Data contracts must define, where applicable:

- expected file format;
- required columns;
- optional columns;
- data types;
- date formats;
- amount formats;
- nullability;
- accepted values;
- source-specific structural requirements.

The contracts must be used by the ingestion layer to validate input files before loading them into DuckDB.

Data contracts are configuration for the ingestion process and must not contain personal transaction data.

---

## 4. Input File Organization

Bank transaction files must be stored under:

    data/raw/YYYY-MM/

The `YYYY-MM` partition represents the period associated with the imported source data.

Multiple files may exist within the same period.

Example:

    data/raw/
    ├── 2026-07/
    │   ├── bbva_account_1.xlsx
    │   ├── bbva_joint.xlsx
    │   └── revolut_joint.csv
    └── 2026-08/
        ├── bbva_account_1.xlsx
        └── revolut_joint.csv

Input configuration files are not partitioned by period because each represents the current managed state of a logical dataset.

Example:

    data/input/
    ├── budget.csv
    ├── income.csv
    ├── family_members.csv
    └── category_rules.csv

Historical versions of these configuration datasets are not required as part of the initial architecture.

---

## 5. Reader Architecture

The ingestion layer must separate file-format reading from financial-institution configuration.

The preferred architecture is:

    File
      ↓
    Format Reader
      ↓
    Source Schema / Configuration
      ↓
    Canonical Transaction Structure
      ↓
    DuckDB

Readers should primarily be responsible for supported file formats such as:

- CSV;
- XLSX.

A new financial institution should reuse an existing reader whenever its file format can be interpreted through configuration.

For example:

    BBVA XLSX ─────┐
    N26 XLSX ──────┤
    Other XLSX ────┤ → XLSX Reader → Source Configuration
                   │
    Revolut CSV ───┤
    N26 CSV ───────┤ → CSV Reader  → Source Configuration
    Other CSV ─────┘

A new reader should only be introduced when a genuinely different file format or parsing mechanism requires it.

Source-specific configuration may define:

- column mappings;
- header location;
- sheet name;
- date format;
- amount format;
- sign conventions;
- source identifier;
- account identifier;
- fields required for transaction identity;
- source-specific transformations required before canonicalization.

This prevents the architecture from becoming dependent on one reader per bank.

---

## 6. Transaction Standardization

All bank and cash transactions must eventually conform to a common analytical structure.

The canonical transaction data must support:

- transaction date;
- original description;
- normalized description;
- amount;
- account;
- source;
- transaction identity;
- category;
- beneficiary;
- review status.

Source information must remain available for traceability.

Amounts and dates must be standardized before analytical aggregation.

Source-specific fields may be preserved when they provide useful traceability or support later processing.

---

## 7. Transaction Identity and Deduplication

The system must generate a deterministic transaction identity when a reliable source identifier is unavailable.

A transaction fingerprint may use attributes such as:

- date;
- description;
- amount;
- account;
- source.

Duplicate transactions must be identified before they reach the final expense marts.

Deduplication must be:

- deterministic;
- reproducible;
- independent of file ordering;
- testable.

The ingestion process must not silently discard records without applying the defined identity and deduplication logic.

---

## 8. Description Normalization and Classification

### 8.1 Normalized Description

The system must generate a `normalized_description` before applying the final classification.

Normalization must be configurable through protected `category_rules`.

Example:

    MERCADONA GIRONA
    MERCADONA BARCELONA
    MERCADONA ES

    ↓

    Mercadona

No separate normalized-description dimension is required.

### 8.2 Unified Rules

Classification is managed through the protected `category_rules` structure.

The same rule framework can support:

- description normalization;
- category assignment;
- beneficiary assignment;
- transaction-specific exceptions.

Rules may contain conditions based on:

- date;
- description;
- normalized description;
- amount;
- account;
- source.

The exact physical schema of `category_rules` may evolve during implementation, but the unified-rule principle must remain.

### 8.3 Rule Priority

The system must support deterministic precedence.

The expected order is:

    Specific transaction rule
            ↓
    Specific merchant / contextual rule
            ↓
    General merchant rule
            ↓
    Default classification

More specific rules must take precedence over broader rules.

The implementation must make rule precedence explicit and deterministic.

### 8.4 Default Classification

If no rule matches:

    Category = Miscellaneous
    Beneficiary = Family
    Review Status = Needs Review

The transaction must remain available for later review.

---

## 9. Category and Analytical Attributes

The `dim_category` seed is the source of truth for category metadata.

Each category should provide:

- category;
- category group;
- expense type;
- need/want;
- active status.

Transactions should reference the category rather than independently defining:

- category group;
- expense type;
- need/want.

The relationship is:

    Transaction
        ↓
    category_id
        ↓
    dim_category
        ├── category
        ├── category_group
        ├── expense_type
        └── need_want

This prevents contradictory classifications.

---

## 10. Beneficiary

Beneficiary is an optional analytical dimension.

Supported values may include:

- Family;
- individual adults;
- individual children.

The beneficiary is independent from category.

For example:

    Category = Shopping
    Beneficiary = Child 1

When no specific beneficiary is identified:

    Beneficiary = Family

Beneficiary assignment must be rule-driven rather than requiring a separate classification engine.

The protected `family_members.csv` input provides the valid beneficiary reference values.

---

## 11. Mixed Purchases

The system must recognize that a single payment may contain multiple conceptual purchases.

Examples include:

- multiple family members' clothing in one payment;
- school-related and personal purchases in one retailer transaction;
- several different Amazon purchases represented by a single bank transaction.

The default classification model operates at transaction level.

Where the source provides insufficient detail to split the payment, the transaction should be assigned according to the most appropriate classification rule rather than creating artificial transaction splits.

Specific rules may use:

- date;
- amount;
- description;
- account;
- source.

Manual transaction splitting is not part of the initial scope unless future requirements demonstrate that it provides sufficient value.

---

## 12. Review Status

Transactions must have a review status to distinguish automatically classified transactions from transactions requiring attention.

At minimum, the model should support:

    Classified
    Needs Review

The exact status vocabulary may evolve.

The default for an unmatched transaction is:

    Category = Miscellaneous
    Beneficiary = Family
    Review Status = Needs Review

Transactions requiring review must remain visible in analytical outputs.

---

## 13. Budget

Budget information must be maintained as protected input data.

Expected location:

    data/input/budget.csv

The system must support:

- budget by period;
- budget by category;
- budget by category group.

The category group should be derived through `dim_category` rather than duplicated in the budget input.

Analytical outputs must allow comparison between:

    Budget
    Actual
    Variance

Budget input data should represent planned allocations and should not contain calculated actual spending.

---

## 14. Income

Income must be maintained separately from expense transactions.

Expected location:

    data/input/income.csv

The system must support:

- income input;
- income transformation;
- income analysis.

Income must not be represented as an expense category.

Income should remain logically independent from transaction classification.

---

## 15. Family Members

Family member reference data must be maintained as protected input data.

Expected location:

    data/input/family_members.csv

The dataset provides the valid beneficiary identifiers used by classification.

The actual member names and identifiers remain local and must not be committed to Git.

The input must support a family-level beneficiary in addition to individual members.

---

## 16. Category Rules

Category rules must be maintained as protected local input data.

Expected location:

    data/input/category_rules.csv

The dataset must support the unified rule framework for:

- description normalization;
- category assignment;
- beneficiary assignment;
- transaction-specific exceptions.

Rules must support deterministic precedence.

The implementation should avoid hard-coding personal merchant rules inside Python or dbt models.

Rules should be data-driven so that the user can update classification behavior by modifying the protected input file rather than changing application code.

---

## 17. Financial Goals

The system must support monthly tracking of:

- Savings;
- Investments;
- Short-Term Goals.

These represent financial allocations rather than ordinary consumption.

Their category metadata is:

    Expense Type = Savings
    Need / Want = Financial Goal

This allows the analytical model to distinguish:

- consumption expenses;
- savings;
- investments;
- short-term goals.

Financial goal contributions must remain visible in the appropriate analytical outputs.

---

## 18. Non-Expense Movements

The system must distinguish expenses from non-expense financial movements.

Examples:

- transfers between own accounts;
- internal movements;
- debt principal repayment.

These must not automatically appear in expense marts.

The system is not intended to provide a complete accounting or cash-flow system.

Non-expense identification should be deterministic and testable.

---

## 19. dbt Models

### 19.1 Staging

Staging models must:

- standardize source structures;
- rename fields;
- normalize data types;
- preserve source traceability;
- expose a consistent source-level structure.

Complex business logic should not be implemented here.

### 19.2 Intermediate

Intermediate models must implement reusable business logic, including:

- transaction identity;
- deduplication;
- amount normalization;
- description normalization;
- classification;
- beneficiary assignment;
- review status;
- non-expense identification.

### 19.3 Marts

Marts must provide business-ready analytical datasets.

Expected marts:

    mart_expenses
    mart_income
    mart_budget
    mart_monthly_financials

The exact internal model decomposition may evolve as implementation progresses.

---

## 20. Tableau

Tableau should consume curated marts rather than raw or intermediate data.

The resulting datasets must support:

- expense analysis;
- budget versus actual;
- fixed versus variable;
- Need versus Want;
- financial goals;
- beneficiary analysis;
- trends;
- review monitoring.

Business logic should remain primarily in dbt rather than being recreated in Tableau.

---

## 21. Ingestion Validation

Before data is loaded into DuckDB, the ingestion process must validate the relevant data contract.

Validation should identify, where applicable:

- missing required columns;
- unexpected column names;
- invalid data types;
- invalid dates;
- invalid amounts;
- malformed records;
- unsupported file formats;
- invalid configuration values.

Invalid files must fail validation clearly rather than being silently loaded with incorrect interpretations.

Validation errors should provide enough information to identify the source file and failing field or record.

---

## 22. Input Processing Flow

The expected ingestion flow is:

    Discover Files
        ↓
    Identify Source / Format
        ↓
    Load Data Contract
        ↓
    Validate Structure
        ↓
    Read File
        ↓
    Apply Source Configuration
        ↓
    Standardize to Canonical Structure
        ↓
    Load DuckDB
        ↓
    Execute dbt
        ↓
    Run Tests

Python is responsible for orchestration and ingestion.

dbt is responsible for reusable analytical transformations.

---

## 23. Protected Data

The following data must remain local and outside Git:

- raw bank files;
- cash transaction inputs;
- budget;
- income;
- family members;
- category rules;
- DuckDB database.

The following project assets may be version-controlled:

- source code;
- tests;
- documentation;
- dbt models;
- dbt tests;
- data contracts;
- `dim_category` seed.

The `.gitignore` configuration must protect all personal data locations.

---

## 24. Functional Acceptance Criteria

The implementation is functionally complete when the system can:

1. Discover supported bank files.
2. Identify the applicable source and file format.
3. Validate files against their data contracts.
4. Ingest supported CSV files.
5. Ingest supported XLSX files.
6. Reuse format readers across multiple financial institutions when their structures can be configured.
7. Register relevant cash expenses.
8. Load protected configuration inputs.
9. Standardize transactions into a common canonical structure.
10. Preserve source traceability.
11. Generate deterministic transaction identity.
12. Deduplicate transactions deterministically.
13. Normalize descriptions.
14. Apply unified deterministic rules.
15. Respect rule precedence.
16. Support specific transaction-level exceptions.
17. Assign categories.
18. Assign beneficiaries when applicable.
19. Default unassigned beneficiaries to Family.
20. Mark unclassified transactions for review.
21. Identify non-expense financial movements.
22. Load and compare budgets against actual spending.
23. Maintain income separately.
24. Track savings, investments, and short-term goals.
25. Produce business-ready marts.
26. Provide Tableau-compatible analytical datasets.
27. Keep protected personal data outside Git.
28. Fail clearly when input files violate their data contracts.
29. Allow additional financial institutions to be added primarily through configuration when they use an already-supported file format.
30. Keep source-specific ingestion concerns separated from analytical business logic.

---

## 25. Functional Design Principles

The implementation should follow these principles:

1. Prefer configuration over hard-coded source-specific logic.
2. Reuse file-format readers whenever possible.
3. Keep financial institution configuration separate from reader implementation.
4. Validate input files before loading them into DuckDB.
5. Keep raw source files immutable.
6. Keep protected personal configuration outside Git.
7. Keep `dim_category` as the stable category reference.
8. Keep `category_rules` as dynamic personal classification configuration.
9. Keep classification deterministic and explainable.
10. Keep the default analytical grain at transaction level.
11. Avoid unnecessary transaction splitting.
12. Keep income separate from expenses.
13. Distinguish financial goals from consumption expenses.
14. Keep business logic primarily in dbt.
15. Keep Tableau focused on visualization and analysis.
16. Introduce new components only when they provide clear value.
17. Prefer simple, testable, maintainable ingestion and transformation logic.