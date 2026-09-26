WITH stored_transactions AS (
    SELECT
            itc.transaction_id,
            itc.category,
            itc.categorization_description,
            itc.family_member,
            itc.category_rule_id,
            itc.categorization_status,
            itc.is_excluded
    FROM
            {{ ref('int_transactions_categorized') }} AS itc
),
current_rules AS (
    SELECT
            transaction_id,
            rule_id,
            priority,
            action,
            category,
            categorization_description,
            family_member,
            rule_notes
    FROM
            {{ ref('int_transaction_category_rule_matches') }}
    WHERE
            rule_rank = 1
),
conflicts AS (
    SELECT
            t.transaction_id,
            t.category_rule_id AS stored_category_rule_id,
            r.rule_id AS current_category_rule_id,
            t.categorization_status AS stored_categorization_status,
            CASE
                WHEN r.action = 'exclude' THEN 'excluded'
                WHEN r.action = 'classify' THEN 'classified'
                ELSE 'uncategorized'
            END AS current_categorization_status,
            t.is_excluded AS stored_is_excluded,
            CASE
                WHEN r.action = 'exclude' THEN TRUE
                ELSE FALSE
            END AS current_is_excluded,
            t.category AS stored_category,
            r.category AS current_category,
            t.categorization_description AS stored_categorization_description,
            r.categorization_description AS current_categorization_description,
            t.family_member AS stored_family_member,
            r.family_member AS current_family_member,
            r.priority AS current_category_rule_priority,
            r.rule_notes AS current_category_rule_notes
    FROM
            stored_transactions AS t
            LEFT JOIN current_rules AS r
                ON t.transaction_id = r.transaction_id
)

SELECT
        transaction_id,
        stored_category_rule_id,
        current_category_rule_id,
        CASE
            WHEN stored_category_rule_id IS NULL
                AND current_category_rule_id IS NOT NULL
                THEN 'new_classification'
            WHEN stored_category_rule_id IS NOT NULL
                AND current_category_rule_id IS NULL
                THEN 'rule_no_longer_matches'
            WHEN stored_category_rule_id <> current_category_rule_id
                THEN 'reclassification'
            WHEN stored_is_excluded <> current_is_excluded
                OR stored_category IS DISTINCT FROM current_category
                OR stored_categorization_description IS DISTINCT FROM current_categorization_description
                OR stored_family_member IS DISTINCT FROM current_family_member
                THEN 'rule_updated'
        END AS conflict_type,
        stored_categorization_status,
        current_categorization_status,
        stored_is_excluded,
        current_is_excluded,
        stored_category,
        current_category,
        stored_categorization_description,
        current_categorization_description,
        stored_family_member,
        current_family_member,
        current_category_rule_priority,
        current_category_rule_notes
FROM
        conflicts
WHERE
        ( stored_category_rule_id IS NULL AND current_category_rule_id IS NOT NULL )
        OR ( stored_category_rule_id IS NOT NULL AND current_category_rule_id IS NULL )
        OR ( stored_category_rule_id <> current_category_rule_id )
        OR ( stored_category_rule_id = current_category_rule_id
            AND ( stored_is_excluded <> current_is_excluded
                OR stored_category IS DISTINCT FROM current_category
                OR stored_categorization_description IS DISTINCT FROM current_categorization_description
                OR stored_family_member IS DISTINCT FROM current_family_member
            )
        )