WITH source AS (
    SELECT * FROM {{ source('finance_raw', 'ibkr_open_positions_raw') }}
),

renamed AS (
    SELECT
        symbol,
        asset_category,
        currency,
        CAST(statement_date AS DATE)       AS statement_date,
        CAST(transaction_date AS DATE)      AS transaction_date,
        SAFE_CAST(quantity AS FLOAT64)      AS quantity,
        SAFE_CAST(cost_price AS FLOAT64)   AS cost_price,
        SAFE_CAST(cost_basis AS FLOAT64)   AS cost_basis,
        SAFE_CAST(close_price AS FLOAT64)  AS close_price,
        SAFE_CAST(value AS FLOAT64)        AS value,
        SAFE_CAST(unrealized_p_l AS FLOAT64) AS unrealized_p_l,
        source_file,
        CAST(loaded_at AS TIMESTAMP)       AS loaded_at,

        -- Add consistent metadata
        CAST('ibkr' AS STRING)   AS source_system,
        CAST('broker' AS STRING)  AS institution_type,

    FROM source
)

SELECT * FROM renamed
