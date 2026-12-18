-- Deterministic synthetic data. setseed() makes every random() call reproducible,
-- so every fresh database gets exactly the same rows.
BEGIN;
SELECT setseed(0.42);

-- ---------------------------------------------------------------- customers (2,000)
INSERT INTO shop.customers (first_name, last_name, email, city, state, country, segment, created_at)
SELECT fn, ln,
       lower(fn || '.' || ln || '.' || g || '@example.com'),
       split_part(loc, '|', 1), split_part(loc, '|', 2), split_part(loc, '|', 3),
       seg, created_at
FROM (
    SELECT g,
           (ARRAY['James','Mary','Robert','Patricia','John','Jennifer','Michael','Linda','David','Elizabeth',
                  'William','Barbara','Richard','Susan','Joseph','Jessica','Thomas','Sarah','Daniel','Karen',
                  'Priya','Arjun','Wei','Mei','Lucas','Sofia','Mateo','Emma','Noah','Olivia',
                  'Liam','Ava','Hiro','Yuki','Omar','Fatima','Ivan','Anna','Kwame','Amara'])[1 + floor(random() * 40)::int] AS fn,
           (ARRAY['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis','Rodriguez','Martinez',
                  'Hernandez','Lopez','Wilson','Anderson','Thomas','Taylor','Moore','Jackson','Martin','Lee',
                  'Patel','Sharma','Chen','Wang','Silva','Rossi','Muller','Kim','Nguyen','Okafor'])[1 + floor(random() * 30)::int] AS ln,
           (ARRAY['New York|NY|USA','Los Angeles|CA|USA','Chicago|IL|USA','Houston|TX|USA','Phoenix|AZ|USA',
                  'Seattle|WA|USA','Boston|MA|USA','Austin|TX|USA','Denver|CO|USA','Miami|FL|USA',
                  'San Francisco|CA|USA','Atlanta|GA|USA','Toronto|ON|Canada','Vancouver|BC|Canada','Montreal|QC|Canada',
                  'London|ENG|United Kingdom','Manchester|ENG|United Kingdom','Edinburgh|SCT|United Kingdom',
                  'Berlin|BE|Germany','Munich|BY|Germany','Bengaluru|KA|India','Mumbai|MH|India',
                  'Sydney|NSW|Australia','Melbourne|VIC|Australia'])[1 + floor(random() * 24)::int] AS loc,
           CASE WHEN random() < 0.70 THEN 'consumer'
                WHEN random() < 0.60 THEN 'small_business'
                ELSE 'corporate' END AS seg,
           timestamptz '2022-01-01' + random() * interval '1400 days' AS created_at
    FROM generate_series(1, 2000) AS g
) s;

-- ---------------------------------------------------------------- products (200)
WITH cat(idx, category, subcats, nouns, base_price) AS (
    VALUES
    (0, 'Electronics',   ARRAY['Audio','Accessories','Wearables'],  ARRAY['Headphones','Speaker','Charger','Smartwatch','Earbuds'], 120),
    (1, 'Computers',     ARRAY['Laptops','Peripherals','Storage'],  ARRAY['Laptop','Keyboard','Mouse','Monitor','SSD'],            350),
    (2, 'Home & Kitchen',ARRAY['Cookware','Appliances','Decor'],    ARRAY['Pan','Blender','Kettle','Lamp','Knife Set'],             60),
    (3, 'Furniture',     ARRAY['Office','Living Room','Bedroom'],   ARRAY['Desk','Chair','Bookshelf','Sofa','Nightstand'],          240),
    (4, 'Clothing',      ARRAY['Men','Women','Kids'],               ARRAY['Jacket','T-Shirt','Jeans','Sweater','Dress'],            45),
    (5, 'Sports',        ARRAY['Fitness','Outdoor','Cycling'],      ARRAY['Yoga Mat','Dumbbells','Tent','Helmet','Backpack'],       70),
    (6, 'Books',         ARRAY['Fiction','Non-fiction','Technical'],ARRAY['Novel','Biography','Cookbook','Guide','Handbook'],       20),
    (7, 'Beauty',        ARRAY['Skincare','Haircare','Fragrance'],  ARRAY['Serum','Shampoo','Perfume','Moisturiser','Cleanser'],    30),
    (8, 'Toys',          ARRAY['Games','Building','Plush'],         ARRAY['Board Game','Puzzle','Block Set','Plush Bear','Robot'],  35),
    (9, 'Grocery',       ARRAY['Coffee & Tea','Snacks','Pantry'],   ARRAY['Coffee Beans','Green Tea','Granola','Olive Oil','Honey'],15)
),
base AS (
    SELECT g, c.*,
           round((c.base_price * (0.4 + random() * 1.8))::numeric, 2) AS price,
           0.45 + random() * 0.3 AS cost_ratio
    FROM generate_series(1, 200) AS g
    JOIN cat c ON c.idx = (g - 1) % 10
)
INSERT INTO shop.products (sku, name, category, subcategory, unit_price, unit_cost, is_active, created_at)
SELECT 'SKU-' || lpad(g::text, 5, '0'),
       (ARRAY['Classic','Pro','Ultra','Eco','Smart','Essential','Premium','Compact','Deluxe','Lite'])[1 + floor(random() * 10)::int]
         || ' ' || nouns[1 + floor(random() * 5)::int] || ' ' || (100 + g),
       category,
       subcats[1 + floor(random() * 3)::int],
       price,
       round(price * cost_ratio::numeric, 2),
       random() > 0.08,
       timestamptz '2022-01-01' + random() * interval '700 days'
