WITH source AS (
    SELECT * FROM {{ source('finance_raw', 'ing_movements_raw') }}
),

standardized AS (
    SELECT
        -- Identity
        CAST('ing' AS STRING)            AS source_system,
        CAST('bank' AS STRING)           AS institution_type,
        CAST('ING Bank' AS STRING)       AS institution_name,

        -- Transaction details
        CAST(transaction_date AS DATE)   AS transaction_date,
        categoria                         AS category,
        subcategoria                       AS subcategory,
        descripcion                        AS description,
        comentario                         AS comment,
        SAFE_CAST(importe_eur AS FLOAT64)  AS amount_eur,
        SAFE_CAST(saldo_eur AS FLOAT64)   AS balance_after_eur,

        -- Derived fields
        CASE
            WHEN SAFE_CAST(importe_eur AS FLOAT64) > 0 THEN 'income'
            WHEN SAFE_CAST(importe_eur AS FLOAT64) < 0 THEN 'expense'
            ELSE 'neutral'
        END                               AS transaction_type,

        CASE
            WHEN SAFE_CAST(importe_eur AS FLOAT64) > 0 THEN SAFE_CAST(importe_eur AS FLOAT64)
            ELSE 0
        END                               AS income_eur,

        CASE
            WHEN SAFE_CAST(importe_eur AS FLOAT64) < 0 THEN ABS(SAFE_CAST(importe_eur AS FLOAT64))
            ELSE 0
        END                               AS expense_eur,

        -- Extract month for grouping
        FORMAT_DATE('%Y-%m', CAST(transaction_date AS DATE)) AS transaction_month,

        -- Audit
        source_file,
        CAST(statement_date AS DATE)      AS statement_date,
        CAST(loaded_at AS TIMESTAMP)      AS loaded_at

    FROM source
)

SELECT * FROM standardized
