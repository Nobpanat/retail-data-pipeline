import argparse
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import create_engine, text

from scripts.config import DATABASE_URL


DEFAULT_ORDER_COUNT = 100
PAYMENT_TYPES = ["credit_card", "boleto", "voucher", "debit_card"]
ORDER_STATUSES = [
    ("delivered", 80),
    ("shipped", 8),
    ("processing", 5),
    ("invoiced", 3),
    ("canceled", 3),
    ("unavailable", 1),
]

engine = create_engine(DATABASE_URL)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate simulated daily Olist transactions in PostgreSQL."
    )
    parser.add_argument(
        "--date",
        dest="business_date",
        default=date.today().isoformat(),
        help="Business date to simulate in YYYY-MM-DD format. Defaults to today.",
    )
    parser.add_argument(
        "--orders",
        type=int,
        default=DEFAULT_ORDER_COUNT,
        help=f"Number of orders to generate. Defaults to {DEFAULT_ORDER_COUNT}.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed. Defaults to a deterministic seed based on business date.",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Delete and recreate the simulated batch for the selected date.",
    )
    return parser.parse_args()


def money(value: float | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def weighted_choice(options: list[tuple[str, int]]) -> str:
    values = [value for value, _ in options]
    weights = [weight for _, weight in options]
    return random.choices(values, weights=weights, k=1)[0]


def random_timestamp(business_date: date) -> datetime:
    seconds = random.randint(0, 86399)
    return datetime.combine(business_date, time.min) + timedelta(seconds=seconds)


def batch_prefix(business_date: date) -> str:
    return f"sim_{business_date:%Y%m%d}_"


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
    for table_name in ["reviews", "payments", "order_items", "orders"]:
        connection.execute(
            text(
                f"""
                DELETE FROM olist.{table_name}
                WHERE order_id LIKE :prefix
                """
            ),
            params,
        )


def fetch_seed_data(connection, order_count: int) -> tuple[list[str], list[dict]]:
    customers = connection.execute(
        text(
            """
            SELECT customer_id
            FROM olist.customers
            ORDER BY random()
            LIMIT :limit
            """
        ),
        {"limit": max(order_count * 2, 100)},
    ).scalars().all()

    product_seller_pairs = connection.execute(
        text(
            """
            SELECT product_id, seller_id, price, freight_value
            FROM olist.order_items
            ORDER BY random()
            LIMIT :limit
            """
        ),
        {"limit": max(order_count * 4, 200)},
    ).mappings().all()

    if not customers:
        raise RuntimeError("No customers found. Run the seed loader first.")
    if not product_seller_pairs:
        raise RuntimeError("No product/seller pairs found. Run the seed loader first.")

    return list(customers), [dict(row) for row in product_seller_pairs]


def build_order_rows(
    business_date: date,
    order_count: int,
    customers: list[str],
    product_seller_pairs: list[dict],
) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    prefix = batch_prefix(business_date)
    orders = []
    order_items = []
    payments = []
    reviews = []

    for order_number in range(1, order_count + 1):
        order_id = f"{prefix}{order_number:06d}"
        customer_id = random.choice(customers)
        status = weighted_choice(ORDER_STATUSES)
        purchase_ts = random_timestamp(business_date)
        approved_at = purchase_ts + timedelta(minutes=random.randint(5, 180))
        estimated_delivery = purchase_ts + timedelta(days=random.randint(7, 20))

        delivered_carrier = None
        delivered_customer = None
        if status in {"delivered", "shipped"}:
            delivered_carrier = approved_at + timedelta(days=random.randint(1, 3))
        if status == "delivered":
            delivered_customer = delivered_carrier + timedelta(days=random.randint(2, 12))

        orders.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_status": status,
                "order_purchase_timestamp": purchase_ts,
                "order_approved_at": None if status == "canceled" else approved_at,
                "order_delivered_carrier_date": delivered_carrier,
                "order_delivered_customer_date": delivered_customer,
                "order_estimated_delivery_date": estimated_delivery,
            }
        )

        item_count = random.choices([1, 2, 3], weights=[80, 15, 5], k=1)[0]
        payment_value = Decimal("0.00")
        for item_number in range(1, item_count + 1):
            source_item = random.choice(product_seller_pairs)
            price = money(Decimal(source_item["price"]) * Decimal(str(random.uniform(0.85, 1.15))))
            freight = money(
                Decimal(source_item["freight_value"]) * Decimal(str(random.uniform(0.80, 1.20)))
            )
            payment_value += price + freight
            order_items.append(
                {
                    "order_id": order_id,
                    "order_item_id": item_number,
                    "product_id": source_item["product_id"],
                    "seller_id": source_item["seller_id"],
                    "shipping_limit_date": purchase_ts + timedelta(days=random.randint(2, 8)),
                    "price": price,
                    "freight_value": freight,
                }
            )

        payment_type = random.choices(PAYMENT_TYPES, weights=[74, 19, 5, 2], k=1)[0]
        payments.append(
            {
                "order_id": order_id,
                "payment_sequential": 1,
                "payment_type": payment_type,
                "payment_installments": random.randint(1, 10) if payment_type == "credit_card" else 1,
                "payment_value": money(payment_value),
            }
        )

        if status == "delivered" and random.random() < 0.70:
            review_creation = delivered_customer + timedelta(days=random.randint(1, 5))
            reviews.append(
                {
                    "review_id": f"review_{order_id}",
                    "order_id": order_id,
                    "review_score": random.choices([1, 2, 3, 4, 5], weights=[5, 7, 13, 30, 45], k=1)[0],
                    "review_comment_title": None,
                    "review_comment_message": None,
                    "review_creation_date": review_creation,
                    "review_answer_timestamp": review_creation + timedelta(hours=random.randint(6, 72)),
                }
            )

    return orders, order_items, payments, reviews


def insert_rows(connection, table_name: str, rows: list[dict]) -> None:
    if not rows:
        return

    columns = list(rows[0].keys())
    column_sql = ", ".join(columns)
    value_sql = ", ".join(f":{column}" for column in columns)
    connection.execute(
        text(
            f"""
            INSERT INTO olist.{table_name} ({column_sql})
            VALUES ({value_sql})
            """
        ),
        rows,
    )


def main() -> None:
    args = parse_args()
    business_date = date.fromisoformat(args.business_date)
    if args.orders <= 0:
        raise ValueError("--orders must be greater than 0")

    seed = args.seed if args.seed is not None else int(business_date.strftime("%Y%m%d"))
    random.seed(seed)
    prefix = batch_prefix(business_date)

    with engine.begin() as connection:
        existing_orders = count_existing_orders(connection, prefix)
        if existing_orders and not args.replace:
            print(
                f"Found {existing_orders:,} existing simulated orders for {business_date}. "
                "Use --replace to recreate this batch."
            )
            return

        if existing_orders and args.replace:
            delete_existing_batch(connection, prefix)
            print(f"Deleted existing simulated batch for {business_date}.")

        customers, product_seller_pairs = fetch_seed_data(connection, args.orders)
        orders, order_items, payments, reviews = build_order_rows(
            business_date=business_date,
            order_count=args.orders,
            customers=customers,
            product_seller_pairs=product_seller_pairs,
        )

        insert_rows(connection, "orders", orders)
        insert_rows(connection, "order_items", order_items)
        insert_rows(connection, "payments", payments)
        insert_rows(connection, "reviews", reviews)

    print(
        f"Generated {len(orders):,} orders, {len(order_items):,} order items, "
        f"{len(payments):,} payments, and {len(reviews):,} reviews for {business_date}."
    )


if __name__ == "__main__":
    main()
