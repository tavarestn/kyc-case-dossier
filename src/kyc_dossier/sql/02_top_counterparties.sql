-- Top five counterparties by value over the last 90 days, with their share of total flow.
CREATE OR REPLACE TABLE top_counterparties AS
WITH base AS (
    SELECT customer_id, counterparty_name, counterparty_country,
           SUM(amount_eur)                                   AS total_eur,
           COUNT(*)                                          AS txn_count,
           SUM(CASE WHEN direction = 'IN' THEN 1 ELSE 0 END) AS inbound_count
    FROM transactions
    WHERE CAST(txn_date AS DATE) <= CAST($as_of AS DATE)
      AND date_diff('day', CAST(txn_date AS DATE), CAST($as_of AS DATE)) < 90
    GROUP BY customer_id, counterparty_name, counterparty_country
), ranked AS (
    SELECT *,
           ROUND(100 * total_eur / SUM(total_eur) OVER (PARTITION BY customer_id), 1) AS share_pct,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY total_eur DESC)       AS rnk
    FROM base
)
SELECT customer_id, rnk, counterparty_name, counterparty_country,
       ROUND(total_eur, 2) AS total_eur, txn_count, inbound_count, share_pct
FROM ranked
WHERE rnk <= 5;
