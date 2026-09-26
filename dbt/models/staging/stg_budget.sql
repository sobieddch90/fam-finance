SELECT
        CAST(period || '-01' AS DATE) AS period,
        TRIM(category) AS category,
        budget_amount,
        TRIM(notes) AS notes
FROM
        {{ source('raw', 'budget') }}