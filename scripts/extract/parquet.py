from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pandas as pd
from google.cloud import storage
from sqlalchemy import text

from scripts.extract.gcs import delete_existing_objects, object_name
from scripts.extract.specs import TableExtract

STRING_COLUMNS = {
    "customers": [
        "customer_id",
        "customer_unique_id",
        "customer_city",
        "customer_state",
    ],
    "geolocation": [
        "geolocation_city",
        "geolocation_state",
    ],
    "order_items": [
        "order_id",
        "product_id",
        "seller_id",
    ],
    "orders": [
        "order_id",
        "customer_id",
        "order_status",
    ],
    "payments": [
        "order_id",
        "payment_type",
    ],
    "product_category_translation": [
        "product_category_name",
        "product_category_name_english",
    ],
    "products": [
        "product_id",
        "product_category_name",
    ],
    "reviews": [
        "review_id",
        "order_id",
        "review_comment_title",
        "review_comment_message",
    ],
    "sellers": [
        "seller_id",
        "seller_city",
        "seller_state",
    ],
}

DATETIME_COLUMNS = {
    "order_items": ["shipping_limit_date"],
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "reviews": [
        "review_creation_date",
        "review_answer_timestamp",
    ],
}


def query_params(extract: TableExtract, extract_date: date) -> dict[str, datetime]:
    if not extract.date_filtered:
        return {}

    start_at = datetime.combine(extract_date, time.min)
    end_at = datetime.combine(extract_date + timedelta(days=1), time.min)
    return {"start_at": start_at, "end_at": end_at}


def read_table_chunks(
    engine,
    extract: TableExtract,
    extract_date: date,
    chunk_size: int,
):
    with engine.connect() as connection:
        yield from pd.read_sql_query(
            sql=text(extract.query),
            con=connection,
            params=query_params(extract, extract_date),
            chunksize=chunk_size,
        )


def add_metadata(
    df: pd.DataFrame,
    extract: TableExtract,
    extract_date: date,
    extract_mode: str,
) -> pd.DataFrame:
    extracted_at = datetime.now(timezone.utc)
    df = df.copy()
    df["_extract_date"] = extract_date
    df["_extract_mode"] = extract_mode
    df["_extracted_at"] = extracted_at
    df["_source_table"] = extract.table_name
    return df


def normalize_for_parquet(df: pd.DataFrame, extract: TableExtract) -> pd.DataFrame:
    df = df.copy()
    for column in STRING_COLUMNS.get(extract.table_name, []):
        if column in df:
            df[column] = df[column].astype("string")

    for column in DATETIME_COLUMNS.get(extract.table_name, []):
        if column in df:
            df[column] = pd.to_datetime(df[column], errors="coerce")

    df["_extract_mode"] = df["_extract_mode"].astype("string")
    df["_source_table"] = df["_source_table"].astype("string")
    df["_extracted_at"] = pd.to_datetime(df["_extracted_at"], utc=True)
    return df


def upload_table(
    engine,
    bucket: storage.Bucket,
    extract: TableExtract,
    extract_date: date,
    extract_mode: str,
    chunk_size: int,
    tmp_dir: Path,
) -> dict[str, object]:
    delete_existing_objects(bucket, extract.table_name, extract_date, extract_mode)

    total_rows = 0
    files = []
    for part_number, chunk in enumerate(
        read_table_chunks(engine, extract, extract_date, chunk_size)
    ):
        if chunk.empty:
            continue

        chunk = add_metadata(chunk, extract, extract_date, extract_mode)
        chunk = normalize_for_parquet(chunk, extract)
        local_path = tmp_dir / f"{extract.table_name}_part_{part_number:06d}.parquet"
        chunk.to_parquet(
            local_path,
            index=False,
            engine="pyarrow",
            compression="snappy",
            coerce_timestamps="us",
            allow_truncated_timestamps=True,
        )

        blob_name = object_name(
            extract.table_name,
            extract_date,
            local_path.name,
            extract_mode,
        )
        bucket.blob(blob_name).upload_from_filename(local_path)
        file_rows = int(len(chunk))
        total_rows += file_rows
        files.append(
            {
                "gcs_uri": f"gs://{bucket.name}/{blob_name}",
                "rows": file_rows,
                "size_bytes": local_path.stat().st_size,
            }
        )
        local_path.unlink()

    return {
        "table": extract.table_name,
        "rows": total_rows,
        "file_count": len(files),
        "files": files,
    }
