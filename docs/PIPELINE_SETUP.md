# Pipeline Setup Guide

## Prerequisites
- A Google Cloud project with **BigQuery**, **Cloud Storage**, and **Cloud Composer** (or a self‑hosted Airflow instance) enabled.
- Service account JSON key with `roles/bigquery.admin`, `roles/storage.objectViewer`, `roles/composer.worker`, and `roles/cloudfunctions.developer` (if using Pub/Sub + Cloud Functions).
- Python 3.10+ virtual environment (`.venv`).

## 1. Create BigQuery Datasets
```bash
bq mk --location=EU your_project_id.finance_raw
bq mk --location=EU your_project_id.finance_staging
bq mk --location=EU your_project_id.finance_int
bq mk --location=EU your_project_id.finance_marts
```

## 2. Create Raw Tables (load from GCS)

For each provider (example for IBKR):
```bash
bq mk --schema=/path/to/ibkr_schema.json \
  your_project_id.finance_raw.ibkr_raw
```

After the first load you can convert the files to Parquet and/or lock the schema.

Later, the **dbt staging layer** will read from `finance_raw` and write cleaned tables to `finance_staging`.
*You can use `--autodetect` on the first load and then lock the schema.*

## 3. Set Up Airflow (Cloud Composer)

### a. Install the Composer environment (if not existing)
```bash
gcloud composer environments create finproject-env \
  --location=EU \
  --zone=YOUR_ZONE \
  --machine-type=n1-standard-2 \
  --image-version=composer-2.X.X-airflow-2.X.X
```

### b. Deploy the DAG
Copy `dags/financial_ingest_and_transform.py` (see the `airflow/dags/` folder) into the Composer bucket:
```bash
gsutil cp airflow/dags/financial_ingest_and_transform.py \
  gs://YOUR_COMPOSER_BUCKET/dags/
```

### c. DAG Overview
| Task | Operator | Description |
|------|----------|-------------|
| `gcs_sensor` | `GoogleCloudStorageObjectSensor` | Waits for new CSV files under `gs://YOUR_GCS_BUCKET/raw/` |
| `bq_load` | `BigQueryInsertJobOperator` | Loads the file into the appropriate staging table |
| `dbt_run` | `BashOperator` (or `DbtRunOperator`) | Executes `dbt run` to transform data |
| `quality_check` | `BigQueryCheckOperator` | Validates row counts / schema |
| `notify` | `EmailOperator` / `SlackWebhookOperator` | Sends success or failure notifications |

### d. Triggering the DAG
- **Manually:** `airflow dags trigger financial_ingest_and_transform`
- **Automatically:** Enable **GCS Pub/Sub notifications** and configure the DAG’s sensor to listen to the Pub/Sub subscription.

## 4. Configure dbt
Create `dbt-project/profiles.yml` (do not commit):
```yaml
personal_finance:
  target: dev
  outputs:
    dev:
      type: bigquery
      method: service-account
      project: your_project_id
      dataset: norm_finance
      key_path: /path/to/your-service-account.json
      threads: 4
      timeout_seconds: 300
      location: EU
```

Run dbt locally to test:
```bash
cd dbt-project
dbt deps
dbt seed   # optional seed data
dbt run
```

## 5. Verify End‑to‑End
1. Place a test CSV in GCS (`gsutil cp ...` or use `upload_exports.py`).
2. Confirm the file appears in the staging table (`bq query 'SELECT * FROM your_project_id.stg_finance.raw_ibkr LIMIT 5'`).
3. Check the transformed tables (`norm_finance`, `mart_finance`, `analytics_finance`).
4. Query the final aggregated table:
```sql
SELECT * FROM `your_project_id.analytics_finance.financial_aggregated` LIMIT 100;
```

## 6. Adding a New Provider
1. Add a staging table (`raw_<provider>`).
2. Create a dbt model `stg_<provider>.sql` that selects from the staging table and normalises column names.
3. Extend the union model in `mart_finance` to include the new source.
4. Update the Airflow DAG’s sensor pattern if needed.

---

Keep this guide up to date as the pipeline evolves. For more detailed dbt model examples, see the `dbt-project/models/` directory.