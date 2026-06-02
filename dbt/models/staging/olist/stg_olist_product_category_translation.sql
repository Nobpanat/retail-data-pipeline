select
    product_category_name,
    product_category_name_english,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'product_category_translation') }}
qualify row_number() over (
    partition by product_category_name
    order by _extracted_at desc, _extract_date desc
) = 1
