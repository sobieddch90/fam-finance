WITH budget AS (
    SELECT
            period,
            category,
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
        c.category_group,
        c.expense_type,
        c.need_want,
        b.budget_amount,
        b.notes
FROM
        budget AS b
        LEFT JOIN categories AS c
            ON b.category = c.category