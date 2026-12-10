-- Check 3 — OVERLAP WITH EXISTING RULES
-- The check that kills more bad ideas than the other three combined.
--
-- A candidate rule can look excellent in isolation and still be worthless: if 80%
-- of its alerts are transactions the live queue is already alerting on, it adds
-- 20% new work and 100% new noise. The marginal value of a rule is the alerts it
-- raises that nothing else raises.

WITH candidate_alerts AS (
    SELECT t.txn_id
    FROM transactions t
    JOIN candidate_rule c ON 1 = 1
    WHERE t.amount_cents     >= c.threshold_cents
      AND t.prior_returns    >= 3
      AND t.account_age_days <  30
),
already AS (
    SELECT DISTINCT la.txn_id
    FROM live_alerts la
    JOIN candidate_alerts ca ON ca.txn_id = la.txn_id
)
SELECT
    (SELECT COUNT(*) FROM candidate_alerts)                     AS candidate_alerts,
    (SELECT COUNT(*) FROM already)                              AS already_alerted,
    (SELECT COUNT(*) FROM candidate_alerts)
        - (SELECT COUNT(*) FROM already)                        AS net_new_alerts,
    ROUND(100.0 * (SELECT COUNT(*) FROM already)
          / NULLIF((SELECT COUNT(*) FROM candidate_alerts), 0), 1) AS pct_redundant;
