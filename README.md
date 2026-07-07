# Financial Data Pipeline

> **Personal project** — This is a personal hobby project to track my own finances. It ingests statements from my banks and brokerage accounts (ING, Interactive Brokers), transforms them with dbt, and produces analytics tables for tracking net worth, cashflow, and spending over time. It is not intended as production software; use it as inspiration or a starting point for your own personal finance tracking.

## Project Overview
This repository implements a data pipeline that ingests raw financial files (CSV, XLS, etc.), parses them into Parquet, loads them into BigQuery, and transforms them with dbt. The pipeline is orchestrated using Apache Airflow (Cloud Composer).

## Data Sources
- **ING** — Monthly account movements and transactions (CSV/XLS exports)
- **Interactive Brokers (IBKR)** — Open positions and portfolio statements
- **Exchange rates** — Currency conversion into EUR

## Repository structure

```
finproject/
├── airflow/                 # Airflow DAGs and plugins
├── data/                    # Local data folders (kept small; most data lives in GCS)
├── docs/                    # Architecture, setup, data model, and FAQ documentation
├── finance_pipeline/        # dbt project that transforms BigQuery data
│   ├── models/
│   │   ├── staging/         # Cleaned source-specific models
│   │   ├── intermediate/    # Business logic and aggregations
│   │   └── marts/           # Final analytics tables
│   └── dbt_project.yml
├── scripts/                 # Python and shell scripts for ingestion, parsing, and loading
│   ├── README.md            # Detailed scripts documentation
│   ├── common/              # Shared configuration, logging, GCS helpers
│   ├── loaders/             # BigQuery MERGE loader logic
│   ├── parsers/             # Provider-specific parsing logic (no I/O)
│   └── run/                 # Runnable entry-point scripts
└── README.md                # This file
```

## Architecture

```
Local exports/
    ↓ grab_downloads.sh
exports/inbox/
    ↓ upload_exports.py
GCS raw/<provider>/<year>/<month>/
    ↓ parse_*_statement.py
GCS processed/bq_raw/<provider>/
    ↓ load_*_*.py
BigQuery finance_raw.<provider>_raw
    ↓ dbt run (finance_pipeline/)
BigQuery finance_pipeline_staging / finance_pipeline_int / finance_pipeline_marts
    ↓ Dashboard / reports
Analytics consumption
```

## Quick Start

1. Activate the virtual environment  
   ```bash
   source .venv/bin/activate
   ```
2. Copy new exports into the inbox  
   ```bash
   ./scripts/grab_downloads.sh
   ```
3. Upload files to Google Cloud Storage  
   ```bash
   python scripts/upload_exports.py
   ```
4. Parse the exports into Parquet  
   ```bash
   python scripts/run/parse_ibkr_statement.py
   python scripts/run/parse_ibkr_statement.py --source_uri gs://YOUR_GCS_BUCKET/raw/ibkr/2026/07/file.csv
   python scripts/run/parse_ing_statement.py --source exports/archived/ing_movements_YYYYMMDD.xls
   ```
5. Load the Parquet files into BigQuery  
   ```bash
   python scripts/run/load_ibkr_open_positions.py
   python scripts/run/load_ing_movements.py
   ```
6. Run dbt transformations  
   ```bash
   cd finance_pipeline
   dbt run
   dbt test
   ```
7. Query the results in BigQuery:  
   ```sql
   SELECT * FROM `YOUR_GCP_PROJECT_ID.finance_pipeline_int.int_ing__monthly_cashflow` LIMIT 100;
   ```

## Development

- Add a new provider: see `scripts/README.md → Adding a new provider`.
- Add a new dbt model: see `finance_pipeline/README.md → Adding a new provider`.

## License

This project is licensed under the [MIT License](LICENSE).

## Documentation

- `docs/ARCHITECTURE.md` — high-level architecture and data flow
- `docs/PIPELINE_SETUP.md` — environment, GCP, and dbt setup instructions
- `docs/DATA_MODEL.md` — BigQuery and dbt data model specification
- `docs/FAQ.md` — frequently asked questions
- `docs/IBKR_PARQUET_DESCRIPTION.md` — details of the IBKR open positions Parquet file
- `finance_pipeline/models/README.md` — dbt model layer conventions

## TODO
- [x] Upload CSV files to GCS (completed)
- [x] Design BigQuery schema (raw, staging, intermediate, marts) (initial version)
- [ ] Set up Airflow DAG for ingestion & dbt execution
- [x] Initialise dbt project with models & tests
- [x] Create BigQuery raw tables and staging/intermediate models
- [x] Build mart models for cross-provider analytics
- [x] Validate pipeline end-to-end with sample data
- [ ] Automate schedule / PubSub notifications
- [x] Document data model & hand‑off
- [x] Update READMEs and add `docs/` folder with architecture and pipeline documentation
