import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")


def get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

POSTGRES_HOST = get_required_env("POSTGRES_HOST")
POSTGRES_PORT = get_required_env("POSTGRES_PORT")
POSTGRES_DB = get_required_env("POSTGRES_DB")
POSTGRES_USER = get_required_env("POSTGRES_USER")
POSTGRES_PASSWORD = get_required_env("POSTGRES_PASSWORD")

RAW_DATA_DIR = Path(os.getenv("RAW_DATA_DIR", "data/raw"))
if not RAW_DATA_DIR.is_absolute():
    RAW_DATA_DIR = PROJECT_ROOT / RAW_DATA_DIR

GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME")
GCS_RAW_PREFIX = os.getenv("GCS_RAW_PREFIX", "raw/olist").strip("/")
GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
BQ_RAW_DATASET_ID = os.getenv("BQ_RAW_DATASET_ID", "retail_raw")
BQ_RAW_TABLE_PREFIX = os.getenv("BQ_RAW_TABLE_PREFIX", "olist_")
GCP_SERVICE_ACCOUNT_KEY_FILE = os.getenv("GCP_SERVICE_ACCOUNT_KEY_FILE")
if GCP_SERVICE_ACCOUNT_KEY_FILE:
    GCP_SERVICE_ACCOUNT_KEY_FILE = Path(GCP_SERVICE_ACCOUNT_KEY_FILE)
    if not GCP_SERVICE_ACCOUNT_KEY_FILE.is_absolute():
        GCP_SERVICE_ACCOUNT_KEY_FILE = PROJECT_ROOT / GCP_SERVICE_ACCOUNT_KEY_FILE

DATABASE_URL = (
    f"postgresql+psycopg2://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)
