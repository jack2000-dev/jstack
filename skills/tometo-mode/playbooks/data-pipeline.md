### Data pipeline

**Build, change, backfill, or repair a pipeline so that running it twice is safe, wrong data never reaches readers, and somebody knows when it is late.** The practices hold for any tool. To choose tools, run `tech-selection` first.

**Sub-agents:** 0 for one pipeline. Add 1 independent reviewer for a backfill or a change to numbers people already rely on. Add 1 per separate source when several are built at once.

#### Agree before building

1. **Who reads it, and to decide what?** No reader means no pipeline.
2. **The contract:** what one row means, the key, column types, units, time zone, and who owns it.
3. **How late is too late, and how wrong is too wrong?** Set both as numbers (`/slo`). Choose the slowest schedule that meets them. Hourly batch is far cheaper to run and repair than streaming, so streaming needs a reader who acts within minutes.
4. **The source's behavior:** volume, growth, late or changed rows, deletes, rate limits, and load on the production database. Read from a replica or a change feed, not from a busy primary.
5. **Sensitive data:** which columns, where they may live, who may see them, and when they are deleted. Leave out what nobody needs.
6. **Cost** per run and per month, per [`references/cost.md`](../references/cost.md).

#### Build

- **Keep the raw input** unchanged, with its load time, so any step can be replayed without asking the source again.
- **Make each run repeatable.** A run covers a fixed slice, such as one day, passed in as a parameter and never read from the clock. It replaces that slice or merges on the key. Running it twice gives the same result (**principle-make-operations-idempotent**).
- **Check before you publish.** Write to a staging place, test it, then swap it in at once. Readers never see half a load.
- **Test what matters:** the key is unique and present, row count against the source, totals against a trusted number, freshness, and allowed values. Decide for each whether a failure stops the pipeline or only warns.
- **Expect late rows.** Reprocess a trailing window that covers how late they really arrive, measured from the data.
- **Expect the source to change.** A new column is allowed through. A missing or retyped one stops the load with a clear error.
- **Set bad rows aside** with the reason, count them, and alert above a limit. Never drop them silently.
- **Limit retries,** with growing waits. Retry a timeout, not a bad record.
- **Report** rows in, rows out, rows rejected, duration, and the newest record's time on every run. Alert on "has not succeeded by 07:00", which also catches a job that never started.

Prove it: run one slice twice and compare, kill it halfway and rerun, feed it a bad row and a late row, and reconcile a full day with the source (**principle-prove-it-works**).

#### Backfill

1. Estimate rows, hours, cost, and the load on the source from one slice. Get approval for the total if it passes the cost limit, and for any rewrite of published data.
2. Write to a new table or partition. Keep the old one until readers confirm.
3. Run small slices with a limit on how many run at once. Record finished slices so it can stop and resume. Pause when the source or the warehouse slows down for others.
4. Compare old and new per slice, and explain the differences. Then swap.

#### Repair wrong or missing data

1. **Stop the spread.** Pause the steps downstream, and tell readers which dates not to trust.
2. **Find the first bad run,** and what changed there: code, schema, source, or late data.
3. **List the damage:** tables, dates, reports, and anything already sent out or billed.
4. **Fix the cause,** then replay from raw through the normal path. Do not edit the result by hand.
5. **Reconcile** with the source, resume, and tell readers what changed.
6. **Add the check** that would have stopped it (**principle-encode-lessons-in-structure**).

**Reply:** what it delivers and to whom, freshness and quality targets, proof from the repeat and failure tests, reconciliation against the source, cost per month, how to rerun a slice, and what is still not covered.
