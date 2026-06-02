select
    order_id,
    cast(payment_sequential as int64) as payment_sequential,
    payment_type,
    cast(payment_installments as int64) as payment_installments,
    cast(payment_value as numeric) as payment_value,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'payments') }}
qualify row_number() over (
    partition by order_id, payment_sequential
    order by _extracted_at desc, _extract_date desc
) = 1
