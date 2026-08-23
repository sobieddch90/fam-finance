# Fam-Finance — Data Model

**Version:** 1.0
**Status:** Defined
**Last updated:** 2026-08-23

---

## 1. Purpose

The Data Model defines the information structure required by Fam-Finance and translates the Business and Functional Requirements into logical entities, relationships, and data rules.

It supports:

- Financial transaction ingestion and traceability.
- Expense, income, and transfer separation.
- Rule-based transaction categorization.
- Category, Expense Type, and Family Member classification.
- Pending transaction review and reprocessing.
- Budget vs Actual analysis.
- Monthly financial analysis.

The model follows the project's Medallion architecture:

```text
Raw → Staging → Intermediate → Marts
```

---

# 2. Model Overview

The core model is organized around four domains:

```text
┌───────────────────────────────────────────────┐
│                 REFERENCE DATA                │
│ Source · Account · Category · Expense Type    │
│ Family Member                                 │
└───────────────────────┬───────────────────────┘
                        │
                        ▼
┌───────────────────────────────────────────────┐
│                  TRANSACTIONS                 │
│ Source transactions + business classification│
└───────────────────────┬───────────────────────┘
                        │
             ┌──────────┴──────────┐
             ▼                     ▼
        Classification          Financial
             │                   Semantics
             ▼                     ▼
      Category / Type /       Expense / Income /
      Family Member           Transfer
             │
             └──────────┬──────────┘
                        ▼
                 Analytical Marts
```

The model deliberately keeps **Category** and **Expense Type** independent.

---

# 3. Core Entities

| Entity | Purpose | Grain |
|---|---|---|
| `source` | Financial institution/provider | One source |
| `account` | Financial account | One account |
| `transaction` | Logical financial transaction | One transaction |
| `category` | High-level expense classification | One category |
| `expense_type` | Independent expense classification | One expense type |
| `family_member` | Person attributed to transaction | One member |
| `categorization_rule` | Automatic classification rule | One rule |
| `category_default_expense_type` | Default Expense Type for a Category | One default mapping |
| `income` | Income record | One income event |
| `budget` | Planned spending | One budget allocation |

---

# 4. Reference Data

## 4.1 Source

`source` identifies the financial institution or provider.

| Field | Description |
|---|---|
| `source_id` | Primary identifier |
| `source_name` | Human-readable name |
| `is_active` | Active/inactive status |

---

## 4.2 Account

`account` represents a financial account belonging to a Source.

| Field | Description |
|---|---|
| `account_id` | Primary identifier |
| `source_id` | Source reference |
| `account_name` | Account name |
| `account_type` | Account type |
| `currency` | Default currency |
| `is_active` | Active/inactive status |

Relationship:

```text
Source 1 ─── N Account
```

---

## 4.3 Category

`category` represents the high-level classification of an expense.

| Field | Description |
|---|---|
| `category_id` | Primary identifier |
| `category_name` | Category name |
| `description` | Optional description |
| `is_active` | Active/inactive status |

Category values are maintained in **English**.

`Other Expenses` is the fallback category for transactions that cannot currently be classified.

---

## 4.4 Expense Type

`expense_type` represents an independent classification dimension.

| Field | Description |
|---|---|
| `expense_type_id` | Primary identifier |
| `expense_type_name` | Expense Type name |
| `description` | Optional description |
| `is_active` | Active/inactive status |

There is no mandatory:

```text
Category → Expense Type
```

hierarchy.

A Category can provide a **default** Expense Type, but the two dimensions remain logically independent.

---

## 4.5 Family Member

`family_member` identifies the family member associated with a transaction.

| Field | Description |
|---|---|
| `family_member_id` | Primary identifier |
| `member_name` | Member name |
| `is_active` | Active/inactive status |

`family_member_id` may be null when an expense belongs to the family as a whole.

---

# 5. Transaction Model

Transactions are processed through three conceptual stages:

```text
Raw Source
    ↓
Staging Transaction
    ↓
Logical Transaction
```

