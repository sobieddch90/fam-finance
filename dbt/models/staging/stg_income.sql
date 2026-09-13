SELECT
        income_date,
        TRIM(income_source) AS income_source,
        amount,
        TRIM(notes) AS notes,
        TRIM(recipient) AS recipient

FROM
        {{ source('raw', 'income') }}