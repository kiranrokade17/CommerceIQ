CREATE SCHEMA control;
CREATE SCHEMA staging;
CREATE SCHEMA clean;

CREATE TABLE control.runs (
    run_id uuid PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at timestamptz,
    mode text NOT NULL CHECK (mode IN ('full','incremental')),
    status text NOT NULL CHECK (status IN ('running','succeeded','unchanged','failed')),
    duration_seconds double precision,
    profile jsonb NOT NULL,
    failure text
);

CREATE TABLE control.sources (
    run_id uuid REFERENCES control.runs,
    source text NOT NULL,
    filename text NOT NULL,
    sha256 char(64) NOT NULL,
    size_bytes bigint NOT NULL,
    staged_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    total integer NOT NULL,
    accepted integer NOT NULL,
    rejected integer NOT NULL,
    clean_rows integer NOT NULL,
    PRIMARY KEY (run_id, source),
    CHECK (accepted + rejected = total AND accepted >= clean_rows AND rejected >= 0)
);

CREATE TABLE control.rejections (
    run_id uuid NOT NULL REFERENCES control.runs,
    source text NOT NULL,
    record_no bigint NOT NULL,
    reason text NOT NULL,
    PRIMARY KEY (run_id, source, record_no)
);

-- Keep the original CSV fields as text. Each source has an independent order of arrival.
CREATE TABLE staging.categories (product_category_name text, product_category_name_english text);
CREATE TABLE staging.geolocation (geolocation_zip_code_prefix text, geolocation_lat text,
    geolocation_lng text, geolocation_city text, geolocation_state text);
CREATE TABLE staging.customers (customer_id text, customer_unique_id text,
    customer_zip_code_prefix text, customer_city text, customer_state text);
CREATE TABLE staging.sellers (seller_id text, seller_zip_code_prefix text, seller_city text, seller_state text);
CREATE TABLE staging.products (product_id text, product_category_name text, product_name_lenght text,
    product_description_lenght text, product_photos_qty text, product_weight_g text,
    product_length_cm text, product_height_cm text, product_width_cm text);
CREATE TABLE staging.orders (order_id text, customer_id text, order_status text,
    order_purchase_timestamp text, order_approved_at text, order_delivered_carrier_date text,
    order_delivered_customer_date text, order_estimated_delivery_date text);
CREATE TABLE staging.items (order_id text, order_item_id text, product_id text, seller_id text,
    shipping_limit_date text, price text, freight_value text);
CREATE TABLE staging.payments (order_id text, payment_sequential text, payment_type text,
    payment_installments text, payment_value text);
CREATE TABLE staging.reviews (review_id text, order_id text, review_score text, review_comment_title text,
    review_comment_message text, review_creation_date text, review_answer_timestamp text);

DO $$
DECLARE src text;
BEGIN
  FOREACH src IN ARRAY ARRAY['categories','geolocation','customers','sellers','products',
                              'orders','items','payments','reviews'] LOOP
    EXECUTE format('ALTER TABLE staging.%I
      ADD COLUMN run_id uuid NOT NULL,
      ADD COLUMN record_no bigint NOT NULL,
      ADD PRIMARY KEY (run_id, record_no),
      ADD FOREIGN KEY (run_id) REFERENCES control.runs', src);
  END LOOP;
END $$;

CREATE TABLE clean.categories (
    product_category_name text PRIMARY KEY,
    product_category_name_english text NOT NULL
);
CREATE TABLE clean.geolocation (
    zip_prefix char(5) PRIMARY KEY,
    latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    observations integer NOT NULL CHECK (observations > 0),
    state_count integer NOT NULL,
    city_count integer NOT NULL
);
CREATE TABLE clean.customers (
    customer_id text PRIMARY KEY,
    customer_unique_id text NOT NULL,
    customer_zip_code_prefix char(5),
    customer_city text,
    customer_state char(2)
);
CREATE TABLE clean.sellers (
    seller_id text PRIMARY KEY,
    seller_zip_code_prefix char(5),
    seller_city text,
    seller_state char(2)
);
CREATE TABLE clean.products (
    product_id text PRIMARY KEY,
    product_category_name text,
    product_name_length integer,
    product_description_length integer,
    product_photos_qty integer,
    product_weight_g integer,
    product_length_cm integer,
    product_height_cm integer,
    product_width_cm integer
);
CREATE TABLE clean.orders (
    order_id text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES clean.customers,
    order_status text NOT NULL,
    order_purchase_timestamp timestamp NOT NULL,
    order_approved_at timestamp,
    order_delivered_carrier_date timestamp,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp
);
CREATE TABLE clean.items (
    order_id text REFERENCES clean.orders,
    order_item_id integer CHECK (order_item_id >= 1),
    product_id text NOT NULL REFERENCES clean.products,
    seller_id text NOT NULL REFERENCES clean.sellers,
    shipping_limit_date timestamp,
    price numeric(14,2) NOT NULL CHECK (price > 0),
    freight_value numeric(14,2) NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, order_item_id)
);
CREATE TABLE clean.payments (
    order_id text REFERENCES clean.orders,
    payment_sequential integer CHECK (payment_sequential > 0),
    payment_type text NOT NULL,
    payment_installments integer CHECK (payment_installments > 0),
    payment_value numeric(14,2) NOT NULL CHECK (payment_value >= 0),
    PRIMARY KEY (order_id, payment_sequential)
);
CREATE TABLE clean.reviews (
    review_id text,
    order_id text REFERENCES clean.orders,
    review_score integer NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title text,
    review_comment_message text,
    review_creation_date timestamp,
    review_answer_timestamp timestamp,
    PRIMARY KEY (review_id, order_id)
);

CREATE INDEX orders_customer ON clean.orders(customer_id);
CREATE INDEX orders_purchase ON clean.orders(order_purchase_timestamp);
CREATE INDEX customers_identity ON clean.customers(customer_unique_id);
CREATE INDEX items_product ON clean.items(product_id);
CREATE INDEX items_seller ON clean.items(seller_id);
CREATE INDEX reviews_order ON clean.reviews(order_id);

CREATE VIEW clean.product_details AS
SELECT p.*, t.product_category_name_english,
       CASE WHEN p.product_category_name IS NULL THEN 'missing'
            WHEN t.product_category_name_english IS NULL THEN 'untranslated'
            ELSE 'translated' END AS translation_status
FROM clean.products p LEFT JOIN clean.categories t USING (product_category_name);

CREATE VIEW clean.customer_frequency AS
SELECT c.customer_unique_id, COUNT(o.order_id) AS orders,
       COUNT(*) FILTER (WHERE o.order_status = 'delivered') AS delivered_orders
FROM clean.customers c LEFT JOIN clean.orders o USING (customer_id)
GROUP BY c.customer_unique_id;

CREATE VIEW clean.delivery_features AS
SELECT order_id,
       CASE WHEN valid THEN EXTRACT(epoch FROM
         (order_delivered_customer_date - order_purchase_timestamp)) / 86400 END AS duration_days,
       CASE WHEN valid AND order_estimated_delivery_date >= order_purchase_timestamp
            THEN order_delivered_customer_date::date - order_estimated_delivery_date::date
       END AS signed_delay_days
FROM (
    SELECT *, order_status = 'delivered' AND order_delivered_customer_date >= order_purchase_timestamp
              AS valid
    FROM clean.orders
) o;