## 5.1 Staging Transaction

`stg_transactions` standardizes source records before business classification.

| Field | Description |
|---|---|
| `staging_transaction_id` | Staging record identifier |
| `source_transaction_id` | Original source identifier, when available |
| `transaction_date` | Transaction date |
| `description` | Original description |
| `amount` | Normalized amount |
| `currency` | Currency |
| `source_id` | Source |
| `account_id` | Account |
| `source_file` | Raw file |
| `source_row_number` | Original row, when applicable |
| `ingestion_timestamp` | Ingestion timestamp |
| `period` | `YYYY-MM` period |

Staging is responsible for **standardization and lineage**, not final business classification.

---

## 5.2 Logical Transaction

`int_transactions` represents one logical financial transaction after business enrichment.

| Field | Description |
|---|---|
| `transaction_id` | Stable transaction identifier |
| `source_transaction_id` | Original source identifier |
| `transaction_date` | Transaction date |
| `period` | `YYYY-MM` |
| `description` | Original description |
| `normalized_description` | Normalized matching value |
| `amount` | Transaction amount |
| `currency` | Currency |
| `source_id` | Source |
| `account_id` | Account |
| `category_id` | Final Category |
| `expense_type_id` | Final Expense Type |
| `family_member_id` | Final Member |
| `financial_type` | `EXPENSE`, `INCOME`, or `TRANSFER` |
| `review_status` | Classification review state |
| `source_file` | Originating Raw file |
| `ingestion_timestamp` | Processing timestamp |

---

# 6. Transaction Identity

A logical transaction must have a stable `transaction_id`.

When the source provides a reliable transaction identifier, it should be preserved as:

```text
source_transaction_id
```

When no reliable identifier exists, the system may derive a deterministic fingerprint using relevant source attributes, such as:

```text
source
+ account
+ transaction_date
+ amount
+ description
```

The implementation may evolve, but the requirement is:

> Reprocessing the same source transaction must not create a new logical transaction.

---

# 7. Financial Semantics

Every financial transaction belongs to one of three conceptual types:

```text
EXPENSE
INCOME
TRANSFER
```

### Expense

Represents money spent and participates in expense analysis and budgets.

### Income

Represents money received and is modeled independently from expenses.

### Transfer

Represents movement of money between accounts and must not be counted as either income or expense.

---

# 8. Classification Model

Transaction classification is deterministic and rule-based.

```mermaid
flowchart TD
    TX[Transaction] --> RULES[Categorization Rules]

    RULES --> MATCH{Match?}

    MATCH -->|Yes| CLASSIFIED[Classified]
    MATCH -->|No| REVIEW[Other Expenses<br/>Needs Review]

    REVIEW --> IMPROVE[Improve Rules]
    IMPROVE --> REPROCESS[Reprocess Pending Transactions]
    REPROCESS --> CLASSIFIED
```

The classification dimensions are independent:

```text
Category
Expense Type
Family Member
```

A rule may assign one or more of these values.

---

# 9. Categorization Rules

`categorization_rule` defines automatic classification logic.

| Field | Description |
|---|---|
| `rule_id` | Primary identifier |
| `priority` | Evaluation priority |
| `rule_name` | Human-readable name |
| `enabled` | Whether rule is active |
| `match_type` | Matching strategy |
| `match_field` | Field evaluated |
| `operator` | Comparison operator |
| `match_value` | Matching value |
| `category_id` | Optional Category |
| `expense_type_id` | Optional Expense Type |
| `family_member_id` | Optional Member |

Complex rules may use a separate condition structure:

```text
categorization_rule
        │
        └── N rule_conditions
```

This is an implementation option rather than a requirement for the first version.

---

# 10. Category Default

`category_default_expense_type` stores an optional default Expense Type for a Category.

| Field | Description |
|---|---|
| `category_id` | Category |
| `expense_type_id` | Default Expense Type |
| `effective_from` | Optional start date |
| `effective_to` | Optional end date |
| `is_active` | Active/inactive status |

The relationship is:

