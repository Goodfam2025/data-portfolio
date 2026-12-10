#!/usr/bin/env python3
"""Deterministic synthetic seed generator for the fraud-rule backtesting case.

Builds a transactions table with a real but imperfect signal, so that a candidate
rule can have genuinely good precision without being perfect — which is the whole
point of backtesting it instead of trusting it.

Fixed seed: every run produces identical output.
"""

from __future__ import annotations

import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

SEED = 20261210
DAYS = 60
PER_DAY = 900
START = date(2026, 9, 1)

CHANNELS = ("ach", "card", "wire")
CHANNEL_WEIGHTS = (0.55, 0.35, 0.10)


def fraud_probability(amount_cents: int, prior_returns: int, age_days: int) -> float:
    """A deliberately imperfect fraud signal.

    Fraud is more likely with a higher amount, more prior returns, and a newer
    account. The interaction term is the strongest effect — which is exactly what
    makes the candidate rule look good, and why the overlap and threshold checks
    still matter.
    """
    p = 0.004
    if prior_returns >= 3:
        p += 0.010
    if age_days < 30:
        p += 0.012
    if amount_cents >= 250_000:
        p += 0.006
    if prior_returns >= 3 and age_days < 30:
        p += 0.450
    if prior_returns >= 5 and amount_cents >= 100_000:
        p += 0.030
    return min(p, 0.85)


def generate(conn: sqlite3.Connection) -> None:
    rng = random.Random(SEED)
    txn_rows: list[tuple] = []
    txn_id = 1
    account_seq = 1

    for day_offset in range(DAYS):
        txn_date = (START + timedelta(days=day_offset)).isoformat()
        # Weekends are quieter.
        dow = (START + timedelta(days=day_offset)).weekday()
        volume = int(PER_DAY * (0.55 if dow >= 5 else 1.0))

        for _ in range(volume):
            # Accounts are reused, but many are new.
            if rng.random() < 0.45:
                account_id = account_seq
                account_seq += 1
                age = rng.randint(0, 45)
            else:
                account_id = rng.randint(1, max(1, account_seq - 1))
                age = rng.randint(0, 1400)

            prior_returns = min(int(rng.expovariate(0.45)), 9)

            # Amount: mostly small, with a right tail.
            base = rng.lognormvariate(5.4, 1.0)
            amount_cents = max(500, int(base * 100))

            channel = rng.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0]

            p = fraud_probability(amount_cents, prior_returns, age)
            is_fraud = 1 if rng.random() < p else 0

            # Outcomes are not known immediately; fraud gets investigated more often.
            outcome_known = 1 if rng.random() < (0.92 if is_fraud else 0.68) else 0
            confirmed = is_fraud if outcome_known else 0

            txn_rows.append(
                (
                    txn_id,
                    account_id,
                    txn_date,
                    amount_cents,
                    channel,
                    prior_returns,
                    age,
                    outcome_known,
                    confirmed,
                )
            )
            txn_id += 1

    conn.executemany(
        "INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?)", txn_rows
    )

    # Live production rules.
    live: list[tuple] = []
    alert_id = 1
    for row in txn_rows:
        (tid, _acct, txn_date, amount, channel, prior_returns, _age, _ok, _conf) = row
        hit = None
        if amount >= 400_000:
            hit = "LIVE-01"
        elif prior_returns >= 5:
            hit = "LIVE-02"
        elif channel == "wire" and amount >= 100_000:
            hit = "LIVE-03"
        if hit:
            live.append((alert_id, hit, tid, txn_date))
            alert_id += 1

    conn.executemany("INSERT INTO live_alerts VALUES (?,?,?,?)", live)

    # Candidate rule threshold, evaluated across a grid.
    grid = [
        (50_000, 0),
        (100_000, 0),
        (150_000, 0),
        (200_000, 0),
        (250_000, 1),
        (300_000, 0),
        (400_000, 0),
        (500_000, 0),
    ]
    conn.executemany("INSERT INTO threshold_grid VALUES (?,?)", grid)
    conn.executemany(
        "INSERT INTO candidate_rule VALUES (?,?)",
        [("NEW-01", t) for t, chosen in grid if chosen],
    )
    conn.commit()


def main() -> int:
    db_path = Path(sys.argv[1] if len(sys.argv) > 1 else "fraud_backtest.db")
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript((Path(__file__).resolve().parent.parent / "schema.sql").read_text())
    generate(conn)
    total = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    fraud = conn.execute("SELECT SUM(is_confirmed_fraud) FROM transactions").fetchone()[0]
    live = conn.execute("SELECT COUNT(*) FROM live_alerts").fetchone()[0]
    print(f"transactions={total} confirmed_fraud={fraud} live_alerts={live} -> {db_path.name}")
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
