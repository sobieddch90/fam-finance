{{ config(
    materialized='incremental',
    unique_key='transaction_id'
) }}

WITH transactions AS (
    SELECT
            itn.transaction_id,
            itn.account,
            itn.source,
            itn.transaction_date,
            itn.transaction_direction,
            itn.transaction_type,
            itn.description,
            itn.amount,
            itn.currency,
            itn.state,
            itn.product,
            itn.location,
            itn.notes,
            itn.source_period,
            itn.source_file,
            itn.created_at,
            itn.ingested_at
    FROM
            {{ ref('int_transactions_normalized') }} AS itn
),
selected_rules AS (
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
existing_categorization AS (
    {% if is_incremental() %}
    SELECT
            transaction_id,
            is_excluded,
            category,
            categorization_description,
            family_member,
            category_rule_id,
            categorization_status,
            category_rule_priority,
            category_rule_notes
    FROM
            {{ this }}
    {% else %}
    SELECT
            transaction_id,
            NULL AS is_excluded,
            NULL AS category,
            NULL AS categorization_description,
            NULL AS family_member,
            NULL AS category_rule_id,
            NULL AS categorization_status,
            NULL AS category_rule_priority,
            NULL AS category_rule_notes
    FROM
            transactions
    WHERE
            1 = 0
    {% endif %}
)

SELECT
        t.transaction_id,
        t.account,
        t.source,
        t.transaction_date,
        t.transaction_direction,
        t.transaction_type,
        t.description,
        t.amount,
        t.currency,
        t.state,
        t.product,
        t.location,
        t.notes,
        t.source_period,
        t.source_file,
        t.created_at,
        t.ingested_at,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.is_excluded
            WHEN r.action = 'exclude'
                THEN TRUE
            ELSE FALSE
        END AS is_excluded,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.category
            WHEN r.action = 'classify'
                THEN r.category
            ELSE NULL
        END AS category,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.categorization_description
            WHEN r.action = 'classify'
                THEN r.categorization_description
            ELSE NULL
        END AS categorization_description,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.family_member
            WHEN r.action = 'classify'
                THEN r.family_member
            ELSE NULL
        END AS family_member,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.category_rule_id
            ELSE r.rule_id
        END AS category_rule_id,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.categorization_status
            WHEN r.action = 'exclude'
                THEN 'excluded'
            WHEN r.action = 'classify'
                THEN 'classified'
            ELSE 'uncategorized'
        END AS categorization_status,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.category_rule_priority
            ELSE r.priority
        END AS category_rule_priority,
        CASE
            WHEN e.categorization_status IN ('classified', 'excluded')
                THEN e.category_rule_notes
            ELSE r.rule_notes
        END AS category_rule_notes
FROM
        transactions AS t
        LEFT JOIN existing_categorization AS e
            ON t.transaction_id = e.transaction_id
        LEFT JOIN selected_rules AS r
            ON t.transaction_id = r.transaction_id
            AND (
                e.transaction_id IS NULL
                OR e.categorization_status = 'uncategorized'
            )