```text
Category
   │
   └── Default Expense Type
```

This is **configuration**, not a hierarchical dependency.

---

# 11. Pending Transactions

Transactions that cannot be sufficiently classified receive:

```text
category = Other Expenses
review_status = NEEDS_REVIEW
```

Pending transactions are not resolved through transaction-specific overrides.

The intended process is:

```text
Pending Transaction
        ↓
Identify Pattern
        ↓
Improve Categorization Rule
        ↓
Reprocess Pending Transactions
        ↓
Updated Classification
```

This keeps the categorization logic centralized and deterministic.

---

# 12. Reprocessing Rules

Reprocessing must:

- Preserve `transaction_id`.
- Preserve source lineage.
- Preserve date and amount.
- Re-evaluate categorization rules.
- Update derived classification fields when appropriate.
- Remove the transaction from `NEEDS_REVIEW` when successfully classified.
- Never create a duplicate logical transaction.

The original financial event does not change; only its derived classification may change.

---

# 13. Income

Income is modeled separately from expense transactions.

`income` represents one income event.

| Field | Description |
|---|---|
| `income_id` | Primary identifier |
| `income_date` | Income date |
| `period` | `YYYY-MM` |
| `description` | Description |
| `amount` | Amount |
| `currency` | Currency |
| `income_type` | Income classification |
| `source` | Income origin |
| `created_at` | Creation timestamp |
| `updated_at` | Last update |

Income does not require Category or Expense Type.

---

# 14. Transfers

The model recognizes:

```text
financial_type = TRANSFER
```

Transfers are excluded from:

```text
Total Income
Total Expenses
```

The initial implementation does not require a complete transfer-matching subsystem.

Future transfer enhancements may introduce:

```text
transfer_group_id
source_account_id
destination_account_id
```

if required.

---

# 15. Budget

`budget` represents planned spending independently from actual transactions.

| Field | Description |
|---|---|
| `budget_id` | Primary identifier |
| `period` | `YYYY-MM` |
| `category_id` | Category |
| `expense_type_id` | Optional Expense Type |
| `family_member_id` | Optional Member |
| `planned_amount` | Budget amount |
| `currency` | Currency |
| `created_at` | Creation timestamp |
| `updated_at` | Last update |

Budget can exist at different granularities:

```text
Category
Category + Expense Type
Category + Family Member
```

Not all dimensions are mandatory.

---

# 16. Analytical Marts

The main analytical datasets are:

```text
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

### `mart_expenses`

One row per final expense transaction.

### `mart_income`

One row per analytical income event.

### `mart_budget`

One row per budget allocation.

### `mart_monthly_financials`

One row per financial period.

---

# 17. Monthly Financial Model

Monthly financial analysis is derived from the independent financial domains:

```text
Income
   +
Expenses
   +
