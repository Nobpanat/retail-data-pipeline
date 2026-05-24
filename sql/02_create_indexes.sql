CREATE INDEX IF NOT EXISTS idx_geolocation_zip_code_prefix
ON olist.geolocation(geolocation_zip_code_prefix);

CREATE INDEX IF NOT EXISTS idx_product_category_translation_name
ON olist.product_category_translation(product_category_name);

CREATE INDEX IF NOT EXISTS idx_products_category_name
ON olist.products(product_category_name);

CREATE INDEX IF NOT EXISTS idx_orders_customer_id
ON olist.orders(customer_id);

CREATE INDEX IF NOT EXISTS idx_orders_purchase_timestamp
ON olist.orders(order_purchase_timestamp);

CREATE INDEX IF NOT EXISTS idx_order_items_order_id
ON olist.order_items(order_id);

CREATE INDEX IF NOT EXISTS idx_order_items_product_id
ON olist.order_items(product_id);

CREATE INDEX IF NOT EXISTS idx_order_items_seller_id
ON olist.order_items(seller_id);

CREATE INDEX IF NOT EXISTS idx_payments_order_id
ON olist.payments(order_id);

CREATE INDEX IF NOT EXISTS idx_reviews_order_id
ON olist.reviews(order_id);