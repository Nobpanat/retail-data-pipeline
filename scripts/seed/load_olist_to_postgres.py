import pandas as pd
from sqlalchemy import create_engine, text

from scripts.config import DATABASE_URL, PROJECT_ROOT, RAW_DATA_DIR

engine = create_engine(DATABASE_URL)

TABLE_LOAD_ORDER = [
    {
        "file": "olist_geolocation_dataset.csv",
        "table": "geolocation",
    },
    {
        "file": "product_category_name_translation.csv",
        "table": "product_category_translation",
    },
    {
        "file": "olist_customers_dataset.csv",
        "table": "customers",
    },
    {
        "file": "olist_sellers_dataset.csv",
        "table": "sellers",
    },
    {
        "file": "olist_products_dataset.csv",
        "table": "products",
    },
    {
        "file": "olist_orders_dataset.csv",
        "table": "orders",
        "parse_dates": [
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    },
    {
        "file": "olist_order_items_dataset.csv",
        "table": "order_items",
        "parse_dates": ["shipping_limit_date"],
    },
    {
        "file": "olist_order_payments_dataset.csv",
        "table": "payments",
    },
    {
        "file": "olist_order_reviews_dataset.csv",
        "table": "reviews",
        "parse_dates": [
            "review_creation_date",
            "review_answer_timestamp",
        ],
    },
]


def run_sql_file(path: str) -> None:
    with open(path, "r", encoding="utf-8") as file:
        sql = file.read()

    with engine.begin() as connection:
        connection.execute(text(sql))


def load_csv_to_postgres(file_name: str, table_name: str, parse_dates=None) -> None:
    file_path = RAW_DATA_DIR / file_name

    if not file_path.exists():
        raise FileNotFoundError(f"Missing file: {file_path}")

    df = pd.read_csv(file_path, parse_dates=parse_dates or [])

    df.to_sql(
        name=table_name,
        con=engine,
        schema="olist",
        if_exists="append",
        index=False,
        method="multi",
        chunksize=5000,
    )

    print(f"Loaded {len(df):,} rows into olist.{table_name}")


def main() -> None:
    print("Creating PostgreSQL schema...")
    run_sql_file(str(PROJECT_ROOT / "sql/01_create_schema.sql"))

    print("Loading Olist CSV files into PostgreSQL...")
    for item in TABLE_LOAD_ORDER:
        load_csv_to_postgres(
            file_name=item["file"],
            table_name=item["table"],
            parse_dates=item.get("parse_dates"),
        )

    print("Creating indexes...")
    run_sql_file(str(PROJECT_ROOT / "sql/02_create_indexes.sql"))

    print("Initial seed loading completed successfully.")


if __name__ == "__main__":
    main()
