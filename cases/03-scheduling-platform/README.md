# Case 03 — From paper schedules to a 200-person platform

**Status:** In progress — architecture and data model written up, live demo pending owner permission
**Capability shown:** Engineering discipline — building software that people depend on at 4 a.m.
**Result:** Drivers get their own schedule on any device; schedule confusion and errors dropped to near zero

---

## 1. The problem

Drivers were calling dispatch to ask what time they started.

That sentence sounds small. It is not. It meant the scheduling information lived in one place
(a printed sheet, or a spreadsheet on one machine) and the people who needed it were somewhere
else — in a truck, at a receiver, at home at 9 p.m. trying to plan tomorrow. Every question the
driver could not answer themselves became a phone call to someone who was already busy
dispatching. The cost was not the call. The cost was the dispatch supervisor taken off the
floor, several dozen times a shift.

And the paper process failed in a way paper always fails: quietly. Missed handoffs, duplicated
assignments, a driver scheduled on a route they were not qualified for. Nobody found out until
the truck did not leave.

## 2. What it had to be

The bar was set by the user, not by me:

- **Readable on a phone, at 4 a.m., by someone half awake.** That is the actual design
  constraint, and it kills most dashboard thinking immediately.
- **Self-service.** Any driver sees their own schedule without calling anyone.
- **Authoritative.** One version of the truth. If it is on the screen, it is what happens.
- **Constrained.** A schedule that violates labour rules is not a schedule, it is a liability.

## 3. The data model

The interesting part is that this is a *scheduling* problem wrapped in a form, and the model
has to support both.

```
route        ──┐
               ├──▶  shift_block   ──▶  assignment  ──▶  driver
time_block   ──┘        (start, end,        (who, which block,
                         route, seats)       which day)
```

- **`route`** — the work that needs doing.
- **`time_block`** — when that work happens. Separating *what* from *when* is what lets a route
  keep its identity while its start time changes.
- **`shift_block`** — the join: a route, in a time block, with a capacity.
- **`assignment`** — driver to shift_block, with the date. This is the grain that matters:
  **one row per driver per shift per day.** Everything a driver sees is a query against this
  table.

Constraints live as rules the solver checks, not as columns someone can set wrong:

- Minimum rest between shifts
- Maximum consecutive days
- Qualification — a driver cannot be assigned a route they are not cleared for
- Capacity — a block cannot be over-filled

## 4. Why it became a scheduling problem

The first version was a form. It replaced paper with typing, which is not an improvement —
it is the same process with more steps and a new place for errors to hide.

The version that worked treated open shifts as something to be **solved**: when a driver drops
a shift, the system proposes who can take it, checking rest, qualification, and capacity
before offering it. That turns a dispatch phone call into a notification, and it means the
constraint check happens at the moment of decision rather than in a supervisor's memory.

## 5. Result

Drivers gained any-device access to their own schedules, and scheduling confusion and errors
fell to near zero. Dispatch stopped being a switchboard.

## 6. What I'd do differently

**Model the constraints before the UI.** I built screens first because screens are visible and
progress feels good. Constraints are invisible until they are violated, and by then they are
expensive. The constraint layer should have been first, with the UI built on top of something
already provable.

**Design for the 4 a.m. phone, not the demo monitor.** Everything looks fine on a 27-inch
display in an office. Half my early layout decisions were undone the first time I looked at it
the way a driver would.

---

## About the demo

A live demo requires the facility's permission, since the application was built for an
operational environment. Until that is confirmed, this case documents the architecture, the
data model, and the constraint design — which is the transferable part — rather than linking to
a public instance.

**Stack:** React · Express · PostgreSQL · constraint-based shift assignment
