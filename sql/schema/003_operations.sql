CREATE SCHEMA replay;
CREATE TABLE replay.sessions (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 snapshot uuid NOT NULL REFERENCES warehouse.refresh_history(run_id),
 state text NOT NULL CHECK(state IN ('running','paused','complete','archived')),
 batch_size integer NOT NULL CHECK(batch_size BETWEEN 1 AND 5000),
 cutoff timestamp, last_order text, next_tick timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX replay_one_session ON replay.sessions ((true)) WHERE state <> 'archived';
CREATE TABLE replay.purchases (
 session_id bigint REFERENCES replay.sessions, order_id text NOT NULL,
 purchased_at timestamp NOT NULL, PRIMARY KEY(session_id, order_id)
);
CREATE TABLE replay.events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 session_id bigint REFERENCES replay.sessions, recorded timestamptz DEFAULT clock_timestamp(),
 action text NOT NULL, released integer NOT NULL DEFAULT 0, cutoff timestamp, alert text
);
CREATE INDEX replay_sequence ON warehouse.fact_orders(purchased_at,order_id);
CREATE VIEW replay.visible AS
 SELECT p.order_id,p.purchased_at,s.cutoff,
 CASE WHEN d.approved_at<=s.cutoff THEN d.approved_at END AS approved_at,
 CASE WHEN d.carrier_at<=s.cutoff THEN d.carrier_at END AS carrier_at,
 CASE WHEN d.delivered_at<=s.cutoff THEN d.delivered_at END AS delivered_at
 FROM replay.sessions s JOIN replay.purchases p ON p.session_id=s.id
 JOIN warehouse.fact_delivery d USING(order_id)
 WHERE s.state <> 'archived' AND s.snapshot=(
 SELECT run_id FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1);
CREATE VIEW replay.items AS SELECT i.* FROM warehouse.fact_order_items i JOIN replay.visible USING(order_id);
CREATE VIEW replay.payments AS SELECT p.* FROM warehouse.fact_payments p JOIN replay.visible o USING(order_id)
 WHERE o.approved_at IS NOT NULL;
CREATE VIEW replay.reviews AS SELECT r.* FROM warehouse.fact_reviews r JOIN replay.visible o USING(order_id)
 WHERE r.answered_at<=o.cutoff AND r.created_at<=o.cutoff;

CREATE SCHEMA bi;
CREATE VIEW bi.orders AS SELECT * FROM warehouse.order_metrics;
CREATE VIEW bi.items AS SELECT i.*,p.category_key,coalesce(c.category_en,c.category_pt,'Uncategorized') AS category
 FROM warehouse.fact_order_items i JOIN warehouse.dim_products p USING(product_id)
 JOIN warehouse.dim_product_category c USING(category_key);
CREATE VIEW bi.sellers AS SELECT seller_id,state FROM warehouse.dim_sellers;
CREATE VIEW bi.payments AS SELECT * FROM warehouse.fact_payments;
CREATE VIEW bi.buyers AS SELECT * FROM warehouse.customer_value;
CREATE VIEW bi.calendar AS SELECT * FROM warehouse.dim_date;
