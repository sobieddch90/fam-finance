# Fam-Finance — Data Model

**Version:** 1.1  
**Status:** Defined  
**Last updated:** 2026-08-23

---

## Purpose

This document defines the logical data model for Fam-Finance.

It describes:

- Core entities.
- Source and configuration data.
- Analytical datasets.
- Relationships.
- Keys and identifiers.
- Data integrity rules.
- Derived financial concepts.

The model supports the requirements defined in:

```text
business_requirements.md
        ↓
functional_requirements.md
        ↓
architecture.md
        ↓
data_model.md
```

This document focuses on the structure and meaning of the data rather than its physical implementation.

---

## Data Model Overview

The model is organized around five main areas:

```text
Source Data
     │
     ▼
Transactions
     │
     ├── Classification
     ├── Income
     ├── Expenses
     └── Transfers
     
Reference Data
     │
     └── Classification Rules

Budget Data
     │
     └── Budget vs Actual

Analytical Data
     │
     └── Financial Reporting
```

The central business entity is the **Transaction**.

---

## Core Entities

The logical model contains the following core entities:

| Entity | Purpose |
|---|---|
| Source | Identifies the origin of financial data |
| Account | Identifies the financial account |
| Transaction | Represents a financial event |
| Category | Defines the expense classification |
| Expense Type | Defines the nature of an expense |
| Family Member | Identifies the person associated with an expense |
| Classification Rule | Defines deterministic transaction classification |
| Budget | Defines planned spending |
| Budget Item | Defines planned spending for a category and period |

These entities form the foundation for the analytical datasets.

---

## Source Data

A **Source** represents the origin of financial transactions.

Examples include:

```text
Bank account
Credit card
Financial institution
Financial export
```

A Source should provide enough information to identify where a transaction originated.

Conceptually:

```text
Source
------
source_id
source_name
source_type
```

Source information is used for:

- Traceability.
- Source-specific ingestion.
- Transaction identification.
- Reprocessing.

The original source files remain the authoritative input data.

---

## Account

An **Account** represents a financial account from which transactions originate or to which transactions belong.

Examples:

```text
Checking account
Savings account
Credit card
Investment account
```

Conceptually:

```text
Account
-------
account_id
source_id
account_name
account_type
currency
```

Relationship:

```text
Source
   │
   └──< Account
```

An account belongs to a Source.

---

## Transaction

A **Transaction** represents a financial event.

It is the central entity of the model.

Conceptually:

```text
Transaction
-----------
transaction_id
source_transaction_id
source_id
account_id
transaction_date
description
amount
currency
financial_type
category_id
expense_type_id
family_member_id
review_status
source_file
```

The final physical schema may contain additional technical attributes.

### Transaction Identity

`transaction_id` represents the canonical identity of the transaction within Fam-Finance.

`source_transaction_id` represents the identifier supplied by the originating source when available.

When a reliable source identifier is unavailable, a deterministic fingerprint may be used to establish transaction identity.

The transaction identity must remain stable across reprocessing.

---

## Financial Type

Every transaction belongs to a financial type.

The initial supported values are:

```text
EXPENSE
INCOME
TRANSFER
```

Financial type determines how a transaction participates in financial calculations.

| Financial Type | Expense | Income | Available Funds |
|---|---:|---:|---:|
| EXPENSE | Yes | No | Decreases |
| INCOME | No | Yes | Increases |
| TRANSFER | No | No | No effect |

Transfers therefore do not represent income or expenses.

---

## Expense Classification

Expense transactions may be classified using three business dimensions:

```text
Category
Expense Type
Family Member
```

These dimensions are independent but may be used together for analysis.

Conceptually:

```text
Transaction
    │
    ├── Category
    ├── Expense Type
    └── Family Member
```

---

## Category

A **Category** represents the primary business classification of an expense.

Examples may include:

```text
Housing
Food
Transportation
Education
Health
Entertainment
Shopping
```

Conceptually:

```text
Category
--------
category_id
category_name
description
active
```

Categories are controlled reference data.

They should not be embedded directly as free-text values in transactions.

---

## Expense Type

An **Expense Type** represents a secondary classification describing the nature of an expense.

Examples may include:

```text
Fixed
Variable
Recurring
One-time
```

Conceptually:

```text
Expense Type
------------
expense_type_id
expense_type_name
description
active
```

Expense Types are controlled reference data.

---

## Family Member

A **Family Member** represents a person associated with a financial expense.

Conceptually:

```text
Family Member
-------------
family_member_id
name
active
```

The model should use an identifier rather than storing the member's name directly on every transaction.

Family Member information is reference data.

---

## Classification Rule

A **Classification Rule** defines how transactions are assigned business attributes.

Conceptually:

```text
Classification Rule
-------------------
rule_id
rule_priority
rule_condition
category_id
expense_type_id
family_member_id
active
```

Rules are evaluated deterministically.

A rule may use transaction attributes such as:

```text
description
normalized description
amount
source
account
financial type
```

The exact rule representation is an implementation concern and may evolve without changing the core transaction model.

---

## Classification Status

Transactions have a review status that indicates whether their derived classification is considered complete.

Initial states include:

```text
CLASSIFIED
NEEDS_REVIEW
```

A transaction that cannot currently be classified remains a valid transaction.

Conceptually:

```text
Transaction
     │
     ▼
Classification
     │
     ├── CLASSIFIED
     │
     └── NEEDS_REVIEW
```

`NEEDS_REVIEW` indicates a classification gap rather than invalid source data.

---

## Pending Classification

Transactions requiring review are not manually overridden.

The resolution process is:

```text
Needs Review
     ↓
Review transaction patterns
     ↓
Create or improve rule
     ↓
Reprocess
     ↓
Classified transaction
```

The transaction identity remains unchanged during this process.

