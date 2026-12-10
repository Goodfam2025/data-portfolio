-- Return and credit alignment.
--
-- This is the query that found more real problems than any chart. A return with
-- no credit is money the customer was charged for product they did not keep. A
-- credit with no return is money given away with no physical event behind it.
-- Both are loss, and neither shows up in a loss chart because neither is a loss
-- *event* — they are a gap between two systems.
--
-- Three buckets:
--   1. returns with no credit at all
--   2. credits with no matching return
--   3. returns credited more than 21 days after the return date

-- ── 1. returns never credited ───────────────────────────────────────────────
SELECT
    'return without credit' AS bucket,
    COUNT(*)                AS events,
    SUM(r.pieces)           AS pieces,
    ROUND(SUM(r.pieces) * 1000.0 /
          (SELECT SUM(pieces_shipped) FROM fact_route_volume), 3) AS pieces_per_1k_shipped
FROM stg_return r
LEFT JOIN stg_credit c ON c.invoice_no = r.invoice_no
WHERE c.credit_id IS NULL;

-- ── 2. credits with no return behind them ──────────────────────────────────
SELECT
    'credit without return' AS bucket,
    COUNT(*)                AS events,
    SUM(c.pieces)           AS pieces,
    ROUND(SUM(c.dollars), 2) AS dollars
FROM stg_credit c
LEFT JOIN stg_return r ON r.invoice_no = c.invoice_no
WHERE r.return_id IS NULL;

-- ── 3. late credits (the clock problem that makes trend lines lie) ─────────
-- A return in week 40 can produce a credit in week 42. Report them in the week
-- they were recorded and the trend improves for no operational reason, then
-- spikes two weeks later. Measuring the lag is how you decide whether to
-- restate history or accept the noise.
-- Note the two joins to dim_date and the arithmetic on date_iso, not date_key.
-- date_key is yyyymmdd, so (c.date_key - r.date_key) returns 20230736-20230701
-- shaped nonsense rather than a day count. It is the single easiest way to
-- produce a lag report that is confidently wrong.
SELECT
    r.route_id,
    rd.fiscal_year,
    COUNT(*)                                                        AS late_credits,
    ROUND(AVG(julianday(cd.date_iso) - julianday(rd.date_iso)), 1)   AS avg_days_late,
    MAX(julianday(cd.date_iso) - julianday(rd.date_iso))             AS max_days_late
FROM stg_return r
JOIN stg_credit c ON c.invoice_no = r.invoice_no
JOIN dim_date  rd ON rd.date_key  = r.date_key   -- return date
JOIN dim_date  cd ON cd.date_key  = c.date_key   -- credit date
WHERE (julianday(cd.date_iso) - julianday(rd.date_iso)) > 21
GROUP BY r.route_id, rd.fiscal_year
ORDER BY late_credits DESC;

-- Portability notes
--   Date arithmetic differs by dialect and is the one thing here that does not
--   port directly:
--     SQLite      : date_a - date_b            (integers, as above)
--     PostgreSQL  : (date_a - date_b)          (interval -> use EXTRACT(DAY FROM ...))
--     Snowflake   : DATEDIFF('day', date_b, date_a)
--   The join and anti-join logic is identical everywhere.
