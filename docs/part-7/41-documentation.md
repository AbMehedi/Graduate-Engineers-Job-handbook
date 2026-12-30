---
description: READMEs, design documents, decision records and runbooks, with a page rewritten line by line.
---

# 41. Technical Documentation

Documentation is how your work survives contact with other people and with your future self. Engineers who write clearly get designs approved, help new colleagues and gain influence sooner.
{ .lead }

Core for **every engineer**
{ .meta }

## 41.1 Know which kind you are writing

The [Diátaxis](https://diataxis.fr/) framework separates four needs. Poor documentation mixes them.

| Kind | The reader says | Shape | Example |
|---|---|---|---|
| **Tutorial** | "Teach me" | A lesson that always works | Your first pipeline in 15 minutes |
| **How-to** | "Help me do this" | Steps to a goal | Change the database password |
| **Reference** | "Give me the facts" | Complete, uniform | All configuration options |
| **Explanation** | "Help me understand" | Discussion, reasons | Why we use events |

A beginner lost in a reference and an expert forced through a tutorial have the same problem: the right content of the wrong kind.

## 41.2 The README

````markdown
# orders-api
Creates and tracks customer orders. Owned by the Orders team (#orders).

## Quick start
```bash
git clone https://github.com/example/orders-api && cd orders-api
cp .env.example .env
docker compose up --build        # http://localhost:8000/docs
```

## Tests
`make test` runs unit and integration tests (needs Docker).

## Configuration
| Variable | Required | Default | Meaning |
|---|---|---|---|
| DATABASE_URL | yes | | PostgreSQL address |
| LOG_LEVEL | no | INFO | DEBUG, INFO, WARNING, ERROR |

## Architecture
One paragraph and one diagram.

## Deployment, dashboards, runbooks
Links.
````

**The test:** can a new colleague run the project from the README alone in 30 minutes? Do not guess. Watch someone try, and stay silent. Every place where they stop is a missing sentence.

## 41.3 Design documents

Write one before work that takes more than about two weeks, affects other teams or is hard to undo.

```markdown
# Design: cursor pagination for /v1/orders
Author, reviewers, status, date

## Problem             what is wrong today, with evidence
## Goals, non-goals    p95 below 100 ms for each page; not: new sort orders
## Proposal            API, data, diagram, rollout, how to go back
## Alternatives        what else was possible, and why not
## Risks               security, privacy, cost
## How we will know    tests, metrics, alerts
## Open questions
```

Experienced reviewers read **Alternatives** first. It shows whether you chose or merely took the first idea.

## 41.4 Architecture decision records

A short note for each important decision, kept in the repository and **never rewritten**. If the decision changes, a new record replaces it.

```markdown
# 0007: PostgreSQL for the orders service
Status: accepted, 2026-10-02

Context       Orders need transactions and reports. Below 500 writes per second.
Decision      Managed PostgreSQL with a standby and two replicas.
Consequences  + transactions, SQL, team knows it
              − one primary limits writes; look again above 5,000 per second
```

The last line is the most useful. It tells a future colleague *when the reasons no longer hold*.

## 41.5 Runbooks

A runbook turns an alert into actions for a tired person at three in the morning:

```markdown
# Alert: OrdersAPIHighErrorRate
Means      more than 2% of requests failed for 5 minutes
Dashboard  <link>    Logs  <link>

1. Was there a deployment in the last hour?
   `kubectl rollout history deploy/orders-api`
   Yes → `kubectl rollout undo deploy/orders-api`, then check panel 1 for 3 minutes
2. Database connections above 90% (panel 4)?
   Yes → reduce API replicas to 6, then look for slow queries
3. Payment provider's status page red?
   Yes → turn on the flag `payments_degraded`
4. No improvement after 20 minutes → call the second person on duty
```

Good runbooks contain commands to copy, a **decision** at each step, what success looks like, and when to call for help.

## 41.6 API documentation

Generate the reference from OpenAPI (FastAPI does so by itself). Then add what no generator knows: how to log in, what each error means *and what to do about it*, limits, paging, idempotency, versions, and an example to copy for each endpoint.

## 41.7 Documentation in the code

```py
def allocate_stock(product_id: int, qty: int, *, timeout_s: float = 2.0) -> bool:
    """Reserve `qty` units of a product for an order.

    Uses a conditional UPDATE, so simultaneous requests cannot oversell
    (see decision record 0011).

    Returns True if reserved, False if there is not enough stock.
    Raises ValueError if qty is not positive.
    """
```

Comments explain **why**. The code already shows what.

| Comment | Value |
|---|---|
| `# increase i` | None |
| `# retry the request` | Little |
| `# retry once: the payment API returns 409 while its replica catches up` | Saves a day |

## 41.8 Writing well

1. **Conclusion first.** Many readers stop after one paragraph.
2. **Numbers, not adjectives.** "p95 rose from 120 to 900 ms", not "it got much slower".
3. **One idea per paragraph.** Short sentences. Say who does what.
4. **Structure in diagrams, comparisons in tables, commands in code blocks.**
5. **Write for someone one level less experienced than you.**
6. **Keep documents next to the code** and change both in one pull request. A wrong document is worse than none, because people trust it.

## 41.9 Real problem: the message nobody understood

**Situation.** An engineer finds that the company will run out of database storage. They write to the team lead. Nothing happens for nine days. Then the database stops.

> Hi, I looked into the postgres thing we discussed. The orders table has grown a lot, mostly because of the events column, and autovacuum seems to be struggling too. We might want to think about partitioning at some point or maybe moving old data somewhere. Disk usage is quite high. Let me know what you think!

**Model.** The information was there. Why did it fail? A busy reader asks four questions and gives up if the answers are not near the top:

| Question | In the message |
|---|---|
| What is this about? | "the postgres thing" |
| Why should I care? | "quite high", in the fifth sentence |
| How urgent is it? | "at some point" |
| What do you want from me? | "let me know what you think" |

**Analysis.** Before rewriting, the engineer must *find out* what the reader needs. "Quite high" hides a small calculation:

$$
\text{days left} = \frac{1{,}000 \text{ GB} - 910 \text{ GB}}{10 \text{ GB per day}} = 9 \text{ days}
$$

The vague adjective contained a deadline. Usually, unclear writing shows that a thought has not been finished.

**Decision.** The new message:

> **The orders database will be full on 14 October (in 9 days). I need your approval for 4,000 taka per month by Thursday.**
>
> - **Now:** 910 of 1,000 GB used, growing 10 GB per day. When it is full, no orders can be placed.
> - **Proposal:** enlarge the disk to 2,000 GB on Friday. No downtime. This gives us 109 days.
> - **Afterwards:** move events older than 90 days to cheap storage. Design document by 1 November.
> - **Alternative:** delete old events now. Free, but the finance team still uses them.
>
> Details and graph: \<link\>

It is a little longer and takes much less time to act on. The bold sentence would be enough by itself.

| Change | Effect |
|---|---|
| Result and request in the first sentence | Can be answered from a phone |
| Date in place of "at some point" | Urgency is clear without drama |
| Consequence for the business | A non-technical reader understands |
| A decision that can be approved with "yes" | No meeting needed |
| Alternative with its drawback | Shows that it was considered |

**Is documentation worth the time?** The same reasoning answers this. If a setup guide takes 6 hours to write and saves each of 10 new people a year 8 hours, plus 2 hours of a colleague's help, it returns 100 hours in the first year. A page that nobody reads returns nothing. Write down whatever you have explained **three times**.

**Where the model breaks.** Not each message needs this form. To a colleague at the next desk, one sentence is enough. And clear writing cannot replace a second channel. If the database will stop in 9 days and nobody answers within a day, call.

## Pitfalls

- **Documentation at the end.** By then, the reasons are forgotten.
- **Documents without an owner.** They grow old and mislead.
- **Screenshots of text.** Nobody can copy or search them.
- **Describing what exists, not what the reader wants to do.**

## Interview questions

??? question "Tell me about a design document you wrote. What alternatives did you consider?"

    Choose a real one, even from a university project. Name the problem with a number, two alternatives, why you decided as you did, and what you would do differently now.

??? question "What makes a good README?"

    Purpose, quick start, tests, configuration, a look at the architecture, an owner and links to runbooks. A newcomer can run the project from it alone.

??? question "What is an architecture decision record?"

    A short, permanent note of a decision with its context and consequences, so that others later know why.

??? question "How do you keep documentation up to date?"

    Next to the code, changed in the same pull request, with an owner, tested where possible, and deleted when obsolete.

??? question "How do you tell a manager about a technical risk?"

    Begin with the effect and the date, then what you need from them. Give the numbers, a proposal and an alternative. Put details at the end.

!!! abstract "On the job"

    People judge your portfolio by its READMEs first. At work, design documents are how junior engineers gain influence.
