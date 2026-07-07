WITH movements AS (
    SELECT * FROM {{ ref('stg_ing__movements') }}
),

monthly AS (
    SELECT
        transaction_month,
        
        -- Totals
        SUM(income_eur) AS total_income_eur,
        SUM(expense_eur) AS total_expense_eur,
        SUM(amount_eur) AS net_cashflow_eur,
        
        -- Transaction count
        COUNT(*) AS transaction_count,
        
        -- Salary
        SUM(CASE 
            WHEN category = 'Nómina y otras prestaciones' THEN income_eur 
            ELSE 0 
        END) AS salary_eur,
        
        -- Transfers to IBKR (investments)
        SUM(CASE 
            WHEN subcategory = 'Fondos de inversión' THEN expense_eur 
            ELSE 0 
        END) AS invested_eur,
        
        -- Rent
        SUM(CASE 
            WHEN description LIKE '%Alquiler%' THEN expense_eur 
            ELSE 0 
        END) AS rent_eur,
        
        -- Bizum (in + out)
        SUM(CASE WHEN subcategory = 'Gasto Bizum' THEN expense_eur ELSE 0 END) AS bizum_sent_eur,
        SUM(CASE WHEN subcategory = 'Ingreso Bizum' THEN income_eur ELSE 0 END) AS bizum_received_eur,
                
        SAFE_DIVIDE(
            SUM(amount_eur),
            SUM(CASE WHEN category = 'Nómina y otras prestaciones' THEN income_eur ELSE 0 END)
        ) AS savings_rate
        
    FROM movements
    GROUP BY transaction_month
)

SELECT * FROM monthly
ORDER BY transaction_month
