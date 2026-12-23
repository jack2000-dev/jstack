### Data pipeline

**Running it twice is safe, wrong data never reaches readers, and somebody knows when it is late.** To choose tools, run `tech-selection` first.

#### Agree first

Who reads it and to decide what, what one row means and its key, how late and how wrong is too much, how the source sends late rows and deletes, which columns are sensitive, and the cost per month from [`references/cost.md`](../references/cost.md). Pick the slowest schedule that is good enough. Read from a replica or change feed, not a busy primary.

#### Build

- Keep the raw input unchanged, so any step can be replayed.
- A run covers a fixed slice passed as a parameter, never the clock. It replaces the slice or merges on the key, and an older file never overwrites a newer version.
- Load to a staging place, test, then swap in at once.
- Test the key, row counts and totals against the source, and freshness. Say which failures stop the load.
- Set bad rows aside with the reason, and count them. A missing or retyped column stops the load.
- Alert on "has not succeeded by 07:00", which also catches a job that never started.

Prove it: run a slice twice, kill it halfway and rerun, feed it a bad row and a late row, and reconcile a day with the source.

#### Backfill

Estimate rows, hours, cost, and source load from one slice. Rewriting published data needs approval. Write beside the old table, in small slices that can stop and resume, compare old with new, then swap. Have one independent agent check it.

#### Repair

Pause what is downstream and tell readers which dates not to trust. Find the first bad run and what changed. List every table, report, and bill affected. Fix the cause, replay from raw through the normal path, reconcile, and add the check that would have caught it.

**Reply:** what it delivers, freshness and quality targets, proof from the repeat and failure tests, cost per month, how to rerun a slice, and what is not covered.
