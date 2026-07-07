# Finance Pipeline (dbt)

This folder contains the dbt project that transforms raw financial data loaded into the `finance_raw` BigQuery dataset into clean staging, intermediate, and mart models.

## What this project does

1. **Sources**: Reads raw tables from the `finance_raw` BigQuery dataset.
2. **Staging**: Cleans and standardizes the raw data into `finance_pipeline_staging`.
3. **Intermediate**: Applies business logic and aggregates data into `finance_pipeline_int`.
4. **Marts**: Builds final analytics tables in `finance_pipeline_marts` for dashboards and reports.

## Project structure

```
finance_pipeline/
├── dbt_project.yml                       # dbt project configuration
├── models/
│   ├── staging/                          # Cleaned source data (views)
│   │   ├── sources.yml                    # Declares BigQuery sources
│   │   ├── _staging_schema.yml            # Tests and docs for staging models
│   │   ├── stg_ibkr__open_positions.sql
│   │   └── stg_ing__movements.sql
│   ├── intermediate/                       # Business logic aggregations (views)
│   │   ├── _intermediate_schema.yml
│   │   ├── int_ibkr__monthly_portfolio.sql
│   │   ├── int_ing__monthly_balance.sql
│   │   ├── int_ing__monthly_cashflow.sql
│   │   └── int_ing__spending_by_category.sql
│   └── marts/                              # Final analytics tables (tables)
├── analyses/                               # Ad-hoc analyses
├── macros/                                 # Custom dbt macros
├── seeds/                                  # Static lookup files
├── snapshots/                              # Slowly changing dimensions
└── tests/                                  # Custom generic tests
```

## Running dbt

Make sure you have dbt installed and a profile named `finance_pipeline` configured in `~/.dbt/profiles.yml` pointing to your BigQuery project.

```bash
cd finance_pipeline

# Install dependencies (if any)
dbt deps

# Run all models
dbt run

# Run tests
dbt test

# Generate and serve documentation
dbt docs generate
dbt docs serve
```

## Models overview

| Layer | Dataset | Model | Description |
|-------|---------|-------|-------------|
| Source | `finance_raw` | `ibkr_open_positions_raw` | Raw IBKR monthly open positions from GCS Parquet files |
| Source | `finance_raw` | `ing_movements_raw` | Raw ING bank transactions from GCS Parquet files |
| Staging | `finance_pipeline_staging` | `stg_ibkr__open_positions` | Cleaned IBKR holdings with standardized metadata |
| Staging | `finance_pipeline_staging` | `stg_ing__movements` | Cleaned ING transactions with derived income/expense flags |
| Intermediate | `finance_pipeline_int` | `int_ibkr__monthly_portfolio` | Monthly portfolio value and category/currency breakdown |
| Intermediate | `finance_pipeline_int` | `int_ing__monthly_cashflow` | Monthly income, expenses, savings rate, and key categories |
| Intermediate | `finance_pipeline_int` | `int_ing__monthly_balance` | End-of-month bank balance from ING |
| Intermediate | `finance_pipeline_int` | `int_ing__spending_by_category` | Monthly spending grouped by ING category and subcategory |

## Adding a new provider

1. Load raw data into a new table in the `finance_raw` dataset.
2. Declare the source in `models/staging/sources.yml`.
3. Create a staging model in `models/staging/` following the naming convention `stg_<provider>__<entity>.sql`.
4. Add model tests in `models/staging/_staging_schema.yml`.
5. Create intermediate models in `models/intermediate/` if business logic is needed.
6. Add intermediate tests in `models/intermediate/_intermediate_schema.yml`.
7. Build a mart model in `models/marts/` for analytics consumption.

## Configuration

- Materializations and schemas are configured in `dbt_project.yml`:
  - `staging` → views in `finance_pipeline_staging`
  - `intermediate` → views in `finance_pipeline_int`
  - `marts` → tables in `finance_pipeline_marts`

- Sources point to the `finance_raw` dataset in BigQuery. Update `models/staging/sources.yml` if the project or dataset names change.
