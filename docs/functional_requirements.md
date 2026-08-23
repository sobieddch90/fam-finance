# Fam-Finance — Functional Requirements

**Version:** 1.1  
**Status:** Defined  
**Last updated:** 2026-08-23

## Purpose

This document defines the functional behavior required for Fam-Finance.

It translates the business requirements into concrete system behaviors covering:

- Financial source ingestion.
- Transaction standardization.
- Transaction identity and deduplication.
- Financial classification.
- Classification rules.
- Classification review and reprocessing.
- Budget management.
- Monthly financial analysis.
- Data quality and traceability.

---

## Source Ingestion

The system must support the ingestion of financial transactions from supported source files.

For each source file, the system must:

- Identify the source.
- Identify the relevant financial account where applicable.
- Preserve the original source file.
- Read the source records.
- Validate the expected source structure.
- Make the source data available for downstream processing.
- Preserve sufficient metadata to trace transactions back to the source file.

A source file must be processed without modifying its original financial content.

---

## Transaction Standardization

The system must transform source-specific transaction structures into a common transaction structure.

Standardization must include, where applicable:

- Consistent field names.
- Consistent data types.
- Transaction date normalization.
- Amount normalization.
- Currency normalization.
- Source identification.
- Account identification.
- Transaction description normalization.
- Source transaction identifier preservation.

The standardized structure must provide the fields required by downstream classification and analytical processes.

---

## Transaction Identity

Each transaction must have a stable internal transaction identifier.

The system must:

- Preserve a reliable source transaction identifier when available.
- Generate a deterministic transaction identifier when a reliable source identifier is unavailable.
- Preserve the transaction identifier across reprocessing.
- Use the identifier to prevent duplicate logical transactions.

Transaction identity must not depend on derived classification attributes.

---

## Deduplication

The system must detect duplicate logical transactions originating from repeated or overlapping source files.

Deduplication must:

- Identify previously processed transactions.
- Prevent duplicate logical transactions from entering the analytical dataset.
- Preserve the original transaction identity.
- Support overlapping source exports.
- Produce deterministic results when the same source data is processed repeatedly.

Where no reliable source identifier exists, the system must use a deterministic transaction fingerprint based on appropriate source attributes.

---

## Financial Transaction Types

The system must classify transactions by financial type.

The supported financial types are:

```text
EXPENSE
INCOME
TRANSFER
```

The classification must determine how each transaction participates in financial calculations.

| Financial Type | Expense Calculations | Income Calculations | Available Funds |
|---|---:|---:|---:|
| EXPENSE | Included | Excluded | Decreases |
| INCOME | Excluded | Included | Increases |
| TRANSFER | Excluded | Excluded | No effect |

---

## Transaction Classification

The system must support deterministic classification of financial transactions.

The classification process must be capable of assigning:

- Category.
- Expense Type.
- Family Member.

Classification must produce the same result when the same transaction data is processed using the same classification rules.

The conceptual flow is:

```text
Transaction
     ↓
Classification Rules
     ↓
Category
Expense Type
Family Member
     ↓
Classification Status
```

---

## Category Classification

The system must assign a Category to applicable expense transactions according to the active classification rules.

Category values must be managed as controlled reference data.

The system must support adding new Categories without modifying the transaction structure.

---

## Expense Type Classification

The system must assign an Expense Type to applicable expense transactions.

Expense Type classification must support:

- Category-based default values.
- Rule-based assignments.
- Deterministic rule priority.

When no higher-priority rule assigns an Expense Type, the applicable Category default may be used.

The conceptual priority is:

```text
Classification Rule
       ↓
Category Default
       ↓
Base / Null Value
```

---

## Family Member Classification

The system must allow a transaction to be assigned to a Family Member independently of Category and Expense Type.

Family Member values must be managed as controlled reference data.

Classification rules must be able to assign Family Member without requiring a specific Category or Expense Type.

---

## Classification Rules

The system must support configurable rules for transaction classification.

Rules may evaluate transaction attributes such as:

- Description.
- Normalized description.
- Amount.
- Source.
- Account.
- Financial type.
- Other supported transaction attributes.

Rules may assign:

- Category.
- Expense Type.
- Family Member.

Each rule must have a deterministic priority.

When multiple rules apply to the same classification attribute, the highest-priority applicable rule must determine the result.

---

## Rule Configuration

Classification rules must be maintained separately from transaction records.

The rule configuration must support:

- Rule identification.
- Rule priority.
- Rule conditions.
- Classification values.
- Rule activation.
- Rule maintenance.

Rules must be configurable without modifying the fundamental transaction structure.

---

## Classification Status

The system must maintain a classification status for transactions.

A transaction that has sufficient information to be classified must be identified as classified.

A valid transaction for which the required classification cannot currently be determined must be identified as:

```text
NEEDS_REVIEW
```

A transaction marked as `NEEDS_REVIEW` must remain available for financial analysis.

---

## Classification Review

The system must support identifying transactions that require classification review.

The review process must allow patterns in unclassified transactions to be identified so that appropriate classification rules can be created or improved.

The functional flow is:

```text
Needs Review
     ↓
Review Transaction
     ↓
Create / Improve Rule
     ↓
Reprocess
     ↓
Updated Classification
```

---

## Reprocessing

The system must support reprocessing transactions using the current classification rules.

Reprocessing must:

