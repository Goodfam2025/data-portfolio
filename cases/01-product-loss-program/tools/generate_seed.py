#!/usr/bin/env python3
"""Generate the synthetic seed data for case 01.

Deterministic: same seed, same output, so a reviewer can regenerate and confirm
nothing was hand-edited to flatter the numbers.

Design targets (so the case study's stated result is reproducible):
  FY24  ~1.30 loss pieces per 1,000 shipped
  FY25  ~0.32 loss pieces per 1,000 shipped   -> about -75% year over year

That is roughly 1.3% of pieces lost in FY24 falling to 0.32% in FY25, which is
in the plausible range for food distribution. Deliberately NOT tuned to hit the
dollar figure in the case study ($0.14 -> $0.035 per piece): that is a real
result from a real operation, and this is a reconstruction of the method.

Calendar note: date_key is yyyymmdd for readability, which means you must never
do arithmetic on it. Adding 35 to 20230701 gives 20230736 -- not a date. Day
math happens on date_iso (julianday() in SQL, datetime in Python). This is a
mistake that produces silently wrong lag buckets, so the model carries a
six-week tail in dim_date to catch late credits instead of dropping them.

Every identifier here is fabricated. See ../../DATA_POLICY.md.
"""
import datetime
import random

SEED = 20261028
OUT = "seed.sql"

ROUTE_NAMES = [
    "North Loop", "South Industrial", "Downtown Core", "Airport Corridor",
    "West Retail", "East Restaurant", "University", "Medical District",
    "Suburban A", "Suburban B", "Regional 01", "Regional 02",
]
SEGMENTS = ["Grocery", "Restaurant", "Healthcare", "Education", "Convenience"]

REASONS = {
    "Damage": ["Crushed in trailer", "Dropped at dock", "Pallet collapse", "Temperature excursion"],
    "Return": ["Refused at delivery", "Short shelf life", "Wrong item shipped", "Ordered in error"],
    "Short Ship": ["Out of stock", "Pick error"],
    "Unaccounted": ["Unexplained variance", "Cycle count adjustment"],
}

RATE_PER_1K = {"FY24": 1.40, "FY25": 0.453}

# Route-level multiplier: a handful of routes are genuinely worse than the fleet.
ROUTE_QUALITY = {1: 1.00, 2: 1.35, 3: 0.85, 4: 1.10, 5: 0.70, 6: 1.20,
                 7: 0.65, 8: 1.50, 9: 0.90, 10: 0.95, 11: 1.15, 12: 1.05}

# How much of a route's FY24 excess carried into FY25. 1.0 keeps its relative
# position; 0.2 means it was fixed hard; 1.1 means it got WORSE relative to the
# fleet and is the route to ask about first. Without this the ranking is flat
# and tells nobody anything.
IMPROVEMENT = {1: 0.55, 2: 1.10, 3: 0.75, 4: 0.40, 5: 0.95, 6: 0.30,
               7: 0.85, 8: 0.35, 9: 0.20, 10: 1.05, 11: 0.65, 12: 0.50}


def build_calendar():
    """104 operating weeks plus a 6-week tail for trailing credits."""
    weeks, day = [], datetime.date(2023, 7, 1)
    for i in range(110):
        fy = "FY24" if i < 52 else ("FY25" if i < 104 else "FY26")
        weeks.append({"idx": i, "date_key": int(day.strftime("%Y%m%d")),
                      "date_iso": day.isoformat(), "fiscal_year": fy,
                      "week_no": (i % 52) + 1})
        day += datetime.timedelta(days=7)
    return weeks


