# Prompts worth copying

Swap in the real paths, skills, and done checks. Informal wording works.

## Infrastructure and data

- `orders database is timing out since 14:00 UTC, client is Northwind. find out why.`
- `site is down. I only have pgAdmin and the AWS console, walk me through it step by step.`
- `set up safe read-only access so you can triage <client>'s servers next time.`
- `we need daily sales from <source> in a dashboard by 7am. which stack fits us, and what will it cost per month?`
- `yesterday's load doubled some rows. stop the damage, fix it, and prove the numbers match the source.`
- `our cloud bill went up 30% this month. find out why and rank what we can cut.`
- `write the client a health check report from <folder>.`
- `turn incident <id> into an RCA for the team and one for the client.`

## Understand

- `/tometo-mode read <thread>. restate the underlying issue in your own words, in plain english.`
- `/in-your-own-words <long or messy ask>`
- `/sharpen <the prompt you're about to send>`
- `/reframe <what you're building, in your own words>`
- `/tometo-mode investigate why <symptom>. give me what we know, what data you used, and your best hypotheses. don't change any code yet.`
- `use /how to understand <subsystem>. then use /why to find out why it broke recently.`
- `/recall my work on <topic> from last week, then read <issue>.`
- `/teach me why you implemented it this way and not <other way>. what did you trade off?`
- `/tometo-mode take over this branch. read the decision log, find what's done, and continue. don't redo finished work.`

## Build

- Bug: `/tometo-mode <symptom>. repro first, then fix and verify.`
- Bug in an app: `/tometo-mode repro this with /verify-<app>. if it repros on main, fix it and show me a video as proof.`
- Bug with a cheap test: `/tometo-mode repro <bug> first. if there's a cheap test path, /tdd it. then fix and rerun.`
- Feature: `/tometo-mode add <behavior>. <current output> stays byte-identical. verify both.`
- Refactor: `/tometo-mode move <code> into one module, zero behavior change. record the current output first and prove it's unchanged after.`
- Perf: `/tometo-mode <operation> takes <time> on <fixture>. trace it, fix the measured cause, show me before and after.`

## Design and plan

- `/tometo-mode prototype a few options for <feature>. take screenshots or videos for me to compare.`
- `/tometo-mode we need <feature>. /architect it first, and answer open questions with prototypes. let me review before proceeding.`
- `/tometo-mode write a tutorial for how i would use <new package> first. then /teach me why it beats the current one.`
- `ask /arena for a second opinion on this thread and our approach.`
- `/tometo-mode turn this design into a plan. small verifiable PRs, each with its own verification steps.`
- `/tometo-mode plan the migration of <library> to <target>. small verifiable PRs. the result must match the original exactly, bugs included.`

## Review and ship

- `/interrogate the whole branch, but skeptically. don't change anything yet. no nitpicks unless it's a real bug or regression.` Read the Dropped list too.
- `/no-prose <dir or repo>` audits agent-facing markdown, encodes enforceable rules in code and lints, and prunes the rest by blinded ablation.
- `/swarm check every package under <dir> against its check script. one worker per package. one report.`
- `/tometo-mode open the pr. small ordered commits, evidence in the description.`
- `/tometo-mode babysit this pr. get it green.` For status only: `/tometo-mode check on pr <number>. anything outstanding?`
- `/tometo-mode land the stack.`

## Away and back

- `/tometo-mode im going to bed. <goal> in a fresh worktree off <base>. done means <checks>. keep a decision log. don't ask me before committing. /loop until done. if you're truly stuck after a few hours, stop and write up why.`
- `/show-me-your-work catch me up on what you did last night.` Read its Attention section first.
- `/ketchup` catches you up on this chat since your last message and lists every call that waits on you.
- `/tometo-mode full autopilot on this queue. each item is independent.`
- `/tometo-mode autopilot these changes, but don't merge. i'll land them.`
- `/reflect capture what we learned so the next run doesn't repeat it.` Approve only edits that change a future decision.
- `/bro` restates the last reply in plain words.
