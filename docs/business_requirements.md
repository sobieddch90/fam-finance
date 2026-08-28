# Fam-Finance — Business Requirements

## 1. Purpose

Fam-Finance is a local personal and family finance analytics project designed to consolidate financial information, classify household expenses, monitor spending against budget, and provide actionable financial insights through Tableau.

The project is intended for personal and family financial control rather than accounting, tax reporting, or full cash-flow management.

The primary objective is to answer questions such as:

- How much are we spending?
- Where are we spending it?
- Are we within our monthly budget?
- Which expenses are fixed or variable?
- Which expenses are Needs versus Wants?
- How much are we allocating to savings, investments, and short-term goals?
- How much are we spending on each family member?
- Which transactions still require review?

---

## 2. Business Scope

The system must consolidate financial information from multiple sources, including bank accounts and manually registered cash expenses.

The solution must support:

- BBVA transactions;
- Revolut transactions;
- manually registered cash expenses;
- income;
- monthly budgets;
- financial goal contributions;
- expense categorization;
- beneficiary assignment.

The system must provide a consistent analytical view regardless of the original source format.

---

## 3. Expense Classification

Expenses must be classified using a controlled category taxonomy.

Categories must be meaningful from a budgeting and analytical perspective and should avoid unnecessary fragmentation.

Each category belongs to a broader category group and has additional analytical attributes such as:

- Expense Type;
- Need / Want;
- active status.

The category taxonomy must remain relatively stable and should not be modified merely to accommodate individual transactions.

---

## 4. Category Structure

The expense taxonomy should cover the main areas of household spending, including:

- Housing;
- Food;
- Household & Utilities;
- Family & Children;
- Health;
- Transportation;
- Lifestyle & Entertainment;
- Shopping;
- Travel;
- Other Expenses;
- Financial Goals.

Specific categories include, where relevant:

- Rent;
- Groceries;
- Utilities & Connectivity;
- Education;
- Childcare;
- Children Activities;
- Health Insurance;
- Healthcare & Medicine;
- Car Fixed Costs;
- Fuel;
- Car Maintenance;
- Public & Other Transport;
- Subscriptions;
- Entertainment;
- Shopping;
- Travel;
- Gifts;
- Administrative & Procedures;
- Miscellaneous;
- Savings;
- Investments;
- Short-Term Goals.

The taxonomy may evolve as real spending patterns become clearer.

---

## 5. Family and Beneficiary Analysis

The system should support identifying who benefits from an expense when this information is useful.

Beneficiary is independent from category.

For example:

```text
Category: Shopping
Beneficiary: Child 1
```

or:

```text
Category: Shopping
Beneficiary: Family
```

Beneficiary classification is optional and should not make the system unnecessarily complex.

When a transaction cannot reasonably be assigned to an individual, the default beneficiary is `Family`.

This enables analysis such as:

- spending for the family;
- spending for each child;
- personal spending by each adult.

---

## 6. Classification Strategy

Transaction classification must be deterministic and explainable.

The system must support both:

- general recurring rules;
- specific transaction-level rules.

This is important for merchants such as Amazon, Decathlon, or other retailers where the same merchant can represent different categories or beneficiaries.

Specific rules may use combinations of:

- date;
- description;
- normalized description;
- amount;
- account;
- source.

More specific rules must take precedence over general rules.

---

## 7. Description Normalization

Bank descriptions may contain location, terminal, country, or other variations.

The system must support a normalized description so that different representations of the same merchant can be grouped when appropriate.

For example:

```text
MERCADONA GIRONA
MERCADONA BARCELONA
MERCADONA ES
```

may become:

```text
Mercadona
```

Description normalization and classification rules are managed through the same protected rule structure.

A separate merchant or normalized-description master table is not required.

---

## 8. Budget and Financial Goals

The primary financial control mechanism is budget versus actual spending.

The system must support comparison by:

- month;
- category;
- category group.

Savings, investments, and short-term goals are represented as monthly financial allocations.

They remain visible in the financial analysis because the objective is to monitor how much is contributed to them each month.

They are not treated as ordinary consumption expenses.

---

## 9. Need / Want and Expense Type

Each category must provide attributes that allow spending to be analyzed by:

- Fixed versus Variable;
- Need versus Want.

Financial goal contributions use:

```text
Expense Type = Savings
Need / Want = Financial Goal
```

These attributes should be derived from the category definition rather than independently classified for every transaction.

---

## 10. Non-Expense Financial Movements

Fam-Finance is focused on expenses and financial allocations, not complete cash-flow management.

Transactions that do not represent household spending should not automatically enter expense analysis.

Examples include:

- transfers between own accounts;
- internal movements;
- debt principal repayments.

Debt repayment is therefore not treated as an expense category.

---

## 11. Review and Data Quality

The system must not silently discard transactions that cannot be classified.

Unclassified transactions should receive a default classification and a review status.

The default should be:

```text
Category = Miscellaneous
Beneficiary = Family
Review Status = Needs Review
```

This allows the system to remain operational while progressively improving classification rules.

---

## 12. Privacy and Data Ownership

Personal financial data must remain local.

The following information is considered protected:

- raw bank files;
- cash transactions;
- category rules;
- family members;
- budget;
- income;
- DuckDB database.

These must not be committed to Git.

The category taxonomy itself is considered project reference data and may be version controlled through a dbt seed.

---

## 13. Analytical Outputs

The system must provide business-ready datasets that support Tableau dashboards.

The analytical solution should support:

- monthly expense monitoring;
- budget versus actual;
- category and group analysis;
- fixed versus variable analysis;
- Need versus Want analysis;
- savings and investment contributions;
- short-term goal contributions;
- beneficiary analysis;
- spending trends;
- transaction review.

The solution should prioritize practical financial control over excessive analytical complexity.