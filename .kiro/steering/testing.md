# Testing Guidelines

## Purpose

This document defines the testing standards and practices for the Fam-Finance project.

The objective is to ensure that changes to the Python pipeline, DuckDB transformations, dbt models, data processing logic, and supporting utilities are reliable, deterministic, and do not introduce regressions.

Testing should focus on **business correctness, data integrity, and reproducibility** rather than maximizing code coverage alone.

---

## General Principles

### 1. Every meaningful change should be testable

Any change that introduces or modifies:

* Business logic
* Data transformations
* Data validation
* Transaction categorization
* Database operations
* File ingestion
* Pipeline behavior
* dbt models
* Configuration that affects processing

should include or update the appropriate tests.

Purely structural changes, documentation changes, or non-functional configuration changes do not necessarily require new tests.

### 2. Tests must be deterministic

Tests must produce the same result regardless of:

* Execution date
* Local machine
* Existing local database state
* Existing source files
* Previous test executions
* External data availability

Tests must not depend on production or personal financial data.

### 3. Tests must be isolated

Tests should not modify:

* Production DuckDB databases
* Original raw files
* User-managed source files
* Production configuration
* External services

Use temporary directories, temporary databases, and test fixtures when required.

### 4. Test behavior, not implementation details

Tests should validate observable behavior and business rules rather than internal implementation details.

Prefer tests such as:

> Given these transactions, the pipeline should produce these normalized transactions.

over tests such as:

> This internal function must call another internal function three times.

This allows the implementation to evolve without unnecessarily breaking the test suite.

---

## Testing Levels

The project should use the following testing levels.

### Unit Tests

Unit tests validate individual functions or small pieces of business logic in isolation.

Use unit tests for:

* Data normalization
* Transaction transformations
* Category assignment rules
* Date handling
* Amount calculations
* Field validation
* Configuration parsing
* Utility functions

Unit tests should use small, explicit input datasets.

They should not require the production database or real financial files.

---

### Integration Tests

Integration tests validate interactions between project components.

Use integration tests for scenarios such as:

* Loading data into DuckDB
* Reading and writing project datasets
* Executing transformation pipelines
* Running multiple pipeline stages together
* Validating the interaction between Python and DuckDB
* Validating dbt models against a test database

Integration tests may use temporary DuckDB databases and temporary filesystem locations.

They should never depend on the user's production data.

---

### Data Quality Tests

Data quality tests validate assumptions about the datasets produced by the pipeline.

Examples include:

* Required columns exist
* Required fields are not null
* Transaction identifiers are unique where applicable
* Amounts have valid numeric values
* Dates are valid
* Categories belong to the allowed domain
* Expected relationships between datasets are preserved
* No unexpected duplicate records are introduced

Data quality tests should be applied at the appropriate transformation layer rather than duplicating the same validation everywhere.

---

### dbt Tests

dbt tests should be used to validate assumptions about transformed datasets and models.

Where appropriate, use:

* Generic schema tests
* `not_null`
* `unique`
* Accepted values
* Relationships
* Custom singular tests for project-specific business rules

dbt tests should focus on **data model correctness and business constraints**.

Do not introduce dbt-specific tests until dbt has been implemented and configured
as part of the project architecture.

Do not duplicate Python unit tests inside dbt when the logic belongs to Python.

---

## Test Organization

Tests should be organized separately from production code.

Recommended structure:

```text
tests/
├── unit/
├── integration/
├── data_quality/
└── fixtures/
```

If dbt is used as a separate transformation layer, dbt-specific tests should remain within the dbt project structure according to dbt conventions.

Test files should use descriptive names that identify the behavior being tested.

Examples:

```text
test_normalize_transactions.py
test_categorize_transactions.py
test_load_transactions.py
test_pipeline_integration.py
```

---

## Test Naming

Test names should describe the expected behavior.

Prefer:

```text
test_transaction_with_matching_rule_is_assigned_category
```

over:

```text
test_category_function
```

For edge cases, explicitly describe the condition:

```text
test_transaction_without_matching_rule_remains_uncategorized
```

```text
test_negative_amount_is_preserved
```

```text
test_duplicate_transaction_is_not_loaded_twice
```

---

## Fixtures and Test Data

Test data should be:

* Small
* Explicit
* Deterministic
* Easy to understand
* Representative of real business scenarios

Use synthetic financial data.

Do not include real personal financial information in:

* Source control
* Test fixtures
* Test snapshots
* Example datasets
* Logs
* Error messages

Fixtures should cover both normal and exceptional cases.

Typical cases include:

* Normal transactions
* Positive and negative amounts
* Missing optional values
* Missing required values
* Duplicate transactions
* Unknown categories
* Transactions without matching categorization rules
* Different date formats where applicable
* Empty datasets

---

## Edge Cases

Business logic should explicitly consider relevant edge cases.

At minimum, tests should consider:

* Empty input
* Single-record input
* Multiple records
* Duplicate records
* Missing values
* Invalid values
* Boundary dates
* Zero amounts
* Negative amounts
* Unexpected categories
* Unknown or unmatched transaction rules

