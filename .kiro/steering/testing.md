# Fam-Finance — Testing Steering

## 1. Testing Philosophy

Testing is required to ensure that financial data is processed:

- correctly;
- deterministically;
- reproducibly;
- safely;
- without silent data corruption.

Because this is a personal finance system, incorrect transformations can directly affect financial decisions.

Tests should prioritize correctness and data integrity over excessive test volume.

---

## 2. Testing Layers

Testing should exist at multiple levels:

    Unit Tests
        ↓
    Integration Tests
        ↓
    dbt Data Tests
        ↓
    End-to-End Pipeline Validation

Each layer should have a clear responsibility.

---

## 3. Unit Tests

Unit tests should validate isolated Python behavior.

Important areas include:

- file discovery;
- source identification;
- source configuration;
- CSV parsing;
- XLSX parsing;
- data-contract loading;
- schema validation;
- date parsing;
- amount parsing;
- canonicalization;
- transaction fingerprint generation;
- configuration handling.

Tests should use synthetic or minimal fixture data.

---

## 4. Reader Tests

Every supported format reader must have tests.

For CSV readers, test:

- valid CSV input;
- required columns;
- optional columns;
- invalid columns;
- malformed records;
- date parsing;
- amount parsing;
- empty files where relevant.

For XLSX readers, test:

- valid workbook;
- expected worksheet;
- header row handling;
- required columns;
- date parsing;
- amount parsing;
- malformed structure.

Do not require real personal bank files for reader unit tests.

---

## 5. Source Configuration Tests

Source-specific configurations must be tested independently from the reader implementation.

For example:

    Generic XLSX Reader
            +
    BBVA Configuration

and:

    Generic CSV Reader
            +
    Revolut Configuration

should be independently testable.

Adding another institution using an existing format should primarily require configuration and corresponding configuration tests.

---

## 6. Data Contract Tests

Each data contract must be validated.

Initial contracts:

    bbva.yaml
    revolut.yaml
    categories.yaml
    budget.yaml
    income.yaml
    family_members.yaml
    category_rules.yaml

Tests should verify:

- contract can be loaded;
- required fields are defined;
- supported types are valid;
- invalid input is rejected;
- valid input is accepted;
- contract changes do not silently break ingestion.

The tests must not contain real personal data.

---

## 7. Validation Tests

Validation tests should explicitly cover common failures.

Examples:

- missing required column;
- unexpected structure;
- invalid date;
- invalid amount;
- invalid categorical value;
- malformed record;
- unsupported file format;
- empty required field;
- invalid configuration.

The expected behavior is explicit failure with a useful error message.

---

## 8. Canonicalization Tests

Canonicalization tests must verify that different source structures produce the expected common transaction representation.

Example:

    BBVA XLSX
        ↓
    Canonical Transaction

and:

    Revolut CSV
        ↓
    Canonical Transaction

should produce equivalent canonical field semantics where the underlying transaction information is equivalent.

---

## 9. Transaction Identity Tests

Transaction fingerprint generation must be deterministic.

Tests should verify:

- identical relevant inputs produce identical fingerprints;
- materially different inputs produce different fingerprints;
- source/account information is incorporated where required;
- the implementation does not rely on random values.

---

## 10. Deduplication Tests

Tests must verify:

- duplicate transactions are identified;
- unique transactions remain;
- deduplication is deterministic;
- file ordering does not change the result;
- legitimate similar transactions are not incorrectly removed where the identity rules distinguish them.

---

## 11. Classification Tests

Classification is a critical business rule and must have extensive deterministic tests.

Tests should cover:

- general merchant rules;
- contextual merchant rules;
- specific transaction rules;
- rule precedence;
- date conditions;
- amount conditions;
- source conditions;
- account conditions;
- normalized description matching;
- beneficiary assignment;
- unmatched transactions.

Expected unmatched result:

    Category = Miscellaneous
    Beneficiary = Family
    Review Status = Needs Review

---

## 12. Rule Precedence Tests

Rule precedence must be explicitly tested.

Example:

    General Merchant Rule
            ↓
    Specific Merchant Rule
            ↓
    Specific Transaction Rule

When multiple rules match the same transaction, the expected highest-priority rule must always win.

Tests must prove that rule ordering is deterministic.

---

## 13. Description Normalization Tests

Tests should verify that:

    MERCADONA GIRONA
    MERCADONA BARCELONA
    MERCADONA ES

can be normalized consistently when configured to do so.

Tests should also verify:

- descriptions without a matching normalization rule;
- overlapping normalization rules;
- priority between normalization rules;
- interaction between normalization and classification.

---

## 14. Beneficiary Tests

Tests must verify:

- explicit beneficiary assignment;
- Family default;
- valid family member references;
- invalid beneficiary references;
- independence between category and beneficiary.

For example:

    Shopping + Child 1

must be possible independently of the category's metadata.

