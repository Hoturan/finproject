{{ config(materialized='table') }}

WITH movements AS (
    SELECT * FROM {{ ref('stg_ing__movements') }}
),

categories AS (
    SELECT * FROM {{ ref('dim_category') }}
)

SELECT
    m.transaction_date,
    m.transaction_month,
    m.category,
    m.subcategory,
    c.category_en,
    c.subcategory_en,
    c.category_group,
    c.category_type,
    m.comment,
    m.amount_eur,
    m.income_eur,
    m.expense_eur,
    m.balance_after_eur,
    m.transaction_type,
    m.source_system,
    m.source_file,
    m.statement_date,
    m.loaded_at
FROM movements m
LEFT JOIN categories c
    ON m.category = c.category
    AND m.subcategory = c.subcategory
ORDER BY m.transaction_date DESC
