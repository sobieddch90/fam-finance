# Fam-Finance — Testing Steering

## Testing Philosophy

Testing must provide confidence in:

- ingestion;
- schema integrity;
- database operations;
- transformations;
- classification;
- data quality;
- pipeline reproducibility.

Tests should prioritize business-critical behavior over implementation details.

## Test Structure

Tests should be organized conceptually as:

```text
tests/
├── unit/
├── integration/
└── ...
```

Unit tests should validate isolated functions.

Integration tests should validate interactions between components such as:

```text
Python → DuckDB
DuckDB → dbt
```

## Python Unit Tests

Readers must be tested independently from the database.

Tests should cover:

- valid input files;
- expected columns;
- data types;
- empty files;
- malformed files;
- source-specific parsing;
- expected normalization of technical fields.

Reader tests should use controlled fixtures rather than personal financial files.

## Writer / Loader Tests

Database loading tests should verify:

- tables are created correctly;
- expected schemas exist;
- rows are loaded;
- repeated execution does not create unintended duplicates;
- invalid data is rejected or handled explicitly;
- connections are correctly managed.

## DuckDB Tests

Tests should verify:

- database path configuration;
- database initialization;
- connection handling;
- table creation;
- schema integrity;
- expected persistence behavior.

Do not use the production personal database for automated tests.

Tests should use temporary or isolated databases where practical.

## dbt Tests

dbt tests should validate:

- primary key uniqueness where applicable;
- non-null required fields;
- valid category references;
- valid beneficiary references;
- valid expense types;
- valid need/want values;
- valid review statuses;
- absence of unexpected duplicates.

## Category Tests

`dim_category` must be validated as reference data.

Tests should verify:

- category identifiers are unique;
- required category attributes are populated;
- category values are valid;
- expense type values are valid;
- need/want values are valid;
- inactive categories are handled correctly.

## Classification Tests

Classification logic is business-critical.

Tests should cover:

### General Rules

A transaction matching a general rule receives the expected:

```text
normalized_description
category
beneficiary
```

### Specific Rules

A specific rule must override a general rule when both match.

Example:

```text
General:
Amazon → Shopping

Specific:
Amazon + date + amount → Shopping + Child 1
```

The specific rule must win.

### Default Classification

An unmatched transaction must become:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

## Normalized Description Tests

Tests should verify that equivalent merchant descriptions can resolve to the same normalized description.

Example:

```text
MERCADONA GIRONA
MERCADONA BARCELONA
```

should be able to resolve to:

```text
Mercadona
```

when configured by the rules.

Normalization must occur before final classification.

## Deduplication Tests

Tests must verify that duplicate transactions are detected consistently.

Test cases should include:

- exact duplicates;
- transactions with different source identifiers but identical fingerprint attributes;
- legitimate similar transactions that must remain separate.

The deduplication logic must be deterministic.

## Beneficiary Tests

Tests should verify:

- specific beneficiary assignment;
- Family default;
- independence between category and beneficiary;
- valid family member references.

Do not create category-specific beneficiary dimensions.

## Amount Tests

Tests must verify:

- source-specific signs are normalized;
- analytical expense amounts are positive;
- zero or invalid amounts are handled according to defined rules.

## Mixed Purchase Tests

The initial implementation must not automatically split a transaction into multiple rows.

Tests should verify that a mixed or ambiguous transaction remains at the transaction grain unless explicit future functionality is introduced.

## Budget Tests

Tests should verify:

- budget records have valid categories;
- periods are valid;
- amounts are valid;
- budget data can be joined to analytical category metadata;
- budget and actual measures do not create unintended duplication.

## Mart Tests

Marts must be tested at their defined grain.

### `mart_expenses`

Expected grain:

```text
One classified expense transaction
```

Tests should verify:

- no unintended duplicates;
- valid categories;
- valid beneficiaries;
- positive expense amounts;
- valid review status.

### `mart_budget`

Expected grain:

```text
One budget allocation for a category and period
```

### `mart_income`

Income must remain separate from expenses.

### `mart_monthly_financials`

Tests must verify that:

- income is not double-counted;
- expenses are not double-counted;
- savings/investments/short-term goals remain distinguishable;
- budget values are not duplicated by joins.

## Privacy Tests

Automated tests must never depend on real personal financial data.

Test fixtures should use synthetic data.

Personal files should remain outside the repository.

## Regression Testing

Every meaningful change to:

- readers;
- writers;
- schemas;
- classification;
- category rules interface;
- dbt models;
- marts

should be followed by the relevant unit and integration tests.

Classification changes should include regression tests for previously supported cases.

## Required Validation

Before considering an implementation complete, run:

```text
pytest
ruff check .
dbt test
```

When applicable, also execute the full local pipeline and validate that expected tables and marts are generated.

All existing tests must continue to pass unless a requirement explicitly changes the expected behavior.