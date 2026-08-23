# Fam-Finance — Business Requirements

**Version:** 1.1  
**Status:** Defined  
**Last updated:** 2026-08-23

## Purpose

Fam-Finance is a personal and family finance data pipeline designed to consolidate financial transactions from different sources, apply deterministic business rules for transaction classification, and provide reliable data for financial analysis and visualization.

The system must prioritize:

- Data integrity.
- Traceability from source transactions to analytical data.
- Deterministic and reproducible classification.
- Separation between financial data, business rules, and reporting.
- Local-first data ownership.
- Simple maintenance and extensibility.

---

## Scope

The initial scope includes:

- Importing financial transactions from supported source files.
- Standardizing transaction data.
- Classifying financial transactions using deterministic business rules.
- Assigning Categories.
- Assigning Expense Types.
- Assigning Family Members independently from Category and Expense Type.
- Identifying Income, Expenses, and Transfers.
- Identifying transactions that require review.
- Reprocessing transactions after classification rules are improved.
- Producing curated datasets for financial reporting and dashboards.
- Maintaining the reference and configuration data required by the classification process.
- Supporting budget and actual-vs-budget analysis.
- Providing monthly financial metrics, including Monthly Available Funds.

---

## Financial Transaction Classification

Each transaction may have several independent classification attributes.

### Category

`Category` represents the financial purpose or area to which an expense belongs.

Categories are maintained in **English** to keep the internal data model homogeneous, regardless of the language used by end users.

Examples may include:

- Housing
- Utilities
- Groceries
- Transportation
- Education
- Healthcare
- Entertainment
- Shopping
- Subscriptions

### Expense Type

`Expense Type` represents the nature of a financial expense and is an independent classification attribute.

Expense Type must not be structurally coupled to:

- Category.
- Family Member.

A Category may provide a default Expense Type as a business-rule convenience.

For example:

```text
Category
   ↓
Default Expense Type
```

A transaction may receive an Expense Type from the applicable Category default unless a higher-priority classification rule provides another value.

### Family Member

`Family Member` identifies the person to whom a transaction is financially attributable.

Family Member is an independent classification attribute and must not be structurally coupled to:

- Category.
- Expense Type.

A transaction may therefore have any valid combination of:

```text
Category
Expense Type
Family Member
```

subject to the applicable business rules.

---

## Categorization Rules

The system must support deterministic rules for automatically classifying transactions.

Rules may assign:

- Category.
- Expense Type.
- Family Member.

Rules must be evaluated according to a deterministic priority mechanism.

The categorization process conceptually follows:

```text
Transaction
     ↓
Classification Rules
     ↓
Category / Expense Type / Family Member
     ↓
Classification Status
```

### Category Default Expense Type

Category metadata may define a default Expense Type.

The default is used when no applicable classification rule provides a different Expense Type.

Therefore:

```text
Category
   ↓
Default Expense Type
```

is a defaulting mechanism rather than a mandatory dependency.

### Rule Priority

When multiple rules may apply, the system must use a deterministic priority mechanism.

A higher-priority applicable rule takes precedence over a lower-priority rule.

The classification process must therefore produce the same result when executed repeatedly with the same transaction data and rules.

---

## Classification Review

A valid transaction may remain unclassified when no applicable rule can determine its business attributes.

Such transactions remain available for financial analysis and are identified as requiring review.

The initial review state is:

```text
review_status = NEEDS_REVIEW
```

The resolution process is:

```text
Needs Review
     ↓
Review transaction patterns
     ↓
Improve or add classification rules
     ↓
Reprocess
     ↓
Classified Transaction
```

The rule system is the source of truth.

---

## Classification Independence

The following concepts must remain independent:

```text
Category
Expense Type
Family Member
```

Their relationship is conceptual rather than a mandatory dependency.

A Category may provide a default Expense Type, but:

- Category does not determine Family Member.
- Family Member does not determine Category.
- Expense Type does not determine Category.
- Expense Type does not determine Family Member.

This separation allows classification rules to evolve without requiring structural changes to the core transaction model.

---

## Financial Transaction Types

Transactions must be distinguishable by their financial nature.

The initial financial types are:

