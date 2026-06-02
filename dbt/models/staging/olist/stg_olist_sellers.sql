select
    seller_id,
    cast(seller_zip_code_prefix as int64) as seller_zip_code_prefix,
    lower(seller_city) as seller_city,
    upper(seller_state) as seller_state,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'sellers') }}
qualify row_number() over (
    partition by seller_id
    order by _extracted_at desc, _extract_date desc
) = 1
