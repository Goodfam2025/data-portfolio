-- Case 05 — synthetic transaction table for fraud-rule backtesting
-- Grain: one row per transaction.
-- Nothing here is real. See ../../DATA_POLICY.md.

DROP TABLE IF EXISTS transactions;
CREATE TABLE transactions (
    txn_id           INTEGER PRIMARY KEY,
    account_id       INTEGER NOT NULL,
    txn_date         TEXT    NOT NULL,          -- YYYY-MM-DD
    amount_cents     INTEGER NOT NULL CHECK (amount_cents > 0),
    channel          TEXT    NOT NULL CHECK (channel IN ('ach', 'card', 'wire')),
    prior_returns    INTEGER NOT NULL CHECK (prior_returns >= 0),
    account_age_days INTEGER NOT NULL CHECK (account_age_days >= 0),
    outcome_known    INTEGER NOT NULL CHECK (outcome_known IN (0, 1)),
    is_confirmed_fraud INTEGER NOT NULL CHECK (is_confirmed_fraud IN (0, 1)),
    CHECK (outcome_known = 0 OR is_confirmed_fraud IN (0, 1)),
    CHECK (outcome_known = 1 OR is_confirmed_fraud = 0)
);

CREATE INDEX idx_txn_date ON transactions (txn_date);
CREATE INDEX idx_txn_account ON transactions (account_id);

-- Alerts already produced by rules currently live in production.
DROP TABLE IF EXISTS live_alerts;
CREATE TABLE live_alerts (
    alert_id   INTEGER PRIMARY KEY,
    rule_id    TEXT    NOT NULL,
    txn_id     INTEGER NOT NULL REFERENCES transactions (txn_id),
    alert_date TEXT    NOT NULL
);

CREATE INDEX idx_live_alerts_txn ON live_alerts (txn_id);

-- The candidate rule under test: amount >= threshold AND prior_returns >= 3
-- AND account_age_days < 30. Only the threshold is being tuned.
DROP TABLE IF EXISTS candidate_rule;
CREATE TABLE candidate_rule (
    rule_id         TEXT    NOT NULL,
    threshold_cents INTEGER NOT NULL
);

-- Thresholds to evaluate. The chosen one is marked.
DROP TABLE IF EXISTS threshold_grid;
CREATE TABLE threshold_grid (
    threshold_cents INTEGER PRIMARY KEY,
    is_chosen       INTEGER NOT NULL CHECK (is_chosen IN (0, 1))
);
