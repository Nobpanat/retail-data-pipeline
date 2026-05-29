from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import pandas as pd
from google.cloud import storage
from sqlalchemy import text

from scripts.extract.gcs import delete_existing_objects, object_name
from scripts.extract.specs import TableExtract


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
        local_path = tmp_dir / f"{extract.table_name}_part_{part_number:06d}.parquet"
        chunk.to_parquet(local_path, index=False, engine="pyarrow", compression="snappy")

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
