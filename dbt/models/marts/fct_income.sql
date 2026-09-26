SELECT
        income_date,
        income_source,
        recipient,
        amount,
        notes
FROM
        {{ ref('stg_income') }}