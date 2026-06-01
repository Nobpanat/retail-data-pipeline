from __future__ import annotations

from enum import StrEnum


class OrderStatus(StrEnum):
    DELIVERED = "delivered"
    SHIPPED = "shipped"
    PROCESSING = "processing"
    INVOICED = "invoiced"
    CANCELED = "canceled"
    UNAVAILABLE = "unavailable"


class PaymentType(StrEnum):
    CREDIT_CARD = "credit_card"
    BOLETO = "boleto"
    VOUCHER = "voucher"
    DEBIT_CARD = "debit_card"


class SimulatedTable(StrEnum):
    ORDERS = "orders"
    ORDER_ITEMS = "order_items"
    PAYMENTS = "payments"
    REVIEWS = "reviews"
