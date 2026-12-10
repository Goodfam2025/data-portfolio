# Case 05: Backtesting a fraud rule before it ships

**Status:** Complete, runnable end to end on synthetic data.
**Capability shown:** Regulated-domain rigor, evidence before deployment.
**Result:** A repeatable four-check gate that answers "should this rule ship?" before it reaches a
queue.

Full prose write-up: **https://analytics.fixelsmith.com/posts/backtesting-fraud-rules/**

---

## 1. The problem

A new detection rule always looks good in the meeting where it is proposed. It is built by someone
who has just looked closely at real fraud, so the examples they found are persuasive, and they are a
biased sample, because they went looking for them.

The failure mode is not that the rule is wrong. It is that the rule is **unaffordable, redundant, or
unmeasurable**, and nobody finds out until investigators are drowning in alerts that the existing
rules already raised, and stop reading them.

That is how a fraud program loses its best rules. Alert fatigue kills the queue before the rule gets
a fair test.

## 2. The gate

Four questions, in this order, because each one can end the conversation:

| # | Check | The question that ends the idea |
|---|---|---|
| 1 | **Alert volume** | Can the investigators' queue survive this many alerts? |
| 2 | **Precision** | Do we always provide enough evidence to keep the investigators' confidence when we are correct? |
| 3 | **Overlap** | Does this rule offer any insight that the live rules do not? |
| 4 | **Threshold sensitivity** | Is it possible to make this work with different settings? Or is it completely unfeasible? |

Check 3 kills more bad ideas than the other three combined. A rule that is accurate and fully
redundant adds nothing but workload.

## 3. The model

Synthetic, generated deterministically, so anyone can reproduce it:

```
transactions ──▶ (candidate rule evaluated at threshold) ──▶ alerts
      │
      └──▶ live_alerts  (what production already raises)
```

- **Grain:** one row per transaction.
- **Ground truth:** `is_confirmed_fraud` plus `outcome_known`. Unresolved alerts are reported
  separately and never counted as false positives. An uninvestigated alert is not evidence.
- **The candidate rule:** `amount >= threshold AND prior_returns >= 3 AND account_age_days < 30`.

## 4. Run it

```bash
cd cases/05-fraud-rule-backtesting
python3 tools/generate_seed.py            # 47,520 transactions, fixed seed
sqlite3 -header -column fraud_backtest.db < queries/01_alert_volume.sql
sqlite3 -header -column fraud_backtest.db < queries/02_precision.sql
sqlite3 -header -column fraud_backtest.db < queries/03_overlap.sql
sqlite3 -header -column fraud_backtest.db < queries/04_threshold_sensitivity.sql
python3 tools/check_backtest.py           # asserts the invariants, prints PASS
```

## 5. What the checks actually say

**Volume.** The live rules raise about **88.7 alerts per day**. The candidate at its chosen $2,500
threshold raises **1.3 per day**, 29 alerts across 60 days. Small, and affordable.

**Precision.** Of 29 alerts, 24 have a resolved outcome and **16 are confirmed fraud, or 0.667**.
That is good enough that investigators would keep reading it, which is the bar that matters.

**Overlap.** **48.3%** of the candidate's alerts are transactions the live queue already raises. So
the rule adds **15 genuinely new alerts** in 60 days. Worth shipping, but the honest framing is "15
net new in two months," not "29 catches."

**Threshold sensitivity.** This is where the rule nearly dies:

| Threshold | Alerts | Precision | % already alerted |
|---:|---:|---:|---:|
| $500 | 755 | 0.580 | 40.7% |
| $1,000 | 244 | 0.589 | 43.4% |
| $2,000 | 52 | 0.628 | 38.5% |
| **$2,500** | **29** | **0.667** | **48.3%** |
| $3,000 | 16 | 0.643 | 50.0% |
| $4,000 | 4 | 1.000 | **100%** |

Precision climbs with the threshold, but at $4,000 it reaches 1.000 with **100% redundancy**. Every
alert it would raise is already in the queue. The most "accurate" setting is the one with zero
value. That is the trap this check exists to catch, and it is invisible if you only look at
precision.

## 6. The verdict this method produces

Ship at $2,500. Accurate enough to trust, small enough to absorb, and 15 net-new alerts per two
months. Do not ship at $4,000 despite perfect precision, because it detects nothing new.

## 7. What I would do differently

**Run the overlap check first.** It is the cheapest and it disqualifies the most candidates. Running
it last means spending a day on precision analysis for a rule that was never going to add anything.

**Report unresolved alerts as their own number.** Early on I folded them into "not fraud," which
made a good rule look mediocre and would have caused it to be discarded. An open investigation is
not a false positive.
