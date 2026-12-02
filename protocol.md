# The protocol

Seven rules. They exist because each one was a real failure first.

## 1. One state file per agent

JSON, living next to the agent's own code. One writer: the agent itself. If two agents need the same fact, one of them owns it and the other reads it; shared writable state between agents is how counters become fiction.

## 2. Write the sentinel last

The state has a sentinel field, `completed_at`, that the run writes only after every other step has succeeded. The write order inside a run:

1. At start: write state with the new `run_date` and `completed_at` set to null.
2. Do the work.
3. At the end: write the full state again with `completed_at` set.

A crash at any point leaves `completed_at` null or stale, which the next run can see. Without the sentinel, a run that died halfway looks identical to one that finished.

## 3. Check the day-date before trusting anything

The first thing a run does is compare `run_date` with the last date the schedule says should have run. Three outcomes:

- Expected date present, sentinel set: normal path, carry on.
- Expected date present with a null or stale sentinel: the last run died partway. Its side effects may be partial; verify them (rule 5) before redoing or skipping work.
- Expected date missing: one or more runs never happened. Branch into catch-up explicitly: process the gap, or log that the gap is being skipped. Never silently pretend continuity.

## 4. Carry counters explicitly

Streaks, totals, and day counts live in the state and are updated by the run, never recomputed from scratch, unless some other system is the true owner of the number. When another system owns it, read it from there every time and do not cache it in state at all. Half-owned numbers drift.

## 5. Verify claims against the owning system

State saying "posted the update" or "sent the report" is the previous run's claim about the world. Before building on a claim that matters, confirm it with the system that owns the fact: the platform's API, the mailbox's sent folder, the calendar. This rule exists because delivery failures are silent precisely where your own logs say success.

## 6. Atomic writes

Write to a temp file in the same directory, then rename over the original. A crash mid-write then leaves the old valid state instead of half a JSON file. Rename within the same filesystem is atomic; that is the whole trick.

## 7. Keep it human-readable

Pretty-printed JSON, descriptive keys, ISO dates. The file is also your debugging interface and your audit log of last resort. If you cannot read it half-awake, it is too clever.

## What goes in the file

Keep it small. State is for handoff, not for archival.

- `agent`: name, so a file found loose identifies itself.
- `run_date`: the date this state describes, ISO format.
- `completed_at`: the sentinel. A full timestamp, or null when the run never finished.
- `counters`: the numbers this agent owns across runs.
- `last_outputs`: just enough identity of what the last run produced to verify claims (an id, a link), not the content itself.

Anything bigger than a few KB belongs in the agent's output directory, referenced by id from `last_outputs`.
