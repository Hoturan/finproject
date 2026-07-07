WITH movements AS (
    SELECT * FROM {{ ref('stg_ing__movements') }}
),

monthly_balance AS (
    SELECT
        transaction_month,
        ARRAY_AGG(
            balance_after_eur 
            ORDER BY transaction_date DESC, loaded_at DESC
        )[OFFSET(0)] AS bank_balance_eur,
        
        ARRAY_AGG(
            transaction_date 
            ORDER BY transaction_date DESC, loaded_at DESC
        )[OFFSET(0)] AS last_transaction_date
    FROM movements
    GROUP BY transaction_month
)

SELECT 
    transaction_month,
    bank_balance_eur,
    last_transaction_date
FROM monthly_balance
ORDER BY transaction_month