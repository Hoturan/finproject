"""
Monthly Finance Pipeline DAG

Pipeline steps:
  1a. Wait for IBKR raw CSV in GCS (gsutil-based sensor)
  1b. Wait for ING raw XLS in GCS (gsutil-based sensor)
  2a. Parse IBKR CSV → Parquet → GCS (open_positions + exchange_rates)
  2b. Parse ING XLS → Parquet → GCS (movements)
  3a. Load IBKR open_positions Parquet → BigQuery (MERGE)
  3b. Load IBKR exchange_rates Parquet → BigQuery (MERGE)
  3c. Load ING movements Parquet → BigQuery (MERGE)
  4.  Run dbt models (staging → intermediate → marts)
  5.  Run dbt tests

Uses gsutil/ADC (gcloud auth application-default login) instead of Airflow's
Google Cloud connection, so no service-account JSON needs to be configured
in the Airflow UI.
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
import subprocess
import time

PROJECT_ROOT = "/mnt/c/_git/finproject"
BUCKET_NAME = "personal-fin-ingest-bucket"

# Use run_dbt.sh which handles .env CRLF stripping + venv activation
DBT_RUN_CMD = f"cd {PROJECT_ROOT} && ./run_dbt.sh run"
DBT_TEST_CMD = f"cd {PROJECT_ROOT} && ./run_dbt.sh test"

default_args = {
    "owner": "david",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def _gsutil_objects_exist(bucket: str, prefix: str) -> bool:
    """Check if any objects exist under a GCS prefix using gsutil."""
    result = subprocess.run(
        ["gsutil", "ls", f"gs://{bucket}/{prefix}"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0 and bool(result.stdout.strip())


def _gsutil_sensor(bucket: str, prefix: str, **context):
    """Poke-style sensor using gsutil. Waits up to 24h for objects to appear."""
    deadline = time.time() + 60 * 60 * 24
    poke_interval = 60 * 10  # 10 minutes

    while time.time() < deadline:
        if _gsutil_objects_exist(bucket, prefix):
            print(f"✅ Found objects under gs://{bucket}/{prefix}")
            return
        print(f"⏳ No objects yet under gs://{bucket}/{prefix}, retrying in {poke_interval}s…")
        time.sleep(poke_interval)

    raise TimeoutError(f"Timed out waiting for objects under gs://{bucket}/{prefix}")


with DAG(
    dag_id="finance_monthly_pipeline",
    default_args=default_args,
    description="Monthly finance data pipeline: parse → load → dbt",
    schedule="0 5 5 * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["finance", "monthly"],
) as dag:

    # ── 1. Sensors: wait for raw files in GCS (gsutil/ADC) ─────────────
    wait_for_ibkr = PythonOperator(
        task_id="wait_for_ibkr_file",
        python_callable=_gsutil_sensor,
        op_kwargs={
            "bucket": BUCKET_NAME,
            "prefix": "raw/ibkr/{{ data_interval_start.year }}/{{ data_interval_start.month:02d }}/",
        },
    )

    wait_for_ing = PythonOperator(
        task_id="wait_for_ing_file",
        python_callable=_gsutil_sensor,
        op_kwargs={
            "bucket": BUCKET_NAME,
            "prefix": "raw/ing/{{ data_interval_start.year }}/{{ data_interval_start.month:02d }}/",
        },
    )

    # ── 2. Parse: CSV/XLS → Parquet → GCS ──────────────────────────────
    parse_ibkr = BashOperator(
        task_id="parse_ibkr_to_parquet",
        bash_command=(
            f"cd {PROJECT_ROOT} && source .venv/bin/activate && "
            f"python scripts/run/parse_ibkr_statement.py"
        ),
    )

    parse_ing = BashOperator(
        task_id="parse_ing_to_parquet",
        bash_command=(
            f"cd {PROJECT_ROOT} && source .venv/bin/activate && "
            f"python scripts/run/parse_ing_statement.py "
            f"--source exports/inbox/ing_movements_"
            f"{{{{ data_interval_start.year }}}}{{{{ data_interval_start.month:02d }}}}.xls"
        ),
    )

    # ── 3. Load: Parquet → BigQuery raw tables (MERGE) ─────────────────
    load_ibkr_open_positions = BashOperator(
        task_id="load_ibkr_open_positions_to_bq",
        bash_command=(
            f"cd {PROJECT_ROOT} && source .venv/bin/activate && "
            f"python scripts/run/load_ibkr_open_positions.py"
        ),
    )

    load_ibkr_exchange_rates = BashOperator(
        task_id="load_ibkr_exchange_rates_to_bq",
        bash_command=(
            f"cd {PROJECT_ROOT} && source .venv/bin/activate && "
            f"python scripts/run/load_ibkr_exchange_rates.py"
        ),
    )

    load_ing_movements = BashOperator(
        task_id="load_ing_movements_to_bq",
        bash_command=(
            f"cd {PROJECT_ROOT} && source .venv/bin/activate && "
            f"python scripts/run/load_ing_movements.py"
        ),
    )

    # ── 4. dbt: build staging → intermediate → marts ───────────────────
    run_dbt = BashOperator(
        task_id="run_dbt_models",
        bash_command=DBT_RUN_CMD,
    )

    # ── 5. dbt: run data tests ─────────────────────────────────────────
    test_dbt = BashOperator(
        task_id="test_dbt_models",
        bash_command=DBT_TEST_CMD,
    )

    # ── Dependencies ───────────────────────────────────────────────────
    # IBKR branch
    wait_for_ibkr >> parse_ibkr
    parse_ibkr >> [load_ibkr_open_positions, load_ibkr_exchange_rates]

    # ING branch
    wait_for_ing >> parse_ing >> load_ing_movements

    # Both branches must complete before dbt
    [load_ibkr_open_positions, load_ibkr_exchange_rates, load_ing_movements] >> run_dbt >> test_dbt