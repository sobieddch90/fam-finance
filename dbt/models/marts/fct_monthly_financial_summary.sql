WITH income AS (
    SELECT
            CAST(DATE_TRUNC('month', income_date) AS DATE) AS month,
            SUM(amount) AS total_income
    FROM
            {{ ref('fct_income') }}
    GROUP BY
            CAST(DATE_TRUNC('month', income_date) AS DATE)
),
expenses AS (
    SELECT
            month,
            SUM(expense_amount) AS total_expenses,
            SUM(
                CASE
                    WHEN categorization_status = 'classified'
                    THEN expense_amount
                    ELSE 0
                END
            ) AS classified_expenses,
            SUM(
                CASE
                    WHEN categorization_status = 'uncategorized'
                    THEN expense_amount
                    ELSE 0
                END
            ) AS uncategorized_expenses
    FROM
            {{ ref('fct_monthly_expenses') }}
    GROUP BY
            month
),
budget AS (
    SELECT
            period AS month,
            SUM(budget_amount) AS total_budget
    FROM
            {{ ref('fct_budget') }}
    GROUP BY
            period
),
monthly_summary AS (
    SELECT
            COALESCE(i.month, e.month, b.month) AS month,
            COALESCE(i.total_income, 0) AS total_income,
            COALESCE(e.total_expenses, 0) AS total_expenses,
            COALESCE(e.classified_expenses, 0) AS classified_expenses,
            COALESCE(e.uncategorized_expenses, 0) AS uncategorized_expenses,
            COALESCE(b.total_budget, 0) AS total_budget
    FROM
            income AS i
            FULL OUTER JOIN expenses AS e
                ON i.month = e.month
            FULL OUTER JOIN budget AS b
                ON COALESCE(i.month, e.month) = b.month
)

SELECT
        month,
        total_income,
        total_expenses,
        classified_expenses,
        uncategorized_expenses,
        total_budget,
        total_budget - classified_expenses AS budget_variance,
        CASE
            WHEN total_budget = 0 THEN NULL
            ELSE classified_expenses / total_budget
        END AS budget_consumption_percentage,
        total_income - total_expenses AS net_cash_flow
FROM
        monthly_summary