def main() -> None:
    rnd = random.Random(SEED)
    weeks = build_calendar()
    operating = [w for w in weeks if w["fiscal_year"] in RATE_PER_1K]

    routes = [(i, f"R-{i:03d}", name) for i, name in enumerate(ROUTE_NAMES, start=1)]
    drivers = [(i, f"DR-{i:02d}") for i in range(1, 25)]
    customers = [(i, f"C-{i:03d}", SEGMENTS[i % len(SEGMENTS)]) for i in range(1, 61)]

    reasons, rid = [], 1
    for group, details in REASONS.items():
        for detail in details:
            reasons.append((rid, group, detail))
            rid += 1
    return_reasons = [r for r in reasons if r[1] == "Return"]

    volume, loss, returns, credits = [], [], [], []
    loss_id = ret_id = cred_id = 1

    def week_after(idx: int, n: int) -> dict:
        """n weeks after week idx, clamped to the end of the calendar."""
        return weeks[min(idx + n, len(weeks) - 1)]

    for week in operating:
        fy = week["fiscal_year"]
        rate = RATE_PER_1K[fy]
        for route_id, _code, _name in routes:
            shipped = rnd.randint(1800, 5200)
            volume.append((week["date_key"], route_id, shipped))

            quality = ROUTE_QUALITY[route_id]
            if fy == "FY25":
                quality = 1 + (quality - 1) * IMPROVEMENT[route_id]
            remaining = (shipped / 1000.0) * rate * quality

            events = 0
            while remaining > 0 and events < 40:
                raw = min(remaining, rnd.randint(1, 8))
                remaining -= raw
                pieces = int(raw)
                if pieces < 1:
                    continue
                events += 1
                customer = rnd.choice(customers)

                if rnd.random() < 0.30:
                    reason = rnd.choice(return_reasons)
                    invoice = f"INV-{week['date_key']}-{route_id:03d}-{customer[0]:03d}"
                    returns.append((ret_id, week["date_key"], route_id,
                                    customer[0], invoice, pieces))
                    ret_id += 1
                    # 14% of returns are never credited: bucket 1 of the
                    # alignment query, and why that query earns its keep.
                    if rnd.random() < 0.86:
                        lag_weeks = rnd.choice([0, 0, 1, 1, 1, 2, 2, 3, 4, 5])
                        credit_week = week_after(week["idx"], lag_weeks)
                        credits.append((cred_id, credit_week["date_key"], invoice,
                                        pieces, round(pieces * rnd.uniform(9.5, 26.0), 2)))
                        cred_id += 1
                else:
                    reason = rnd.choice(reasons)

                driver = rnd.choice(drivers)[0] if rnd.random() > 0.09 else "NULL"
                loss.append((loss_id, week["date_key"], route_id, driver, customer[0],
                             reason[0], pieces, round(pieces * rnd.uniform(8.5, 31.0), 2)))
                loss_id += 1

    # Orphan credits: money out the door with no physical return behind it.
    # Small in count, large in signal -- bucket 2 of the alignment query.
    used_invoices = {r[4] for r in returns}
    for i in range(40):
        week = rnd.choice(weeks[:104])
        invoice = f"INV-{week['date_key']}-900-{i:03d}"
        if invoice in used_invoices:
            continue
        credit_week = week_after(week["idx"], rnd.choice([0, 1, 2]))
        credits.append((cred_id, credit_week["date_key"], invoice,
                        rnd.randint(2, 18), round(rnd.uniform(40, 420), 2)))
        cred_id += 1

    def emit(table, rows):
        out = []
        for i in range(0, len(rows), 400):
            out.append(f"INSERT INTO {table} VALUES\n  "
                       + ",\n  ".join(rows[i:i + 400]) + ";")
        return out

    lines = [
        "-- Synthetic seed data for case 01. Deterministic: seed 20261028.",
        "-- Generated by tools/generate_seed.py -- regenerate rather than hand-edit.",
        "-- Every identifier is fabricated. See ../../DATA_POLICY.md.",
        "BEGIN TRANSACTION;",
    ]
    lines += emit("dim_route", [f"({a},'{b}','{c}')" for a, b, c in routes])
    lines += emit("dim_driver", [f"({a},'{b}')" for a, b in drivers])
    lines += emit("dim_customer", [f"({a},'{b}','{c}')" for a, b, c in customers])
    lines += emit("dim_reason", [f"({a},'{b}','{c}')" for a, b, c in reasons])
    lines += emit("dim_date", [f"({w['date_key']},'{w['date_iso']}',"
                               f"'{w['fiscal_year']}',{w['week_no']})" for w in weeks])
    lines += emit("fact_route_volume", [f"({a},{b},{c})" for a, b, c in volume])
    lines += emit("fact_loss_line", [f"({a},{b},{c},{d},{e},{f},{g},{h})" for a, b, c, d, e, f, g, h in loss])
    lines += emit("stg_return", [f"({a},{b},{c},{d},'{e}',{f})" for a, b, c, d, e, f in returns])
    lines += emit("stg_credit", [f"({a},{b},'{c}',{d},{e})" for a, b, c, d, e in credits])
    lines.append("COMMIT;")

    with open(OUT, "w") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"volume={len(volume)} loss={len(loss)} returns={len(returns)} credits={len(credits)}")


if __name__ == "__main__":
    main()
