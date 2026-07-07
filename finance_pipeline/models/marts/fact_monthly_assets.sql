{{ config(materialized='table') }}

-- IBKR positions (converted to EUR)
SELECT
    statement_date,
    FORMAT_DATE('%Y-%m', statement_date) AS month,
    'ibkr' AS source_system,
    'broker' AS institution_type,
    'Interactive Brokers' AS institution_name,
    symbol AS asset_name,
    asset_category,
    currency AS original_currency,
    value AS original_value,
    value_eur AS asset_value_eur,       
    quantity,
    unrealized_p_l_eur AS unrealized_p_l_eur  
FROM {{ ref('int_ibkr__positions_eur') }}

UNION ALL

-- ING bank balance (already EUR)
SELECT
    last_transaction_date AS statement_date,
    transaction_month AS month,
    'ing' AS source_system,
    'bank' AS institution_type,
    'ING Bank' AS institution_name,
    'Cash EUR' AS asset_name,
    'Cash' AS asset_category,
    'EUR' AS original_currency,
    bank_balance_eur AS original_value,
    bank_balance_eur AS asset_value_eur,
    1 AS quantity,
    NULL AS unrealized_p_l_eur
FROM {{ ref('int_ing__monthly_balance') }}
