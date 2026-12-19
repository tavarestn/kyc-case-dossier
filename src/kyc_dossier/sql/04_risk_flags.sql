-- Rule-based red flags. Each row explains itself, so an analyst can verify it.
CREATE OR REPLACE TABLE risk_flags AS
WITH high_risk AS (
    SELECT customer_id,
           ROUND(SUM(amount_eur), 2) AS hr_value,
           COUNT(*)                  AS hr_count,
           STRING_AGG(DISTINCT counterparty_country, ', ') AS hr_countries
    FROM transactions
    WHERE counterparty_country IN ('IR','KP','MM','SY','AF','YE')
      AND date_diff('day', CAST(txn_date AS DATE), CAST($as_of AS DATE)) BETWEEN 0 AND 89
    GROUP BY customer_id
), near_threshold AS (
    SELECT customer_id, COUNT(*) AS n_near, COUNT(DISTINCT counterparty_name) AS n_senders
    FROM transactions
    WHERE direction = 'IN'
      AND amount_eur >= 0.85 * $threshold AND amount_eur < $threshold
      AND date_diff('day', CAST(txn_date AS DATE), CAST($as_of AS DATE)) BETWEEN 0 AND 89
    GROUP BY customer_id
)
SELECT customer_id, 'TURNOVER_MISMATCH' AS flag, 'HIGH' AS severity,
       'Average monthly inflow over 90 days is ' || turnover_ratio || 'x the declared turnover' AS evidence
FROM volume_windows WHERE turnover_ratio >= 2
UNION ALL
SELECT customer_id, 'HIGH_RISK_JURISDICTION', 'HIGH',
       hr_count || ' transactions worth EUR ' || hr_value || ' with ' || hr_countries || ' in 90 days'
FROM high_risk
UNION ALL
SELECT customer_id, 'POSSIBLE_STRUCTURING', 'MEDIUM',
       n_near || ' inbound payments from ' || n_senders || ' different senders between 85% and 100% of the EUR ' || CAST($threshold AS INTEGER) || ' threshold in 90 days'
FROM near_threshold WHERE n_near >= 20 AND n_senders >= 15
UNION ALL
SELECT customer_id, 'OWNERSHIP_GAP', 'MEDIUM',
       'Declared ownership totals ' || declared_ownership_pct || '%; remaining ownership is unexplained'
FROM ownership_summary WHERE declared_ownership_pct < 99.5
UNION ALL
SELECT customer_id, 'PEP_OWNER', 'HIGH',
       'At least one beneficial owner is flagged as a politically exposed person'
FROM ownership_summary WHERE has_pep_owner;
