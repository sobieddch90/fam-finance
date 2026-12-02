WITH budget AS (
    SELECT
            period,
            category,
            category_group,
            expense_type,
            need_want,
            budget_amount
    FROM
            {{ ref('fct_budget_aggregated') }}
),
actual_expenses AS (
    SELECT
            month,
            category,
            SUM(expense_amount) AS actual_amount
    FROM
            {{ ref('fct_monthly_expenses') }}
    WHERE
            categorization_status = 'classified'
    GROUP BY
            month,
            category
),
budget_vs_actual AS (
    SELECT
            b.period AS month,
            b.category,
            b.category_group,
            b.expense_type,
            b.need_want,
            b.budget_amount,
            COALESCE(a.actual_amount, 0) AS actual_amount
    FROM
            budget AS b
            LEFT JOIN actual_expenses AS a
                ON b.period = a.month
                AND b.category = a.category
)

SELECT
        month,
        category,
        category_group,
        expense_type,
        need_want,
        budget_amount,
        actual_amount,
        budget_amount - actual_amount AS variance_amount,
        CASE
            WHEN budget_amount = 0 THEN NULL
            ELSE actual_amount / budget_amount
        END AS budget_consumption_percentage
FROM
        budget_vs_actual