-- Budget input at line-item grain. All raw fields are passed through
-- so every budget movement remains individually visible and testable.
-- Grain: (period, category, description)
SELECT
        CAST(period || '-01' AS DATE) AS period,
        TRIM(category) AS category,
        TRIM(description) AS description,
        budget_amount,
        TRIM(notes) AS notes
FROM
        {{ source('raw', 'budget') }}
