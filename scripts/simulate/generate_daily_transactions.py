from __future__ import annotations

import argparse
from datetime import date
from random import Random

from sqlalchemy import create_engine

from scripts.config import DATABASE_URL
from scripts.simulate.generator import batch_prefix, build_order_rows
from scripts.simulate.repository import (
    count_existing_orders,
    delete_existing_batch,
    fetch_seed_data,
    insert_simulated_rows,
)
from scripts.simulate.rules import DEFAULT_ORDER_COUNT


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


def seed_for_date(business_date: date, seed: int | None) -> int:
    return seed if seed is not None else int(business_date.strftime("%Y%m%d"))


def run_simulation(
    business_date: date,
    order_count: int,
    seed: int | None,
    replace: bool,
) -> dict[str, int | str]:
    if order_count <= 0:
        raise ValueError("--orders must be greater than 0")

    simulation_seed = seed_for_date(business_date, seed)
    rng = Random(simulation_seed)
    prefix = batch_prefix(business_date)
    engine = create_engine(DATABASE_URL)

    with engine.begin() as connection:
        existing_orders = count_existing_orders(connection, prefix)
        if existing_orders and not replace:
            return {
                "status": "skipped_existing_batch",
                "business_date": business_date.isoformat(),
                "orders": existing_orders,
            }

        if existing_orders and replace:
            delete_existing_batch(connection, prefix)

        customers, product_seller_pairs = fetch_seed_data(
            connection,
            order_count,
            simulation_seed,
        )
        orders, order_items, payments, reviews = build_order_rows(
            business_date=business_date,
            order_count=order_count,
            customers=customers,
            product_seller_pairs=product_seller_pairs,
            rng=rng,
        )

        insert_simulated_rows(connection, orders, order_items, payments, reviews)

    return {
        "status": "generated",
        "business_date": business_date.isoformat(),
        "orders": len(orders),
        "order_items": len(order_items),
        "payments": len(payments),
        "reviews": len(reviews),
    }


def main() -> None:
    args = parse_args()
    business_date = date.fromisoformat(args.business_date)
    result = run_simulation(
        business_date=business_date,
        order_count=args.orders,
        seed=args.seed,
        replace=args.replace,
    )

    if result["status"] == "skipped_existing_batch":
        print(
            f"Found {result['orders']:,} existing simulated orders for {business_date}. "
            "Use --replace to recreate this batch."
        )
        return

    print(
        f"Generated {result['orders']:,} orders, {result['order_items']:,} order items, "
        f"{result['payments']:,} payments, and {result['reviews']:,} reviews for {business_date}."
    )


if __name__ == "__main__":
    main()
