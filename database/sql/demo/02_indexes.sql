CREATE INDEX idx_orders_customer_id      ON shop.orders (customer_id);
CREATE INDEX idx_orders_order_date       ON shop.orders (order_date);
CREATE INDEX idx_orders_status           ON shop.orders (status);
CREATE INDEX idx_order_items_order_id    ON shop.order_items (order_id);
CREATE INDEX idx_order_items_product_id  ON shop.order_items (product_id);
CREATE INDEX idx_payments_order_id       ON shop.payments (order_id);
CREATE INDEX idx_products_category       ON shop.products (category);
CREATE INDEX idx_customers_location      ON shop.customers (country, state);
