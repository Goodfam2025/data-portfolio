# Case 04: Budget recovery, $400K over to $814K under

**Status:** In progress. Methodology drafted, variance decomposition still being written up.
**Capability shown:** Financial fluency, connecting an operational metric to a budget line.
**Result:** A $1.2M swing in departmental budget performance in one year.

---

## 1. The problem

The department finished FY24 $400,000 over budget. FY25 finished $814,000 under.

Two numbers like that invite a story, and the tempting story is the flattering one: "we cut shrink,
therefore we saved the department $1.2 million." That story is almost certainly wrong in its
attribution, and presenting it that way would be the most damaging thing this portfolio could do,
because the first finance person who reads it will take it apart.

So this case is about the method, and it is explicit about what it does *not* yet claim.

## 2. Why the naive attribution fails

A $1.2M year-over-year swing is not one decision. It is at least five things moving at once, and
they are not independent:

- **Volume.** More or fewer pieces shipped changes every rate-based cost regardless of performance.
- **Rate.** Contract, fuel, or labor rate changes move the total without anyone managing anything.
- **Mix.** A shift toward longer routes or heavier product changes cost per piece on its own.
- **Loss reduction.** The genuine effect of the shrink program, real and smaller than the headline.
- **One-time items.** Credits, accrual releases, and prior-period adjustments that land in one year
  and not the other.

Presenting the total as "savings from my program" would fold four other effects into the credit for
one. That is how a portfolio becomes a liability in an interview.

## 3. The method

**Variance decomposition by driver**, in this order:

1. **Rebuild the same-period comparison.** Same weeks, same accounting calendar. Budget periods
   rarely align to calendar months, and a mismatch alone can manufacture six figures.
2. **Separate volume from rate.** Recompute the prior year at current volume, and the reverse, to
   isolate how much of the change is "more pieces" versus "different cost per piece."
3. **Hold mix constant** where the data allows, so a route-mix shift is not reported as efficiency.
4. **Isolate the loss line.** Product loss has its own measured result, $0.14 to $0.035 per piece,
   a 75% reduction, which converts to dollars at actual piece volume. That conversion is the
   program's defensible contribution.
5. **Attribute the residual explicitly.** Whatever remains is labeled as rate, mix, one-time, or
   unattributed. "Unattributed" is an acceptable answer. A fabricated attribution is not.
6. **Render it as a waterfall**, so each bar is a claim someone can challenge individually.

## 4. What the waterfall has to show

```
FY24 variance  ──▶  volume  ──▶  rate  ──▶  mix  ──▶  loss program  ──▶  one-time  ──▶  FY25 variance
   -$400K                                                                               +$814K
```

Each bar is a separate, challengeable number. That is the entire point. A reviewer can disagree with
one bar without disagreeing with the total, which is exactly how a finance review actually works.

## 5. Result: what is confirmed and what is not

**Confirmed:** departmental budget performance moved from $400,000 over budget in FY24 to $814,000
under budget in FY25. That is a $1.2M swing, and it is reported on the resume.

**Confirmed:** the product-loss program reduced loss from $0.14 to $0.035 per piece, a 75%
reduction, measured on the same basis across both years.

**Not yet established:** how much of the $1.2M is attributable to loss reduction versus the other
four drivers. That decomposition is the work still to be finished here, and until it is done, this
case will not present a split. The honest statement today is that loss reduction was a real and
measured contributor, and it was not the whole story.

> This is deliberately the least complete case in the repository, and it stays that way until the
> numbers support a claim. Publishing a waterfall I cannot defend would undermine every other case
> here.

## 6. What I would do differently

**Build the decomposition as the reporting, not after it.** The variance analysis was a year-end
exercise. It should have been a monthly line in the reporting, so the story was never in doubt and
nobody had to reconstruct it twelve months later.

**Date every definition change.** When a cost line's definition shifts mid-year, the comparison
silently breaks. A dated definition log would have saved a week.
