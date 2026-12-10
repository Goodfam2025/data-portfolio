-- Check 1 — ALERT VOLUME
-- Before asking whether a rule is accurate, ask whether the queue can survive it.
-- A rule that is right 90% of the time but generates 40,000 alerts is not a rule,
-- it is a backlog.
--
-- Compares the candidate rule's projected daily volume against the live queue it
-- would be added to.

WITH candidate_alerts AS (
    SELECT t.txn_id, t.txn_date
    FROM transactions t
    JOIN candidate_rule c ON 1 = 1
    WHERE t.amount_cents     >= c.threshold_cents
      AND t.prior_returns    >= 3
      AND t.account_age_days <  30
),
alert_events AS (
    SELECT 'live rules (3)' AS alert_source, alert_date AS txn_date FROM live_alerts
    UNION ALL
    SELECT 'candidate NEW-01',             txn_date FROM candidate_alerts
),
daily AS (
    SELECT alert_source, txn_date, COUNT(*) AS alerts_that_day
    FROM alert_events
    GROUP BY alert_source, txn_date
)
SELECT
    alert_source,
    SUM(alerts_that_day)                          AS alerts,
    COUNT(*)                                      AS active_days,
    ROUND(1.0 * SUM(alerts_that_day) / COUNT(*), 1) AS alerts_per_day,
    MAX(alerts_that_day)                          AS busiest_day
FROM daily
GROUP BY alert_source
ORDER BY alert_source DESC;
