-- Budget fact at line-item grain.
-- Grain: (period, category, description)
-- Consumers that need (period, category) amounts must use
-- fct_budget_aggregated to avoid duplicating actuals.
WITH budget AS (
    SELECT
            period,
            category,
            description,
            budget_amount,
            notes
    FROM
            {{ ref('stg_budget') }}
),
categories AS (
    SELECT
            category,
            category_group,
            expense_type,
            need_want
    FROM
            {{ ref('dim_categories') }}
)
SELECT
        b.period,
        b.category,
        b.description,
        c.category_group,
        c.expense_type,
        c.need_want,
        b.budget_amount,
        b.notes
FROM
        budget AS b
        LEFT JOIN categories AS c
            ON b.category = c.category
