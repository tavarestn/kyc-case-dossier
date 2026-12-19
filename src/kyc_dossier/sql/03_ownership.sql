-- Ownership structure: declared total, owners at or above the 25% UBO threshold, PEP exposure.
CREATE OR REPLACE TABLE ownership_summary AS
SELECT
    customer_id,
    ROUND(SUM(ownership_pct), 1)                               AS declared_ownership_pct,
    COUNT(*)                                                   AS owners_declared,
    SUM(CASE WHEN ownership_pct >= 25 THEN 1 ELSE 0 END)       AS ubos_25pct,
    BOOL_OR(is_pep)                                            AS has_pep_owner,
    STRING_AGG(owner_name || ' (' || ownership_pct || '%)', '; ' ORDER BY ownership_pct DESC) AS owners_list
FROM owners
GROUP BY customer_id;
