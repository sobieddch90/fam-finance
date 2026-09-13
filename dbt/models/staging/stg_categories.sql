SELECT
        TRIM(category) AS category,
        TRIM(category_group) AS category_group,
        TRIM(expense_type) AS expense_type,
        TRIM(need_want) AS need_want

FROM
        {{ ref('categories') }}