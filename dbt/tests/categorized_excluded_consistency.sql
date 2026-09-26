SELECT
        transaction_id
FROM
        {{ ref('int_transactions_categorized') }}
WHERE
        categorization_status = 'excluded'
        AND (
            is_excluded IS DISTINCT FROM TRUE
            OR category IS NOT NULL
            OR categorization_description IS NOT NULL
            OR family_member IS NOT NULL
        )