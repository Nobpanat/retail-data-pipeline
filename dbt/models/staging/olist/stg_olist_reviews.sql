select
    review_id,
    order_id,
    cast(review_score as int64) as review_score,
    review_comment_title,
    review_comment_message,
    review_creation_date,
    review_answer_timestamp,
    _extract_date,
    _extract_mode,
    _extracted_at,
    _source_table
from {{ source('olist_raw', 'reviews') }}
qualify row_number() over (
    partition by review_id
    order by _extracted_at desc, _extract_date desc
) = 1
