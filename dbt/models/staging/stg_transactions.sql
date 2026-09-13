SELECT
        transaction_id,
        TRIM(source) AS source,
        TRIM(account) AS account,
        created_date AS created_at,
        transaction_date,
        TRIM(transaction_type) AS transaction_type,
        REGEXP_REPLACE(TRIM(description), '\s+', ' ', 'g') AS description,
        amount,
        COALESCE(fee, 0) AS fee,
        UPPER(TRIM(currency)) AS currency,
        TRIM(notes) AS notes,
        TRIM(state) AS state,
        TRIM(product) AS product,
        TRIM(location) AS location,
        TRIM(source_period) AS source_period,
        TRIM(source_file) AS source_file,
        ingestion_timestamp AS ingested_at

FROM
        {{ source('raw', 'transactions') }}