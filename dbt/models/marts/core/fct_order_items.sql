with order_payments as (
    select
        order_id,
        count(*) as payment_count,
        string_agg(distinct payment_type, ', ' order by payment_type) as payment_types,
        max(payment_installments) as max_payment_installments,
        sum(payment_value) as total_payment_value
    from {{ ref('stg_olist_payments') }}
    group by order_id
),

order_reviews as (
    select
        order_id,
        count(*) as review_count,
        avg(review_score) as avg_review_score,
        max(review_score) as max_review_score
    from {{ ref('stg_olist_reviews') }}
    group by order_id
)

select
    concat(items.order_id, '-', cast(items.order_item_id as string)) as order_item_key,
    items.order_id,
    items.order_item_id,
    orders.customer_id,
    items.product_id,
    items.seller_id,
    orders.order_status,
    orders.order_purchase_timestamp,
    orders.order_purchase_date,
    orders.order_approved_at,
    orders.order_delivered_carrier_date,
    orders.order_delivered_customer_date,
    orders.order_estimated_delivery_date,
    items.shipping_limit_date,
    items.price,
    items.freight_value,
    items.price + items.freight_value as item_total_value,
    payments.payment_count,
    payments.payment_types,
    payments.max_payment_installments,
    payments.total_payment_value,
    reviews.review_count,
    reviews.avg_review_score,
    reviews.max_review_score
from {{ ref('stg_olist_order_items') }} as items
inner join {{ ref('stg_olist_orders') }} as orders
    on items.order_id = orders.order_id
left join order_payments as payments
    on items.order_id = payments.order_id
left join order_reviews as reviews
    on items.order_id = reviews.order_id
