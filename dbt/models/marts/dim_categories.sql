SELECT
        category,
        category_group,
        expense_type,
        need_want
FROM
        {{ ref('stg_categories') }}