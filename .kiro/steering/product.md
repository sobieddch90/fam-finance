# Fam-Finance — Product Steering

## Purpose

Fam-Finance is a local personal and family finance analytics project.

The system consolidates financial transactions, classifies expenses, compares spending against budget, tracks income and financial goal contributions, and provides analytical datasets for Tableau.

The project is intended for practical household financial control.

It is not intended to become:

- a full accounting system;
- a tax reporting system;
- a complete cash-flow management system;
- a financial forecasting platform;
- a machine-learning classification system.

## Core Business Goals

The system must allow the user to understand:

- how much the family spends;
- where money is being spent;
- whether spending is within budget;
- which expenses are Fixed or Variable;
- which expenses are Needs or Wants;
- how much is allocated to Savings, Investments and Short-Term Goals;
- how spending is distributed among family members;
- which transactions require review.

## Expense Classification

Expenses use a controlled category taxonomy.

Categories should remain sufficiently broad to be useful for budgeting and analysis without creating unnecessary fragmentation.

The category is the source of truth for:

- category group;
- expense type;
- need/want.

Individual transaction exceptions must be handled through protected classification rules rather than by creating new categories.

## Financial Goals

The following remain valid categories:

- Savings
- Investments
- Short-Term Goals

These represent monthly financial allocations and must remain visible in financial analysis.

They are not ordinary consumption expenses.

Their expected attributes are:

```text
Expense Type = Savings
Need / Want = Financial Goal
```

## Beneficiary

Beneficiary is an optional analytical dimension.

It allows expenses to be associated with:

- Family;
- individual adults;
- individual children.

If an expense cannot reasonably be assigned to a specific individual, the beneficiary should default to:

```text
Family
```

Beneficiary must remain independent from category.

For example:

```text
Shopping + Child 1
Shopping + Adult 1
Healthcare & Medicine + Family
```

## Classification Rules

Classification must be deterministic and explainable.

The protected `category_rules` input may contain rules for:

- normalized description;
- category;
- beneficiary;
- transaction-specific exceptions.

Rules may use combinations of:

- date;
- description;
- normalized description;
- amount;
- account;
- source.

Specific transaction rules must be able to override more general rules.

## Normalized Description

The system must support normalized descriptions for merchants whose bank descriptions vary.

Example:

```text
MERCADONA GIRONA
MERCADONA BARCELONA
```

may normalize to:

```text
Mercadona
```

`normalized_description` is a transaction attribute.

A separate merchant dimension is not required.

## Mixed Purchases

The default analytical grain is one financial transaction.

A single payment may contain multiple conceptual purchases.

The initial system must not automatically split such transactions.

When sufficient information exists, specific rules may classify the transaction using date, description and amount.

If the transaction cannot be reliably classified, it should remain visible with:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

## Privacy

Personal financial information must remain local.

The following must not be committed to Git:

- raw financial files;
- cash transaction data;
- category rules;
- family members;
- budget;
- income;
- DuckDB database.

The category taxonomy is reference data and may be version controlled as a dbt seed.

## Design Philosophy

Prefer:

- simple solutions;
- deterministic behavior;
- explainable transformations;
- local processing;
- reproducibility;
- maintainability;
- clear separation of responsibilities.

Avoid unnecessary complexity unless it provides clear business value.