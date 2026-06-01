from __future__ import annotations

from decimal import Decimal

from scripts.simulate.types import OrderStatus, PaymentType


DEFAULT_ORDER_COUNT = 100

ORDER_STATUS_WEIGHTS = [
    (OrderStatus.DELIVERED, 80),
    (OrderStatus.SHIPPED, 8),
    (OrderStatus.PROCESSING, 5),
    (OrderStatus.INVOICED, 3),
    (OrderStatus.CANCELED, 3),
    (OrderStatus.UNAVAILABLE, 1),
]

DELIVERY_STARTED_STATUSES = frozenset(
    {
        OrderStatus.DELIVERED,
        OrderStatus.SHIPPED,
    }
)

ITEM_COUNT_WEIGHTS = [
    (1, 80),
    (2, 15),
    (3, 5),
]

PAYMENT_TYPE_WEIGHTS = [
    (PaymentType.CREDIT_CARD, 74),
    (PaymentType.BOLETO, 19),
    (PaymentType.VOUCHER, 5),
    (PaymentType.DEBIT_CARD, 2),
]

REVIEW_SCORE_WEIGHTS = [
    (1, 5),
    (2, 7),
    (3, 13),
    (4, 30),
    (5, 45),
]

REVIEW_PROBABILITY = 0.70
PRICE_MULTIPLIER_RANGE = (Decimal("0.85"), Decimal("1.15"))
FREIGHT_MULTIPLIER_RANGE = (Decimal("0.80"), Decimal("1.20"))
