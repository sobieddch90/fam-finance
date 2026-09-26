SELECT
        transaction_id
FROM
        {{ ref('int_transactions_categorized') }}
WHERE
        categorization_status = 'uncategorized'
        AND (
            is_excluded IS DISTINCT FROM FALSE
            OR category IS NOT NULL
            OR category_rule_id IS NOT NULL
        )