When an edge case represents a known business rule, the test should document that expectation.

---

## Database Testing

DuckDB tests should use isolated databases.

Do not run tests against the project's production DuckDB database.

Prefer temporary databases created for the test or test session.

Example conceptual flow:

```text
Create temporary DuckDB
        ↓
Create required test tables
        ↓
Load fixture data
        ↓
Execute operation/model
        ↓
Assert expected result
        ↓
Dispose temporary database
```

Tests should not rely on the current state of a persistent local database.

---

## File System Testing

Tests involving CSV, XLSX, or other input files should use temporary test files or controlled fixtures.

Do not modify the user's original source files during testing.

When testing ingestion:

```text
Test fixture
    ↓
Temporary input location
    ↓
Pipeline
    ↓
Expected output
```

The original raw data location should remain untouched.

---

## Pipeline Testing

The complete pipeline should be tested at integration level.

A pipeline test should validate that:

1. Input data can be ingested.
2. Data is transformed correctly.
3. Expected datasets are produced.
4. Business rules are applied correctly.
5. No unexpected records are lost or duplicated.
6. The final output satisfies the required data quality constraints.

Pipeline tests should use a small representative dataset rather than the complete personal financial history.

---

## Regression Testing

When a bug is discovered, add a regression test before or together with the fix whenever practical.

The test should reproduce the problematic scenario and verify that the expected behavior is preserved.

Example:

```text
Bug discovered
    ↓
Create minimal reproducible test
    ↓
Confirm test fails
    ↓
Implement fix
    ↓
Confirm test passes
```

This prevents the same business rule from breaking again in future changes.

---

## Assertions

Assertions should verify meaningful outcomes.

Prefer explicit assertions:

```python
assert result["category"] == "Groceries"
```

over assertions that only verify that code executed:

```python
assert result is not None
```

When testing datasets, verify relevant:

* Row counts
* Column names
* Values
* Data types
* Uniqueness
* Nullability
* Business rules

Avoid over-asserting implementation details that are irrelevant to the expected behavior.

---

## External Dependencies

Tests should avoid depending on external services whenever possible.

Tests should not require:

* Internet access
* Google Sheets
* External APIs
* Production credentials
* User authentication
* External databases

If an external dependency must be tested, isolate it behind a clear integration boundary.

The majority of the test suite should remain executable locally and offline.

---

## Test Execution

The project should provide a simple command to execute the test suite.

The preferred test framework is:

```text
pytest
```

The exact command and project configuration should be defined by the project's Python tooling.

At minimum, developers should be able to run:

```bash
pytest
```

to execute the complete Python test suite.

Specific subsets can be executed when developing:

```bash
pytest tests/unit
```

```bash
pytest tests/integration
```

---

## Test Coverage

Code coverage is a useful metric but should not be treated as the primary definition of quality.

Priority should be given to testing:

1. Financial calculations
2. Transaction transformations
3. Categorization logic
4. Data integrity rules
5. Database operations
6. Pipeline behavior
7. Error handling

High coverage of trivial code does not compensate for missing tests around critical financial logic.

---

## Error Handling Tests

Expected failures should be explicitly tested.

Examples:

* Invalid input format
* Missing required columns
* Invalid data types
* Invalid configuration
* Database errors
* Unsupported values
* Malformed source files

Tests should verify both:

* The failure occurs.
* The failure is handled or reported as expected.

Avoid silently swallowing errors merely to make tests pass.

---

## Test Independence

Tests must be independent from each other.

A test must not require another test to have executed previously.

Avoid:

* Shared mutable state
* Persistent test databases
* Test-order dependencies
* Reliance on previous generated files
* Global configuration modified by another test

Each test should establish the state it requires.

---

## Definition of Done for Code Changes

A code change is considered sufficiently tested when:

* Relevant unit tests exist or existing tests adequately cover the change.
* Integration tests are added when component interaction is affected.
* Data quality tests are added when data assumptions change.
* Relevant dbt tests are updated when dbt models or data contracts change.
* Edge cases are considered.
* Existing tests continue to pass.
* Tests do not depend on production data.
* Tests do not modify user data.
* No sensitive financial information is introduced into test fixtures.

---

## Kiro Implementation Guidelines

When generating or modifying code, Kiro should:

1. Identify which behavior is being changed.
2. Determine the appropriate testing level.
3. Reuse existing test patterns before introducing new ones.
4. Add or update tests for meaningful behavior changes.
5. Prefer small deterministic fixtures.
6. Avoid using real personal financial data.
7. Use temporary databases and filesystem locations for integration tests.
8. Add regression tests when fixing bugs.
9. Run the relevant tests after implementation.
10. Avoid changing existing tests solely to make a failing implementation pass.
11. Preserve the project's existing testing conventions.
12. Keep tests readable and focused on business behavior.

Kiro should not consider an implementation complete solely because the code executes successfully. The relevant automated tests and data quality validations should also pass.
