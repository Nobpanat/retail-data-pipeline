select
    product_id,
    product_category_name,
    cast(product_name_lenght as int64) as product_name_length,
    cast(product_description_lenght as int64) as product_description_length,
    cast(product_photos_qty as int64) as product_photos_qty,
    cast(product_weight_g as int64) as product_weight_g,
    cast(product_length_cm as int64) as product_length_cm,
    cast(product_height_cm as int64) as product_height_cm,
    cast(product_width_cm as int64) as product_width_cm,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'products') }}
qualify row_number() over (
    partition by product_id
    order by _extracted_at desc, _extract_date desc
) = 1
