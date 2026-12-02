-- fct_budget_aggregated must preserve the line-item totals of fct_budget
-- for every (period, category) combination.
WITH detail AS (
    SELECT
            period,
            category,
            SUM(budget_amount) AS detail_amount
    FROM
            {{ ref('fct_budget') }}
    GROUP BY
            period,
            category
),
aggregated AS (
    SELECT
            period,
            category,
            budget_amount
    FROM
            {{ ref('fct_budget_aggregated') }}
)
SELECT
        COALESCE(d.period, a.period) AS period,
        COALESCE(d.category, a.category) AS category,
        d.detail_amount,
        a.budget_amount
FROM
        detail AS d
        FULL OUTER JOIN aggregated AS a
            ON d.period = a.period
            AND d.category = a.category
WHERE
        d.detail_amount IS DISTINCT FROM a.budget_amount
