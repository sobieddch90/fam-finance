SELECT
        st.transaction_id,
        st.account,
        st.source,
        COALESCE(st.transaction_date, st.created_at) AS transaction_date,
        CASE
            WHEN LOWER(st.source) = 'cash' THEN 'outflow'
            WHEN LOWER(st.source) = 'bbva' AND LOWER(TRIM(st.description)) = 'traspaso a cuenta'
                THEN 'internal_transfer'
            WHEN LOWER(st.source) = 'revolut' AND LOWER(TRIM(st.transaction_type)) = 'cash transfer'
                THEN 'internal_transfer'
            WHEN st.amount < 0 THEN 'outflow'
            WHEN st.amount > 0 THEN 'inflow'
            ELSE 'unknown'
        END AS transaction_direction,
        CASE
            WHEN LOWER(st.source) = 'bbva' THEN
                CASE
                    WHEN LOWER(TRIM(st.transaction_type)) = 'pago con tarjeta'
                        THEN 'card_payment'
                    WHEN LOWER(TRIM(st.transaction_type)) LIKE 'adeudo nº%'
                        OR LOWER(TRIM(st.description)) LIKE 'adeudo%'
                        THEN 'direct_debit'
                    WHEN LOWER(TRIM(st.description)) = 'transferencia realizada'
                        THEN 'bank_transfer'
                    WHEN LOWER(TRIM(st.description)) = 'traspaso a cuenta'
                        THEN 'account_transfer'
                    WHEN LOWER(TRIM(st.description)) = 'bizum'
                        THEN 'bizum_transfer'
                    WHEN LOWER(TRIM(st.description)) = 'otros'
                        AND LOWER(TRIM(st.transaction_type)) = 'ret. efectivo  a debito con tarj. en cajero. aut.'
                        THEN 'cash_withdrawal'
                    ELSE LOWER(TRIM(st.transaction_type))
                END
            WHEN LOWER(st.source) = 'revolut' THEN
                CASE
                    WHEN LOWER(TRIM(st.transaction_type)) = 'card payment'
                        THEN 'card_payment'
                    WHEN LOWER(TRIM(st.transaction_type)) = 'transfer'
                        THEN 'bank_transfer'
                    WHEN LOWER(TRIM(st.transaction_type)) = 'cash withdrawal'
                        THEN 'cash_withdrawal'
                    ELSE LOWER(TRIM(st.transaction_type))
                END
            WHEN LOWER(st.source) = 'cash'
                THEN 'cash_transaction'
            ELSE LOWER(TRIM(st.transaction_type))
        END AS transaction_type,
        CASE
            WHEN LOWER(st.source) = 'bbva'
                AND LOWER(TRIM(st.description)) IN (
                    'transferencia realizada',
                    'traspaso a cuenta',
                    'bizum'
                )
                THEN TRIM(st.transaction_type)
            WHEN LOWER(st.source) = 'bbva'
                AND (
                    LOWER(TRIM(st.transaction_type)) LIKE 'adeudo nº%'
                    OR LOWER(TRIM(st.description)) LIKE 'adeudo%'
                )
                AND REGEXP_MATCHES(TRIM(st.notes), '^[Nn][[:space:]]+[0-9]+[[:space:]]+.+$')
                THEN TRIM(REGEXP_REPLACE(TRIM(st.notes), '^[Nn][[:space:]]+[0-9]+[[:space:]]+', ''))
            ELSE TRIM(st.description)
        END AS description,
        ABS(st.amount) AS amount,
        COALESCE(st.fee, 0) AS fee,
        UPPER(TRIM(st.currency)) AS currency,
        st.notes,
        st.state,
        st.product,
        st.location,
        st.source_period,
        st.source_file,
        st.created_at,
        st.ingested_at
FROM
        {{ ref('stg_transactions') }} AS st