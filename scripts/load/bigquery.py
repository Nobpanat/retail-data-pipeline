from __future__ import annotations

from datetime import date
from typing import Any

from google.api_core.exceptions import NotFound
from google.cloud import bigquery

from scripts.config import (
    BQ_RAW_DATASET_ID,
    BQ_RAW_TABLE_PREFIX,
    GCP_PROJECT_ID,
    GCP_SERVICE_ACCOUNT_KEY_FILE,
)


def build_bigquery_client() -> bigquery.Client:
    if GCP_SERVICE_ACCOUNT_KEY_FILE and GCP_SERVICE_ACCOUNT_KEY_FILE.exists():
        return bigquery.Client.from_service_account_json(
            str(GCP_SERVICE_ACCOUNT_KEY_FILE),
            project=GCP_PROJECT_ID,
        )
    return bigquery.Client(project=GCP_PROJECT_ID)


def raw_table_id(source_table: str) -> str:
    return f"{BQ_RAW_TABLE_PREFIX}{source_table}"


def table_ref(client: bigquery.Client, table_id: str) -> bigquery.TableReference:
    return bigquery.DatasetReference(client.project, BQ_RAW_DATASET_ID).table(table_id)


def batch_filter_params(
    extract_date: date,
    extract_mode: str,
) -> list[bigquery.ScalarQueryParameter]:
    return [
        bigquery.ScalarQueryParameter("extract_date", "DATE", extract_date),
        bigquery.ScalarQueryParameter("extract_mode", "STRING", extract_mode),
    ]


def delete_existing_batch_rows(
    client: bigquery.Client,
    table_id: str,
    extract_date: date,
    extract_mode: str,
) -> None:
    query = f"""
        delete from `{client.project}.{BQ_RAW_DATASET_ID}.{table_id}`
        where _extract_date = @extract_date
          and _extract_mode = @extract_mode
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=batch_filter_params(extract_date, extract_mode)
    )
    try:
        client.query(query, job_config=job_config).result()
    except NotFound:
        return


def count_loaded_rows(
    client: bigquery.Client,
    table_id: str,
    extract_date: date,
    extract_mode: str,
) -> int:
    query = f"""
        select count(*) as row_count
        from `{client.project}.{BQ_RAW_DATASET_ID}.{table_id}`
        where _extract_date = @extract_date
          and _extract_mode = @extract_mode
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=batch_filter_params(extract_date, extract_mode)
    )
    try:
        rows = client.query(query, job_config=job_config).result()
        return int(next(rows).row_count)
    except NotFound:
        return 0


def load_job_config(extract_mode: str) -> bigquery.LoadJobConfig:
    return bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        create_disposition=bigquery.CreateDisposition.CREATE_IF_NEEDED,
        time_partitioning=bigquery.TimePartitioning(
            type_=bigquery.TimePartitioningType.DAY,
            field="_extract_date",
        ),
        labels={
            "pipeline": "retail",
            "layer": "raw",
            "extract_mode": extract_mode,
        },
    )


def load_table(
    client: bigquery.Client,
    table_manifest: dict[str, Any],
    extract_date: date,
    extract_mode: str,
) -> dict[str, Any]:
    source_table = table_manifest["table"]
    table_id = raw_table_id(source_table)
    expected_rows = int(table_manifest.get("rows", 0))
    source_uris = [file_info["gcs_uri"] for file_info in table_manifest.get("files", [])]

    delete_existing_batch_rows(client, table_id, extract_date, extract_mode)

    if not source_uris:
        loaded_rows = count_loaded_rows(client, table_id, extract_date, extract_mode)
        return {
            "source_table": source_table,
            "destination_table": f"{client.project}.{BQ_RAW_DATASET_ID}.{table_id}",
            "expected_rows": expected_rows,
            "loaded_rows": loaded_rows,
            "file_count": 0,
            "status": "skipped_empty_manifest",
        }

    job = client.load_table_from_uri(
        source_uris,
        table_ref(client, table_id),
        job_config=load_job_config(extract_mode),
        job_id_prefix=f"load_{table_id}_{extract_mode}_{extract_date:%Y%m%d}_",
    )
    job.result()

    loaded_rows = count_loaded_rows(client, table_id, extract_date, extract_mode)
    if loaded_rows != expected_rows:
        raise RuntimeError(
            f"Loaded row count mismatch for {table_id}: "
            f"expected {expected_rows}, got {loaded_rows}"
        )

    return {
        "source_table": source_table,
        "destination_table": f"{client.project}.{BQ_RAW_DATASET_ID}.{table_id}",
        "expected_rows": expected_rows,
        "loaded_rows": loaded_rows,
        "file_count": len(source_uris),
        "job_id": job.job_id,
        "status": "loaded",
    }
