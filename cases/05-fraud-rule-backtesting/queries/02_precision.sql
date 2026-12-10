-- Check 2 — PRECISION AGAINST KNOWN OUTCOMES
-- Of the alerts the rule would have raised where the outcome is actually known,
-- how many were confirmed fraud? Alerts with no resolved outcome are reported
-- separately rather than counted as failures — they are not yet evidence either way.
--
-- This is the number that decides whether investigators will keep taking the rule
-- seriously. A rule that is wrong most of the time teaches the queue to ignore it.

WITH candidate_alerts AS (
    SELECT t.txn_id, t.outcome_known, t.is_confirmed_fraud
    FROM transactions t
    JOIN candidate_rule c ON 1 = 1
    WHERE t.amount_cents     >= c.threshold_cents
      AND t.prior_returns    >= 3
      AND t.account_age_days <  30
)
SELECT
    COUNT(*)                                                    AS alerts,
    SUM(outcome_known)                                          AS outcome_known,
    COUNT(*) - SUM(outcome_known)                               AS unresolved,
    SUM(is_confirmed_fraud)                                     AS confirmed_fraud,
    ROUND(1.0 * SUM(is_confirmed_fraud)
          / NULLIF(SUM(outcome_known), 0), 3)                   AS precision_on_known,
    ROUND(100.0 * SUM(outcome_known) / COUNT(*), 1)             AS pct_resolved
FROM candidate_alerts;
