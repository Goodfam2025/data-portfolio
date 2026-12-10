# Case 01: Building a product-loss program from zero

**Status:** Method complete. Schema and seed data runnable. Power BI visual is a recreation.
**Result:** product loss per piece fell from **$0.14 (FY24)** to **$0.035 (FY25)**, a 75% reduction.
**My role:** I built the program. The reporting did not exist before. I defined the model, wrote the
reporting, and presented it weekly and monthly to site and regional leadership.

---

## 1. The problem

In a food-distribution operation, product loss shows up in five different places and none of them
talk to each other:

- **Damage:** product written off because it was crushed, dropped, or stacked wrong.
- **Returns:** product that went out and came back, sometimes creditable, sometimes not.
- **Credits:** the money side of a return, frequently recorded by a different team on a different
  day than the physical event.
- **Short ships:** product that never made it onto the truck.
- **Unaccounted loss:** the residue after the other four are subtracted, which is where the real
  argument usually lives.

The operation knew product loss was a problem. What it could not answer was the only question that
changes behavior: **loss on which route, for which driver, at which customer?** Without that, every
corrective action is a guess aimed at the whole building, and the same loss repeats next month in
the same place because nobody can see where "the same place" is.

The gap was not a missing chart. It was a missing **grain**.

## 2. The data

The loss showed up in five categories, and the records lived in half a dozen systems that were never
designed to be joined.

**The five categories of loss:** damage, returns, credits, short ships, and unaccounted loss.

**Where the records actually lived:** Tableau, Salesforce, SharePoint, and several internal web
tools that each owned a slice of the truth. One handled routing, one held sales and customer data,
one held documents and policy, and others carried shipment and invoice detail. On top of those sat
the layer I built to pull them together: a Smartsheet scheduling and tracking system, an Excel
modeling layer (Power Query, pivot models), and the Power BI model that produced the reporting.

That stack is the point. The interesting work was not charting loss. It was deciding what a "loss
event" was across six systems that each disagreed, then making the join survive monthly refreshes.

Three problems had to be solved before any report was worth building.

**Different grains.** Damage events are per line item. Returns are per shipment. Credits are per
invoice. None of them share a key by default, and each source system counted "a shipment" slightly
differently.

**Different clocks.** A return in week 40 can produce a credit in week 42. If you report them in the
week they were recorded, the trend line lies. Loss appears to improve and then spike two weeks later
for no operational reason.

**Disagreement on definitions.** "Shrink" meant different things to different departments, which is
the most common reason a loss metric gets argued with instead of acted on.

So the first deliverable was not a dashboard. It was **one written definition of the measure and one
grain everyone agreed to**, because a report that six people interpret eight ways is worse than no
report. It produces confident, wrong action.

## 3. The model

The grain is one row per loss event at the **line level**, attributed to the route, driver, and
customer that handled it. Everything else (damage, returns, credits, short ships) resolves to that
grain.

```
dim_date        ─┐
dim_route       ─┤
dim_driver      ─┼──▶  fact_loss_line  ◀── attributed to one route,
dim_customer    ─┤      (one row per           one driver, one customer
dim_reason      ─┘       loss event)           per event
```

`dim_reason` is the part people skip, and it is the part that matters. Storing *why* a loss
happened (damage code, return reason, credit type) as a proper dimension rather than three
overloaded text columns is what makes "which reason is growing" a question the model can actually
answer.

Two decisions worth calling out.

**Attribution is a modeling decision, not a truth.** A credit may not name a driver. In that case I
attributed to the route, and left driver null rather than guessing. Null is information. A plausible
guess is a permanent lie in a fact table.

**Loss per piece, not loss in dollars.** Dollars conflate volume with performance, so a big week
looks worse than a small one no matter how well it went. Normalizing by pieces shipped makes weeks
comparable, which is the entire point of a trend.

## 4. The queries

Runnable against the included synthetic seed data. See [`schema.sql`](schema.sql) and
[`seed.sql`](seed.sql).

```bash
python3 tools/generate_seed.py          # deterministic, seed 20261028
sqlite3 shrink.db < schema.sql
sqlite3 shrink.db < seed.sql
sqlite3 -header -column shrink.db < queries/attribution_by_route.sql
python3 tools/check_reconstruction.py   # verifies the build and the result
```

`check_reconstruction.py` builds the model in memory and asserts the year-over-year change lands
within three points of the recorded result. It also asserts the referential integrity that a chart
will never tell you about. The first version of this model failed it, because `date_key` is
`yyyymmdd` and adding days to it produces dates like `20230736`.

- [`queries/attribution_by_route.sql`](queries/attribution_by_route.sql): loss per 1,000 pieces by
  route, with the trailing trend that makes a route's direction visible rather than its position.
- [`queries/credit_return_alignment.sql`](queries/credit_return_alignment.sql): return events with
  no matching credit, and credits with no matching return. This query found more real problems than
  any chart did.

## 5. The result

| | FY24 | FY25 |
|---|---|---|
| Product loss per piece (actual) | $0.14 | **$0.035** |
| Change | | **-75%** |

The reconstruction in this folder models the same move on generated data: **1.296 to 0.319 loss
pieces per 1,000 shipped, or -75.4%**. Two different units on purpose. The real reported result is
dollars per piece; the reconstruction tracks a loss *rate*. I am not going to present synthetic
dollars as if they were the real ones, so the rate is the honest thing to rebuild.

The mechanism was not a clever query. It was that a named route with a rising trend could finally be
asked about directly, by the person responsible for it, in a meeting where the number had already
been agreed to. Reporting only creates value at the moment someone changes what they do.

Budget moved in the same period from **$400,000 over** (FY24) to **$814,000 under** (FY25). See
[case 04](../04-budget-recovery/), which is where that number belongs, because the causal story is
partly loss reduction and partly a different set of decisions.

## 6. What I would do differently

**Define the measure before building anything.** I built the first version of the report, then spent
weeks defending definitional choices I should have settled in a room with the people who would use
it. The definition is the deliverable. The dashboard is packaging.

**Model the reason dimension on day one.** My first pass treated return reason as free text.
Cleaning that up later cost more than the original build.

**Report uncertainty, not just the point estimate.** A route with 40 pieces shipped and a route with
4,000 show the same loss-per-piece number and mean completely different things. I would put a volume
floor on any ranked view from the start, so nobody chases a rate built on nothing.

---

## About the numbers

The FY24 and FY25 results above are real and are the figures I report in interviews. **The data in
this folder is synthetic.** I rebuilt the model and the queries on generated rows so the method is
inspectable without republishing anyone's operational records. See
[DATA_POLICY.md](../../DATA_POLICY.md).

The Power BI recreation will live in [`dashboard/`](dashboard/) when built: same layout logic, same
measures, synthetic values. There is deliberately no screenshot of the original.
