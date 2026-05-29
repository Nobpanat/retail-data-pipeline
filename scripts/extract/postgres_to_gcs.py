from __future__ import annotations

import argparse
import json
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine

from scripts.config import DATABASE_URL, GCS_BUCKET_NAME, GCS_RAW_PREFIX
from scripts.extract.gcs import build_storage_client, upload_manifest
from scripts.extract.parquet import upload_table
from scripts.extract.specs import (
    DAILY_TRANSACTIONAL_EXTRACTS,
    FULL_SOURCE_EXTRACTS,
    SNAPSHOT_EXTRACTS,
)


def parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD format") from exc


def run_extract(
    extract_date: date,
    include_snapshots: bool,
    full_refresh: bool,
    chunk_size: int,
) -> dict[str, object]:
    if not GCS_BUCKET_NAME:
        raise RuntimeError("Missing required environment variable: GCS_BUCKET_NAME")

    extract_mode = "full_refresh" if full_refresh else "daily"
    if full_refresh:
        extracts = list(FULL_SOURCE_EXTRACTS)
    else:
        extracts = list(DAILY_TRANSACTIONAL_EXTRACTS)
    if include_snapshots and not full_refresh:
        extracts.extend(SNAPSHOT_EXTRACTS)

    client = build_storage_client()
    bucket = client.bucket(GCS_BUCKET_NAME)
    engine = create_engine(DATABASE_URL)

    with tempfile.TemporaryDirectory(prefix="retail_extract_") as tmp:
        tmp_dir = Path(tmp)
        tables = []
        for extract in extracts:
            tables.append(
                upload_table(
                    engine,
                    bucket,
                    extract,
                    extract_date,
                    extract_mode,
                    chunk_size,
                    tmp_dir,
                )
            )

    manifest = {
        "extract_date": extract_date.isoformat(),
        "extract_mode": extract_mode,
        "chunk_size": chunk_size,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "bucket": GCS_BUCKET_NAME,
        "prefix": GCS_RAW_PREFIX,
        "tables": tables,
    }
    manifest_uri = upload_manifest(bucket, extract_date, extract_mode, manifest)
    manifest["manifest_uri"] = manifest_uri
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract Olist source tables from PostgreSQL to Parquet files in GCS."
    )
    parser.add_argument(
        "--date",
        required=True,
        type=parse_date,
        help=(
            "Extract batch date in YYYY-MM-DD format. In daily mode this is also "
            "the order_purchase_timestamp date filter."
        ),
    )
    parser.add_argument(
        "--full-refresh",
        action="store_true",
        help="Export every source table without a date filter. Use for initial loads or backfills.",
    )
    parser.add_argument(
        "--include-snapshots",
        action="store_true",
        help=(
            "In daily mode, also export small master-data snapshot tables for the selected date. "
            "Ignored by --full-refresh because full refresh exports every source table."
        ),
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=100_000,
        help="Maximum number of rows to read and write per Parquet part.",
    )
    args = parser.parse_args()
    if args.chunk_size < 1:
        parser.error("--chunk-size must be greater than 0")

    manifest = run_extract(
        args.date,
        args.include_snapshots,
        args.full_refresh,
        args.chunk_size,
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
