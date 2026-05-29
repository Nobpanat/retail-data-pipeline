from __future__ import annotations

import json
from datetime import date

from google.cloud import storage

from scripts.config import GCP_SERVICE_ACCOUNT_KEY_FILE, GCS_RAW_PREFIX


def build_storage_client() -> storage.Client:
    if GCP_SERVICE_ACCOUNT_KEY_FILE and GCP_SERVICE_ACCOUNT_KEY_FILE.exists():
        return storage.Client.from_service_account_json(str(GCP_SERVICE_ACCOUNT_KEY_FILE))
    return storage.Client()


def object_prefix(table_name: str, extract_date: date, extract_mode: str) -> str:
    return (
        f"{GCS_RAW_PREFIX}/{table_name}/"
        f"extract_type={extract_mode}/"
        f"extract_date={extract_date.isoformat()}/"
    )


def object_name(
    table_name: str,
    extract_date: date,
    filename: str,
    extract_mode: str,
) -> str:
    return f"{object_prefix(table_name, extract_date, extract_mode)}{filename}"


def delete_existing_objects(
    bucket: storage.Bucket,
    table_name: str,
    extract_date: date,
    extract_mode: str,
) -> None:
    prefix = object_prefix(table_name, extract_date, extract_mode)
    for blob in bucket.list_blobs(prefix=prefix):
        blob.delete()


def upload_manifest(
    bucket: storage.Bucket,
    extract_date: date,
    extract_mode: str,
    manifest: dict[str, object],
) -> str:
    manifest_name = object_name("manifests", extract_date, "manifest.json", extract_mode)
    blob = bucket.blob(manifest_name)
    blob.upload_from_string(
        json.dumps(manifest, indent=2, sort_keys=True),
        content_type="application/json",
    )
    return f"gs://{bucket.name}/{manifest_name}"
