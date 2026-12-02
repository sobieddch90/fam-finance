-- Aggregated budget fact at (period, category) grain.
-- Aggregates the line items of fct_budget so downstream models
-- can join on period and category without duplicating rows.
WITH budget AS (
    SELECT
            period,
            category,
            category_group,
            expense_type,
            need_want,
            SUM(budget_amount) AS budget_amount
    FROM
            {{ ref('fct_budget') }}
    GROUP BY
            period,
            category,
            category_group,
            expense_type,
            need_want
)
SELECT
        period,
        category,
        category_group,
        expense_type,
        need_want,
        budget_amount
FROM
        budget
