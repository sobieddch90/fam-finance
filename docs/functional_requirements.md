# Fam-Finance — Functional Requirements

## 1. Purpose

This document defines the functional behavior required by Fam-Finance.

The system must implement the following logical flow:

```text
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
```

---

## 2. Input Management

### 2.1 Bank Transactions

The system must ingest transactions from supported financial institutions.

Initial sources:

- BBVA;
- Revolut.

The system must support heterogeneous source formats, including XLSX and CSV files.

Source-specific parsing must be handled during ingestion while downstream analytical models use a common structure.

### 2.2 Cash Transactions

The system must support manually registered cash expenses.

Cash management is intentionally limited to relevant expenses.

The system does not need to track:

- cash withdrawals;
- cash balances;
- physical cash;
- withdrawal reconciliation.

### 2.3 Other Inputs

The system must support protected local inputs for:

- category rules;
- family members;
- budget;
- income.

The category taxonomy is maintained separately as the `dim_category` dbt seed.

---

## 3. Transaction Standardization

All bank and cash transactions must eventually conform to a common analytical structure.

The canonical transaction data must support:

- transaction date;
- original description;
- normalized description;
- amount;
- account/source;
- transaction identity;
- category;
- beneficiary;
- review status.

Source information must remain available for traceability.

Amounts and dates must be standardized before analytical aggregation.

---

## 4. Transaction Identity and Deduplication

The system must generate a deterministic transaction identity when a reliable source identifier is unavailable.

A transaction fingerprint may use attributes such as:

- date;
- description;
- amount;
- account/source.

Duplicate transactions must be identified before they reach the final expense marts.

Deduplication must be deterministic and reproducible.

---

## 5. Description Normalization and Classification

### 5.1 Normalized Description

The system must generate a `normalized_description` before applying the final classification.

Normalization must be configurable through protected rules.

Example:

```text
MERCADONA GIRONA
MERCADONA BARCELONA
```

can be normalized to:

```text
Mercadona
```

No separate normalized-description dimension is required.

### 5.2 Unified Rules

Classification is managed through a protected `category_rules` structure.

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

### 5.3 Rule Priority

The system must support deterministic precedence.

The expected order is:

```text
Specific transaction rule
        ↓
Specific merchant / contextual rule
        ↓
General merchant rule
        ↓
Default classification
```

This allows a merchant such as Amazon to have a general rule while individual transactions can override it.

### 5.4 Default Classification

If no rule matches:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

The transaction must remain available for later review.

---

## 6. Category and Analytical Attributes

The `dim_category` seed is the source of truth for category metadata.

Each category should provide:

- category;
- category group;
- expense type;
- need/want;
- active status.

Transactions should reference the category rather than independently storing these attributes as separate classifications.

This prevents inconsistencies such as a category being simultaneously classified as Fixed and Variable.

---

## 7. Beneficiary

Beneficiary is an optional analytical dimension.

Supported values may include:

- Family;
- individual adults;
- individual children.

The beneficiary is independent from category.

For example:

```text
Category = Shopping
Beneficiary = Child 1
```

When no specific beneficiary is identified:

```text
Beneficiary = Family
```

Beneficiary assignment must be rule-driven rather than requiring a separate classification engine.

---

## 8. Mixed Purchases

The system must recognize that a single payment may contain multiple conceptual purchases.

Examples include:

- multiple family members' clothing in one payment;
- school-related and personal purchases in one retailer transaction;
- several different Amazon purchases represented by a single bank transaction.

The default classification model operates at transaction level.

Where the source provides insufficient detail to split the payment, the transaction should be assigned according to the most appropriate classification rule rather than creating artificial transaction splits.

Specific rules may use date, amount, and description to identify exceptional cases.

Manual transaction splitting is not part of the initial scope unless future requirements demonstrate that it provides sufficient value.

---

## 9. Budget

Budget information must be maintained as protected input data.

The system must support:

- budget by period;
- budget by category;
- budget by category group.

Analytical outputs must allow comparison between:

```text
Budget
Actual
Variance
```

---

## 10. Income

Income must be maintained separately from expense transactions.

The system must support:

- income input;
- income transformation;
- income analysis.

Income must not be represented as an expense category.

---

## 11. Financial Goals

The system must support monthly tracking of:

- Savings;
- Investments;
- Short-Term Goals.

These represent financial allocations rather than ordinary consumption.

Their category metadata is:

```text
Expense Type = Savings
Need / Want = Financial Goal
```

---

## 12. Non-Expense Movements

The system must distinguish expenses from non-expense financial movements.

Examples:

- transfers between accounts;
- debt principal repayment;
- internal movements.

These must not automatically appear in expense marts.

The system is not intended to provide a complete accounting or cash-flow system.

---

## 13. dbt Models

### 13.1 Staging

Staging models must:

- standardize source structures;
- rename fields;
- normalize data types;
- preserve source traceability.

Complex business logic should not be implemented here.

### 13.2 Intermediate

Intermediate models must implement reusable business logic, including:

- transaction identity;
- deduplication;
- amount normalization;
- description normalization;
- classification;
- beneficiary assignment;
- review status.

### 13.3 Marts

Marts must provide business-ready analytical datasets.

Expected marts:

```text
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

---

## 14. Tableau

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

## 15. Functional Acceptance Criteria

The implementation is functionally complete when the system can:

1. Ingest supported bank files.
2. Register relevant cash expenses.
3. Load protected configuration inputs.
4. Standardize transactions into a common structure.
5. Generate transaction identity.
6. Deduplicate transactions.
7. Normalize descriptions.
8. Apply unified deterministic rules.
9. Support specific transaction-level exceptions.
10. Assign categories.
11. Assign beneficiaries when applicable.
12. Default unassigned beneficiaries to Family.
13. Mark unclassified transactions for review.
14. Load and compare budgets against actual spending.
15. Maintain income separately.
16. Track savings, investments, and short-term goals.
17. Exclude non-expense financial movements.
18. Produce business-ready marts.
19. Provide Tableau-compatible analytical datasets.
20. Keep protected personal data outside Git.