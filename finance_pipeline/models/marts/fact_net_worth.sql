{{ config(materialized='table') }}

WITH assets AS (
    SELECT * FROM {{ ref('fact_monthly_assets') }}
),

latest_assets AS (
    SELECT *
    FROM (
        SELECT
            *,
            DENSE_RANK() OVER (
                PARTITION BY month, source_system
                ORDER BY statement_date DESC
            ) AS rn
        FROM assets
    )
    WHERE rn = 1
),

monthly_totals AS (
    SELECT
        month,
        SUM(asset_value_eur) AS net_worth_eur,        
        
        SUM(CASE WHEN source_system = 'ing' THEN asset_value_eur ELSE 0 END) AS bank_balance_eur,
        SUM(CASE WHEN source_system = 'ibkr' THEN asset_value_eur ELSE 0 END) AS portfolio_value_eur,
        
        SUM(CASE WHEN asset_category = 'Stocks' THEN asset_value_eur ELSE 0 END) AS stocks_value_eur,
        SUM(CASE WHEN asset_category = 'Crypto' THEN asset_value_eur ELSE 0 END) AS crypto_value_eur,
        SUM(CASE WHEN asset_category = 'Cash' THEN asset_value_eur ELSE 0 END) AS cash_value_eur,
        
        COUNT(DISTINCT CASE WHEN source_system = 'ibkr' THEN asset_name END) AS holdings_count,
        SUM(unrealized_p_l_eur) AS total_unrealized_p_l_eur
    FROM latest_assets
    GROUP BY month
),

with_change AS (
    SELECT
        *,
        net_worth_eur - LAG(net_worth_eur) OVER (ORDER BY month) AS net_worth_change_eur,
        SAFE_DIVIDE(
            net_worth_eur - LAG(net_worth_eur) OVER (ORDER BY month),
            LAG(net_worth_eur) OVER (ORDER BY month)
        ) * 100 AS net_worth_pct_change
    FROM monthly_totals
)

SELECT * FROM with_change
ORDER BY month
