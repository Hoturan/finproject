# `scripts/` — Financial Data Pipeline Scripts

This folder contains the operational Python and shell scripts for ingesting, parsing, and loading financial data into BigQuery.

## Layout

```
scripts/
├── README.md                        # This file
├── grab_downloads.sh                # Copy latest exports from Windows Downloads
├── upload_exports.py                # Upload files from exports/inbox to GCS raw/<provider>/
├── generic_parquet_loader.py      # Backwards-compatible CLI shim to scripts.loaders
├── common/                          # Shared configuration, logging, GCS helpers
│   ├── __init__.py
│   ├── config.py
│   ├── gcs.py
│   ├── logging.py
│   └── providers.py
├── parsers/                         # Pure parsing logic (no I/O)
│   ├── __init__.py
│   ├── ibkr.py
│   └── ing.py
├── loaders/                         # BigQuery MERGE loader logic
│   ├── __init__.py
│   ├── bigquery.py
│   └── cli.py
└── run/                             # Runnable entry-point scripts
    ├── parse_ibkr_statement.py
    ├── parse_ing_statement.py
    ├── load_ibkr_open_positions.py
    ├── load_ing_movements.py
    ├── load_ing_transactions.py
    └── load_template_parquet.py
```

## How scripts work together

1. `grab_downloads.sh` copies new exports into `exports/inbox/`.
2. `upload_exports.py` validates file names, uploads them to
   `gs://<bucket>/raw/<provider>/<year>/<month>/`, and archives the local files.
3. `run/parse_ibkr_statement.py` reads an IBKR CSV from GCS, splits it into tables,
    cleans numeric columns, and writes Parquet files to
    `gs://<bucket>/processed/bq_raw/ibkr/`.
4. `run/parse_ing_statement.py` reads an ING movements XLS file locally, normalises
    Spanish column names, and writes a Parquet file to
    `gs://<bucket>/processed/bq_raw/ing/`.
5. `run/load_*.py` scripts use the shared BigQuery loader in `scripts/loaders/bigquery.py`
    to merge the Parquet files into the corresponding raw BigQuery table.

## Adding a new provider

1. Add a parser module under `scripts/parsers/` if the provider requires custom CSV/XLS
   parsing. Keep it free of GCS/BigQuery I/O.
2. Add a parse script at `scripts/run/parse_<provider>_statement.py`.
3. Add a load script by copying `scripts/run/load_template_parquet.py` to
    `scripts/run/load_<provider>_<table>.py` and filling in provider-specific values.
4. Update `scripts/grab_downloads.sh` and `scripts/common/providers.py` if the
   provider uses a new filename prefix.

## Running the generic loader from the CLI

```bash
python scripts/generic_parquet_loader.py \
  --gcs_uri gs://bucket/processed/bq_raw/source/*.parquet \
  --main_table project.dataset.table_raw \
  --temp_table project.dataset.table_temp \
  --key_columns id \
  --date_columns transaction_date
```

## Running the ING pipeline

After placing an ING movements XLS in `exports/inbox/`:

```bash
python scripts/upload_exports.py
python scripts/run/parse_ing_statement.py --source exports/archived/ing_movements_YYYYMMDD.xls
F