---

## Budget

A **Budget** represents planned spending for a defined period.

Budget information is independent from actual transactions.

Conceptually:

```text
Budget
------
budget_id
period
status
```

A Budget contains one or more Budget Items.

Relationship:

```text
Budget
   │
   └──< Budget Item
```

---

## Budget Item

A **Budget Item** represents the planned amount for a specific category and period.

Conceptually:

```text
Budget Item
-----------
budget_item_id
budget_id
category_id
planned_amount
```

The relationship is:

```text
Budget
   │
   └──< Budget Item
             │
             └──> Category
```

Budget values represent planned spending and do not modify historical transactions.

---

## Analytical Datasets

The main analytical datasets are:

```text
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

These datasets provide business-oriented views of the underlying data.

### mart_expenses

Contains expense transactions prepared for analysis.

Typical analytical attributes include:

```text
transaction
date
account
category
expense type
family member
amount
review status
```

### mart_income

Contains income transactions prepared for analysis.

Income does not require expense classification.

### mart_budget

Contains budget information prepared for budget analysis.

### mart_monthly_financials

Provides monthly financial metrics combining:

```text
Income
Expenses
Budget
```

Core metrics include:

```text
Available Funds
Actual Spending
Budget
Variance
Remaining Budget
```

---

## Financial Calculations

The main financial calculations are:

```text
Available Funds
    = Income - Expenses
```

```text
Variance
    = Actual - Budget
```

```text
Remaining Budget
    = Budget - Actual
```

Transfers are excluded from these calculations.

---

## Relationships

The core logical relationships are:

```text
Source
   │
   └──< Account
            │
            └──< Transaction
                      │
                      ├──> Category
                      ├──> Expense Type
                      └──> Family Member


Classification Rule
        │
        ├──> Category
        ├──> Expense Type
        └──> Family Member


Budget
   │
   └──< Budget Item
              │
              └──> Category
```

Conceptually:

```mermaid
erDiagram
    SOURCE ||--o{ ACCOUNT : contains
    ACCOUNT ||--o{ TRANSACTION : generates

    CATEGORY ||--o{ TRANSACTION : classifies
    EXPENSE_TYPE ||--o{ TRANSACTION : classifies
    FAMILY_MEMBER ||--o{ TRANSACTION : attributes

    CATEGORY ||--o{ CLASSIFICATION_RULE : assigns
    EXPENSE_TYPE ||--o{ CLASSIFICATION_RULE : assigns
    FAMILY_MEMBER ||--o{ CLASSIFICATION_RULE : assigns

    BUDGET ||--o{ BUDGET_ITEM : contains
    CATEGORY ||--o{ BUDGET_ITEM : budgets
```

---

## Transaction Identity & Deduplication

A transaction must have a stable canonical identity.

The model follows these principles:

- Prefer the source transaction identifier when reliable.
- Preserve the source identifier when available.
- Use a deterministic fingerprint when no reliable source identifier exists.
- Do not create a new transaction during reprocessing.
- Do not allow overlapping source files to create duplicate logical transactions.

The identity mechanism must support idempotent ingestion and reprocessing.

---

## Source Traceability

Transactions must preserve enough information to trace them back to their origin.

Minimum lineage information should support:

```text
Source
Account
Source transaction identifier
Source file
```

The exact technical metadata may be extended during implementation.

---

## Data Integrity Rules

The model must enforce the following principles:

### Transaction

- Every transaction has a stable identity.
- Every transaction belongs to an account.
- Every account belongs to a source.
- Transaction amount and date must be valid.
- Financial type must be valid.

### Classification

- Categories must reference controlled Category data.
- Expense Types must reference controlled Expense Type data.
- Family Members must reference controlled Family Member data.
- Classification must be deterministic.
- A classification gap must not invalidate the transaction.

### Budget

- Budget Items belong to a Budget.
- Budget Items reference valid Categories.
- Planned amounts must be valid monetary values.
- Budget data must remain independent from actual transactions.

### Reprocessing

- Reprocessing must preserve transaction identity.
- Reprocessing must not create duplicate financial events.
- Derived classification attributes may change when rules change.

---

## Reference Data

The following are controlled reference datasets:

```text
Sources
Accounts
Categories
Expense Types
Family Members
Classification Rules
```

Reference data should be version-controlled or otherwise managed as controlled configuration.

Reference data must remain separate from transactional data.

---

## Data Ownership

The logical ownership of the main data areas is:

| Data | Role |
|---|---|
| Raw Files | Original source |
| Source / Account | Reference data |
| Transaction | Core financial event |
| Category / Expense Type / Family Member | Classification reference data |
| Classification Rule | Business configuration |
| Budget / Budget Item | Planning data |
| Marts | Derived analytical data |

Derived datasets must not become the source of truth for transactional data.

---

## Model Boundaries

The data model intentionally excludes:

```text
User authentication
Application users
Manual transaction overrides
Machine-learning predictions
Real-time transaction events
External payment processing
```

These capabilities are outside the current functional scope.

---

## Summary

The Fam-Finance data model is centered on the Transaction entity and separates:

```text
Source Data
    ↓
Transactions
    ↓
Classification
    ↓
Analytical Data
```

Reference and configuration data remain separate from financial events:

```text
Reference Data
    ├── Sources
    ├── Accounts
    ├── Categories
    ├── Expense Types
    └── Family Members

Configuration
    └── Classification Rules

Financial Data
    └── Transactions

Planning Data
    └── Budgets

Analytical Data
    ├── mart_expenses
    ├── mart_income
    ├── mart_budget
    └── mart_monthly_financials
```

The model is designed to support deterministic classification, idempotent processing, traceability, reprocessing, and financial analysis while keeping transactional, reference, configuration, planning, and analytical data logically separated.