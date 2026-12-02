-- fct_budget is at (period, category, description) grain.
SELECT
        period,
        category,
        description
FROM
        {{ ref('fct_budget') }}
GROUP BY
        period,
        category,
        description
HAVING
        COUNT(*) > 1
