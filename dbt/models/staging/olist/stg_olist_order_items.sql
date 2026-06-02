select
    order_id,
    cast(order_item_id as int64) as order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    cast(price as numeric) as price,
    cast(freight_value as numeric) as freight_value,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'order_items') }}
qualify row_number() over (
    partition by order_id, order_item_id
    order by _extracted_at desc, _extract_date desc
) = 1
