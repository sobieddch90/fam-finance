# Fam-Finance - Business Requirements

**Version:** 1.0
**Status:** Defined
**Last updated:** 2026-08-23

## 1. Purpose

Fam-Finance is a personal and family finance data pipeline designed to consolidate financial transactions from different sources into a structured local database, apply deterministic business rules for transaction categorization, and provide reliable data for financial analysis and visualization.

The system must prioritize:

* Data integrity.
* Traceability from source transactions to transformed data.
* Deterministic and reproducible categorization.
* Separation between source data, business rules, transformations, and reporting.
* Local-first data storage.
* Simple maintenance and extensibility.

---

## 2. Scope

The initial scope includes:

* Importing financial transactions from supported source files.
* Standardizing transaction data.
* Storing raw and transformed data in DuckDB.
* Applying business rules to transactions.
* Assigning financial categories.
* Assigning Expense Types.
* Assigning Family Members independently from Category and Expense Type.
* Supporting manual transaction overrides.
* Producing curated datasets for financial reporting and dashboards.
* Maintaining metadata required by the categorization process.

The following are outside the initial scope:

* Automatic machine-learning-based transaction classification.
* PySpark/SparkSQL processing.
* Cloud-based database infrastructure.
* Direct modification of source bank files.
* Real-time transaction ingestion.

---

## 3. Financial Transaction Classification

Each transaction may have several independent classification attributes.

### 3.1 Category

`Category` represents the financial purpose or area to which a transaction belongs.

Categories are maintained in **English** to keep the internal data model homogeneous, regardless of the language used by end users.

Examples may include:

* Housing
* Utilities
* Groceries
* Transportation
* Education
* Healthcare
* Entertainment
* Shopping
* Subscriptions
* Income

However, `Income` and `IGNORE` are not part of the final Category business model.

The previous use of `Income` and `IGNORE` was related to Google Sheets dropdown validation rules and is no longer required by the new architecture.

---

### 3.2 Expense Type

`Expense Type` represents the nature of the financial expense and is an independent classification attribute.

Expense Type must **not** be structurally coupled to:

* Category
* Family Member

A Category may provide a **default Expense Type**, but this is a business-rule convenience and not a database dependency.

For example:

```text
Category → default Expense Type
```

A transaction may therefore receive an Expense Type from Category metadata unless another applicable rule or manual override specifies a different value.

---

### 3.3 Family Member

`Family Member` identifies the person to whom a transaction is financially attributable.

Family Member is an independent classification attribute and must not be structurally coupled to:

* Category
* Expense Type

A transaction may therefore have any valid combination of:

```text
Category
Expense Type
Family Member
```

subject to the applicable business rules.

---

## 4. Categorization Rules

The system must support deterministic rules for automatically classifying transactions.

Rules may assign or override:

* Category
* Family Member
* Expense Type

Rules must be evaluated according to a deterministic priority mechanism.

The categorization process should conceptually follow:

```text
Raw Transaction
       ↓
Standardized Transaction
       ↓
Categorization Rules
       ↓
Category / Family Member / Expense Type
       ↓
Manual Overrides
       ↓
Final Transaction Classification
```

### 4.1 Category Default Expense Type

Category metadata may define a default Expense Type.

The default is applied when no higher-priority rule or manual override provides a different Expense Type.

Therefore:

```text
Category
   ↓
Default Expense Type
```

is a defaulting mechanism, not a hard relationship.

---

### 4.2 Rule Overrides

Rules may explicitly override the default Expense Type supplied by the Category.

For example:

```text
Category = Transportation
Default Expense Type = Variable

Rule match
Expense Type = Fixed
```

The rule-provided value takes precedence over the Category default.

---

### 4.3 Manual Overrides

Manual transaction-level overrides have the highest priority.

The final classification priority is:

```text
Manual Override
      ↓
Rule Assignment
      ↓
Category Default
      ↓
Base / Null Value
```

Manual overrides must persist independently from the automatic categorization process so that re-running the pipeline does not unintentionally remove intentional user decisions.

---

## 5. Classification Independence

The following three concepts must remain independent in the data model:

```text
Category
Expense Type
Family Member
```

Their relationship is therefore conceptual rather than a mandatory relational dependency.

A Category may provide a default Expense Type, but:

* Category does not determine Family Member.
* Family Member does not determine Category.
* Expense Type does not determine Category.
* Expense Type does not determine Family Member.

This separation allows future business rules to evolve without requiring structural changes to the underlying transaction model.

---

## 6. Data Processing Requirements

The pipeline must preserve the distinction between:

### Raw Data

Original imported transaction information.

Raw data should remain as close as possible to the source representation and should not contain business-rule transformations that make reconstruction of the original transaction impossible.

### Standardized Data

Normalized transaction data with consistent field names, data types, formats, and values.

### Business-Enriched Data

Transactions with business classifications and derived attributes applied.

### Reporting Data

Curated datasets optimized for financial analysis and dashboard consumption.

The implementation may use a layered architecture such as:

```text
Raw
 ↓
Cleaned
 ↓
Enriched
 ↓
Gold
```

The exact physical implementation of these layers belongs to the technical architecture and functional/technical requirements rather than this document.

---

## 7. Monthly Available Funds

The official business term for the amount available after considering the applicable monthly financial flows is:

**Monthly Available Funds**

This terminology should be used consistently throughout the project, including:

* Data model documentation.
* Business requirements.
* Functional requirements.
* Transformations.
* Metrics.
* Dashboard definitions.

---

## 8. Data Integrity

The system must ensure that:

* Source transactions are not silently lost during processing.
* Transaction identifiers are stable where possible.
* Transformations are reproducible.
* Business-rule application is deterministic.
* Manual classifications are preserved.
* Re-running the pipeline does not create unintended duplicates.
* Changes in categorization rules can be identified and traced.
* Final reporting data can be traced back to the originating transaction.

---

## 9. Extensibility

The design must allow future additions without requiring major changes to the core transaction model.

Potential future extensions include:

* Additional financial institutions.
* Additional transaction sources.
* New Categories.
* New Expense Types.
* New Family Members.
* Additional categorization rules.
* Additional financial metrics.
* Additional reporting dimensions.
* New dashboarding tools.

The classification model should therefore favor independent dimensions and metadata-driven behavior rather than hard-coded relationships.

---

## 10. Business Requirements Summary

| ID     | Requirement                                                                                                                              |
|--------|------------------------------------------------------------------------------------------------------------------------------------------|
| BR-001 | The system must consolidate financial transactions from supported sources.                                                               |
| BR-002 | The system must allow Category, Expense Type, and Family Member to be assigned independently to a transaction.                           |
| BR-003 | Category may define a default Expense Type for a transaction.                                                                            |
| BR-004 | Categorization rules may independently assign or override Category, Expense Type, and Family Member.                                     |
| BR-005 | Categorization rules must be evaluated according to a deterministic priority.                                                            |
| BR-006 | Manual transaction overrides must have the highest classification priority.                                                              |
| BR-007 | Manual transaction overrides must persist across subsequent pipeline executions.                                                         |
| BR-008 | The system must allow new Categories, Expense Types, and Family Members to be added without modifying the fundamental transaction model. |

---

## 11. Status

Business requirements are considered **defined** at this stage.

The next documentation artifact is:

```text
docs/requirements/functional_requirements.md
```

The functional requirements will translate these business requirements into concrete system behaviors, processing rules, data flows, and acceptance criteria.
