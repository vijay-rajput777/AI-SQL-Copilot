-- Demo e-commerce schema. Comments are read by the schema service and fed to the LLM.
CREATE SCHEMA shop;
COMMENT ON SCHEMA shop IS 'Demo e-commerce data: customers, products, orders, order items and payments.';

CREATE TABLE shop.customers (
    customer_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name   text        NOT NULL,
    last_name    text        NOT NULL,
    email        text        NOT NULL UNIQUE,
    city         text        NOT NULL,
    state        text        NOT NULL,
    country      text        NOT NULL,
    segment      text        NOT NULL CHECK (segment IN ('consumer', 'corporate', 'small_business')),
    created_at   timestamptz NOT NULL
);
COMMENT ON TABLE  shop.customers IS 'People and companies who have an account in the store.';
COMMENT ON COLUMN shop.customers.segment IS 'Customer type: consumer, corporate or small_business.';
COMMENT ON COLUMN shop.customers.created_at IS 'When the customer signed up.';

CREATE TABLE shop.products (
    product_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku          text          NOT NULL UNIQUE,
    name         text          NOT NULL,
    category     text          NOT NULL,
    subcategory  text          NOT NULL,
    unit_price   numeric(10,2) NOT NULL CHECK (unit_price >= 0),
    unit_cost    numeric(10,2) NOT NULL CHECK (unit_cost >= 0),
    is_active    boolean       NOT NULL DEFAULT true,
    created_at   timestamptz   NOT NULL
);
COMMENT ON TABLE  shop.products IS 'Product catalogue.';
COMMENT ON COLUMN shop.products.unit_price IS 'Current list price in USD.';
COMMENT ON COLUMN shop.products.unit_cost IS 'Cost to the store in USD; margin = unit_price - unit_cost.';
COMMENT ON COLUMN shop.products.is_active IS 'False when the product is discontinued.';

CREATE TABLE shop.orders (
    order_id       integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id    integer       NOT NULL REFERENCES shop.customers (customer_id) ON DELETE RESTRICT,
    order_date     timestamptz   NOT NULL,
    status         text          NOT NULL CHECK (status IN ('pending', 'shipped', 'delivered', 'cancelled', 'returned')),
    channel        text          NOT NULL CHECK (channel IN ('web', 'mobile', 'store')),
    shipping_cost  numeric(10,2) NOT NULL DEFAULT 0 CHECK (shipping_cost >= 0),
    total_amount   numeric(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0)
);
COMMENT ON TABLE  shop.orders IS 'One row per customer order.';
COMMENT ON COLUMN shop.orders.status IS 'pending, shipped, delivered, cancelled or returned. Revenue usually counts shipped and delivered only.';
COMMENT ON COLUMN shop.orders.channel IS 'Where the order was placed: web, mobile or store.';
COMMENT ON COLUMN shop.orders.total_amount IS 'Sum of line totals after discount, plus shipping_cost, in USD.';

CREATE TABLE shop.order_items (
    order_item_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id       integer       NOT NULL REFERENCES shop.orders (order_id) ON DELETE RESTRICT,
    product_id     integer       NOT NULL REFERENCES shop.products (product_id) ON DELETE RESTRICT,
    quantity       integer       NOT NULL CHECK (quantity > 0),
    unit_price     numeric(10,2) NOT NULL CHECK (unit_price >= 0),
    discount       numeric(4,3)  NOT NULL DEFAULT 0 CHECK (discount BETWEEN 0 AND 1)
);
COMMENT ON TABLE  shop.order_items IS 'Line items of an order. Line total = quantity * unit_price * (1 - discount).';
COMMENT ON COLUMN shop.order_items.unit_price IS 'Price per unit at the time of the order (may differ from products.unit_price).';
COMMENT ON COLUMN shop.order_items.discount IS 'Fractional discount, e.g. 0.15 = 15% off.';

CREATE TABLE shop.payments (
    payment_id  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id    integer       NOT NULL REFERENCES shop.orders (order_id) ON DELETE RESTRICT,
    paid_at     timestamptz   NOT NULL,
    amount      numeric(12,2) NOT NULL CHECK (amount >= 0),
    method      text          NOT NULL CHECK (method IN ('card', 'paypal', 'bank_transfer', 'gift_card')),
    status      text          NOT NULL CHECK (status IN ('succeeded', 'failed', 'refunded'))
);
COMMENT ON TABLE  shop.payments IS 'Payment attempts and refunds for orders. An order can have several rows.';
COMMENT ON COLUMN shop.payments.status IS 'succeeded, failed or refunded. Refund rows carry the refunded amount.';
