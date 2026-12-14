-- Every result is evaluated against the latest committed clean snapshot.
SELECT
    (SELECT count(*) FROM clean.orders) AS orders,
    (SELECT count(*) FROM clean.customer_frequency) AS customer_identities,
    (SELECT sum(orders) FROM clean.customer_frequency) AS frequency_orders,
    (SELECT count(*) FROM clean.orders WHERE order_status = 'delivered') AS delivered,
    (SELECT count(duration_days) FROM clean.delivery_features) AS valid_durations,
    (SELECT count(signed_delay_days) FROM clean.delivery_features) AS valid_delays,
    (SELECT count(*) FROM clean.product_details WHERE translation_status = 'missing') AS missing_categories,
    (SELECT count(*) FROM clean.product_details WHERE translation_status = 'untranslated') AS untranslated,
    (SELECT sum(observations) FROM clean.geolocation) AS unique_points,
    (SELECT count(*) FROM clean.geolocation WHERE state_count > 1) AS multiple_state_prefixes,
    (SELECT count(*) FROM clean.payments WHERE payment_installments IS NULL) AS unknown_installments,
    (SELECT count(*) FROM clean.reviews) AS reviews;
