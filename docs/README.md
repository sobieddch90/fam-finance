# Fam-Finance — Documentation Package

This package contains the reconstructed Markdown documentation for validation of the Fam-Finance project.

## Documents

| Document | Purpose |
|---|---|
| `architecture.md` | System architecture, technology choices, data flow and architectural decisions |
| `business_requirements.md` | Business objectives, domain rules and business requirements |
| `functional_requirements.md` | Functional system behavior and acceptance criteria |
| `data_model.md` | Conceptual and logical data model |

## Validation order

Recommended review sequence:

1. `business_requirements.md`
2. `functional_requirements.md`
3. `data_model.md`
4. `architecture.md`

The business requirements define **why** the system exists.

The functional requirements define **what** it must do.

The data model defines the business entities and relationships.

The architecture defines **how** the system is structured technically.

## Important validation points

Pay particular attention to:

- Python + DuckDB + dbt responsibilities.
- Local-first architecture.
- Raw data preservation.
- English category values.
- Removal of `Ingresos` and `IGNORAR`.
- Independence of Category, Member and Expense Type.
- Income as transaction semantics rather than a legacy category.
- Transfer treatment.
- Transaction grain.
- Amount/sign convention.
- Transaction identity.
- Categorization rule design.
- Budget grain.
- Mermaid rendering.
- Directory structure.
- Git/privacy rules.

## Status

These documents are a reconstructed validation baseline based on the decisions reached during the Fam-Finance design discussions.

They should be compared with the current repository documents before being treated as the final project specification.
