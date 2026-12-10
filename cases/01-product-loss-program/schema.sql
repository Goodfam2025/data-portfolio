-- Case 01 — product-loss model
-- Dialect: SQLite (portable to PostgreSQL / Snowflake with type changes noted inline).
--
-- Grain rules:
--   fact_loss_line     one row per loss event, at line level
--   fact_route_volume  one row per route per week (the denominator)
--
-- The denominator is deliberately a separate fact table. Shipping volume and
-- loss events arrive from different systems at different cadences; putting
-- pieces_shipped on the loss line would double-count it once per loss event.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_loss_line;
DROP TABLE IF EXISTS fact_route_volume;
DROP TABLE IF EXISTS stg_credit;
DROP TABLE IF EXISTS stg_return;
DROP TABLE IF EXISTS dim_reason;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_driver;
DROP TABLE IF EXISTS dim_route;
DROP TABLE IF EXISTS dim_date;

-- ── dimensions ─────────────────────────────────────────────────────────────

CREATE TABLE dim_date (
  date_key    INTEGER PRIMARY KEY,     -- yyyymmdd
  date_iso    TEXT    NOT NULL,
  fiscal_year TEXT    NOT NULL,        -- e.g. 'FY24'
  week_no     INTEGER NOT NULL
);

CREATE TABLE dim_route (
  route_id    INTEGER PRIMARY KEY,
  route_code  TEXT    NOT NULL UNIQUE, -- e.g. 'R-014'
  description TEXT    NOT NULL
);

CREATE TABLE dim_driver (
  driver_id   INTEGER PRIMARY KEY,
  driver_code TEXT    NOT NULL UNIQUE  -- synthetic; never a real employee id
);

CREATE TABLE dim_customer (
  customer_id   INTEGER PRIMARY KEY,
  customer_code TEXT    NOT NULL UNIQUE,
  segment       TEXT    NOT NULL       -- 'Grocery', 'Restaurant', 'Healthcare', ...
);

-- The dimension people skip. Storing *why* as a real dimension, rather than
-- three overloaded text columns, is what makes "which reason is growing" a
-- question the model can answer.
CREATE TABLE dim_reason (
  reason_id     INTEGER PRIMARY KEY,
  reason_group  TEXT NOT NULL,          -- 'Damage', 'Return', 'Short Ship', 'Unaccounted'
  reason_detail TEXT NOT NULL
);

-- ── staging (as received, before agreement on grain) ───────────────────────

-- Returns: one row per returned shipment line, with the invoice it came off.
CREATE TABLE stg_return (
  return_id   INTEGER PRIMARY KEY,
  date_key    INTEGER NOT NULL REFERENCES dim_date(date_key),
  route_id    INTEGER NOT NULL REFERENCES dim_route(route_id),
  customer_id INTEGER NOT NULL REFERENCES dim_customer(customer_id),
  invoice_no  TEXT    NOT NULL,
  pieces      INTEGER NOT NULL CHECK (pieces > 0)
);

-- Credits: the money side, recorded by a different team, usually days later.
-- Not every return produces a credit, and not every credit has a return.
CREATE TABLE stg_credit (
  credit_id  INTEGER PRIMARY KEY,
  date_key   INTEGER NOT NULL REFERENCES dim_date(date_key),
  invoice_no TEXT    NOT NULL,
  pieces     INTEGER NOT NULL,
  dollars    REAL    NOT NULL
);

-- ── facts ──────────────────────────────────────────────────────────────────

CREATE TABLE fact_loss_line (
  loss_id     INTEGER PRIMARY KEY,
  date_key    INTEGER NOT NULL REFERENCES dim_date(date_key),
  route_id    INTEGER NOT NULL REFERENCES dim_route(route_id),
  driver_id   INTEGER          REFERENCES dim_driver(driver_id),  -- NULL when unattributable
  customer_id INTEGER NOT NULL REFERENCES dim_customer(customer_id),
  reason_id   INTEGER NOT NULL REFERENCES dim_reason(reason_id),
  loss_pieces INTEGER NOT NULL CHECK (loss_pieces >= 0),
  loss_dollars REAL   NOT NULL CHECK (loss_dollars >= 0)
);

CREATE TABLE fact_route_volume (
  date_key       INTEGER NOT NULL REFERENCES dim_date(date_key),
  route_id       INTEGER NOT NULL REFERENCES dim_route(route_id),
  pieces_shipped INTEGER NOT NULL CHECK (pieces_shipped >= 0),
  PRIMARY KEY (date_key, route_id)
);

CREATE INDEX idx_loss_route ON fact_loss_line(route_id, date_key);
CREATE INDEX idx_loss_reason ON fact_loss_line(reason_id);
CREATE INDEX idx_volume_route ON fact_route_volume(route_id, date_key);
