# Fam-Finance — Technical Steering

## Technology Stack

The project uses:

- Python 3.11;
- DuckDB;
- dbt Core;
- pandas;
- openpyxl;
- pytest;
- Ruff;
- Git;
- Tableau.

The architecture is:

```text
Python
    ↓
DuckDB
    ↓
dbt Core
    ↓
Staging
    ↓
Intermediate
    ↓
Marts
    ↓
Tableau
```

## Python

Python is responsible for ingestion and orchestration.

Python must handle:

- input file discovery;
- file type detection;
- source-specific reading;
- input validation;
- basic source standardization;
- loading data into DuckDB;
- invoking dbt;
- pipeline orchestration.

Python should not become the primary location for analytical business rules.

## Readers

Readers must isolate source-specific parsing logic.

Examples:

```text
BBVA XLSX reader
Revolut CSV reader
Cash input reader
Budget input reader
Income input reader
Category rules reader
Family members reader
```

Readers should transform source-specific structures into predictable Python structures or DataFrames.

They should not implement category classification.

## Writers / Loaders

Writers are responsible for loading validated input data into DuckDB.

The loading process should:

1. validate the input;
2. normalize the technical schema where appropriate;
3. load the dataset into DuckDB;
4. preserve source traceability;
5. avoid accidental duplication.

Database writes should be deterministic and reproducible.

## DuckDB

DuckDB is the local analytical database.

Expected database path:

```text
data/database/fam_finance.duckdb
```

Database access should be centralized through reusable Python utilities rather than opening unmanaged connections throughout the codebase.

The database file must be ignored by Git.

## dbt

dbt Core is responsible for SQL transformations.

Use:

```text
models/staging/
models/intermediate/
models/marts/
seeds/
tests/
```

Business logic should be implemented in dbt wherever practical.

## dbt Seed

The project intentionally uses only one seed:

```text
dim_category.csv
```

The seed contains stable category metadata.

Expected fields include:

```text
category_id
category
category_group
expense_type
need_want
active
```

Do not create seeds for personal or frequently changing configuration.

In particular, do not create seeds for:

- category rules;
- family members;
- budget;
- income;
- personal transaction data.

## Category Rules

`category_rules` is protected local configuration.

It supports:

- normalized description;
- category assignment;
- beneficiary assignment;
- specific transaction exceptions.

The rule system must support precedence.

Preferred conceptual order:

```text
Specific transaction rule
        ↓
Specific contextual rule
        ↓
General merchant rule
        ↓
Default classification
```

The implementation should not assume that merchant alone determines category.

## Normalized Description

`normalized_description` is created before final category classification.

It is a transaction attribute.

Do not introduce a separate normalized-description dimension unless a future requirement explicitly justifies it.

Normalization should be driven by `category_rules`.

## Classification

Classification is deterministic.

It should use:

- category rules;
- `dim_category`;
- family members where required.

Category metadata should not be independently recalculated per transaction.

A transaction receives a category and beneficiary.

Category metadata is obtained from `dim_category`.

## Beneficiary

Beneficiary is optional.

Use a protected family member reference.

If no specific member is identified:

```text
Family
```

Beneficiary must not be encoded into the category itself.

For example, do not create categories such as:

```text
Shopping - Child 1
Shopping - Adult 1
```

Use:

```text
Category = Shopping
Beneficiary = Child 1
```

## Amounts

Final analytical expense amounts should use a consistent sign convention.

Expenses should be represented as positive values in analytical marts.

Source-specific signs must be normalized during transformation.

## Dates

Source dates must be standardized.

Where available, preserve:

- source/created date;
- completed/transaction date.

The analytical transaction date should be clearly defined and used consistently.

## Transaction Identity

When a reliable source transaction identifier is unavailable, create a deterministic fingerprint using relevant fields such as:

```text
date
description
amount
account/source
```

The exact fingerprint implementation may evolve, but it must be deterministic.

## Mixed Purchases

Do not automatically split a transaction into multiple analytical rows.

If a single payment contains several conceptual purchases, classify it using available transaction-level information.

Specific date + description + amount rules are allowed.

## Default Classification

When no classification rule matches:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

The transaction must remain in the analytical dataset.

## Data Privacy

Never hard-code personal financial information.

Do not commit:

- raw bank files;
- category rules;
- family members;
- budgets;
- income;
- personal cash transactions;
- DuckDB database.

Use local configuration and environment-independent paths.

## Code Quality

Follow:

- PEP 8;
- type hints where practical;
- small single-purpose functions;
- clear naming;
- explicit error handling;
- deterministic behavior.

Use Ruff for linting.

Avoid unnecessary abstractions.
