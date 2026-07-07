WITH positions AS (
    SELECT * FROM {{ ref('stg_ibkr__open_positions') }}
),

rates AS (
    SELECT * FROM {{ ref('stg_exchange_rates') }}
),

matched AS (
    SELECT
        p.symbol,
        p.asset_category,
        p.statement_date,
        p.currency,
        p.quantity,
        p.value,
        p.unrealized_p_l,
        r.rate_to_eur,
        ROW_NUMBER() OVER (
            PARTITION BY p.symbol, p.statement_date, p.currency
            ORDER BY r.transaction_date DESC
        ) AS rn
    FROM positions p
    LEFT JOIN rates r
        ON p.currency = r.currency
        AND r.transaction_date <= p.statement_date
),

converted AS (
    SELECT
        symbol,
        asset_category,
        statement_date,
        currency,
        quantity,
        value,
        unrealized_p_l,
        
        CASE
            WHEN currency = 'EUR' THEN value
            ELSE value * rate_to_eur
        END AS value_eur,
        
        CASE
            WHEN currency = 'EUR' THEN unrealized_p_l
            ELSE unrealized_p_l * rate_to_eur
        END AS unrealized_p_l_eur,
        
        currency AS original_currency,
        value AS original_value
        
    FROM matched
    WHERE rn = 1
)

SELECT * FROM converted
