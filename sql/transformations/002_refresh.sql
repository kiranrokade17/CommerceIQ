-- The clean layer rejects disappearing keys. Upsert changed rows, preserving stable keys.
CREATE FUNCTION warehouse.refresh_snapshot(snapshot_id uuid) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(1783286447);
    IF snapshot_id IS NULL OR snapshot_id IS DISTINCT FROM (
        SELECT run_id FROM control.runs WHERE status = 'succeeded'
        ORDER BY finished_at DESC LIMIT 1
    ) THEN
        RAISE EXCEPTION 'Refresh requires the most recent successful ingestion';
    END IF;

    INSERT INTO warehouse.dim_date AS old (calendar_date, month_start, quarter_start, week_start, iso_weekday, is_weekend)
    SELECT t::date, date_trunc('month', t)::date, date_trunc('quarter', t)::date,
           date_trunc('week', t)::date, extract(isodow FROM t), extract(isodow FROM t) >= 6
    FROM (SELECT min(order_purchase_timestamp)::date AS lo,
                 max(order_purchase_timestamp)::date AS hi FROM clean.orders) b
    CROSS JOIN LATERAL generate_series(lo::timestamp, hi::timestamp, interval '1 day') t
    ON CONFLICT (calendar_date) DO UPDATE SET
        month_start = excluded.month_start,
        quarter_start = excluded.quarter_start,
        week_start = excluded.week_start,
        iso_weekday = excluded.iso_weekday,
        is_weekend = excluded.is_weekend
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.dim_date;

    INSERT INTO warehouse.dim_geography AS old (zip_prefix, latitude, longitude, observations, state_count, city_count)
    SELECT z.zip_prefix, g.latitude, g.longitude, coalesce(g.observations,0),
           coalesce(g.state_count,0), coalesce(g.city_count,0)
    FROM (SELECT zip_prefix FROM clean.geolocation
          UNION SELECT customer_zip_code_prefix FROM clean.customers
          UNION SELECT seller_zip_code_prefix FROM clean.sellers) z
    LEFT JOIN clean.geolocation g USING (zip_prefix) WHERE z.zip_prefix IS NOT NULL
    ON CONFLICT (zip_prefix) DO UPDATE SET
        latitude = excluded.latitude,
        longitude = excluded.longitude,
        observations = excluded.observations,
        state_count = excluded.state_count,
        city_count = excluded.city_count
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.dim_geography;

    INSERT INTO warehouse.dim_customers AS old (customer_id, customer_unique_id, zip_prefix, city, state)
    SELECT customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state
    FROM clean.customers
    ON CONFLICT (customer_id) DO UPDATE SET
        customer_unique_id = excluded.customer_unique_id,
        zip_prefix = excluded.zip_prefix,
        city = excluded.city,
        state = excluded.state
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.dim_customers;

    INSERT INTO warehouse.dim_sellers AS old (seller_id, zip_prefix, city, state)
    SELECT seller_id, seller_zip_code_prefix, seller_city, seller_state FROM clean.sellers
    ON CONFLICT (seller_id) DO UPDATE SET
        zip_prefix = excluded.zip_prefix,
        city = excluded.city,
        state = excluded.state
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.dim_sellers;

    INSERT INTO warehouse.dim_product_category AS old (category_key, category_pt, category_en, translation_status)
    SELECT 'pt:' || product_category_name, product_category_name, product_category_name_english,
           CASE WHEN product_category_name_english IS NULL THEN 'untranslated' ELSE 'translated' END
    FROM (SELECT product_category_name FROM clean.categories
          UNION SELECT product_category_name FROM clean.products) p
    LEFT JOIN clean.categories USING (product_category_name) WHERE product_category_name IS NOT NULL
    UNION ALL SELECT 'missing', NULL, NULL, 'missing'
    ON CONFLICT (category_key) DO UPDATE SET
        category_pt = excluded.category_pt,
        category_en = excluded.category_en,
        translation_status = excluded.translation_status
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.dim_product_category;

    INSERT INTO warehouse.dim_products AS old (product_id, category_key, weight_g, length_cm, height_cm, width_cm, photos)
    SELECT product_id, coalesce('pt:' || product_category_name, 'missing'), product_weight_g,
           product_length_cm, product_height_cm, product_width_cm, product_photos_qty
    FROM clean.products
    ON CONFLICT (product_id) DO UPDATE SET
        category_key = excluded.category_key,
        weight_g = excluded.weight_g,
        length_cm = excluded.length_cm,
        height_cm = excluded.height_cm,
        width_cm = excluded.width_cm,
        photos = excluded.photos
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.dim_products;

    INSERT INTO warehouse.fact_orders AS old (order_id, customer_id, purchase_date, purchased_at, status)
    SELECT order_id, customer_id, order_purchase_timestamp::date, order_purchase_timestamp, order_status
    FROM clean.orders
    ON CONFLICT (order_id) DO UPDATE SET
        customer_id = excluded.customer_id,
        purchase_date = excluded.purchase_date,
        purchased_at = excluded.purchased_at,
        status = excluded.status
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.fact_orders;

    INSERT INTO warehouse.fact_order_items AS old (order_id, item_sequence, product_id, seller_id, shipping_limit, price, freight)
    SELECT order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value
    FROM clean.items
    ON CONFLICT (order_id, item_sequence) DO UPDATE SET
        product_id = excluded.product_id,
        seller_id = excluded.seller_id,
        shipping_limit = excluded.shipping_limit,
        price = excluded.price,
        freight = excluded.freight
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.fact_order_items;

    INSERT INTO warehouse.fact_payments AS old (order_id, sequence_no, method, installments, amount)
    SELECT order_id, payment_sequential, payment_type, payment_installments, payment_value
    FROM clean.payments
    ON CONFLICT (order_id, sequence_no) DO UPDATE SET
        method = excluded.method,
        installments = excluded.installments,
        amount = excluded.amount
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.fact_payments;

    INSERT INTO warehouse.fact_reviews AS old (order_id, review_id, score, created_at, answered_at, has_comment)
    SELECT order_id, review_id, review_score, review_creation_date, review_answer_timestamp,
           review_comment_message IS NOT NULL FROM clean.reviews
    ON CONFLICT (order_id, review_id) DO UPDATE SET
        score = excluded.score,
        created_at = excluded.created_at,
        answered_at = excluded.answered_at,
        has_comment = excluded.has_comment
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.fact_reviews;

    INSERT INTO warehouse.fact_delivery AS old (order_id, approved_at, carrier_at, delivered_at, estimated_at, duration_days, signed_delay_days)
    SELECT order_id, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date,
           order_estimated_delivery_date, duration_days, signed_delay_days
    FROM clean.orders JOIN clean.delivery_features USING (order_id)
    ON CONFLICT (order_id) DO UPDATE SET
        approved_at = excluded.approved_at,
        carrier_at = excluded.carrier_at,
        delivered_at = excluded.delivered_at,
        estimated_at = excluded.estimated_at,
        duration_days = excluded.duration_days,
        signed_delay_days = excluded.signed_delay_days
    WHERE old IS DISTINCT FROM excluded;
    ANALYZE warehouse.fact_delivery;

    REFRESH MATERIALIZED VIEW warehouse.order_metrics;
    ANALYZE warehouse.order_metrics;
    IF (SELECT count(*) FROM warehouse.order_metrics) <> (SELECT count(*) FROM clean.orders) THEN
        RAISE EXCEPTION 'Order grain reconciliation failed';
    END IF;
    INSERT INTO warehouse.refresh_history (run_id, order_count)
    SELECT snapshot_id, count(*) FROM warehouse.order_metrics
    ON CONFLICT (run_id) DO UPDATE SET refreshed_at = clock_timestamp(),
        order_count = excluded.order_count;
END;
$$;

-- Backfill an existing installation. Fresh installs populate on the first successful load.
SELECT warehouse.refresh_snapshot(run_id)
FROM (SELECT run_id FROM control.runs WHERE status = 'succeeded'
      ORDER BY finished_at DESC LIMIT 1) latest;
