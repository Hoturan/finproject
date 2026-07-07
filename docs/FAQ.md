# Frequently Asked Questions

## General

**Q: What is the purpose of this repository?**  
A: It provides a reproducible pipeline to ingest raw financial CSV files from various providers, load them into BigQuery, transform the data with dbt, and expose a unified analytics table for reporting.

**Q: Which providers are currently supported?**  
A: The skeleton includes `ibkr`, `ing`, `revolut`, `finpension`, and `mapfre`. Adding a new provider only requires a staging table and corresponding dbt model.

## BigQuery

**Q: How are the tables partitioned?**  
A: Staging tables are partitioned by the derived `date` (extracted from the filename). The fact table in `mart_finance` is partitioned by `transaction_date`. This reduces query cost and improves performance.

**Q: Do I need to lock the schema of staging tables?**  
A: After the first successful load you can lock the schema using the BigQuery UI or CLI (`bq update --schema_update_option=ALLOW_FIELD_ADDITION`). This prevents accidental schema drift.

## Airflow

**Q: How often does the DAG run?**  
A: The default schedule is hourly (`0 * * * *`). Adjust the `schedule_interval` in `financial_ingest_and_transform.py` to meet your latency requirements.

**Q: What happens if a load job fails?**  
A: The DAG will mark the task as failed and retry according to the Airflow `retries` setting (default 3). Notification operators will send an alert.

## dbt

**Q: Where are the dbt models stored?**  
A: In the `dbt-project/models/` directory. The project follows the standard dbt folder layout (`staging/`, `intermediate/`, `mart/`).

**Q: How can I test my dbt models?**  
A: Use dbt’s built‑in testing framework: `dbt test`. Define tests in `.yml` files under the same directory as the model.

## Adding a New Provider

1. Upload a sample CSV to GCS.
2. Create a staging table in `stg_finance` (e.g., `raw_newprovider`).
3. Add a dbt model `stg_newprovider.sql` that selects from the staging table and maps columns to the unified schema.
4. Update the union model `fact_financial_transactions.sql` to include `SELECT * FROM {{ ref('stg_newprovider') }}`.
5. Deploy the changes and run the Airflow DAG.

## Troubleshooting

**Q: I get `DefaultCredentialsError` when running scripts.**  
A: Ensure Application Default Credentials are set (`gcloud auth application-default login`) or provide a service‑account key via the `GOOGLE_APPLICATION_CREDENTIALS` environment variable.

**Q: My DAG does not fire on new files.**  
A: Verify that GCS Pub/Sub notifications are enabled for the bucket and that the Airflow sensor is listening to the correct subscription.

**Q: dbt run is very slow.**  
A: Check that your BigQuery tables are properly partitioned and clustered. Also, consider increasing the `threads` setting in `profiles.yml`.

---

If you have additional questions, open an issue in the repository or contact the maintainers.