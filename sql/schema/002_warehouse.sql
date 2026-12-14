-- Take the same transaction lock as the importer during initial publication.
SELECT pg_advisory_xact_lock(1783286447);
CREATE SCHEMA warehouse;

CREATE TABLE warehouse.dim_date (
    calendar_date date PRIMARY KEY,
    month_start date NOT NULL,
    quarter_start date NOT NULL,
    week_start date NOT NULL,
    iso_weekday smallint NOT NULL CHECK (iso_weekday BETWEEN 1 AND 7),
    is_weekend boolean NOT NULL
);
CREATE TABLE warehouse.dim_geography (
    zip_prefix char(5) PRIMARY KEY,
    latitude double precision,
    longitude double precision,
    observations integer NOT NULL CHECK (observations >= 0),
    state_count integer NOT NULL,
    city_count integer NOT NULL
);
CREATE TABLE warehouse.dim_customers (
    customer_id text PRIMARY KEY,
    customer_unique_id text NOT NULL,
    zip_prefix char(5) REFERENCES warehouse.dim_geography,
    city text,
    state char(2)
);
CREATE TABLE warehouse.dim_sellers (
    seller_id text PRIMARY KEY,
    zip_prefix char(5) REFERENCES warehouse.dim_geography,
    city text,
    state char(2)
);
CREATE TABLE warehouse.dim_product_category (
    category_key text PRIMARY KEY,
    category_pt text UNIQUE,
    category_en text,
    translation_status text NOT NULL CHECK (translation_status IN ('translated','untranslated','missing'))
);
CREATE TABLE warehouse.dim_products (
    product_id text PRIMARY KEY,
    category_key text NOT NULL REFERENCES warehouse.dim_product_category,
    weight_g integer,
    length_cm integer,
    height_cm integer,
    width_cm integer,
    photos integer
);

CREATE TABLE warehouse.fact_orders (
    order_id text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES warehouse.dim_customers,
    purchase_date date NOT NULL REFERENCES warehouse.dim_date,
    purchased_at timestamp NOT NULL,
    status text NOT NULL,
    CHECK (purchase_date = purchased_at::date)
);
CREATE TABLE warehouse.fact_order_items (
    order_id text REFERENCES warehouse.fact_orders,
    item_sequence integer CHECK (item_sequence > 0),
    product_id text NOT NULL REFERENCES warehouse.dim_products,
    seller_id text NOT NULL REFERENCES warehouse.dim_sellers,
    shipping_limit timestamp,
    price numeric(14,2) NOT NULL CHECK (price > 0),
    freight numeric(14,2) NOT NULL CHECK (freight >= 0),
    PRIMARY KEY (order_id, item_sequence)
);
CREATE TABLE warehouse.fact_payments (
    order_id text REFERENCES warehouse.fact_orders,
    sequence_no integer CHECK (sequence_no > 0),
    method text NOT NULL,
    installments integer,
    amount numeric(14,2) NOT NULL CHECK (amount >= 0),
    PRIMARY KEY (order_id, sequence_no)
);
CREATE TABLE warehouse.fact_reviews (
    order_id text REFERENCES warehouse.fact_orders,
    review_id text,
    score smallint NOT NULL CHECK (score BETWEEN 1 AND 5),
    created_at timestamp,
    answered_at timestamp,
    has_comment boolean NOT NULL,
    PRIMARY KEY (order_id, review_id)
);
CREATE TABLE warehouse.fact_delivery (
    order_id text PRIMARY KEY REFERENCES warehouse.fact_orders,
    approved_at timestamp,
    carrier_at timestamp,
    delivered_at timestamp,
    estimated_at timestamp,
    duration_days numeric CHECK (duration_days >= 0),
    signed_delay_days integer,
    CHECK (signed_delay_days IS NULL OR duration_days IS NOT NULL)
);
CREATE TABLE warehouse.refresh_history (
    run_id uuid PRIMARY KEY REFERENCES control.runs,
    refreshed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    order_count bigint NOT NULL
);

CREATE INDEX orders_by_date ON warehouse.fact_orders(purchase_date, status);
CREATE INDEX orders_by_customer ON warehouse.fact_orders(customer_id);
CREATE INDEX customers_by_identity ON warehouse.dim_customers(customer_unique_id);
CREATE INDEX products_by_category ON warehouse.dim_products(category_key);
CREATE INDEX items_by_seller ON warehouse.fact_order_items(seller_id, order_id);
CREATE INDEX items_by_product ON warehouse.fact_order_items(product_id, order_id);
CREATE INDEX payments_by_method ON warehouse.fact_payments(method, order_id);
