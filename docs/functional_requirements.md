# Fam-Finance — Functional Requirements

**Version:** 1.0
**Status:** Defined
**Last updated:** 2026-08-23

---

# 1. Purpose

This document defines the functional requirements of Fam-Finance.

It describes **what the system must do** to satisfy the business requirements.

It does not define implementation details such as:

- Programming languages.
- Database engines.
- Transformation frameworks.
- Directory structures.
- Deployment mechanisms.

Those decisions are defined in `architecture.md`.

---

# 2. Scope

Fam-Finance shall provide a local financial data pipeline capable of:

1. Importing financial source files.
2. Standardizing transaction data.
3. Preserving source traceability.
4. Preventing duplicate transactions.
5. Classifying expenses using configurable rules.
6. Identifying transactions that require review.
7. Reprocessing pending transactions after classification rules are improved.
8. Managing income independently from expenses.
9. Managing budgets independently from transactions.
10. Producing analytical datasets for financial reporting.
11. Supporting monthly financial analysis.
12. Maintaining reproducible and deterministic processing.

---

# 3. Functional Domains

The system is divided into the following functional domains:

```text
Source Management
       ↓
Transaction Processing
       ↓
Expense Classification
       ↓
Income
       ↓
Budget
       ↓
Financial Analytics
```

Supporting all domains:

```text
Reference Data
Data Quality
Traceability
Reprocessing
```

---

# 4. Source File Management

## FR-001 — Source File Import

The system shall allow financial data to be imported from supported source files.

Initial supported formats may include:

```text
CSV
Excel
```

The source format must be transformed into the system's standardized transaction structure.

---

## FR-002 — Source Identification

Each imported source must identify:

```text
Source
Account
```

The controlled filename convention is:

```text
<source>_<account>.csv
```

The source and account represented by the file must be associated with the imported records.

---

## FR-003 — Raw Preservation

The system shall preserve the original imported financial data before business transformations are applied.

Raw data must remain available for downstream reprocessing and reconstruction.

---

## FR-004 — Raw Period Organization

Raw source files shall be organized by financial period using:

```text
raw/YYYY-MM/
```

The period corresponds to the source file's reporting period.

The Raw organization must not require additional source/account subfolders.

---

## FR-005 — Source File Replacement

When a newer export represents the same source period, the latest valid source file may replace the previous version.

The processing system must ensure that replacing a source file does not result in duplicate logical transactions.

---

# 5. Transaction Processing

## FR-006 — Standardized Transactions

The system shall transform source-specific transaction structures into a standardized transaction representation.

The standardized representation shall contain the information required for:

- Transaction identification.
- Financial analysis.
- Expense classification.
- Source traceability.
- Monthly aggregation.

---

## FR-007 — Transaction Identity

Each logical transaction shall have a stable `transaction_id`.

The transaction identity must remain stable when the transaction is:

- Reprocessed.
- Reclassified.
- Included in a new analytical build.

Changing classification must not create a new transaction.

---

## FR-008 — Source Transaction Identity

Where available, the system shall preserve the source transaction identifier.

The system shall maintain sufficient information to associate a processed transaction with its original source record.

---

## FR-009 — Source Traceability

Each transaction shall remain traceable to its originating source.

Relevant source information shall be preserved, including where applicable:

```text
Source
Account
Source file
Source transaction identifier
Original transaction description
```

Source-specific information that is relevant to financial analysis shall not be unnecessarily discarded.

---

## FR-010 — Transaction Date

Each transaction shall contain a valid `transaction_date`.

The transaction date shall be the basis for time-based financial analysis.

---

## FR-011 — Financial Period

The analytical period shall be derived from `transaction_date`.

The system shall not require a manually maintained period value for standard transaction processing.

The resulting period follows:

```text
transaction_date
        ↓
YYYY-MM
```

---

## FR-012 — Amount

Each transaction shall contain a normalized financial amount.

The system shall preserve the sign and financial meaning of the source amount according to the standardized transaction convention.

---

## FR-013 — Description

The system shall preserve the original transaction description.

Where required for classification, a normalized representation of the description may also be generated.

The original description must remain available for traceability.

---

# 6. Transaction Deduplication

## FR-014 — Duplicate Detection

The system shall detect duplicate logical transactions.

