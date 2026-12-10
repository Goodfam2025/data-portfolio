# Data & Operations Portfolio

Case studies from five years of building the reporting systems people actually ran their day on,
plus the SQL, the data models, and the code behind them, rebuilt on synthetic data so you can run
the work instead of taking my word for it.

**Adam Goodman** · Waverly, Nebraska

[LinkedIn](https://linkedin.com/in/a-goodman-ne) · [Technical writing](https://analytics.fixelsmith.com) · [Presentation work samples](https://github.com/Goodfam2025/presentation-portfolio)

---

## What I actually do

I find the number that changes a decision, and then I make it cheap to keep finding.

Most of my career has been in operations where the data was an afterthought: a 250+ employee,
three-state, $150M transportation operation, and now a state program integrity team producing
federally required reporting inside audit and confidentiality constraints. In both places the hard
part was never the chart. It was deciding what a "loss event" or an "error rate" is, getting six
systems that disagree to agree, and making the answer survive the next refresh.

That combination is the thing I have that most analysts do not. I ran the operation, and then I
built the analytics for it.

## Range: four capabilities, four different proofs

| | Capability | The question it answers | Evidence |
|---|---|---|---|
| **01** | **Analytical judgment** | Can you decide what to measure before you build anything? | [Product-loss program from zero](cases/01-product-loss-program/) |
| **02** | **Business ownership** | Can you make a number move and explain why? | [15-KPI operations scoreboard](cases/02-kpi-scoreboard/) |
| **03** | **Engineering discipline** | Does it still work next month, or only on the day I built it? | [Paper schedules to a 200-person platform](cases/03-scheduling-platform/) |
| **04** | **Financial fluency** | Can you turn reporting into a budget result? | [Budget recovery: $400K over to $814K under](cases/04-budget-recovery/) |
| **05** | **Regulated-domain rigor** | Do you understand audits, rules and evidence? | [Backtesting a fraud rule before it ships](cases/05-fraud-rule-backtesting/) |

Each case marks its own status at the top. Some are complete and runnable. Some are in progress and
say so. I would rather show you an honest work in progress than pad the list.

---

## Start with the one that runs

[**Case 01, building a product-loss program from zero**](cases/01-product-loss-program/) ships with
a schema, a deterministic seed generator, two queries, and a verification script that rebuilds the
model and checks the result against the recorded outcome.

```bash
cd cases/01-product-loss-program
python3 tools/generate_seed.py
sqlite3 shrink.db < schema.sql
sqlite3 shrink.db < seed.sql
sqlite3 -header -column shrink.db < queries/attribution_by_route.sql
python3 tools/check_reconstruction.py     # prints PASS
```

No installs. SQLite is enough to inspect every decision in the model.

[**Case 05, backtesting a fraud rule before it ships**](cases/05-fraud-rule-backtesting/) also runs
end to end: four SQL checks against a synthetic transaction table, plus a verification script. It
is the shortest path to seeing how I decide whether something is ready to ship.

---

## How each case is written

Same shape every time, because that is the shape of the work:

1. **The problem.** What was unknown, and what it cost to keep not knowing.
2. **The data.** What existed, what was missing, what had to be defined first.
3. **The model.** Grain, keys, and why that grain.
4. **The queries.** The actual SQL, runnable against the included data.
5. **The result.** What changed, in which direction, by how much.
6. **What I would do differently.** Because a case study without hindsight is a brochure.

---

## A note on the data

**Every dataset in this repository is generated.** Names, routes, customers, drivers, and dollar
figures are synthetic. No employer, client, or public-sector records appear anywhere here, not in
seed files, not in query output, and not in screenshots.

Where a dashboard originally lived on an employer system, what you see is a **recreation**: same
structure, same design logic, same measures, new rows. The method and the judgment are the work.
The rows never were.

Read [DATA_POLICY.md](DATA_POLICY.md) for the specific rules I hold myself to, and why.

---

## Running the SQL

The examples use SQLite so there is nothing to install. The same statements run on Snowflake and
PostgreSQL with trivial changes (`$1` placeholders, date functions). Each query file notes the
portability difference rather than pretending the dialects are identical.

---

## Background

Five years of hands-on SQL, Power BI, and Snowflake work across logistics and state government,
built on 14 years of leading regulated operations. I built the analytics function from scratch at
a 250+ employee, three-state, $150M transportation operation: a product-loss program and a 15-KPI
executive reporting suite that cut shrink 75% and moved the department from $400K over budget to
$814K under. I currently produce state and federal reporting at Nebraska DHHS inside strict
confidentiality and audit requirements.

**Stack:** SQL (Snowflake, PostgreSQL, SQL Server) · Power BI (DAX, Power Query, star schema) ·
Python (pandas, pipelines, validation) · React / FastAPI / Express · Git, automated testing

**Education:** MBA, Western Governors University, April 2026 · B.S. Political Science, Cum Laude,
Liberty University · B.S./M.S. Information Technology in progress

---

## Related

- [Presentation portfolio](https://github.com/Goodfam2025/presentation-portfolio): executive slide
  reconstructions with change logs defending every edit and everything deliberately left alone
- [Technical writing](https://analytics.fixelsmith.com): SQL, fraud detection, public-sector
  analytics
