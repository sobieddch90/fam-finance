WITH expenses AS (
    SELECT
            transaction_date,
            category,
            category_group,
            expense_type,
            need_want,
            family_member,
            amount,
            categorization_status
    FROM
            {{ ref('fct_transactions') }}
    WHERE
            transaction_direction = 'outflow'
            AND is_excluded = FALSE
),
monthly_expenses AS (
    SELECT
            DATE_TRUNC('month', transaction_date) AS month,
            category,
            category_group,
            expense_type,
            need_want,
            family_member,
            categorization_status,
            SUM(amount) AS expense_amount,
            COUNT(*) AS transaction_count
    FROM
            expenses
    GROUP BY
            DATE_TRUNC('month', transaction_date),
            category,
            category_group,
            expense_type,
            need_want,
            family_member,
            categorization_status
)

SELECT
        month,
        category,
        category_group,
        expense_type,
        need_want,
        family_member,
        categorization_status,
        expense_amount,
        transaction_count
FROM
        monthly_expenses
