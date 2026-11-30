WITH ranked_transactions AS (
    SELECT
            *,
            ROW_NUMBER() OVER (
                PARTITION BY
                    source,
                    account,
                    notes,
                    amount,
                    transaction_date
                ORDER BY
                    ingestion_timestamp DESC,
                    CASE
                        WHEN LOWER(TRIM(description)) = 'adeudo a su cargo' THEN 1
                        ELSE 2
                    END,
                    transaction_id
            ) AS row_num
    FROM
            {{ source('raw', 'transactions') }}
    WHERE
            LOWER(TRIM(source)) = 'bbva'
            AND LOWER(TRIM(description)) LIKE 'adeudo%'
),
deduplicated_transactions AS (
    SELECT
            *
    FROM
            ranked_transactions
    WHERE
            row_num = 1
)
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
WHERE
        LOWER(TRIM(source)) <> 'bbva'
        OR LOWER(TRIM(description)) NOT LIKE 'adeudo%'

UNION ALL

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
        deduplicated_transactions