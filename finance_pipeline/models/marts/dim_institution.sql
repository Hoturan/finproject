{{ config(materialized='table') }}

SELECT
    'ibkr' AS institution_id,
    'Interactive Brokers' AS institution_name,
    'broker' AS institution_type,
    'EUR' AS base_currency
UNION ALL
SELECT
    'ing' AS institution_id,
    'ING Bank' AS institution_name,
    'bank' AS institution_type,
    'EUR' AS base_currency
-- Add Revolut, Finpension, Mapfre here later