Duplicate detection shall use the strongest available transaction identity information.

Where no reliable source identifier exists, a deterministic identity mechanism may be derived from relevant transaction attributes.

---

## FR-015 — Idempotent Processing

Processing the same source data multiple times shall not create duplicate logical transactions.

The expected behavior is:

```text
Same source
    +
Same processing rules
    ↓
Same logical transactions
```

---

## FR-016 — Overlapping Source Exports

The system shall support source files whose transaction periods overlap.

For example:

```text
January export
January–February export
February export
```

Overlapping records must not result in duplicate logical transactions.

---

# 7. Expense Transactions

## FR-017 — Expense Transaction Domain

The transaction dataset shall represent expense transactions.

Income and budget information shall not be mixed into the expense transaction domain.

---

## FR-018 — Expense Classification

Expense transactions shall support classification through:

```text
Category
Expense Type
Family Member
```

These attributes shall be independently assignable.

---

# 8. Category Management

## FR-019 — Categories

The system shall support a controlled set of expense Categories.

Categories shall use English names for consistency across the project.

---

## FR-020 — Category Assignment

The system shall assign a Category to an expense transaction according to the applicable classification rules.

---

## FR-021 — Unclassified Category

When no applicable categorization rule can classify a transaction, the system shall assign:

```text
Category = Other Expenses
```

The transaction shall also be marked:

```text
Review Status = Needs Review
```

---

# 9. Expense Type Management

## FR-022 — Expense Types

The system shall support Expense Types independently from Categories.

An Expense Type represents a different classification dimension and shall not be inherently dependent on a Category.

---

## FR-023 — Expense Type Assignment

The system shall assign an Expense Type independently according to the applicable business rules.

A change to Category must not inherently require a change to Expense Type.

---

# 10. Family Member Assignment

## FR-024 — Family Member

The system shall support assigning an expense transaction to a Family Member when applicable.

Family Member shall remain an independent classification dimension.

---

## FR-025 — Independent Classification Dimensions

The system shall not assume a fixed relationship between:

```text
Category
Expense Type
Family Member
```

Each dimension may be determined independently by the applicable rules.

---

# 11. Categorization Rules

## FR-026 — Rule-Based Classification

The system shall classify transactions using configurable categorization rules.

Rules shall be evaluated deterministically.

The same transaction evaluated against the same rules shall produce the same classification result.

---

## FR-027 — Rule Inputs

Categorization rules may use relevant transaction attributes such as:

```text
Description
Normalized Description
Amount
Source
Account
Financial Type
Other standardized transaction attributes
```

---

## FR-028 — Rule Priority

Where multiple rules may apply, the system shall use a deterministic rule evaluation order.

Rule priority must be explicit and reproducible.

---

## FR-029 — Rule Configuration

Classification rules shall be maintained as controlled reference/configuration data rather than being embedded directly into individual transaction records.

---

# 12. Pending Transactions

## FR-030 — Pending Classification

Transactions that cannot be fully classified shall remain in the system.

They shall not be discarded because classification is incomplete.

The minimum unresolved state is:

```text
Category = Other Expenses
Review Status = Needs Review
```

---

## FR-031 — Pending Review

The system shall allow pending transactions to be identified for review.

The purpose of review is to identify patterns that may justify creating or improving categorization rules.

---

## FR-032 — Rule-Based Resolution

Pending transactions shall be resolved by improving or adding categorization rules.

The system shall not use transaction-specific manual overrides as part of the classification model.

---

# 13. Reprocessing

## FR-033 — Pending Reprocessing

The system shall support reprocessing transactions marked as:

```text
Needs Review
```

after categorization rules have been updated.

---

## FR-034 — Reprocessing Behavior

During reprocessing, the system shall:

1. Load the current categorization rules.
2. Evaluate pending transactions.
3. Update their derived classification attributes.
4. Update their review status.
5. Preserve the original transaction identity.
6. Make the updated transactions available to downstream analytical models.

Conceptually:

```text
Needs Review
      ↓
Updated Rules
      ↓
Reprocess
      ↓
New Classification
      ↓
Updated Analytical Data
```

---

## FR-035 — Reprocessing Idempotency

Reprocessing the same pending transactions using unchanged rules shall not create duplicate transactions.

---

