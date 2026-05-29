from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TableExtract:
    table_name: str
    query: str
    date_filtered: bool = False


DAILY_TRANSACTIONAL_EXTRACTS = [
    TableExtract(
        table_name="orders",
        date_filtered=True,
        query="""
            select *
            from olist.orders
            where order_purchase_timestamp >= :start_at
              and order_purchase_timestamp < :end_at
            order by order_id
        """,
    ),
    TableExtract(
        table_name="order_items",
        date_filtered=True,
        query="""
            select oi.*
            from olist.order_items as oi
            join olist.orders as o using (order_id)
            where o.order_purchase_timestamp >= :start_at
              and o.order_purchase_timestamp < :end_at
            order by oi.order_id, oi.order_item_id
        """,
    ),
    TableExtract(
        table_name="payments",
        date_filtered=True,
        query="""
            select p.*
            from olist.payments as p
            join olist.orders as o using (order_id)
            where o.order_purchase_timestamp >= :start_at
              and o.order_purchase_timestamp < :end_at
            order by p.order_id, p.payment_sequential
        """,
    ),
    TableExtract(
        table_name="reviews",
        date_filtered=True,
        query="""
            select r.*
            from olist.reviews as r
            join olist.orders as o using (order_id)
            where o.order_purchase_timestamp >= :start_at
              and o.order_purchase_timestamp < :end_at
            order by r.order_id, r.review_id
        """,
    ),
]

SNAPSHOT_EXTRACTS = [
    TableExtract("customers", "select * from olist.customers order by customer_id"),
    TableExtract("sellers", "select * from olist.sellers order by seller_id"),
    TableExtract("products", "select * from olist.products order by product_id"),
    TableExtract(
        "product_category_translation",
        "select * from olist.product_category_translation order by product_category_name",
    ),
]

FULL_SOURCE_EXTRACTS = [
    TableExtract("customers", "select * from olist.customers order by customer_id"),
    TableExtract(
        "geolocation",
        """
            select *
            from olist.geolocation
            order by geolocation_zip_code_prefix, geolocation_lat, geolocation_lng
        """,
    ),
    TableExtract(
        "product_category_translation",
        "select * from olist.product_category_translation order by product_category_name",
    ),
    TableExtract("sellers", "select * from olist.sellers order by seller_id"),
    TableExtract("products", "select * from olist.products order by product_id"),
    TableExtract("orders", "select * from olist.orders order by order_id"),
    TableExtract(
        "order_items",
        "select * from olist.order_items order by order_id, order_item_id",
    ),
    TableExtract(
        "payments",
        "select * from olist.payments order by order_id, payment_sequential",
    ),
    TableExtract("reviews", "select * from olist.reviews order by order_id, review_id"),
]
