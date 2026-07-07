-- models/marts/dim_category.sql
{{ config(materialized='table') }}

WITH movements AS (
    SELECT DISTINCT category, subcategory
    FROM {{ ref('stg_ing__movements') }}
)

SELECT
    category,
    subcategory,
    
    -- English category names
    CASE
        WHEN category = 'Alimentación' THEN 'Food'
        WHEN category = 'Compras' THEN 'Shopping'
        WHEN category = 'Educación y salud' THEN 'Health & Fitness'
        WHEN category = 'Hogar' THEN 'Home'
        WHEN category = 'Inversión' THEN 'Investing'
        WHEN category = 'Nómina y otras prestaciones' THEN 'Salary & Benefits'
        WHEN category = 'Ocio y viajes' THEN 'Leisure & Travel'
        WHEN category = 'Otros gastos' THEN 'Other Expenses'
        WHEN category = 'Otros ingresos' THEN 'Other Income'
        WHEN category = 'Vehículo y transporte' THEN 'Transport'
        ELSE category
    END AS category_en,
    
    -- English subcategory names
    CASE
        WHEN subcategory = 'Supermercados y alimentación' THEN 'Supermarkets & Food'
        WHEN subcategory = 'Compras (otros)' THEN 'Other Shopping'
        WHEN subcategory = 'Electrónica' THEN 'Electronics'
        WHEN subcategory = 'Ropa y complementos' THEN 'Clothing & Accessories'
        WHEN subcategory = 'Regalos y juguetes' THEN 'Gifts & Toys'
        WHEN subcategory = 'Deporte y gimnasio' THEN 'Sports & Gym'
        WHEN subcategory = '"Farmacia, herbolario y nutrición"' THEN 'Pharmacy & Health'
        WHEN subcategory = '"Teléfono, TV e internet"' THEN 'Phone, TV & Internet'
        WHEN subcategory = 'Fondos de inversión' THEN 'Investment Funds'
        WHEN subcategory = 'Nómina o Pensión' THEN 'Salary or Pension'
        WHEN subcategory = 'Cafeterías y restaurantes' THEN 'Cafes & Restaurants'
        WHEN subcategory = '"Libros, música y videojuegos"' THEN 'Books, Music & Games'
        WHEN subcategory = 'Gasto Bizum' THEN 'Bizum Sent'
        WHEN subcategory = 'Ingreso Bizum' THEN 'Bizum Received'
        WHEN subcategory = 'Otros gastos (otros)' THEN 'Other Expenses'
        WHEN subcategory = 'Otros seguros' THEN 'Other Insurance'
        WHEN subcategory = 'Transferencias' THEN 'Transfers'
        WHEN subcategory = 'Ingresos de otras entidades' THEN 'Income from Other Institutions'
        WHEN subcategory = 'Gasolina y combustible' THEN 'Fuel'
        WHEN subcategory = 'Peajes' THEN 'Tolls'
        WHEN subcategory = 'Transporte público' THEN 'Public Transport'
        ELSE subcategory
    END AS subcategory_en,
    
    -- Income or expense
    CASE
        WHEN category = 'Nómina y otras prestaciones' THEN 'income'
        WHEN category = 'Otros ingresos' THEN 'income'
        WHEN subcategory = 'Ingreso Bizum' THEN 'income'
        ELSE 'expense'
    END AS category_type,
    
    -- Higher-level grouping for dashboard
    CASE
        WHEN category = 'Alimentación' THEN 'Living'
        WHEN category = 'Compras' THEN 'Shopping'
        WHEN category = 'Educación y salud' THEN 'Health & Fitness'
        WHEN category = 'Hogar' THEN 'Living'
        WHEN category = 'Inversión' THEN 'Investing'
        WHEN category = 'Nómina y otras prestaciones' THEN 'Income'
        WHEN category = 'Ocio y viajes' THEN 'Leisure'
        WHEN category = 'Otros gastos' THEN 'Fixed & Other'
        WHEN category = 'Otros ingresos' THEN 'Income'
        WHEN category = 'Vehículo y transporte' THEN 'Transport'
        ELSE 'Other'
    END AS category_group
FROM movements
