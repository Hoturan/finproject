# dbt Models

This folder contains all dbt models for the finance pipeline, organized into three layers.

## Folder layout

```
models/
├── staging/        # Cleaned, source-specific data (views)
├── intermediate/   # Business logic and aggregations (views)
└── marts/          # Final analytics tables (tables)
```

## Naming conventions

- Staging models: `stg_<provider>__<entity>.sql`
- Intermediate models: `int_<provider>__<purpose>.sql`
- Mart models: `fct_<subject>` or `dim_<subject>`

## Staging layer

Staging models are responsible for:
- Reading from the sources defined in `sources.yml`
- Renaming and type-casting columns
- Adding consistent metadata columns such as `source_system` and `institution_type`
- Deriving basic flags (e.g., `transaction_type`, `income_eur`, `expense_eur`)

## Intermediate layer

Intermediate models are responsible for:
- Aggregating transactions by month, category, or other dimensions
- Joining data within a single provider
- Calculating business metrics such as savings rate, invested amounts, and portfolio breakdowns

## Marts layer

Mart models are the final output layer. They should be:
- Easy to consume by dashboards and reports
- Materialized as tables for fast querying
- Cross-provider where useful (e.g., a unified monthly net worth table combining ING and IBKR data)

## Adding a new model

1. Create the `.sql` file in the appropriate layer folder.
2. Add the model description and tests to the corresponding `_<layer>_schema.yml` file.
3. Run `dbt run` and `dbt test` to validate.
