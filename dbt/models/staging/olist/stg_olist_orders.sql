select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    date(order_purchase_timestamp) as order_purchase_date,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'orders') }}
qualify row_number() over (
    partition by order_id
    order by _extracted_at desc, _extract_date desc
) = 1
