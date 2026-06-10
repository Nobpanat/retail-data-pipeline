from __future__ import annotations

from datetime import datetime

from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    dag_id="retail_daily_source_simulation",
    description="Generate simulated daily transactions in the PostgreSQL source database.",
    start_date=datetime(2026, 5, 25),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["retail", "source", "simulation"],
) as dag:
    generate_daily_transactions = BashOperator(
        task_id="generate_daily_transactions",
        bash_command=(
            "cd /opt/airflow/project && "
            "python -m scripts.simulate.generate_daily_transactions "
            "--date {{ ds }} "
            "--min-orders ${SIMULATED_DAILY_MIN_ORDERS:-70} "
            "--max-orders ${SIMULATED_DAILY_MAX_ORDERS:-150}"
        ),
    )

    extract_postgres_to_gcs = BashOperator(
        task_id="extract_postgres_to_gcs",
        bash_command=(
            "cd /opt/airflow/project && "
            "python -m scripts.extract.postgres_to_gcs "
            "--date {{ ds }}"
        ),
    )

    load_gcs_to_bigquery_raw = BashOperator(
        task_id="load_gcs_to_bigquery_raw",
        bash_command=(
            "cd /opt/airflow/project && "
            "python -m scripts.load.gcs_to_bigquery "
            "--date {{ ds }} "
            "--extract-mode daily"
        ),
    )

    run_dbt_build = BashOperator(
        task_id="run_dbt_build",
        bash_command=(
            "cd /opt/airflow/project && "
            "dbt build --project-dir dbt --profiles-dir dbt"
        ),
    )

    (
        generate_daily_transactions
        >> extract_postgres_to_gcs
        >> load_gcs_to_bigquery_raw
        >> run_dbt_build
    )
