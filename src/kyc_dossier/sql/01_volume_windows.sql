-- Inflows and outflows over 30, 60 and 90 days, compared with declared turnover.
CREATE OR REPLACE TABLE volume_windows AS
WITH t AS (
    SELECT customer_id, direction, amount_eur,
           date_diff('day', CAST(txn_date AS DATE), CAST($as_of AS DATE)) AS age_days
    FROM transactions
    WHERE CAST(txn_date AS DATE) <= CAST($as_of AS DATE)
)
SELECT
    c.customer_id,
    c.declared_monthly_turnover_eur,
    COALESCE(SUM(CASE WHEN direction = 'IN'  AND age_days < 30 THEN amount_eur END), 0) AS in_30d,
    COALESCE(SUM(CASE WHEN direction = 'OUT' AND age_days < 30 THEN amount_eur END), 0) AS out_30d,
    COALESCE(SUM(CASE WHEN direction = 'IN'  AND age_days < 60 THEN amount_eur END), 0) AS in_60d,
    COALESCE(SUM(CASE WHEN direction = 'OUT' AND age_days < 60 THEN amount_eur END), 0) AS out_60d,
    COALESCE(SUM(CASE WHEN direction = 'IN'  AND age_days < 90 THEN amount_eur END), 0) AS in_90d,
    COALESCE(SUM(CASE WHEN direction = 'OUT' AND age_days < 90 THEN amount_eur END), 0) AS out_90d,
    COUNT(CASE WHEN age_days < 90 THEN 1 END)                                           AS txn_count_90d,
    ROUND(COALESCE(SUM(CASE WHEN direction = 'IN' AND age_days < 90 THEN amount_eur END), 0) / 3, 2)
                                                                                         AS avg_monthly_in_90d,
    ROUND(COALESCE(SUM(CASE WHEN direction = 'IN' AND age_days < 90 THEN amount_eur END), 0) / 3
          / NULLIF(c.declared_monthly_turnover_eur, 0), 2)                               AS turnover_ratio
FROM customers c
LEFT JOIN t USING (customer_id)
GROUP BY c.customer_id, c.declared_monthly_turnover_eur;
