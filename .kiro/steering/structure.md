# Fam-Finance — Project Structure Steering

## Repository Structure

The project follows this structure:

```text
fam-finance/
│
├── .env.example
├── .gitignore
├── README.md
├── pyproject.toml
│
├── docs/
│   ├── business_requirements.md
│   ├── functional_requirements.md
│   ├── architecture.md
│   ├── data_model.md
│   └── ...
│
├── src/
│   └── fam_finance/
│       ├── __init__.py
│       ├── ...
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── ...
│
├── dbt/
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── seeds/
│   │   └── dim_category.csv
│   └── tests/
│
└── data/
    ├── raw/
    │   └── YYYY-MM/
    ├── input/
    └── database/
        └── fam_finance.duckdb
```

The exact directory structure may evolve when implementation requirements justify it, but responsibilities should remain separated.

## Application Responsibilities

### `src/fam_finance`

Python application code.

Responsible for:

- input file discovery;
- input validation;
- source-specific readers;
- canonicalization required before loading;
- DuckDB interaction;
- writers/loaders;
- pipeline orchestration.

Python should not contain the main analytical classification logic.

### `dbt`

Responsible for:

- SQL transformations;
- data modeling;
- classification;
- normalization;
- deduplication;
- analytical marts;
- data quality tests.

### `data/raw`

Contains original source files.

Raw files should not be modified by the pipeline.

Expected organization:

```text
data/raw/YYYY-MM/
```

### `data/input`

Contains protected manually maintained inputs and configuration.

Potential inputs include:

```text
category_rules
family_members
budget
income
cash_transaction
```

These files are local and must not be committed to Git.

### `data/database`

Contains the local DuckDB database.

The database file must not be committed to Git.

## Data Model Files

The main logical input datasets are:

```text
bank_transaction
cash_transaction
category_rules
family_members
budget
income
dim_category
```

Only:

```text
dim_category
```

is a dbt seed.

## Data Layers

The implemented analytical layers are:

```text
Input
    ↓
Staging
    ↓
Intermediate
    ↓
Marts
```

Conceptually:

```text
Raw / Input → Bronze
Staging     → Bronze
Intermediate → Silver
Marts        → Gold
```

The dbt terminology is authoritative for implementation.

## Staging

Staging models standardize source-specific data.

Examples:

```text
stg_bbva_transactions
stg_revolut_transactions
stg_cash_transactions
stg_budget
stg_income
```

Model names may evolve if required by implementation.

Staging must remain focused on source standardization.

## Intermediate

Intermediate models contain reusable business logic.

Expected responsibilities include:

- transaction identity;
- deduplication;
- amount normalization;
- normalized description;
- classification;
- beneficiary assignment;
- review status.

## Marts

Expected analytical marts:

```text
mart_expenses
mart_income
mart_budget
mart_monthly_financials
```

Marts must be business-ready and suitable for Tableau consumption.

## Configuration and Reference Data

`dim_category` is version-controlled reference data.

`category_rules` is protected dynamic configuration.

`family_members` is protected personal reference data.

Do not move personal configuration into Git merely for convenience.

## Naming

Use:

- `snake_case` for Python;
- `snake_case` for database fields;
- `stg_` for staging models;
- `int_` for intermediate models;
- `mart_` for marts;
- `dim_` for dimensions/reference models.

Use descriptive names and avoid unexplained abbreviations.