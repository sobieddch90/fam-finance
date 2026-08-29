# Fam-Finance — Technical Steering

## 1. Technology Stack

The project uses:

- Python 3.11+;
- Pandas;
- OpenPyXL;
- DuckDB;
- dbt Core;
- pytest;
- Ruff;
- Git;
- Tableau.

The project should remain local-first.

---

## 2. Python Responsibilities

Python is responsible for:

- file discovery;
- source identification;
- data-contract loading;
- input validation;
- CSV reading;
- XLSX reading;
- source-specific configuration;
- canonicalization;
- DuckDB loading;
- pipeline orchestration.

Python should not contain the main analytical business logic.

---

## 3. Reader Architecture

Readers are organized primarily by file format rather than financial institution.

Initial supported formats:

- CSV;
- XLSX.

The architecture should support:

    Format Reader
          +
    Source Configuration
          ↓
    Canonical Structure

The same reader implementation should be reusable across multiple financial institutions.

A new reader is justified only when the input format or parsing mechanism genuinely requires it.

---

## 4. Source Configuration

Financial institutions should be represented through configuration whenever possible.

Source configuration may define:

- source name;
- account;
- file format;
- file naming pattern;
- worksheet;
- header row;
- column mappings;
- date format;
- amount format;
- decimal conventions;
- sign conventions;
- source identifiers;
- fields used for transaction identity.

Source configuration must not contain merchant-specific classification rules.

Merchant-specific behavior belongs in:

    data/input/category_rules.csv

---

## 5. Data Contracts

Data contracts are YAML files stored under:

    data_contracts/

Initial contracts:

    bbva.yaml
    revolut.yaml
    categories.yaml
    budget.yaml
    income.yaml
    family_members.yaml
    category_rules.yaml

Contracts define expected input structures and validation rules.

They may define:

- file format;
- required fields;
- optional fields;
- data types;
- nullable fields;
- date formats;
- amount formats;
- accepted values;
- structural constraints.

Contracts must be version-controlled.

Contracts must not contain real personal data.

---

## 6. Validation

Validation must occur before loading data into DuckDB.

The ingestion process should:

1. discover the input;
2. identify source and format;
3. load the applicable contract;
4. validate structure;
5. read and parse the file;
6. apply source configuration;
7. produce canonical data;
8. load DuckDB.

Invalid input should fail clearly.

Validation errors should identify:

- source file;
- failing field;
- validation reason;
- relevant record when possible.

Do not silently coerce invalid data into plausible but incorrect values.

---

## 7. Canonical Transaction Structure

Bank and cash transactions must converge into a common canonical representation.

At minimum, the structure should support:

- transaction identity;
- source;
- account;
- transaction date;
- created date when available;
- completed date when available;
- original description;
- normalized description;
- amount;
- category;
- beneficiary;
- review status.

Source-specific fields may be preserved when useful for traceability.

---

## 8. Amount Handling

Amounts must be standardized before analytical aggregation.

The final analytical expense representation uses positive expense amounts.

Sign conventions from individual sources must be handled during ingestion or standardization.

Do not encode source-specific sign assumptions inside Tableau.

---

## 9. Date Handling

Dates must be parsed explicitly according to the applicable source contract.

Avoid relying on implicit locale-dependent parsing.

Canonical dates should use consistent data types before data enters analytical models.

When a source provides multiple dates, preserve the relevant source dates and explicitly identify the analytical transaction date.

---

## 10. Transaction Identity

When a reliable source transaction identifier is unavailable, generate a deterministic fingerprint.

The fingerprint may use:

- date;
- description;
- amount;
- account;
- source.

The identity logic must be deterministic and reproducible.

Do not use random identifiers for deduplication.

---

## 11. Deduplication

Deduplication must occur before transactions reach the final expense mart.

Deduplication logic must be:

- deterministic;
- reproducible;
- testable.

The implementation must preserve enough information to explain why a transaction was retained or identified as a duplicate when practical.

---

## 12. Category Rules

