# Architecture Overview

## Components

| Component | Purpose |
|-----------|---------|
| **Google Cloud Storage (GCS)** | Holds raw CSV files under `gs://YOUR_GCS_BUCKET/raw/<provider>/<year>/<month>/`. |
| **Airflow (Cloud Composer)** | Orchestrates the pipeline – detects new files, triggers BigQuery load jobs, and runs dbt transformations. |
| **BigQuery Raw Dataset (`finance_raw`)** | Landing zone for raw data loaded directly from GCS as Parquet tables (one table per source). |
| **BigQuery Staging Dataset (`finance_staging`)** | dbt staging layer that cleans, renames, and type‑casts raw data. |
| **BigQuery Intermediate Dataset (`finance_int`)** | dbt intermediate layer that applies business logic, joins multiple sources, and creates enriched tables. |
| **BigQuery Marts Dataset (`finance_marts`)** | Final analytics layer containing fact and dimension tables ready for dashboards. |
| **dbt** | Executes the transformation logic across the above datasets. |
| **Optional Pub/Sub & Cloud Functions** | Enable near‑real‑time ingestion by publishing a message when a new object lands in GCS, which can start the Airflow DAG. |
| **Optional Pub/Sub & Cloud Functions** | Enable near‑real‑time ingestion by publishing a message when a new object lands in GCS, which can start the Airflow DAG. |

## Data Flow

```
1️⃣  Raw CSV files → GCS
2️⃣  Airflow DAG (sensor) detects new objects
3️⃣  BigQuery Load Job writes to `finance_raw.<provider>_raw`
4️⃣  dbt runs:
   - Staging models clean data into `finance_staging.stg_<provider>_transactions`
   - Intermediate models combine data into `finance_int.int_all_transactions` (and other business‑logic tables)
   - Mart models create final tables in `finance_marts` (e.g., `finance_marts.fact_finance_transactions`, `finance_marts.dim_account`)
5️⃣  Dashboard tools consume the tables in `finance_marts`.
```

## Why This Stack?

* **Scalability** – BigQuery handles petabyte‑scale analytics.
* **Maintainability** – dbt provides version‑controlled transformations and testing.
* **Observability** – Airflow gives clear DAG visualisation, retries, and alerting.
* **Flexibility** – Adding a new provider only requires a new staging table and a small dbt model.

---

> The diagram above is intentionally textual to keep the documentation lightweight. Feel free to replace it with a rendered image in your own repo.