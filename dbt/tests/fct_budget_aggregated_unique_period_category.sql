-- fct_budget_aggregated must be exactly one row per (period, category)
-- so downstream joins do not duplicate actuals.
SELECT
        period,
        category
FROM
        {{ ref('fct_budget_aggregated') }}
GROUP BY
        period,
        category
HAVING
        COUNT(*) > 1