`category_rules.csv` is protected personal configuration.

It must not be hard-coded into Python or dbt models.

It provides rules for:

- description normalization;
- category assignment;
- beneficiary assignment;
- transaction-specific exceptions.

Rules may match using:

- date;
- description;
- normalized description;
- amount;
- account;
- source.

Rule precedence must be explicit and deterministic.

---

## 13. Classification

Classification belongs in the analytical transformation layer.

The expected sequence is:

    Canonical Transaction
        ↓
    Transaction Identity
        ↓
    Deduplication
        ↓
    Amount Normalization
        ↓
    Description Normalization
        ↓
    Classification
        ↓
    Beneficiary Assignment
        ↓
    Review Status

Do not implement the core classification engine in Tableau.

---

## 14. Default Classification

When no classification rule matches:

    Category = Miscellaneous
    Beneficiary = Family
    Review Status = Needs Review

The transaction must remain visible in the analytical output.

---

## 15. Category Reference

`dim_category` is the source of truth for category metadata.

Expected location:

    dbt/seeds/dim_category.csv

It provides:

- category;
- category group;
- expense type;
- need/want;
- active status.

Do not duplicate these classifications through independent transaction-level logic.

---

## 16. Beneficiary Reference

`family_members.csv` is the protected source for valid beneficiary values.

Expected location:

    data/input/family_members.csv

Beneficiary remains independent from category.

When no specific beneficiary is known:

    beneficiary = Family

---

## 17. Non-Expense Transactions

The analytical pipeline must identify non-expense financial movements before they reach `mart_expenses`.

Examples:

- transfers between own accounts;
- internal movements;
- debt principal repayment.

The system is not a complete accounting system.

---

## 18. DuckDB

DuckDB is the local analytical database.

Expected path:

    data/database/fam_finance.duckdb

Python loads source data into DuckDB.

dbt reads and transforms data in DuckDB.

The database file must remain outside Git.

---

## 19. dbt

dbt Core is responsible for:

- staging;
- intermediate transformations;
- marts;
- analytical tests.

Expected layers:

    dbt/
    └── models/
        ├── staging/
        ├── intermediate/
        └── marts/

The initial marts are:

    mart_expenses
    mart_income
    mart_budget
    mart_monthly_financials

Do not use dbt as the file ingestion layer.

---

## 20. dbt Seeds

Only stable, version-controlled reference data should be implemented as a dbt seed.

Initial seed:

    dim_category

Do not use dbt seeds for protected personal inputs such as:

- budget;
- income;
- family members;
- category rules.

---

## 21. Error Handling

Errors should fail explicitly when continuing would produce incorrect financial data.

Examples include:

- unsupported file format;
- missing required column;
- invalid date;
- invalid amount;
- invalid configuration;
- contract violation;
- database loading failure.

Avoid silent fallback behavior that hides data-quality problems.

---

## 22. Configuration over Hard-Coding

Prefer configuration when behavior varies by financial institution.

Do not create duplicated code such as:

    read_bbva()
    read_n26()
    read_myinvestor()
    read_traderepublic()

when a generic format reader plus source configuration can solve the problem.

Prefer:

    read_xlsx(file, source_config)
    read_csv(file, source_config)

with source-specific mappings and parsing rules.

---

## 23. Dependency Philosophy

Use the smallest practical dependency set.

Do not introduce additional frameworks or libraries unless they provide clear value.

Existing project dependencies should be preferred when they already solve the problem adequately.

---

## 24. Code Quality

Python code should:

- follow clear module boundaries;
- use explicit types where useful;
- avoid unnecessary abstraction;
- provide deterministic behavior;
- be testable;
- be readable.

Ruff should be used for linting.

Pytest should be used for Python tests.

---

## 25. Security and Privacy

Never hard-code:

- personal financial data;
- family member names;
- merchant rules;
- secrets;
- credentials.

Protected data must remain outside Git.

The `.env` file and personal data directories must be excluded through `.gitignore`.

Local-first processing is preferred.