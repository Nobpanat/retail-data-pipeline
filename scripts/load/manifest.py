from __future__ import annotations

import json
from datetime import date
from typing import Any

from scripts.config import GCS_BUCKET_NAME
from scripts.extract.gcs import build_storage_client, object_name


def parse_gs_uri(uri: str) -> tuple[str, str]:
    if not uri.startswith("gs://"):
        raise ValueError(f"Expected a gs:// URI, got: {uri}")

    bucket_and_object = uri.removeprefix("gs://")
    bucket_name, separator, object_path = bucket_and_object.partition("/")
    if not bucket_name or not separator or not object_path:
        raise ValueError(f"Expected a full gs://bucket/object URI, got: {uri}")
    return bucket_name, object_path


def default_manifest_uri(extract_date: date, extract_mode: str) -> str:
    if not GCS_BUCKET_NAME:
        raise RuntimeError("Missing required environment variable: GCS_BUCKET_NAME")

    manifest_name = object_name(
        "manifests",
        extract_date,
        "manifest.json",
        extract_mode,
    )
    return f"gs://{GCS_BUCKET_NAME}/{manifest_name}"


def load_manifest(manifest_uri: str) -> dict[str, Any]:
    bucket_name, object_path = parse_gs_uri(manifest_uri)
    client = build_storage_client()
    blob = client.bucket(bucket_name).blob(object_path)
    if not blob.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_uri}")

    return json.loads(blob.download_as_text())


def validate_manifest(
    manifest: dict[str, Any],
    extract_date: date,
    extract_mode: str,
) -> None:
    manifest_date = manifest.get("extract_date")
    manifest_mode = manifest.get("extract_mode")
    if manifest_date != extract_date.isoformat():
        raise ValueError(
            f"Manifest extract_date {manifest_date!r} does not match "
            f"{extract_date.isoformat()!r}"
        )
    if manifest_mode != extract_mode:
        raise ValueError(
            f"Manifest extract_mode {manifest_mode!r} does not match {extract_mode!r}"
        )