- Preserve transaction identity.
- Preserve source information.
- Re-evaluate applicable classification rules.
- Update derived classification attributes.
- Update classification status.
- Resolve eligible `NEEDS_REVIEW` transactions.
- Avoid creating duplicate transactions.

The result of reprocessing must replace the previous derived classification for the same transaction rather than creating a new financial event.

---

## Reprocessing Determinism

Reprocessing the same transaction with the same rule configuration must produce the same classification result.

For example:

```text
Transaction A
      +
Rules Version X
      ↓
Classification Result X
```

Repeated execution with the same inputs must produce the same result.

Changes in classification rules may produce a different derived classification while preserving the transaction identity.

---

## Reference Data

The system must maintain controlled reference data for business classification.

Reference data must include, where applicable:

```text
Categories
Expense Types
Family Members
Financial Types
Accounts
Sources
```

Reference values must be managed independently from individual transaction records.

The system must support adding or modifying reference values without changing the fundamental transaction structure.

---

## Budget Management

The system must support budget planning by financial period.

Budget data must allow:

- Defining a budget period.
- Defining a planned amount.
- Associating planned amounts with an expense Category.
- Retrieving budget values for financial analysis.

Budget data must remain independent from transaction history.

---

## Budget vs Actual

The system must compare actual expenses against the corresponding budget.

The system must support calculating:

```text
Actual
Budget
Variance
Remaining Budget
```

The calculation must be based on classified expense transactions and applicable budget records.

Core calculations are:

```text
Variance
    = Actual - Budget

Remaining Budget
    = Budget - Actual
```

---

## Monthly Financial Analysis

The system must provide monthly financial metrics based on financial transactions and budget information.

At minimum, the monthly analytical dataset must support:

- Total Income.
- Total Expenses.
- Monthly Available Funds.
- Budget.
- Actual Spending.
- Budget Variance.
- Remaining Budget.

Monthly Available Funds must be calculated as:

```text
Monthly Available Funds
    = Income - Expenses
```

Transfers must not affect Monthly Available Funds.

---

## Transaction Traceability

The system must maintain transaction-level traceability throughout processing.

A processed transaction must be traceable to its source through appropriate identifiers and metadata.

Traceability must support identifying:

```text
Source
Account
Source File
Source Transaction
Internal Transaction
```

Derived classification attributes must not break source traceability.

---

## Data Quality

The system must validate important data quality conditions throughout processing.

At minimum, validation must cover:

- Required transaction fields.
- Valid transaction dates.
- Valid amounts.
- Valid financial types.
- Valid reference values.
- Transaction identity.
- Duplicate transactions.
- Classification rule consistency.
- Referential integrity where applicable.

Invalid data must be identified without silently producing incorrect analytical results.

---

## Pipeline Idempotency

Repeated execution with the same source data and configuration must not create unintended duplicates.

The system must satisfy:

```text
Same Input
+
Same Configuration
        ↓
Same Result
```

Idempotency must apply to both transaction ingestion and downstream processing.

---

## Error Handling

The system must distinguish between invalid financial data and transactions that simply require classification.

A valid but unclassified transaction must result in:

```text
NEEDS_REVIEW
```

rather than a pipeline failure.

Technical or structural processing errors must be surfaced as processing errors and must not be silently ignored.

---

## Analytical Data

The system must provide business-ready datasets for financial analysis.

Analytical datasets must support:

- Expense analysis.
- Income analysis.
- Budget analysis.
- Monthly financial analysis.
- Classification analysis.
- Review of transactions requiring classification.

Analytical data must preserve the relationship between financial transactions and their derived business attributes.

---

## Functional Requirements Summary

| ID | Requirement |
|---|---|
| FR-001 | The system must ingest financial transactions from supported source files. |
| FR-002 | The system must preserve source file information required for transaction traceability. |
| FR-003 | The system must standardize source transactions into a common transaction structure. |
| FR-004 | The system must assign a stable internal identifier to each logical transaction. |
| FR-005 | The system must detect and prevent duplicate logical transactions. |
| FR-006 | The system must classify transactions as EXPENSE, INCOME, or TRANSFER. |
| FR-007 | The system must support independent classification of Category, Expense Type, and Family Member. |
| FR-008 | The system must support configurable classification rules. |
| FR-009 | The system must evaluate classification rules according to deterministic priority. |
| FR-010 | The system must support Category-based default Expense Types. |
| FR-011 | The system must identify valid transactions requiring classification review. |
| FR-012 | The system must support reprocessing using the current classification rules. |
| FR-013 | Reprocessing must preserve transaction identity and source traceability. |
| FR-014 | Reprocessing must not create duplicate financial transactions. |
| FR-015 | The system must maintain controlled reference data for classification and financial processing. |
| FR-016 | The system must support budget planning by financial period and Category. |
| FR-017 | The system must calculate actual spending, budget variance, and remaining budget. |
| FR-018 | The system must calculate Monthly Available Funds from Income and Expenses. |
| FR-019 | Transfers must be excluded from income, expense, and Monthly Available Funds calculations. |
| FR-020 | The system must validate key data quality and integrity conditions. |
| FR-021 | The system must produce deterministic results when processing the same inputs and configuration. |
| FR-022 | The system must provide analytical datasets suitable for financial reporting and visualization. |

---

## Status

Functional requirements are considered **defined** at this stage.

The functional requirements establish the expected behavior of the system independently of the specific implementation technologies.