Budget
```

The key calculation is:

```text
Available Funds = Total Income - Total Expenses
```

Budget comparison is:

```text
Variance = Actual - Budget
```

```text
Remaining Budget = Budget - Actual
```

Transfers are excluded from these calculations.

---

# 18. Relationships

The core relationships are:

```mermaid
erDiagram
    SOURCE ||--o{ ACCOUNT : has
    ACCOUNT ||--o{ TRANSACTION : contains

    CATEGORY ||--o{ TRANSACTION : classifies
    EXPENSE_TYPE ||--o{ TRANSACTION : classifies
    FAMILY_MEMBER ||--o{ TRANSACTION : attributes

    CATEGORY ||--o| CATEGORY_DEFAULT : defines
    EXPENSE_TYPE ||--o{ CATEGORY_DEFAULT : defaults

    CATEGORY ||--o{ BUDGET : applies_to
    EXPENSE_TYPE ||--o{ BUDGET : applies_to
    FAMILY_MEMBER ||--o{ BUDGET : applies_to
```

There is intentionally **no `manual_override` entity or relationship**.

---

# 19. Data Layers

The logical entities are implemented across the project's Medallion layers.

```text
┌──────────────────────────┐
│ RAW                      │
│ Original source files    │
└────────────┬─────────────┘
             ↓
┌──────────────────────────┐
│ STAGING                  │
│ Source standardization   │
└────────────┬─────────────┘
             ↓
┌──────────────────────────┐
│ INTERMEDIATE             │
│ Business enrichment      │
└────────────┬─────────────┘
             ↓
┌──────────────────────────┐
│ MARTS                    │
│ Analytical datasets      │
└──────────────────────────┘
```

### Raw

Immutable source data.

### Staging

Standardization, typing, and source lineage.

### Intermediate

Business rules, classification, deduplication, and enrichment.

### Marts

Business-ready analytical datasets.

---

# 20. Data Lineage

Every final transaction must remain traceable to its source.

Minimum lineage:

```text
transaction_id
source_transaction_id
source_id
account_id
source_file
```

Logical lineage:

```text
Raw File
   ↓
Staging Record
   ↓
Logical Transaction
   ↓
Expense Mart
```

---

# 21. Data Quality Rules

The following constraints apply:

| Rule | Requirement |
|---|---|
| Transaction identity | `transaction_id` must be unique |
| Source | Every bank transaction has a valid Source |
| Account | Every bank transaction has a valid Account |
| Category | Final expenses always have a valid Category |
| Expense Type | Must reference controlled values when assigned |
| Family Member | Must reference controlled values when assigned |
| Financial Type | Must be `EXPENSE`, `INCOME`, or `TRANSFER` |
| Duplicate handling | Overlapping exports must not duplicate logical transactions |
| Lineage | Final transactions remain traceable to Raw |
| Reprocessing | Must preserve transaction identity |

---

# 22. Historical Data Integrity

Raw financial data is immutable.

Changes to:

```text
Categorization Rules
Category Defaults
Reference Data
```

must not silently alter historical source records.

Reclassification occurs only through an explicit processing/reprocessing operation.

The system therefore separates:

```text
Historical Financial Fact
```

from:

```text
Current Classification Configuration
```

---

# 23. Initial Physical Model

The initial DuckDB implementation should remain simple.

```text
Reference
─────────
dim_source
dim_account
dim_category
dim_expense_type
dim_family_member

Rules
─────
classification_rules
category_default_expense_type

Transactions
────────────
stg_transactions
int_transactions

Financial
─────────
income
budget

Marts
─────
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

A `manual_overrides` table is **not part of the model**.

---

# 24. Optional / Future Extensions

The following are intentionally outside the current model:

```text
Transfer groups
Account balances
Recurring transactions
Recurring income
Merchant dimension
Payment method
Tags
Financial goals
Savings goals
Investment transactions
Multi-currency enhancements
Historical classification versions
```

They may be introduced only when supported by a future business or functional requirement.

---

# 25. Design Principles

The model follows these principles:

1. **Keep financial domains separate.**
2. **Keep Category and Expense Type independent.**
3. **Use deterministic rule-based classification.**
4. **Use `Other Expenses + Needs Review` as the fallback.**
5. **Improve rules instead of storing transaction-specific overrides.**
6. **Reprocess pending transactions after rule improvements.**
7. **Preserve transaction identity across reprocessing.**
8. **Keep Raw data immutable.**
9. **Maintain source lineage.**
10. **Prevent duplicate logical transactions.**
11. **Keep Budget independent from Actual.**
12. **Prefer a simple physical model over unnecessary normalization.**

---

# 26. Alignment

The documentation hierarchy is:

```text
Business Requirements
        ↓
Functional Requirements
        ↓
Data Model
        ↓
Architecture
        ↓
Implementation & Tests
```

Each document has a different responsibility:

| Document | Answers |
|---|---|
| `business_requirements.md` | Why does Fam-Finance exist? |
| `functional_requirements.md` | What must it do? |
| `data_model.md` | What data does it need? |
| `architecture.md` | How is it structured technically? |

The Data Model should define **data semantics and relationships**, while implementation details belong in the Architecture and code.

---