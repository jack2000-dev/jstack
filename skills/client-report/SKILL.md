---
name: client-report
description: Write a short, professional PDF report that a client understands on one read, with the answer first, clear steps, and charts or diagrams. Checks for leaked internal details before it builds. Use for /client-report, a health check, assessment, migration or project summary, monthly report, proposal, or any PDF reply to a client. For an incident or RCA, use /rca-report.
disable-model-invocation: true
---

# Client report

The reader is busy and may not be technical. After 30 seconds on page one they should know **how things are, what it means for them, and what to do**.

You write a short Markdown file. `jstack-report` does the layout, charts, and diagrams. Never write HTML, CSS, or drawing code.

## 1. Settle the message

- Who reads it, and what should they decide or do?
- The one sentence they must remember. It opens the summary.
- Evidence for each claim. Compute numbers from the data with a script, and give each its period and comparison (**principle-explain-the-number**).
- Brand, language, and page size from the client's memory.

## 2. Write it

Aim for one to three pages. Pick the outline, and drop any section with nothing to say:

| Report | Sections |
|---|---|
| Health check | Where things stand · What needs attention · What we recommend |
| Migration or project | What changed · Results before and after · What is left · What we need from you |
| Assessment or proposal | The problem · Options compared · Our recommendation · Cost and timeline |
| Monthly report | This month in numbers · What we did · What we are watching · Next month |

- Start each section with its conclusion.
- Use the client's words. "Orders failed for 23 minutes", not "elevated 5xx". Explain a technical term the first time, or leave it out.
- Keep paragraphs under four lines. Turn a sequence into `steps`, and a comparison into a table.
- Use one visual per main point, only where it is quicker than a sentence. Usually `flow` for how something works or failed, `chart` for change over time or size, `kpis` for status.
- State bad news plainly, with the fix beside it. Never blame a person.
- Every recommendation says why, by when, and what it costs.

## 3. Format

````markdown
---
title: Database health check
client: Northwind Retail
type: Health check
date: 2026-12-22
author: Acme Infrastructure
status: warn                          # good | warn | bad | info
status_text: Action needed in 30 days
summary: |
  **The database is healthy, but it will run out of space in about six weeks.**
  We recommend adding storage before 20 January.
accent: "#1f5fae"                     # optional, as are logo, page (a4 | letter), and lang
---

## Where things stand

```kpis
Availability | 99.98% | target 99.9% | good
Disk used | 81% | alert level is 80% | warn
```

```chart
type: line
title: Order search response time
unit: ms
x: [2026-10, 2026-11, 2026-12]
series: {Search: [610, 180, 95]}
threshold: {value: 300, label: Agreed limit}
```

```flow
Web store -> Order service -> Database !warn
Database -> Backup !bad: not tested
```

```steps
Add 500 GB of storage | Prevents an outage. No downtime. | by 20 January
```

```timeline
14:05 | Checkout errors began | bad
14:28 | Service recovered | good
```

> [!warning] One thing the reader must not miss.
````

- `chart`: `type` is `line` or `bar`. For a data file, use `data: file.csv`, `x: column`, `y: [columns]`. Use `marks: [{x: ..., label: ...}]` for events. Lines keep gaps where data is missing.
- `flow`: up to 16 boxes. Fewer than 8 reads best. Add `!good`, `!warn`, or `!bad` after a name.
- Normal Markdown works for text, lists, tables, links, code, and local images on their own line.

## 4. Build and check

```bash
jstack-report build report.md --preview
```

If the command is missing, run it without installing: `uvx --from "git+https://github.com/jack2000-dev/jstack.git#subdirectory=tools/jstack-report" jstack-report build report.md --preview`.

1. **If it is blocked,** the text contains a secret, an internal name or address, a ticket ID, another client's name, or a term on the client's never-in-reports list. Rewrite the sentence for the reader. Use `allow: ["exact text"]` in the header only for something the client should see, such as your support email. Tell the user what you allowed.
2. **Look at every preview page.** Check that labels are readable, nothing is cut off, and page one works alone.
3. **Check every number** in the PDF against its source.
4. **Read it for people's names** and anything a pattern cannot catch, including text inside images.
5. Run `/unslop` on the wording if it is longer than a page.

Then stop. **The user sends it, not you.** Offer a two-line message to go with it.

**Reply:** the PDF path, the one-sentence message, page count, anything allowed through the check, numbers you could not verify, and the draft message.
