WITH source AS (
    SELECT * FROM {{ source('finance_raw', 'exchange_rates_raw') }}
),

standardized AS (
    SELECT
        currency,
        SAFE_CAST(rate_to_eur AS FLOAT64) AS rate_to_eur,
        CAST(transaction_date AS DATE) AS transaction_date,
        CAST(statement_date AS DATE) AS statement_date,
        source_file,
        CAST(loaded_at AS TIMESTAMP) AS loaded_at
    FROM source
    WHERE currency IS NOT NULL
      AND currency != ''
)

SELECT * FROM standardized