## FR-036 — Closed Periods

Closed financial periods shall not be automatically reprocessed as part of normal processing.

Reprocessing of closed periods shall require an explicit operation.

This prevents historical financial results from changing unexpectedly.

---

# 14. Review Status

## FR-037 — Review Status

Expense transactions shall support a review status indicating whether classification requires attention.

At minimum, the system shall distinguish:

```text
Classified
Needs Review
```

---

## FR-038 — Review Status Updates

A transaction marked `Needs Review` shall transition to a classified state when applicable rules successfully classify it.

The review status shall therefore reflect the current classification state rather than historical review activity.

---

# 15. Income

## FR-039 — Income Separation

Income shall be managed independently from expense transactions.

Income shall not be categorized using the expense Category / Expense Type classification system unless explicitly required by a future business requirement.

---

## FR-040 — Income Records

The system shall maintain sufficient information to support:

```text
Income amount
Income date
Income period
Source
Account
```

---

## FR-041 — Income Analysis

The system shall provide income data suitable for monthly financial analysis.

---

# 16. Transfers

## FR-042 — Transfer Identification

Financial transfers shall be distinguishable from income and expenses.

Transfers shall use:

```text
Financial Type = TRANSFER
```

---

## FR-043 — Transfer Exclusion

Transfers shall not be included in:

```text
Income totals
Expense totals
Available Funds calculations
```

---

# 17. Budget

## FR-044 — Budget Management

The system shall support budget information independently from actual financial transactions.

---

## FR-045 — Budget Structure

Budget data shall support analysis by the relevant budgeting dimensions, including:

```text
Period
Category
Budget amount
```

Additional dimensions may be supported where defined by the business requirements.

---

## FR-046 — Budget vs Actual

The system shall support comparison between:

```text
Budget
Actual Expenses
```

for the applicable financial period.

---

## FR-047 — Budget Independence

Budget values shall not modify or overwrite historical transaction data.

---

# 18. Monthly Financial Analysis

## FR-048 — Monthly Aggregation

The system shall support monthly aggregation of:

```text
Income
Expenses
Budget
```

using the transaction/budget period.

---

## FR-049 — Available Funds

The system shall calculate Available Funds as:

```text
Available Funds
    = Income - Expenses
```

Transfers shall be excluded.

---

## FR-050 — Budget Variance

The system shall support calculation of budget variance:

```text
Variance
    = Actual - Budget
```

---

## FR-051 — Remaining Budget

The system shall support calculation of:

```text
Remaining Budget
    = Budget - Actual
```

---

# 19. Analytical Outputs

## FR-052 — Expense Dataset

The system shall provide an analytical expense dataset containing the information required to analyze:

```text
Expenses
Categories
Expense Types
Family Members
Periods
Sources
Accounts
Review Status
```

---

## FR-053 — Income Dataset

The system shall provide an analytical income dataset suitable for:

```text
Monthly analysis
Source analysis
Account analysis
Financial summaries
```

---

## FR-054 — Budget Dataset

The system shall provide an analytical budget dataset suitable for:

```text
Budget analysis
Budget vs Actual
Monthly financial reporting
```

---

## FR-055 — Monthly Financial Dataset

The system shall provide a consolidated monthly financial dataset suitable for dashboarding and financial analysis.

It shall support at minimum:

```text
Income
Expenses
Budget
Available Funds
Budget Variance
Remaining Budget
```

---

# 20. Data Quality

## FR-056 — Source Validation

The system shall validate imported source data before it is used for downstream financial processing.

Validation shall identify invalid or incomplete source records where applicable.

---

## FR-057 — Required Data

Transactions shall contain the minimum fields required to:

- Identify the transaction.
- Determine the transaction date.
- Determine the amount.
- Identify its source.
- Perform required financial analysis.

---

## FR-058 — Invalid Records

Invalid source records shall not silently become valid financial transactions.

The system shall make validation failures identifiable through processing results or logs.

---

## FR-059 — Classification Quality

The system shall distinguish between:

```text
Invalid data
```

and:

```text
Valid transaction without a matching classification rule
```

A valid but unclassified transaction shall become:

```text
Other Expenses
Needs Review
```

rather than being treated as a processing failure.

---

# 21. Traceability

## FR-060 — Source Lineage

