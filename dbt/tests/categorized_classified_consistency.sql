SELECT
        transaction_id
FROM
        {{ ref('int_transactions_categorized') }}
WHERE
        categorization_status = 'classified'
        AND (
            is_excluded IS DISTINCT FROM FALSE
            OR category IS NULL
        )