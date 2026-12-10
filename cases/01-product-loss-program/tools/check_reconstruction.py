#!/usr/bin/env python3
"""Verify the case-01 reconstruction builds and reproduces its stated result.

Run from cases/01-product-loss-program:

    python3 tools/check_reconstruction.py

Exits non-zero if anything is off. An in-memory database is used, so nothing is
written to disk. This is the same check I would want on a real reporting model:
if the numbers move, something changed, and I want to know which.
"""
import pathlib
import sqlite3
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent

FY24_MIN, FY25_MIN = 1.20, 1.45      # loss pieces per 1,000 shipped, FY24
CHANGE_TARGET = -75.0                # stated result
CHANGE_TOLERANCE = 3.0               # percentage points

FAILURES = []


def check(condition: bool, message: str) -> None:
    status = "ok  " if condition else "FAIL"
    print(f"  [{status}] {message}")
    if not condition:
        FAILURES.append(message)


def main() -> int:
    script = (HERE / "schema.sql").read_text() + (HERE / "seed.sql").read_text()
    db = sqlite3.connect(":memory:")
    db.executescript(script)
    print("Build")
    check(True, "schema.sql + seed.sql apply cleanly")

    print("\nFact grain")
    dupes = db.execute(
        "SELECT COUNT(*) FROM (SELECT date_key, route_id FROM fact_route_volume"
        " GROUP BY 1,2 HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    check(dupes == 0, "fact_route_volume is unique on (date_key, route_id)")

    negatives = db.execute(
        "SELECT COUNT(*) FROM fact_loss_line WHERE loss_pieces < 0 OR loss_dollars < 0"
    ).fetchone()[0]
    check(negatives == 0, "no negative loss rows")

    orphans = db.execute(
        "SELECT COUNT(*) FROM fact_loss_line f"
        " LEFT JOIN dim_route r ON r.route_id = f.route_id"
        " WHERE r.route_id IS NULL"
    ).fetchone()[0]
    check(orphans == 0, "every loss row resolves to a dimension row")

    print("\nReconstruction reproduces the stated direction and magnitude")
    rows = db.execute("""
        SELECT d.fiscal_year,
               SUM(f.loss_pieces) * 1000.0 / (
                 SELECT SUM(v.pieces_shipped) FROM fact_route_volume v
                 JOIN dim_date dd ON dd.date_key = v.date_key
                 WHERE dd.fiscal_year = d.fiscal_year
               ) AS loss_per_1k
        FROM fact_loss_line f
        JOIN dim_date d ON d.date_key = f.date_key
        GROUP BY 1
    """).fetchall()
    rates = {fy: round(rate, 3) for fy, rate in rows}
    check(set(rates) == {"FY24", "FY25"}, f"both fiscal years present: {rates}")

    chg = (rates["FY25"] - rates["FY24"]) / rates["FY24"] * 100
    print(f"      FY24 {rates['FY24']} -> FY25 {rates['FY25']} per 1,000 = {chg:+.1f}%")
    check(abs(chg - CHANGE_TARGET) <= CHANGE_TOLERANCE,
          f"year-over-year change is {CHANGE_TARGET}% +/- {CHANGE_TOLERANCE}pp")
    check(rates["FY24"] > rates["FY25"], "FY25 is an improvement over FY24")

    print("\nAlignment query has something to say")
    no_credit = db.execute(
        "SELECT COUNT(*) FROM stg_return r LEFT JOIN stg_credit c"
        " ON c.invoice_no = r.invoice_no WHERE c.credit_id IS NULL"
    ).fetchone()[0]
    no_return = db.execute(
        "SELECT COUNT(*) FROM stg_credit c LEFT JOIN stg_return r"
        " ON r.invoice_no = c.invoice_no WHERE r.return_id IS NULL"
    ).fetchone()[0]
    check(no_credit > 0, f"returns without a credit exist ({no_credit} rows)")
    check(no_return > 0, f"credits without a return exist ({no_return} rows)")

    late = db.execute(
        "SELECT COUNT(*) FROM stg_return r JOIN stg_credit c"
        " ON c.invoice_no = r.invoice_no WHERE (c.date_key - r.date_key) > 21"
    ).fetchone()[0]
    check(late > 0, f"late credits exist, so the lag bucket is not empty ({late} rows)")

    print()
    if FAILURES:
        print(f"FAILED: {len(FAILURES)} check(s)")
        return 1
    print("PASS — reconstruction builds and reproduces the recorded result")
    return 0


if __name__ == "__main__":
    sys.exit(main())
