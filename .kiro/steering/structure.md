# Fam-Finance — Project Structure Steering

## 1. Repository Structure

The project follows this structure:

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
    ├── data_contracts/
    │   ├── bbva.yaml
    │   ├── revolut.yaml
    │   ├── categories.yaml
    │   ├── budget.yaml
    │   ├── income.yaml
    │   ├── family_members.yaml
    │   └── category_rules.yaml
    │
    ├── data/
    │   ├── raw/
    │   │   └── YYYY-MM/
    │   ├── input/
    │   │   ├── budget.csv
    │   │   ├── income.csv
    │   │   ├── family_members.csv
    │   │   └── category_rules.csv
    │   └── database/
    │       └── fam_finance.duckdb
    │
    ├── src/
    │   └── fam_finance/
    │       ├── __init__.py
    │       └── ...
    │
    ├── tests/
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
    └── ...

---

## 2. Data Directory Rules

### `data/raw/`

Contains immutable source transaction files.

Structure:

    data/raw/YYYY-MM/

The directory may contain multiple files for different accounts or institutions.

Example:

    data/raw/
    ├── 2026-07/
    │   ├── bbva_account_1.xlsx
    │   ├── bbva_joint.xlsx
    │   └── revolut_joint.csv
    └── 2026-08/
        ├── bbva_account_1.xlsx
        └── revolut_joint.csv

Do not modify raw files during ingestion.

Do not transform raw files in place.

---

## 3. `data/input/`

Contains current user-managed financial and configuration data.

Expected files:

    data/input/
    ├── budget.csv
    ├── income.csv
    ├── family_members.csv
    └── category_rules.csv

These files represent the current managed state of their respective datasets.

They are not partitioned by `YYYY-MM`.

Do not create unnecessary subdirectories when there is only one logical file for each dataset.

All files in this directory containing personal or financial data must remain outside Git.

---

## 4. `data_contracts/`

Contains version-controlled YAML definitions for input validation.

Initial files:

    data_contracts/
    ├── bbva.yaml
    ├── revolut.yaml
    ├── categories.yaml
    ├── budget.yaml
    ├── income.yaml
    ├── family_members.yaml
    └── category_rules.yaml

Contracts describe expected input structures.

Contracts must not contain actual personal data.

The contracts should remain independent from the physical data files.

---

## 5. Database

The DuckDB database must be located at:

    data/database/fam_finance.duckdb

The database file is generated data and must not be committed to Git.

The database should be treated as a local execution artifact.

---

## 6. Source Code Structure

Python source code belongs under:

    src/fam_finance/

Python modules should be organized by responsibility rather than by individual financial institution whenever possible.

The ingestion architecture should conceptually separate:

    File Format Reader
            ↓
    Source Configuration
            ↓
    Canonicalization
            ↓
    DuckDB Loader

Do not create one reader implementation per bank when the same file format can be supported through configuration.

For example:

    CSV Reader
        ├── Revolut configuration
        ├── N26 configuration
        └── Other CSV configuration

    XLSX Reader
        ├── BBVA configuration
        ├── N26 configuration
        └── Other XLSX configuration

---

## 7. Reader Responsibilities

Format readers should be responsible for reading files of a supported format.

Examples:

- CSV reader;
- XLSX reader.

Readers should not contain personal merchant rules or business classification logic.

Source configuration should define source-specific structural information such as:

- column mappings;
- sheet names;
- header locations;
- date formats;
- amount formats;
- sign conventions;
- source identifiers;
- account identifiers.

---

## 8. Ingestion Modules

The ingestion layer should be decomposed into clear responsibilities.

Conceptual responsibilities include:

    File Discovery
    Source Identification
    Contract Loading
    Validation
    File Reading
    Source Configuration
    Canonicalization
    DuckDB Loading
    Orchestration

Avoid creating overly large modules that combine all ingestion responsibilities.

Avoid abstractions that do not provide practical value.

---

## 9. dbt Structure

dbt models must follow:

    dbt/
    ├── models/
    │   ├── staging/
    │   ├── intermediate/
    │   └── marts/
    ├── seeds/
    └── tests/

### Staging

Standardize source data.

### Intermediate

Implement reusable business transformations.

### Marts

Expose business-ready analytical datasets.

Expected marts:

    mart_expenses
    mart_income
    mart_budget
    mart_monthly_financials

---

## 10. dbt Seed

The only initial dbt seed is:

    dbt/seeds/dim_category.csv

Do not convert protected personal configuration into dbt seeds.

In particular, the following remain under `data/input/`:

- category rules;
- family members;
- budget;
- income.

---

## 11. Tests

Tests belong under:

    tests/

Python tests should focus on ingestion, validation, configuration, canonicalization, and infrastructure behavior.

dbt tests should focus on analytical model correctness and data quality.

Tests must not require personal production data when fixtures or synthetic data can be used.

---

## 12. Documentation

Project documentation belongs under:

    docs/

The authoritative documents include:

- `business_requirements.md`;
- `functional_requirements.md`;
- `architecture.md`;
- `data_model.md`.

Implementation decisions must remain consistent with these documents.

---

## 13. Git Rules

Git should contain:

- source code;
- tests;
- documentation;
- dbt models;
- dbt tests;
- data contracts;
- `dim_category.csv`;
- project configuration.

Git must not contain:

- raw bank files;
- personal input files;
- family member data;
- category rules;
- personal budget;
- personal income;
- DuckDB database;
- secrets.

The `.gitignore` file must enforce these boundaries.