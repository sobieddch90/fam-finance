WITH transactions AS (
    SELECT
            transaction_id,
            account,
            source,
            transaction_date,
            transaction_direction,
            transaction_type,
            description,
            amount,
            currency,
            state,
            product,
            location,
            notes,
            source_period,
            source_file,
            created_at,
            ingested_at,
            is_excluded,
            category,
            categorization_description,
            family_member,
            category_rule_id,
            categorization_status,
            category_rule_priority,
            category_rule_notes
    FROM
            {{ ref('int_transactions_categorized') }}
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
        t.transaction_id,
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
        t.is_excluded,
        t.category,
        c.category_group,
        c.expense_type,
        c.need_want,
        t.categorization_description,
        t.family_member,
        t.account,
        t.source,
        t.category_rule_id,
        t.categorization_status,
        t.category_rule_priority,
        t.category_rule_notes
FROM
        transactions AS t
        LEFT JOIN categories AS c
            ON t.category = c.category