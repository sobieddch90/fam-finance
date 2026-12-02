WITH income AS (
    SELECT
            CAST(DATE_TRUNC('month', income_date) AS DATE) AS month,
            SUM(amount) AS total_income
    FROM
            {{ ref('fct_income') }}
    GROUP BY
            1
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
            {{ ref('fct_budget_aggregated') }}
    GROUP BY
            period
),
available_months AS (
    SELECT
            month
    FROM
            income
    UNION ALL
    SELECT
            month
    FROM
            expenses
    UNION ALL
    SELECT
            month
    FROM
            budget
),
month_bounds AS (
    SELECT
            MIN(month) AS min_month,
            MAX(month) AS max_month
    FROM
            available_months
),
calendar AS (
    SELECT
            CAST(generated_month AS DATE) AS month
    FROM
            month_bounds,
            GENERATE_SERIES(
                min_month,
                max_month,
                INTERVAL 1 MONTH
            ) AS series(generated_month)
    WHERE
            min_month IS NOT NULL
),
monthly_summary AS (
    SELECT
            c.month,
            i.total_income,
            e.total_expenses,
            e.classified_expenses,
            e.uncategorized_expenses,
            b.total_budget
    FROM
            calendar AS c
            LEFT JOIN income AS i
                ON c.month = i.month
            LEFT JOIN expenses AS e
                ON c.month = e.month
            LEFT JOIN budget AS b
                ON c.month = b.month
),
monthly_metrics AS (
    SELECT
            month,
            total_income,
            total_expenses,
            classified_expenses,
            uncategorized_expenses,
            total_budget,
            CASE
                WHEN total_budget IS NULL
                    OR classified_expenses IS NULL
                THEN NULL
                ELSE total_budget - classified_expenses
            END AS budget_variance,
            CASE
                WHEN total_budget IS NULL
                    OR total_budget = 0
                    OR classified_expenses IS NULL
                THEN NULL
                ELSE classified_expenses / total_budget
            END AS budget_consumption_percentage,
            CASE
                WHEN total_income IS NULL
                    OR total_expenses IS NULL
                THEN NULL
                ELSE total_income - total_expenses
            END AS net_cash_flow
    FROM
            monthly_summary
),
monthly_comparison AS (
    SELECT
            current_month.*,
            previous_month.total_income AS previous_month_income,
            previous_month.total_expenses AS previous_month_expenses,
            previous_month.net_cash_flow AS previous_month_net_cash_flow,
            current_month.total_income - previous_month.total_income AS income_change,
            current_month.total_expenses - previous_month.total_expenses AS expenses_change,
            current_month.net_cash_flow - previous_month.net_cash_flow AS net_cash_flow_change
    FROM
            monthly_metrics AS current_month
            LEFT JOIN monthly_metrics AS previous_month
                ON previous_month.month = current_month.month - INTERVAL 1 MONTH
)

SELECT
        month,
        total_income,
        previous_month_income,
        income_change,
        CASE
            WHEN previous_month_income IS NULL
                OR previous_month_income = 0
            THEN NULL
            ELSE income_change / ABS(previous_month_income)
        END AS income_change_percentage,
        total_expenses,
        previous_month_expenses,
        expenses_change,
        CASE
            WHEN previous_month_expenses IS NULL
                OR previous_month_expenses = 0
            THEN NULL
            ELSE expenses_change / ABS(previous_month_expenses)
        END AS expenses_change_percentage,
        classified_expenses,
        uncategorized_expenses,
        total_budget,
        budget_variance,
        budget_consumption_percentage,
        net_cash_flow,
        previous_month_net_cash_flow,
        net_cash_flow_change
FROM
        monthly_comparison