---

## 15. Non-Expense Tests

Tests must verify that non-expense movements are identified correctly.

Examples:

- own-account transfers;
- internal movements;
- debt principal repayments.

These records must not incorrectly appear as household expenses.

---

## 16. Financial Goal Tests

Tests must verify that:

- Savings;
- Investments;
- Short-Term Goals

remain analytically visible.

They must retain:

    Expense Type = Savings
    Need / Want = Financial Goal

They must not be incorrectly treated as ordinary consumption expenses.

---

## 17. Input Protection Tests

Tests or repository checks should verify that protected data locations are not accidentally committed.

Protected locations include:

    data/raw/
    data/input/
    data/database/

Sensitive configuration files must not be included in Git.

The exact Git protection mechanism should be tested where practical.

---

## 18. DuckDB Integration Tests

Integration tests should verify:

- database creation;
- connection handling;
- table creation/loading;
- loading canonical transaction data;
- loading configuration inputs;
- successful interaction between Python and DuckDB.

Tests should use temporary databases or isolated test databases.

Do not use the personal production database in automated tests.

---

## 19. dbt Tests

dbt tests should validate analytical model integrity.

Important checks include:

- uniqueness;
- not-null constraints;
- accepted values;
- referential integrity;
- category validity;
- beneficiary validity;
- transaction identity uniqueness;
- mart-level grain;
- absence of unintended duplicate transactions.

---

## 20. Mart Tests

The final marts should be tested according to their expected grain.

### `mart_expenses`

Expected grain:

    One classified expense transaction

Tests should verify:

- transaction identity uniqueness;
- valid category;
- valid beneficiary;
- valid review status;
- positive expense amounts;
- exclusion of non-expense movements.

### `mart_budget`

Expected grain:

    One budget allocation for a category and period

Tests should verify:

- valid category;
- valid period;
- appropriate budget grain;
- no unintended duplication.

### `mart_income`

Tests should verify:

- valid income records;
- correct dates/periods;
- valid amounts;
- appropriate grain.

### `mart_monthly_financials`

Tests should verify:

- no double-counting;
- correct monthly aggregation;
- correct relationship between income, expenses, financial goals, and budget.

---

## 21. End-to-End Testing

End-to-end testing should validate the complete pipeline:

    Input Files
        ↓
    Data Contract Validation
        ↓
    Reader
        ↓
    Source Configuration
        ↓
    Canonicalization
        ↓
    DuckDB
        ↓
    dbt Staging
        ↓
    dbt Intermediate
        ↓
    dbt Marts

The test should verify that representative synthetic inputs produce the expected analytical outputs.

---

## 22. Test Data

Tests should use:

- synthetic data;
- minimal fixtures;
- deterministic examples.

Do not place personal financial data inside:

- test fixtures;
- source code;
- test snapshots;
- repository examples.

Real personal files may be used manually for local validation but must not become automated test fixtures.

---

## 23. Regression Testing

Every bug discovered in ingestion or transformation should result in a regression test when practical.

Examples:

- a new bank file structure;
- a changed header position;
- a new amount format;
- a classification edge case;
- a duplicate detection issue;
- an incorrect rule precedence result.

Regression tests should prevent previously fixed behavior from silently breaking.

---

## 24. Test Execution

Before considering an implementation complete:

1. Run Python unit tests.
2. Run Python integration tests.
3. Run Ruff.
4. Run dbt tests when dbt models are involved.
5. Run relevant end-to-end tests.
6. Confirm no protected data has been introduced into Git.

All tests must pass before merging implementation changes.

---

## 25. Kiro Implementation Testing Rules

Kiro should:

- create tests alongside new functionality;
- prefer deterministic fixtures;
- avoid relying on personal data;
- test failure cases as well as successful cases;
- preserve existing tests;
- run the relevant test suite after changes;
- avoid modifying tests merely to make implementation pass;
- investigate failures rather than bypassing them.

When implementing ingestion functionality, tests should be created for both:

    Valid Input
    Invalid Input

---

## 26. Testing Priorities

When deciding what to test first, prioritize:

1. Data-contract validation.
2. File readers.
3. Source configuration.
4. Canonicalization.
5. Transaction identity.
6. Deduplication.
7. Classification and rule precedence.
8. Beneficiary assignment.
9. Non-expense identification.
10. dbt model integrity.
11. Mart correctness.
12. End-to-end pipeline behavior.

Financial correctness is more important than achieving an arbitrary test coverage percentage.

---

## 27. Definition of Done

An implementation is considered complete when:

- relevant unit tests exist;
- relevant integration tests exist;
- invalid inputs are tested;
- deterministic behavior is verified;
- existing tests continue to pass;
- Ruff passes;
- dbt tests pass when applicable;
- protected data remains outside Git;
- the implementation follows the documented architecture;
- no unnecessary architectural complexity has been introduced.