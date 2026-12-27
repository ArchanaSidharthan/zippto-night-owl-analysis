-- Zippto Night Owl | DuckDB SQL companion
-- Run from repo root after extracting the supplied files under ./data.

CREATE OR REPLACE TEMP VIEW raw_orders AS
SELECT *,
  CASE WHEN right(created_at, 1) = 'Z'
       THEN CAST(replace(replace(created_at, 'T', ' '), 'Z', '') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(replace(created_at, 'T', ' ') AS TIMESTAMP) END AS created_ist,
  CASE WHEN right(created_at, 1) = 'Z' THEN TRUE ELSE FALSE END AS was_utc,
  CASE
    WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
    WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
    WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
    WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad'
  END AS city_clean
FROM read_csv_auto('data/orders.csv', all_varchar = true);

CREATE OR REPLACE TEMP VIEW dedup_orders AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id, status ORDER BY created_ist) rn
  FROM raw_orders
) WHERE rn = 1;

CREATE OR REPLACE TEMP VIEW delivered AS
SELECT *, CAST(gmv AS DOUBLE) gmv_n, CAST(discount AS DOUBLE) discount_n,
          CAST(delivery_fee AS DOUBLE) fee_n,
          CAST(delivered_minutes AS DOUBLE) <= CAST(promised_minutes AS DOUBLE) on_time,
          (hour(created_ist) < 4) is_night
FROM dedup_orders
WHERE status = 'DELIVERED' AND lower(is_test) = 'false';

CREATE OR REPLACE TEMP VIEW refund_by_order AS
SELECT regexp_replace(order_id, '-R$', '') order_id,
       sum(abs(CAST(gmv AS DOUBLE))) refund_gmv
FROM dedup_orders
WHERE status = 'REFUNDED' AND lower(is_test) = 'false'
GROUP BY 1;

CREATE OR REPLACE TEMP VIEW clean_orders AS
SELECT d.*, coalesce(r.refund_gmv, 0) refund_gmv,
       0.22 * (d.gmv_n - d.discount_n) + d.fee_n net_revenue,
       CASE WHEN d.is_night THEN 'Night' ELSE 'Day' END hour_band
FROM delivered d LEFT JOIN refund_by_order r USING (order_id)
WHERE d.city_clean IS NOT NULL;

-- Q1. Clean delivered order count across the full 16 weeks.
SELECT count(*) delivered_orders FROM clean_orders;

-- Q2. Net GMV by city since launch, ranked.
SELECT city_clean city, sum(gmv_n - refund_gmv) net_gmv_inr
FROM clean_orders WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY 1 ORDER BY 2 DESC;

-- Q3. Night share since launch.
SELECT 100.0 * count(*) FILTER (WHERE is_night) / count(*) night_share_pct
FROM clean_orders WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00';

-- Q4. GMV AOV by band since launch.
SELECT hour_band, avg(gmv_n) aov_gmv_inr FROM clean_orders
WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY 1;

-- Q5. On-time percentage by band since launch.
SELECT hour_band, 100.0 * avg(CAST(on_time AS INTEGER)) on_time_pct FROM clean_orders
WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY 1;

-- Q6/Q7. Margin build. Fixed cost is charged for every enabled store-night;
-- occupied nights allocate their store's fixed cost across its night orders.
WITH launch AS (
  SELECT * FROM clean_orders WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00'
), occupied AS (
  SELECT store_id, CAST(created_ist AS DATE) night_date, count(*) n
  FROM launch WHERE is_night GROUP BY 1,2
), fixed AS (
  SELECT s.store_id, count(*) * 2300.0 fixed_cost
  FROM read_csv_auto('data/stores.csv') s
  CROSS JOIN generate_series(DATE '2026-09-28', (SELECT max(CAST(created_ist AS DATE)) FROM launch), INTERVAL 1 DAY) days(day)
  WHERE s.night_enabled GROUP BY 1
), nightly AS (
  SELECT l.*, 58.0 rider_cost, 7.0 packaging,
         CASE WHEN s.night_enabled THEN 2300.0 / o.n ELSE 0 END fixed_alloc
  FROM launch l JOIN occupied o ON l.store_id=o.store_id AND CAST(l.created_ist AS DATE)=o.night_date
  JOIN read_csv_auto('data/stores.csv') s USING (store_id)
  WHERE l.is_night
)
SELECT 'Night' band, (sum(net_revenue-rider_cost-packaging-fixed_alloc))/count(*) contribution_margin_per_order
FROM nightly
UNION ALL
SELECT 'Day', avg(net_revenue - CASE
  WHEN hour(created_ist) BETWEEN 6 AND 21 THEN 34.0
  WHEN hour(created_ist) IN (4,5,22,23) THEN 42.0 END - 7.0)
FROM launch WHERE NOT is_night;

-- Q7 city ranking. City fixed cost counts each enabled city store for every launch night.
WITH n AS (
 SELECT * FROM clean_orders WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00' AND is_night
), costs AS (
 SELECT city, count(*) * 56 * 2300.0 fixed_cost
 FROM read_csv_auto('data/stores.csv') WHERE night_enabled GROUP BY 1
)
SELECT n.city_clean city,
 (sum(n.net_revenue-58.0-7.0)-coalesce(max(c.fixed_cost),0))/count(*) margin_per_night_order
FROM n LEFT JOIN costs c ON n.city_clean=c.city GROUP BY 1 ORDER BY 2;

-- Q8. Night repeat rate.
WITH counts AS (
 SELECT customer_id, count(*) n FROM clean_orders
 WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00' AND is_night GROUP BY 1
)
SELECT 100.0 * count(*) FILTER (WHERE n>=2)/count(*) night_repeat_pct FROM counts;

-- Q9. Refund GMV / delivered GMV, grouped by the delivered order's IST band.
SELECT hour_band, 100.0 * sum(refund_gmv)/sum(gmv_n) refund_rate_pct
FROM clean_orders WHERE created_ist >= TIMESTAMP '2026-09-28 00:00:00' GROUP BY 1;

-- Q10. Duplicate rows removed.
SELECT count(*) - count(DISTINCT order_id || '|' || status) duplicate_rows_removed FROM raw_orders;

-- Q11. Raw UTC-stamped timestamps.
SELECT count(*) FILTER (WHERE was_utc) raw_utc_rows FROM raw_orders;

-- Q12. Intention-to-treat nighttime outcomes per assigned customer.
SELECT a.experiment_group, count(DISTINCT a.customer_id) assigned_users,
       count(o.order_id) night_orders,
       count(o.order_id)::DOUBLE/count(DISTINCT a.customer_id) night_orders_per_assigned_user,
       count(DISTINCT o.customer_id)::DOUBLE/count(DISTINCT a.customer_id) night_conversion
FROM read_csv_auto('data/experiment_assignment.csv') a
LEFT JOIN clean_orders o ON a.customer_id=o.customer_id
 AND o.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AND o.is_night
GROUP BY 1;
