-- Check 4 — THRESHOLD SENSITIVITY
-- A rule's precision and volume are both functions of its threshold. Reporting a
-- single number hides the trade-off that actually decides the setting.
--
-- Read this table as: pick the row that the queue can survive. If no row is both
-- affordable and accurate, the rule is not ready — that is a valid answer and it
-- is the answer most of the time.

WITH candidates AS (
    SELECT
        g.threshold_cents,
        g.is_chosen,
        t.txn_id,
        t.outcome_known,
        t.is_confirmed_fraud
    FROM threshold_grid g
    JOIN transactions t
      ON t.amount_cents     >= g.threshold_cents
     AND t.prior_returns    >= 3
     AND t.account_age_days <  30
),
live AS (
    SELECT DISTINCT txn_id FROM live_alerts
)
SELECT
    c.threshold_cents / 100                                AS threshold_dollars,
    CASE WHEN MAX(c.is_chosen) = 1 THEN 'yes' ELSE '' END  AS chosen,
    COUNT(*)                                               AS alerts,
    SUM(c.outcome_known)                                   AS resolved,
    SUM(c.is_confirmed_fraud)                              AS confirmed_fraud,
    ROUND(1.0 * SUM(c.is_confirmed_fraud)
          / NULLIF(SUM(c.outcome_known), 0), 3)            AS precision,
    SUM(CASE WHEN live.txn_id IS NOT NULL THEN 1 ELSE 0 END) AS redundant,
    ROUND(100.0 * SUM(CASE WHEN live.txn_id IS NOT NULL THEN 1 ELSE 0 END)
          / COUNT(*), 1)                                   AS pct_redundant
FROM candidates c
LEFT JOIN live ON live.txn_id = c.txn_id
GROUP BY c.threshold_cents
ORDER BY c.threshold_cents;
