WITH movements AS (
    SELECT * FROM {{ ref('stg_ing__movements') }}
),

by_category AS (
    SELECT
        transaction_month,
        category,
        subcategory,
        
        SUM(expense_eur) AS total_spent_eur,
        SUM(income_eur) AS total_received_eur,
        COUNT(*) AS transaction_count
        
    FROM movements
    GROUP BY transaction_month, category, subcategory
)

SELECT * FROM by_category
ORDER BY transaction_month, total_spent_eur DESC
