# Fam-Finance — Product Steering

## 1. Project Purpose

Fam-Finance is a local-first personal and family finance data pipeline.

The system consolidates heterogeneous financial data into reliable, business-ready analytical datasets for Tableau.

The primary objectives are:

- consolidate financial transactions from multiple sources;
- standardize heterogeneous input formats;
- classify expenses deterministically;
- compare actual spending against budget;
- track income;
- track savings, investments, and short-term financial goals;
- analyze spending by category and beneficiary;
- identify transactions requiring review;
- preserve privacy by keeping personal financial data local.

The project is intended to provide practical financial analysis rather than become a full accounting system.

---

## 2. Core Business Scope

The system focuses on:

- household expense management;
- budget monitoring;
- income tracking;
- financial goal tracking;
- category analysis;
- beneficiary analysis;
- transaction review.

The system does not aim to provide:

- complete accounting;
- tax accounting;
- cash balance management;
- physical cash reconciliation;
- investment portfolio management;
- automated financial advice.

---

## 3. Financial Sources

Initial supported transaction sources:

- BBVA;
- Revolut;
- manually registered cash expenses.

The architecture must support adding future institutions such as:

- N26;
- MyInvestor;
- Trade Republic;
- other financial institutions.

Adding a new institution should preferably require configuration rather than a new reader implementation when the source uses an already-supported file format.

---

## 4. Input Categories

The project distinguishes between three types of data.

### Transaction Sources

Raw financial transaction files are stored under:

    data/raw/YYYY-MM/

These files represent imported source data and should remain immutable.

### User-Managed Inputs

User-managed configuration and financial data are stored under:

    data/input/

Expected files:

    data/input/
    ├── budget.csv
    ├── income.csv
    ├── family_members.csv
    └── category_rules.csv

These files contain personal or dynamic information and must remain local.

### Version-Controlled Reference Data

The stable category taxonomy is maintained as:

    dbt/seeds/dim_category.csv

`dim_category` is the only initial dbt seed.

---

## 5. Data Contracts

The ingestion process uses explicit data contracts stored under:

    data_contracts/

Initial contracts:

    data_contracts/
    ├── bbva.yaml
    ├── revolut.yaml
    ├── categories.yaml
    ├── budget.yaml
    ├── income.yaml
    ├── family_members.yaml
    └── category_rules.yaml

Contracts define the expected structure and validation requirements of input files.

Data contracts must not contain personal transaction data.

---

## 6. Expense Classification

Expense classification is deterministic and rule-based.

The system uses:

    category_rules

for:

- description normalization;
- category assignment;
- beneficiary assignment;
- transaction-specific exceptions.

Rule precedence must be deterministic.

Expected precedence:

    Specific transaction rule
            ↓
    Specific merchant / contextual rule
            ↓
    General merchant rule
            ↓
    Default classification

If no rule matches:

    Category = Miscellaneous
    Beneficiary = Family
    Review Status = Needs Review

---

## 7. Category Philosophy

The category taxonomy must remain relatively small and meaningful.

Do not create a new category for every merchant or transaction.

Use:

    dim_category

as the single source of truth for:

- category;
- category group;
- expense type;
- need/want;
- active status.

Use `category_rules` for transaction-specific classification.

---

## 8. Beneficiary Philosophy

Beneficiary is independent from category.

Supported conceptual values include:

- Family;
- individual adults;
- individual children.

When a transaction cannot reasonably be attributed to a specific member:

    Beneficiary = Family

The actual family member names and identifiers are protected local data.

---

## 9. Financial Goals

The system tracks:

- Savings;
- Investments;
- Short-Term Goals.

These are financial allocations rather than ordinary consumption.

Their analytical metadata is:

    Expense Type = Savings
    Need / Want = Financial Goal

They must remain visible in financial analysis while remaining distinguishable from ordinary consumption expenses.

---

## 10. Cash Philosophy

Cash tracking is intentionally limited.

The system captures relevant cash expenses but does not track:

- cash withdrawals;
- cash balances;
- physical cash;
- withdrawal reconciliation.

Cash expenses should enter the same canonical analytical transaction structure as bank expenses.

---

## 11. Mixed Purchases

The default analytical grain is one bank or cash transaction.

The system must not automatically split a single payment into multiple transactions.

Transaction-specific rules may identify the most appropriate category and beneficiary when enough information exists.

Manual transaction splitting is outside the initial scope.

---

## 12. Privacy

Personal financial information must remain local.

Protected data includes:

- raw bank files;
- cash transaction inputs;
- budget;
- income;
- family members;
- category rules;
- DuckDB database.

These must not be committed to Git.

The project should always prefer local processing over external data services.

---

## 13. Architectural Boundaries

Python is responsible for:

- ingestion;
- file discovery;
- validation;
- source configuration;
- loading DuckDB;
- orchestration.

dbt is responsible for:

- analytical transformations;
- staging;
- intermediate business logic;
- marts.

DuckDB is responsible for:

- local analytical storage;
- integration between Python and dbt.

Tableau is responsible for:

- visualization;
- analysis;
- dashboards.

Do not move core business logic into Tableau.

---

## 14. Change Philosophy

The project should prioritize:

- simplicity;
- maintainability;
- deterministic behavior;
- privacy;
- testability;
- practical financial value.

Do not introduce additional technologies, layers, services, or abstractions unless they provide clear value.

Architectural changes should be proposed before implementation when they affect the established project architecture.

The authoritative project requirements are defined in:

- `docs/business_requirements.md`;
- `docs/functional_requirements.md`;
- `docs/architecture.md`;
- `docs/data_model.md`.

Steering files guide implementation but must not contradict the authoritative documentation.