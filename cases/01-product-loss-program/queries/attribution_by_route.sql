-- Loss per 1,000 pieces by route, FY24 vs FY25, with direction of travel.
--
-- Why per 1,000 pieces rather than dollars: dollars conflate volume with
-- performance, so a big week always looks worse than a small one no matter how
-- well it went. Normalising makes weeks and routes comparable.
--
-- The volume floor is not cosmetic. A route with 400 pieces and a route with
-- 400,000 can produce the same rate and mean entirely different things; ranking
-- them together invites someone to chase a rate built on nothing.

WITH route_fy AS (
    SELECT
        r.route_code,
        d.fiscal_year,
        SUM(f.loss_pieces)  AS loss_pieces,
        SUM(f.loss_dollars) AS loss_dollars
    FROM fact_loss_line f
    JOIN dim_date  d ON d.date_key  = f.date_key
    JOIN dim_route r ON r.route_id  = f.route_id
    GROUP BY r.route_code, d.fiscal_year
),
volume_fy AS (
    SELECT
        r.route_code,
        d.fiscal_year,
        SUM(v.pieces_shipped) AS pieces_shipped
    FROM fact_route_volume v
    JOIN dim_date  d ON d.date_key = v.date_key
    JOIN dim_route r ON r.route_id = v.route_id
    GROUP BY r.route_code, d.fiscal_year
),
joined AS (
    SELECT
        v.route_code,
        v.fiscal_year,
        v.pieces_shipped,
        COALESCE(l.loss_pieces, 0)                       AS loss_pieces,
        ROUND(COALESCE(l.loss_pieces, 0) * 1000.0
              / NULLIF(v.pieces_shipped, 0), 3)          AS loss_per_1k
    FROM volume_fy v
    LEFT JOIN route_fy l
           ON l.route_code = v.route_code
          AND l.fiscal_year = v.fiscal_year
)
SELECT
    route_code,
    MAX(CASE WHEN fiscal_year = 'FY24' THEN loss_per_1k END) AS fy24_rate,
    MAX(CASE WHEN fiscal_year = 'FY25' THEN loss_per_1k END) AS fy25_rate,
    ROUND(
        (MAX(CASE WHEN fiscal_year = 'FY25' THEN loss_per_1k END)
       - MAX(CASE WHEN fiscal_year = 'FY24' THEN loss_per_1k END))
      * 100.0
      / NULLIF(MAX(CASE WHEN fiscal_year = 'FY24' THEN loss_per_1k END), 0)
    , 1)                                                     AS pct_change,
    SUM(CASE WHEN fiscal_year = 'FY25' THEN pieces_shipped END) AS fy25_pieces
FROM joined
GROUP BY route_code
HAVING SUM(CASE WHEN fiscal_year = 'FY25' THEN pieces_shipped END) >= 10000
ORDER BY pct_change DESC;   -- worst direction of travel first

-- Portability notes
--   PostgreSQL / Snowflake: identical except ROUND(numeric, n) typing; alias the
--   CTE columns explicitly. NULLIF behaves the same in all three.
--   Snowflake: MAX(CASE WHEN ...) works; DIV0NULL() is the local idiom if you
--   prefer it to NULLIF.
