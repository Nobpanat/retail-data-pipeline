select
    cast(geolocation_zip_code_prefix as int64) as geolocation_zip_code_prefix,
    cast(geolocation_lat as float64) as geolocation_lat,
    cast(geolocation_lng as float64) as geolocation_lng,
    lower(geolocation_city) as geolocation_city,
    upper(geolocation_state) as geolocation_state,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'geolocation') }}
qualify row_number() over (
    partition by
        geolocation_zip_code_prefix,
        cast(geolocation_lat as string),
        cast(geolocation_lng as string),
        geolocation_city,
        geolocation_state
    order by _extracted_at desc, _extract_date desc
) = 1
