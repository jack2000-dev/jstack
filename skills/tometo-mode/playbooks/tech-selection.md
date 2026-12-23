### Tech selection

**Recommend a stack that fits this team and this workload, from today's official sources.** What you remember about versions, prices, and features is out of date, so look it up. This playbook has no favorite tools.

**Sub-agents:** 0 for one component. For a full stack, 1 per separate component, 3 at most, each with the same constraints and output table.

**Steps:**
1. **Write down the constraints.** Workload now and in two years, latency and freshness needed, data size and location rules, budget per month, who will run it at 3 AM and what they already know, and what must connect to it. Take what you can from the client's memory and the repository. **Do not stop to ask.** Assume the most likely value for what is missing, list the assumptions, and carry on to a full recommendation. With it, ask at most three questions, each with how the answer would change the choice.
2. **Ask whether you need a new tool.** The best choice is often one already in the stack, used better. A new tool must beat that by enough to pay for learning, running, and securing it.
3. **Find two or three real candidates.** Always include "keep what you have" and one plain, widely used option. Search the web, including for what has been released or retired in the last year.
4. **Check each at its source.** Use the vendor's own pages, and note the date:

   | Check | Where |
   |---|---|
   | It does what is needed, in the version and region you would use | Official documentation, limits and quotas page |
   | Real monthly cost for this workload | Official pricing page or calculator, per [`references/cost.md`](../references/cost.md) |
   | Still maintained | Release notes, end-of-life policy, recent commits |
   | License allows this use | License file, not a summary |
   | Security record and compliance | Security advisories, trust page |
   | What goes wrong in practice | Issue tracker, and independent postmortems |

   Vendor benchmarks and comparison posts are marketing. Use them to find questions, not answers. When sources disagree, say so.
5. **Remove any candidate that fails a hard constraint,** and say which one. Compare the rest on fit, cost, effort to run, and effort to leave. Do not invent weighted scores.
6. **Test the riskiest claim.** Run a small trial with realistic data when the choice is expensive to undo (`playbooks/prototype.md`).
7. **Recommend one.** Say what would change your mind.

**Reply:**
- **Recommendation** in one sentence, with the main reason.
- **The stack:** each component, its job, the version, and its monthly cost.
- **Options table:** what each does well, its weakness here, cost per month, effort to run, and how hard it is to leave.
- **Risks,** and the first step to try it cheaply.
- **Sources** with links and the date you read them. Mark anything you could not confirm `not verified`.

If the user agrees, save the decision and its reason in the client's memory, and continue with `infra-architect` or `data-pipeline`.
