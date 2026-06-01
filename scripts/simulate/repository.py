from __future__ import annotations

from sqlalchemy import text

from scripts.simulate.types import SimulatedTable


SIMULATED_TABLE_DELETE_ORDER = [
    SimulatedTable.REVIEWS,
    SimulatedTable.PAYMENTS,
    SimulatedTable.ORDER_ITEMS,
    SimulatedTable.ORDERS,
]


def count_existing_orders(connection, prefix: str) -> int:
    return connection.execute(
        text(
            """
            SELECT COUNT(*)
            FROM olist.orders
            WHERE order_id LIKE :prefix
            """
        ),
        {"prefix": f"{prefix}%"},
    ).scalar_one()


def delete_existing_batch(connection, prefix: str) -> None:
    params = {"prefix": f"{prefix}%"}
    for table_name in SIMULATED_TABLE_DELETE_ORDER:
        connection.execute(
            text(
                f"""
                DELETE FROM olist.{table_name.value}
                WHERE order_id LIKE :prefix
                """
            ),
            params,
        )


def fetch_seed_data(connection, order_count: int, seed: int) -> tuple[list[str], list[dict]]:
    seed_text = str(seed)
    customers = connection.execute(
        text(
            """
            SELECT customer_id
            FROM olist.customers
            ORDER BY md5(customer_id || :seed_text)
            LIMIT :limit
            """
        ),
        {"limit": max(order_count * 2, 100), "seed_text": seed_text},
    ).scalars().all()

    product_seller_pairs = connection.execute(
        text(
            """
            SELECT product_id, seller_id, price, freight_value
            FROM olist.order_items
            ORDER BY md5(order_id || '-' || order_item_id::text || '-' || :seed_text)
            LIMIT :limit
            """
        ),
        {"limit": max(order_count * 4, 200), "seed_text": seed_text},
    ).mappings().all()

    if not customers:
        raise RuntimeError("No customers found. Run the seed loader first.")
    if not product_seller_pairs:
        raise RuntimeError("No product/seller pairs found. Run the seed loader first.")

    return list(customers), [dict(row) for row in product_seller_pairs]


def insert_rows(connection, table_name: SimulatedTable, rows: list[dict]) -> None:
    if not rows:
        return

    columns = list(rows[0].keys())
    column_sql = ", ".join(columns)
    value_sql = ", ".join(f":{column}" for column in columns)
    connection.execute(
        text(
            f"""
            INSERT INTO olist.{table_name.value} ({column_sql})
            VALUES ({value_sql})
            """
        ),
        rows,
    )


def insert_simulated_rows(
    connection,
    orders: list[dict],
    order_items: list[dict],
    payments: list[dict],
    reviews: list[dict],
) -> None:
    insert_rows(connection, SimulatedTable.ORDERS, orders)
    insert_rows(connection, SimulatedTable.ORDER_ITEMS, order_items)
    insert_rows(connection, SimulatedTable.PAYMENTS, payments)
    insert_rows(connection, SimulatedTable.REVIEWS, reviews)
