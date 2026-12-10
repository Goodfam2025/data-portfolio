#!/usr/bin/env python3
"""Verification for the fraud-rule backtesting case.

Builds the synthetic dataset in memory, runs the four checks, and asserts the
invariants that make the method meaningful. If any of these break, the case study
is wrong, not the reader.

Exit code 0 on PASS.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE_DIR = HERE.parent
sys.path.insert(0, str(HERE))

import generate_seed  # noqa: E402

CHOSEN_PRECISION_FLOOR = 0.40
MAX_REDUNDANCY_PCT = 70.0


def build() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript((CASE_DIR / "schema.sql").read_text())
    generate_seed.generate(conn)
    return conn


def fail(msg: str) -> int:
    print(f"  [FAIL] {msg}")
    return 1


def main() -> int:
    conn = build()
    errors = 0

    print("Dataset")
    total = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    fraud = conn.execute("SELECT SUM(is_confirmed_fraud) FROM transactions").fetchone()[0]
    live = conn.execute("SELECT COUNT(*) FROM live_alerts").fetchone()[0]
    print(f"  transactions ...................... {total}")
    print(f"  confirmed fraud ................... {fraud}")
    print(f"  live alerts ....................... {live}")
    if total < 10_000:
        errors += fail("dataset is too small to be a meaningful test")

    print("Referential integrity")
    orphans = conn.execute(
        "SELECT COUNT(*) FROM live_alerts la "
        "LEFT JOIN transactions t ON t.txn_id = la.txn_id WHERE t.txn_id IS NULL"
    ).fetchone()[0]
    print(f"  live alerts with no transaction .... {orphans}")
    if orphans:
        errors += fail(f"{orphans} live alerts reference a missing transaction")

    print("Check 1: alert volume")
    cand_daily = conn.execute(
        """
        SELECT COUNT(*), COUNT(DISTINCT t.txn_date)
        FROM transactions t JOIN candidate_rule c ON 1=1
        WHERE t.amount_cents >= c.threshold_cents
          AND t.prior_returns >= 3
          AND t.account_age_days < 30
        """
    ).fetchone()
    cand_total, cand_days = cand_daily
    print(f"  candidate alerts .................. {cand_total}")
    print(f"  candidate alerts per day .......... {cand_total / max(cand_days, 1):.1f}")
    if cand_total == 0:
        errors += fail("candidate rule never fires, so there is nothing to backtest")

    print("Check 2: precision on known outcomes")
    p = conn.execute(
        """
        SELECT COUNT(*), SUM(outcome_known), SUM(is_confirmed_fraud)
        FROM transactions t JOIN candidate_rule c ON 1=1
        WHERE t.amount_cents >= c.threshold_cents
          AND t.prior_returns >= 3
          AND t.account_age_days < 30
        """
    ).fetchone()
    alerts, resolved, confirmed = p
    precision = confirmed / resolved if resolved else 0.0
    print(f"  alerts ............................ {alerts}")
    print(f"  resolved .......................... {resolved}")
    print(f"  confirmed fraud ................... {confirmed}")
    print(f"  precision on resolved ............. {precision:.3f}")
    if precision < CHOSEN_PRECISION_FLOOR:
        errors += fail(
            f"precision {precision:.3f} below floor {CHOSEN_PRECISION_FLOOR}, so the rule is not worth shipping"
        )

    print("Check 3: overlap with live rules")
    redundant = conn.execute(
        """
        SELECT COUNT(DISTINCT la.txn_id)
        FROM live_alerts la
        JOIN transactions t ON t.txn_id = la.txn_id
        JOIN candidate_rule c ON 1=1
        WHERE t.amount_cents >= c.threshold_cents
          AND t.prior_returns >= 3
          AND t.account_age_days < 30
        """
    ).fetchone()[0]
    pct = 100.0 * redundant / alerts if alerts else 0.0
    print(f"  already alerted ................... {redundant}")
    print(f"  percent redundant ................. {pct:.1f}%")
    print(f"  net new alerts .................... {alerts - redundant}")
    if pct >= MAX_REDUNDANCY_PCT:
        errors += fail(
            f"redundancy {pct:.1f}% at or above {MAX_REDUNDANCY_PCT}%, so the rule re-raises the existing queue"
        )

    print("Check 4: threshold sensitivity")
    rows = conn.execute(
        """
        SELECT g.threshold_cents, COUNT(*)
        FROM threshold_grid g
        JOIN transactions t
          ON t.amount_cents >= g.threshold_cents
         AND t.prior_returns >= 3
         AND t.account_age_days < 30
        GROUP BY g.threshold_cents
        ORDER BY g.threshold_cents
        """
    ).fetchall()
    for threshold_cents, n in rows:
        print(f"  ${threshold_cents/100:>8,.0f} .................... {n:>6} alerts")
    counts = [n for _t, n in rows]
    if counts != sorted(counts, reverse=True):
        errors += fail("alert volume is not monotonically decreasing as the threshold rises")
    if len(rows) < 3:
        errors += fail("threshold grid needs at least three points to show a trade-off")

    conn.close()

    print()
    if errors:
        print(f"FAIL: {errors} assertion(s) failed")
        return 1
    print("PASS: backtest builds, the rule has signal, and it is not redundant")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
