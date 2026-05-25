WITH expected_counts(table_name, expected_rows) AS (
    VALUES
        ('olist.customers', 99441),
        ('olist.geolocation', 1000163),
        ('olist.order_items', 112650),
        ('olist.payments', 103886),
        ('olist.reviews', 99224),
        ('olist.orders', 99441),
        ('olist.products', 32951),
        ('olist.sellers', 3095),
        ('olist.product_category_translation', 71)
),
actual_seed_counts AS (
    SELECT 'olist.customers' AS table_name, COUNT(*) AS actual_rows FROM olist.customers
    UNION ALL
    SELECT 'olist.geolocation' AS table_name, COUNT(*) AS actual_rows FROM olist.geolocation
    UNION ALL
    SELECT 'olist.order_items' AS table_name, COUNT(*) AS actual_rows
    FROM olist.order_items
    WHERE order_id NOT LIKE 'sim_%'
    UNION ALL
    SELECT 'olist.payments' AS table_name, COUNT(*) AS actual_rows
    FROM olist.payments
    WHERE order_id NOT LIKE 'sim_%'
    UNION ALL
    SELECT 'olist.reviews' AS table_name, COUNT(*) AS actual_rows
    FROM olist.reviews
    WHERE order_id NOT LIKE 'sim_%'
    UNION ALL
    SELECT 'olist.orders' AS table_name, COUNT(*) AS actual_rows
    FROM olist.orders
    WHERE order_id NOT LIKE 'sim_%'
    UNION ALL
    SELECT 'olist.products' AS table_name, COUNT(*) AS actual_rows FROM olist.products
    UNION ALL
    SELECT 'olist.sellers' AS table_name, COUNT(*) AS actual_rows FROM olist.sellers
    UNION ALL
    SELECT 'olist.product_category_translation' AS table_name, COUNT(*) AS actual_rows
    FROM olist.product_category_translation
)
SELECT
    expected_counts.table_name,
    expected_counts.expected_rows AS expected_seed_rows,
    actual_seed_counts.actual_rows AS actual_seed_rows,
    actual_seed_counts.actual_rows = expected_counts.expected_rows AS passed
FROM expected_counts
JOIN actual_seed_counts USING (table_name)
ORDER BY expected_counts.table_name;

SELECT
    'orders.customer_id -> customers.customer_id' AS check_name,
    COUNT(*) AS orphan_rows,
    COUNT(*) = 0 AS passed
FROM olist.orders orders
LEFT JOIN olist.customers customers
    ON orders.customer_id = customers.customer_id
WHERE customers.customer_id IS NULL

UNION ALL

SELECT
    'order_items.order_id -> orders.order_id' AS check_name,
    COUNT(*) AS orphan_rows,
    COUNT(*) = 0 AS passed
FROM olist.order_items order_items
LEFT JOIN olist.orders orders
    ON order_items.order_id = orders.order_id
WHERE orders.order_id IS NULL

UNION ALL

SELECT
    'order_items.product_id -> products.product_id' AS check_name,
    COUNT(*) AS orphan_rows,
    COUNT(*) = 0 AS passed
FROM olist.order_items order_items
LEFT JOIN olist.products products
    ON order_items.product_id = products.product_id
WHERE products.product_id IS NULL

UNION ALL

SELECT
    'order_items.seller_id -> sellers.seller_id' AS check_name,
    COUNT(*) AS orphan_rows,
    COUNT(*) = 0 AS passed
FROM olist.order_items order_items
LEFT JOIN olist.sellers sellers
    ON order_items.seller_id = sellers.seller_id
WHERE sellers.seller_id IS NULL

UNION ALL

SELECT
    'payments.order_id -> orders.order_id' AS check_name,
    COUNT(*) AS orphan_rows,
    COUNT(*) = 0 AS passed
FROM olist.payments payments
LEFT JOIN olist.orders orders
    ON payments.order_id = orders.order_id
WHERE orders.order_id IS NULL

UNION ALL

SELECT
    'reviews.order_id -> orders.order_id' AS check_name,
    COUNT(*) AS orphan_rows,
    COUNT(*) = 0 AS passed
FROM olist.reviews reviews
LEFT JOIN olist.orders orders
    ON reviews.order_id = orders.order_id
WHERE orders.order_id IS NULL;

WITH simulated_batches AS (
    SELECT
        SUBSTRING(order_id FROM 5 FOR 8) AS batch_key,
        COUNT(*) AS orders
    FROM olist.orders
    WHERE order_id LIKE 'sim_%'
    GROUP BY 1
)
SELECT
    batch_key,
    orders,
    (
        SELECT COUNT(*)
        FROM olist.order_items order_items
        WHERE order_items.order_id LIKE 'sim_%'
            AND SUBSTRING(order_items.order_id FROM 5 FOR 8) = simulated_batches.batch_key
    ) AS order_items,
    (
        SELECT COUNT(*)
        FROM olist.payments payments
        WHERE payments.order_id LIKE 'sim_%'
            AND SUBSTRING(payments.order_id FROM 5 FOR 8) = simulated_batches.batch_key
    ) AS payments,
    (
        SELECT COUNT(*)
        FROM olist.reviews reviews
        WHERE reviews.order_id LIKE 'sim_%'
            AND SUBSTRING(reviews.order_id FROM 5 FOR 8) = simulated_batches.batch_key
    ) AS reviews
FROM simulated_batches
ORDER BY batch_key;
