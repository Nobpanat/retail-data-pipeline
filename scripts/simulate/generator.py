from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from random import Random
from typing import TypeVar

from scripts.simulate.rules import (
    DELIVERY_STARTED_STATUSES,
    FREIGHT_MULTIPLIER_RANGE,
    ITEM_COUNT_WEIGHTS,
    ORDER_STATUS_WEIGHTS,
    PAYMENT_TYPE_WEIGHTS,
    PRICE_MULTIPLIER_RANGE,
    REVIEW_PROBABILITY,
    REVIEW_SCORE_WEIGHTS,
)
from scripts.simulate.types import OrderStatus, PaymentType


T = TypeVar("T")


def batch_prefix(business_date: date) -> str:
    return f"sim_{business_date:%Y%m%d}_"


def money(value: float | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def weighted_choice(options: list[tuple[T, int]], rng: Random) -> T:
    values = [value for value, _ in options]
    weights = [weight for _, weight in options]
    return rng.choices(values, weights=weights, k=1)[0]


def random_timestamp(business_date: date, rng: Random) -> datetime:
    seconds = rng.randint(0, 86399)
    return datetime.combine(business_date, time.min) + timedelta(seconds=seconds)


def random_multiplier(bounds: tuple[Decimal, Decimal], rng: Random) -> Decimal:
    start, end = bounds
    return start + (end - start) * Decimal(str(rng.random()))


def build_order_rows(
    business_date: date,
    order_count: int,
    customers: list[str],
    product_seller_pairs: list[dict],
    rng: Random,
) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    prefix = batch_prefix(business_date)
    orders = []
    order_items = []
    payments = []
    reviews = []

    for order_number in range(1, order_count + 1):
        order_id = f"{prefix}{order_number:06d}"
        customer_id = rng.choice(customers)
        status = weighted_choice(ORDER_STATUS_WEIGHTS, rng)
        purchase_ts = random_timestamp(business_date, rng)
        approved_at = purchase_ts + timedelta(minutes=rng.randint(5, 180))
        estimated_delivery = purchase_ts + timedelta(days=rng.randint(7, 20))

        delivered_carrier = None
        delivered_customer = None
        if status in DELIVERY_STARTED_STATUSES:
            delivered_carrier = approved_at + timedelta(days=rng.randint(1, 3))
        if status == OrderStatus.DELIVERED:
            delivered_customer = delivered_carrier + timedelta(days=rng.randint(2, 12))

        orders.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_status": status.value,
                "order_purchase_timestamp": purchase_ts,
                "order_approved_at": None if status == OrderStatus.CANCELED else approved_at,
                "order_delivered_carrier_date": delivered_carrier,
                "order_delivered_customer_date": delivered_customer,
                "order_estimated_delivery_date": estimated_delivery,
            }
        )

        item_count = weighted_choice(ITEM_COUNT_WEIGHTS, rng)
        payment_value = Decimal("0.00")
        for item_number in range(1, item_count + 1):
            source_item = rng.choice(product_seller_pairs)
            price = money(
                Decimal(source_item["price"]) * random_multiplier(PRICE_MULTIPLIER_RANGE, rng)
            )
            freight = money(
                Decimal(source_item["freight_value"])
                * random_multiplier(FREIGHT_MULTIPLIER_RANGE, rng)
            )
            payment_value += price + freight
            order_items.append(
                {
                    "order_id": order_id,
                    "order_item_id": item_number,
                    "product_id": source_item["product_id"],
                    "seller_id": source_item["seller_id"],
                    "shipping_limit_date": purchase_ts + timedelta(days=rng.randint(2, 8)),
                    "price": price,
                    "freight_value": freight,
                }
            )

        payment_type = weighted_choice(PAYMENT_TYPE_WEIGHTS, rng)
        payments.append(
            {
                "order_id": order_id,
                "payment_sequential": 1,
                "payment_type": payment_type.value,
                "payment_installments": (
                    rng.randint(1, 10) if payment_type == PaymentType.CREDIT_CARD else 1
                ),
                "payment_value": money(payment_value),
            }
        )

        if status == OrderStatus.DELIVERED and rng.random() < REVIEW_PROBABILITY:
            review_creation = delivered_customer + timedelta(days=rng.randint(1, 5))
            reviews.append(
                {
                    "review_id": f"review_{order_id}",
                    "order_id": order_id,
                    "review_score": weighted_choice(REVIEW_SCORE_WEIGHTS, rng),
                    "review_comment_title": None,
                    "review_comment_message": None,
                    "review_creation_date": review_creation,
                    "review_answer_timestamp": review_creation + timedelta(hours=rng.randint(6, 72)),
                }
            )

    return orders, order_items, payments, reviews
