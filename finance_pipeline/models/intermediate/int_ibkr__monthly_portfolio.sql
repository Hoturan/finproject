WITH positions AS (
    SELECT * FROM {{ ref('stg_ibkr__open_positions') }}
),

monthly AS (
    SELECT
        statement_date,
        FORMAT_DATE('%Y-%m', statement_date) AS month,
        
        -- Total portfolio value (mixed currencies, raw)
        SUM(value) AS portfolio_value_raw,
        
        -- By asset category
        SUM(CASE WHEN asset_category = 'Stocks' THEN value ELSE 0 END) AS stocks_value,
        SUM(CASE WHEN asset_category = 'Crypto' THEN value ELSE 0 END) AS crypto_value,
        SUM(CASE WHEN asset_category = 'Forex' THEN value ELSE 0 END) AS forex_value,
        
        -- By currency
        SUM(CASE WHEN currency = 'EUR' THEN value ELSE 0 END) AS value_eur,
        SUM(CASE WHEN currency = 'USD' THEN value ELSE 0 END) AS value_usd,
        
        -- Position count
        COUNT(DISTINCT symbol) AS holdings_count
        
    FROM positions
    GROUP BY statement_date, FORMAT_DATE('%Y-%m', statement_date)
)

SELECT * FROM monthly
ORDER BY statement_date
