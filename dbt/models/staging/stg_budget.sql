SELECT
        period,
        TRIM(category) AS category,
        budget_amount,
        TRIM(notes) AS notes

FROM
        {{ source('raw', 'budget') }}