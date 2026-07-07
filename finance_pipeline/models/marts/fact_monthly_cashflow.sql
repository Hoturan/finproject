{{ config(materialized='table') }}

WITH cashflow AS (
    SELECT * FROM {{ ref('int_ing__monthly_cashflow') }}
),

with_change AS (
    SELECT
        *,
        total_income_eur - LAG(total_income_eur) OVER (ORDER BY transaction_month) AS income_change,
        total_expense_eur - LAG(total_expense_eur) OVER (ORDER BY transaction_month) AS expense_change,
        net_cashflow_eur - LAG(net_cashflow_eur) OVER (ORDER BY transaction_month) AS cashflow_change
    FROM cashflow
)

SELECT * FROM with_change
ORDER BY transaction_month