```text
EXPENSE
INCOME
TRANSFER
```

These types determine how transactions participate in financial analysis.

| Financial Type | Expense | Income | Available Funds |
|---|---:|---:|---:|
| EXPENSE | Yes | No | Decreases |
| INCOME | No | Yes | Increases |
| TRANSFER | No | No | No effect |

Transfers do not participate in income or expense totals.

---

## Budget Management

The system must support planned financial spending independently from actual transactions.

Budget data must allow:

- Defining planned spending for a period.
- Assigning planned amounts to expense Categories.
- Comparing actual spending against planned amounts.
- Calculating budget variance.
- Calculating remaining budget.

Budget data remains independent from historical transactions.

Core concepts are:

```text
Budget
   ↓
Budget Item
   ↓
Category
```

---

## Monthly Financial Analysis

The system must provide monthly financial analysis based on income, expenses, and budget data.

The official business term for the amount available after considering applicable monthly financial flows is:

**Monthly Available Funds**

The calculation is:

```text
Monthly Available Funds
    = Income - Expenses
```

Transfers do not participate in this calculation.

The system must also support:

```text
Variance
    = Actual - Budget

Remaining Budget
    = Budget - Actual
```

The terminology **Monthly Available Funds** should be used consistently throughout the project.

---

## Data Integrity & Traceability

The system must ensure that:

- Source transactions are not silently lost during processing.
- Transaction identifiers remain stable across reprocessing.
- Financial transactions can be traced to their originating source.
- Classification is deterministic.
- Classification rules produce reproducible results.
- Reprocessing does not create duplicate financial events.
- Overlapping source files do not create duplicate logical transactions.
- Changes to classification rules can be applied through reprocessing.
- Historical transaction identity is preserved when derived classifications change.
- Analytical results can be traced back to their originating transactions.

---

## Reprocessing

The system must support reprocessing of transactions when classification rules are added or modified.

Reprocessing must:

- Apply the current classification rules.
- Preserve transaction identity.
- Preserve source information.
- Update derived classification attributes when applicable.
- Resolve transactions previously marked as `NEEDS_REVIEW` when sufficient rules become available.
- Avoid creating duplicate financial events.

The desired behavior is:

```text
Same Transaction
      +
Updated Rules
      ↓
Updated Classification
```

---

## Extensibility

The business model must allow future additions without requiring major changes to the core transaction model.

Potential future extensions include:

- Additional financial institutions.
- Additional transaction sources.
- New Categories.
- New Expense Types.
- New Family Members.
- Additional classification rules.
- Additional financial metrics.
- Additional reporting dimensions.
- New dashboarding tools.

The classification model should therefore favor independent dimensions and configurable business rules rather than hard-coded relationships.

---

## Business Requirements Summary

| ID | Requirement |
|---|---|
| BR-001 | The system must consolidate financial transactions from supported sources. |
| BR-002 | The system must preserve traceability between analytical transactions and their originating sources. |
| BR-003 | The system must identify transactions as EXPENSE, INCOME, or TRANSFER. |
| BR-004 | The system must allow Category, Expense Type, and Family Member to be assigned independently to a transaction. |
| BR-005 | Category may define a default Expense Type for an expense transaction. |
| BR-006 | Classification rules may independently assign Category, Expense Type, and Family Member. |
| BR-007 | Classification rules must be evaluated according to a deterministic priority. |
| BR-008 | The system must identify valid transactions that cannot currently be classified as requiring review. |
| BR-009 | The system must support reprocessing when classification rules are added or modified. |
| BR-010 | Reprocessing must preserve transaction identity and must not create duplicate financial events. |
| BR-011 | The system must support budget planning and actual-vs-budget analysis. |
| BR-012 | The system must provide Monthly Available Funds as a core financial metric. |
| BR-013 | The system must allow new Categories, Expense Types, Family Members, and classification rules to be added without modifying the fundamental transaction model. |

---

## Status

Business requirements are considered **defined** at this stage.

The next documentation artifact is:

```text
docs/functional_requirements.md
```

The functional requirements translate these business requirements into concrete system behaviors, processing rules, data flows, and acceptance criteria.