FROM base
ORDER BY g;

-- ---------------------------------------------------------------- orders (15,000)
-- 13,500 orders with growing volume over 2023-2025 (sqrt skews toward later dates),
-- plus 1,500 holiday-season orders in Nov/Dec. power(random(), 1.6) concentrates
-- orders on lower customer ids, giving a realistic set of heavy buyers.
INSERT INTO shop.orders (customer_id, order_date, status, channel, shipping_cost)
SELECT 1 + floor(power(random(), 1.6) * 2000)::int,
       d,
       CASE WHEN d > timestamptz '2025-12-24' AND random() < 0.6 THEN 'pending'
            WHEN r < 0.72 THEN 'delivered'
            WHEN r < 0.82 THEN 'shipped'
            WHEN r < 0.90 THEN 'cancelled'
            WHEN r < 0.96 THEN 'returned'
            ELSE 'pending' END,
       CASE WHEN random() < 0.55 THEN 'web' WHEN random() < 0.7 THEN 'mobile' ELSE 'store' END,
       CASE WHEN random() < 0.35 THEN 0 ELSE round((4.99 + random() * 15)::numeric, 2) END
FROM (
    SELECT timestamptz '2023-01-01' + sqrt(random()) * interval '1095 days' AS d, random() AS r
    FROM generate_series(1, 13500)
    UNION ALL
    SELECT make_timestamptz(2023 + floor(random() * 3)::int, 11, 1, 0, 0, 0, 'UTC')
             + random() * interval '58 days', random()
    FROM generate_series(1, 1500)
) src
ORDER BY d;

-- ---------------------------------------------------------------- order_items (~45,000)
INSERT INTO shop.order_items (order_id, product_id, quantity, unit_price, discount)
SELECT o.order_id, p.product_id, q.quantity, p.unit_price, q.discount
FROM shop.orders o
CROSS JOIN LATERAL generate_series(1, 1 + floor(random() * 5)::int + o.order_id * 0) AS line
CROSS JOIN LATERAL (
    SELECT 1 + floor(power(random(), 1.3) * 200)::int + line * 0 AS product_id,
           CASE WHEN random() < 0.75 THEN 1 WHEN random() < 0.7 THEN 2 ELSE 3 + floor(random() * 3)::int END AS quantity,
           CASE WHEN random() < 0.7 THEN 0 ELSE round((0.05 + random() * 0.25)::numeric, 3) END AS discount
) q
JOIN shop.products p ON p.product_id = q.product_id;

UPDATE shop.orders o
SET total_amount = round(t.items_total + o.shipping_cost, 2)
FROM (
    SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS items_total
    FROM shop.order_items
    GROUP BY order_id
) t
WHERE t.order_id = o.order_id;

-- ---------------------------------------------------------------- payments (~15,000+)
-- Failed attempts first (about 6% of paid orders), then the successful payment.
INSERT INTO shop.payments (order_id, paid_at, amount, method, status)
SELECT order_id, order_date + interval '5 minutes', total_amount, 'card', 'failed'
FROM shop.orders
WHERE status <> 'pending' AND random() < 0.06;

INSERT INTO shop.payments (order_id, paid_at, amount, method, status)
SELECT order_id,
       order_date + random() * interval '2 hours' + interval '10 minutes',
       total_amount,
       CASE WHEN r < 0.62 THEN 'card' WHEN r < 0.84 THEN 'paypal' WHEN r < 0.95 THEN 'bank_transfer' ELSE 'gift_card' END,
       'succeeded'
FROM (SELECT o.*, random() AS r FROM shop.orders o WHERE status IN ('shipped', 'delivered', 'returned', 'cancelled')) s;

-- Returned and cancelled orders were refunded in full.
INSERT INTO shop.payments (order_id, paid_at, amount, method, status)
SELECT p.order_id, p.paid_at + (3 + floor(random() * 25)::int) * interval '1 day', p.amount, p.method, 'refunded'
FROM shop.payments p
JOIN shop.orders o ON o.order_id = p.order_id
WHERE p.status = 'succeeded' AND o.status IN ('returned', 'cancelled');

COMMIT;

ANALYZE;