The system shall preserve enough lineage information to trace an analytical transaction back to its source data.

At minimum, lineage should support:

```text
Transaction
    ↓
Source record
    ↓
Source file
```

---

## FR-061 — Derived Attributes

Derived attributes such as:

```text
Category
Expense Type
Family Member
Review Status
Period
```

shall be distinguishable from source attributes.

This ensures that derived values can be recalculated without losing original source information.

---

# 22. Reproducibility

## FR-062 — Rebuildable Data

The system shall allow processed analytical datasets to be rebuilt from preserved source data and controlled configuration.

Conceptually:

```text
Raw
 ↓
Transformations
 ↓
Analytical Data
```

---

## FR-063 — Deterministic Results

Given:

```text
Same source data
+
Same configuration
+
Same transformation logic
```

the system shall produce equivalent analytical results.

---

# 23. Processing Control

## FR-064 — New Data Processing

Normal processing shall identify and process new source data without unnecessarily duplicating previously processed transactions.

---

## FR-065 — Pending Processing

Normal processing shall be able to identify transactions requiring classification review.

Pending transactions may subsequently be reprocessed after rules are updated.

---

## FR-066 — Full Rebuild

The system shall support a controlled full rebuild of derived datasets.

A full rebuild shall recreate downstream data from preserved source data and current transformation logic.

---

# 24. Functional Boundaries

The following capabilities are explicitly outside the current functional scope:

```text
Manual transaction-specific classification overrides
Machine-learning transaction classification
Real-time transaction ingestion
Multi-user transaction editing
Cloud-based financial data storage
Automatic closed-period reclassification
Complex automatic transfer matching
```

These capabilities may only be introduced through future requirements.

---

# 25. Functional Requirements Summary

The core functional flow is:

```text
1. Import source files
          ↓
2. Preserve source data
          ↓
3. Standardize transactions
          ↓
4. Identify duplicates
          ↓
5. Classify expenses
          ↓
6. Mark unresolved transactions
          ↓
7. Improve classification rules
          ↓
8. Reprocess pending transactions
          ↓
9. Produce analytical datasets
          ↓
10. Analyze income, expenses and budget
```

The fundamental classification workflow is:

```text
Transaction
     ↓
Classification Rules
     ↓
 ┌───────────────┐
 │ Classification│
 │   successful? │
 └───────┬───────┘
         │
    ┌────┴────┐
   Yes        No
    ↓          ↓
Classified  Other Expenses
              +
           Needs Review
              │
              ↓
        Improve Rules
              │
              ↓
        Reprocess Pending
              │
              ↓
          Classified
```

The fundamental financial analysis model is:

```text
Income ─────────────┐
                    │
Expenses ───────────┼──→ Monthly Financials
                    │
Budget ─────────────┘
```

Transfers remain outside the income and expense calculations.

---

# 26. Requirement Traceability

The functional requirements support the main business capabilities as follows:

| Business Capability | Functional Requirements |
|---|---|
| Import financial data | FR-001 – FR-005 |
| Standardize transactions | FR-006 – FR-013 |
| Prevent duplicates | FR-014 – FR-016 |
| Categorize expenses | FR-017 – FR-029 |
| Handle pending transactions | FR-030 – FR-038 |
| Reprocess pending transactions | FR-033 – FR-036 |
| Manage income | FR-039 – FR-041 |
| Handle transfers | FR-042 – FR-043 |
| Manage budgets | FR-044 – FR-047 |
| Monthly financial analysis | FR-048 – FR-051 |
| Analytical outputs | FR-052 – FR-055 |
| Data quality | FR-056 – FR-059 |
| Traceability | FR-060 – FR-061 |
| Reproducibility | FR-062 – FR-063 |
| Processing control | FR-064 – FR-066 |

---

# 27. Functional Requirement Principles

Fam-Finance must remain:

```text
Deterministic
Idempotent
Traceable
Reproducible
Rule-based
Reviewable
```

The system resolves classification gaps through:

```text
Review
  ↓
Rule improvement
  ↓
Reprocessing
```

rather than through transaction-specific manual overrides.

The functional design therefore separates:

```text
Source Data
      ↓
Derived Transaction Data
      ↓
Analytical Data
```

while keeping the original financial information available for reconstruction and auditability.