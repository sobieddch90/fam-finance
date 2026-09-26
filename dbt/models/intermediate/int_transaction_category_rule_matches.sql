{{ config(materialized='ephemeral') }}

WITH transactions AS (
    SELECT
            itn.transaction_id,
            itn.account,
            itn.source,
            itn.transaction_date,
            itn.description,
            itn.amount
    FROM
            {{ ref('int_transactions_normalized') }} AS itn
),
rules AS (
    SELECT
            scr.rule_id,
            scr.priority,
            scr.action,
            scr.match_type,
            scr.description_pattern,
            scr.date_from,
            scr.date_to,
            scr.amount_min,
            scr.amount_max,
            scr.category,
            scr.categorization_description,
            scr.family_member,
            scr.account,
            scr.source,
            scr.notes
    FROM
            {{ ref('stg_category_rules') }} AS scr
    WHERE
            scr.active = TRUE
),
matched_rules AS (
    SELECT
            t.transaction_id,
            r.rule_id,
            r.priority,
            r.action,
            r.category,
            r.categorization_description,
            r.family_member,
            r.notes AS rule_notes,
            ROW_NUMBER() OVER (
                PARTITION BY t.transaction_id
                ORDER BY r.priority
            ) AS rule_rank
    FROM
            transactions AS t
            INNER JOIN rules AS r
                ON (
                    (
                        r.match_type = 'exact'
                        AND LOWER(t.description) = LOWER(r.description_pattern)
                    )
                    OR (
                        r.match_type = 'contains'
                        AND LOWER(t.description) LIKE '%' || LOWER(r.description_pattern) || '%'
                    )
                )
                AND (r.date_from IS NULL OR t.transaction_date >= r.date_from)
                AND (r.date_to IS NULL OR t.transaction_date <= r.date_to)
                AND (r.amount_min IS NULL OR t.amount >= r.amount_min)
                AND (r.amount_max IS NULL OR t.amount <= r.amount_max)
                AND (r.account IS NULL OR t.account = r.account)
                AND (r.source IS NULL OR t.source = r.source)
)

SELECT
        transaction_id,
        rule_id,
        priority,
        action,
        category,
        categorization_description,
        family_member,
        rule_notes,
        rule_rank
FROM
        matched_rules