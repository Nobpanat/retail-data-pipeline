{{
    config(
        partition_by={
            "field": "order_purchase_date",
            "data_type": "date",
            "granularity": "day"
        },
        cluster_by=[
            "customer_state",
            "seller_state",
            "product_category_name_english"
        ]
    )
}}

select
    facts.order_item_key,
    facts.order_id,
    facts.order_item_id,
    facts.order_status,
    facts.order_purchase_timestamp,
    facts.order_purchase_date,
    extract(year from facts.order_purchase_date) as order_purchase_year,
    extract(month from facts.order_purchase_date) as order_purchase_month,
    format_date('%Y-%m', facts.order_purchase_date) as order_purchase_month_label,
    facts.order_approved_at,
    facts.order_delivered_carrier_date,
    facts.order_delivered_customer_date,
    facts.order_estimated_delivery_date,
    date_diff(
        date(facts.order_delivered_customer_date),
        date(facts.order_purchase_timestamp),
        day
    ) as delivery_days,
    date_diff(
        date(facts.order_delivered_customer_date),
        date(facts.order_estimated_delivery_date),
        day
    ) as delivery_delay_days,
    facts.customer_id,
    customers.customer_unique_id,
    customers.customer_city,
    customers.customer_state,
    facts.seller_id,
    sellers.seller_city,
    sellers.seller_state,
    facts.product_id,
    products.product_category_name,
    products.product_category_name_english,
    facts.price as item_price,
    facts.freight_value,
    facts.item_total_value,
    facts.payment_count,
    facts.payment_types,
    facts.max_payment_installments,
    facts.total_payment_value,
    facts.review_count,
    facts.avg_review_score,
    facts.max_review_score,
    case
        when facts.order_status = 'delivered' then true
        else false
    end as is_delivered,
    case
        when facts.order_delivered_customer_date > facts.order_estimated_delivery_date
            then true
        when facts.order_delivered_customer_date is null
            then null
        else false
    end as is_delivered_late,
    1 as order_item_count
from {{ ref('fct_order_items') }} as facts
left join {{ ref('dim_customers') }} as customers
    on facts.customer_id = customers.customer_id
left join {{ ref('dim_sellers') }} as sellers
    on facts.seller_id = sellers.seller_id
left join {{ ref('dim_products') }} as products
    on facts.product_id = products.product_id
