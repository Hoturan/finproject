{{ config(materialized='table') }}

WITH spending AS (
    SELECT * FROM {{ ref('int_ing__spending_by_category') }}
),

categories AS (
    SELECT * FROM {{ ref('dim_category') }}
)

SELECT
    s.transaction_month,
    s.category,
    s.subcategory,
    c.category_en,
    c.subcategory_en,
    c.category_group,
    c.category_type,
    s.total_spent_eur,
    s.total_received_eur,
    s.transaction_count,
    ROUND(
        SAFE_DIVIDE(s.total_spent_eur, 
            SUM(s.total_spent_eur) OVER (PARTITION BY s.transaction_month)
        ) * 100, 2
    ) AS pct_of_monthly_spending
FROM {{ ref('int_ing__spending_by_category') }} s
LEFT JOIN {{ ref('dim_category') }} c
    ON s.category = c.category
    AND s.subcategory = c.subcategory
ORDER BY s.transaction_month, s.total_spent_eur DESC
