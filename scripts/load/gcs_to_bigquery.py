from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from typing import Any

from scripts.config import BQ_RAW_DATASET_ID, GCP_PROJECT_ID
from scripts.load.bigquery import build_bigquery_client, load_table
from scripts.load.manifest import default_manifest_uri, load_manifest, validate_manifest


EXTRACT_MODES = ("daily", "full_refresh")


def parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD format") from exc


def run_load(
    extract_date: date,
    extract_mode: str,
    manifest_uri: str | None = None,
) -> dict[str, Any]:
    if not GCP_PROJECT_ID:
        raise RuntimeError("Missing required environment variable: GCP_PROJECT_ID")

    manifest_uri = manifest_uri or default_manifest_uri(extract_date, extract_mode)
    manifest = load_manifest(manifest_uri)
    validate_manifest(manifest, extract_date, extract_mode)

    client = build_bigquery_client()
    tables = [
        load_table(client, table_manifest, extract_date, extract_mode)
        for table_manifest in manifest.get("tables", [])
    ]

    return {
        "extract_date": extract_date.isoformat(),
        "extract_mode": extract_mode,
        "manifest_uri": manifest_uri,
        "project_id": client.project,
        "dataset_id": BQ_RAW_DATASET_ID,
        "loaded_at": datetime.now(timezone.utc).isoformat(),
        "tables": tables,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load GCS Parquet extracts into BigQuery raw tables."
    )
    parser.add_argument(
        "--date",
        required=True,
        type=parse_date,
        help="Extract batch date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--extract-mode",
        choices=EXTRACT_MODES,
        default="daily",
        help="Which extract manifest to load.",
    )
    parser.add_argument(
        "--manifest-uri",
        help="Optional explicit gs:// URI to a manifest.json file.",
    )
    args = parser.parse_args()

    result = run_load(args.date, args.extract_mode, args.manifest_uri)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
