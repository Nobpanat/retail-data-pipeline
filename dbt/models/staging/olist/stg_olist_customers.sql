select
    customer_id,
    customer_unique_id,
    cast(customer_zip_code_prefix as int64) as customer_zip_code_prefix,
    lower(customer_city) as customer_city,
    upper(customer_state) as customer_state,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'customers') }}
qualify row_number() over (
    partition by customer_id
    order by _extracted_at desc, _extract_date desc
) = 1
