---
description: STRIDE, risk registers, incident response and blameless reviews, with an investigation of who used a vulnerability.
---

# 39. Threat Modelling and Incident Response

Threat modelling finds design flaws before attackers do. Incident response limits the damage when prevention fails. Both are repeatable processes, not heroics.
{ .lead }

Core for **security** and **SRE** roles, useful for **every** developer
{ .meta }

## 39.1 Four questions

1. **What are we building?** Draw the data flow and the trust boundaries.
2. **What can go wrong?** Go through STRIDE for each element.
3. **What will we do about it?** Mitigate, transfer, avoid or accept.
4. **Did we do a good job?** Test the defences and look again when the design changes.

```mermaid
flowchart LR
    B["Customer's browser"] -->|HTTPS| G
    P["Payment provider"] -->|webhook| G
    S["Support staff"] -->|SSO| M
    subgraph Company
        G["API gateway"] --> O["Orders API"] --> D[("Orders DB")]
        M["Admin panel"] --> O
        O --> L[("Audit log")]
    end
```

Every arrow that enters the box crosses a **trust boundary**. Begin there. Nothing that crosses may be believed without a check.

## 39.2 STRIDE

| Threat | Violates | In the Orders API | Defence |
|---|---|---|---|
| **S**poofing | Authentication | A false payment message marks orders as paid | HMAC signature with a timestamp |
| **T**ampering | Integrity | The browser sends its own price | Calculate prices on the server |
| **R**epudiation | Non-repudiation | A support agent denies a refund | Audit log that cannot be changed |
| **I**nformation disclosure | Confidentiality | Another customer's order is visible | Check ownership, return few fields |
| **D**enial of service | Availability | An expensive search is flooded | Rate limits, page limits, timeouts |
| **E**levation of privilege | Authorisation | A support user calls an admin endpoint | Check roles on the server, MFA for admins |

Record the results in a short **risk register**, with an owner for each row:

| ID | Threat | Likelihood | Impact | Risk | Defence | Owner | Status |
|---|---|:-:|:-:|:-:|---|---|---|
| T1 | Forged payment message | 2 | 3 | 6 | Signature, time limit, idempotency | Payments | Done |
| T2 | Orders of others visible | 3 | 3 | **9** | Shared ownership check, route test | Orders | In progress |
| T3 | Search flooded | 2 | 2 | 4 | Rate limit, page size at most 100 | Platform | Planned |

The numbers (1 to 3 each, multiplied) only decide the *order* of work. A 6 is not "twice" a 3.

## 39.3 Other methods

An **attack tree** starts from the attacker's goal and works backwards:

```mermaid
flowchart TD
    G["Get goods without paying"] --> A["Change the price"]
    G --> B["Fake the payment message"]
    G --> C["Misuse a coupon"]
    G --> D["Take over an account"]
    C --> C1["Use it 100 times at once"]
    C --> C2["Guess codes"]
    D --> D1["Stolen passwords"]
    D --> D2["Persuade support"]
```

The attacker needs only *one* branch, so look for the cheapest leaf. An **abuse case** turns a leaf into a test: "As an attacker, I send the same coupon 100 times at the same moment" ([Chapter 16](../part-3/16-transactions.md)).

LINDDUN applies the same thinking to privacy. MITRE ATT&CK lists the techniques real attackers use.

**When?** Whenever a feature touches login, payments, personal data, uploads or another company's system. One hour at a whiteboard, while changes are still cheap, is enough.

## 39.4 Incident response

<figure markdown="span">
![Six phases in order: prepare, detect and analyse, contain, remove, recover, review, and back to prepare](../assets/figures/ch39-response.svg)
<figcaption>The review feeds the next preparation.</figcaption>
</figure>

| Phase | What happens |
|---|---|
| **Prepare** | Plan, roles, on-call list, logs, contacts for legal and press, practice |
| **Detect and analyse** | Is it real? Which systems, data, accounts? Set the severity, start a timeline |
| **Contain** | Isolate machines, block accounts, withdraw keys. Save evidence first where possible |
| **Remove** | Delete backdoors, close the hole, replace every credential that may be exposed |
| **Recover** | Restore from known good backups, rebuild machines, watch closely |
| **Review** | Blameless review, actions with owners, required notifications |

| Role | Task |
|---|---|
| Incident commander | Coordinates and decides. Does **not** debug |
| Technical lead | Investigates and fixes |
| Communication | Regular updates for users and management |
| Scribe | Timeline of observations and actions |
| Legal, privacy | Duties to report, handling of evidence |

In a small company one person has several roles. Say aloud who has which.

## 39.5 Playbook: a cloud key was leaked

*An access key was pushed to a public repository 40 minutes ago.*

1. **Contain now.** Deactivate the key. Deleting the commit is useless, because bots copy new commits within minutes.
2. **Scope.** Search the audit log for everything the key did: new users, keys or machines, data read, permissions changed.
3. **Remove** whatever the attacker created. Replace every secret the key could read.
4. **Recover.** Give the workload a role with short-lived credentials, not another key.
5. **Learn.** Why did a permanent key exist? Add secret scanning before each commit and an alert for new keys.

```bash
aws iam update-access-key --user-name ci-bot \
  --access-key-id AKIAEXAMPLEKEY --status Inactive

aws cloudtrail lookup-events --region us-east-1 \
  --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=AKIAEXAMPLEKEY \
  --query 'Events[].{time:EventTime,name:EventName}'
```

!!! warning "What this command does not show"

    `lookup-events` covers one region, 90 days, and *management* events. Reading files in S3 is a **data event**. It is recorded only if you switched that on beforehand. Check today, because you cannot do it after an incident.

## 39.6 Evidence

Save first, change afterwards. Copy disks and memory of affected machines, export logs to storage that cannot be overwritten, record hashes, and note who collected what and when (the **chain of custody**). Rebuilding a machine destroys evidence. Cut it off from the network, copy it, and only then rebuild.

## 39.7 The blameless review

```markdown
# Review: <title> (severity 2)
**Summary**       two or three sentences: what, effect, duration
**Impact**        users, data, money, error budget
**Timeline**      start → detection → decisions → end (with time zone)
**Causes**        technical and organisational; keep asking why
**What helped, what hurt, where we were lucky**
**Actions**       action | prevents, detects or limits | owner | date
```

"Blameless" means asking how the system allowed a sensible person to make this mistake. People who fear punishment hide information, and hidden information causes the next incident. "Be more careful" is never an action. "The deployment refuses an empty configuration" is.

## 39.8 Real problem: was the hole used?

**Situation.** In [Chapter 36](36-web-security.md), a team found that any logged-in user could download any invoice as a PDF. The hole was open for 30 days and is now closed. The lawyers ask: "Did anyone take data? Whose?" The answer decides whether thousands of customers must be informed.

**Model.** The access log records user, invoice and status. The invoice table knows the owner. A download by someone who is not the owner is **unauthorised**. But why it happened matters as well:

- *Accident:* somebody mistyped a number. One or two foreign invoices, no pattern.
- *Attack:* many different invoices, often consecutive, quickly.

**Analysis.** We rebuild the situation with artificial data: normal use, some accidents, and one attacker who took a small part each day to avoid attention:

```python
import numpy as np

rng = np.random.default_rng(3)
N_INV, N_USERS = 50_000, 4_000
owner = rng.integers(0, N_USERS, N_INV)
mine = [np.flatnonzero(owner == u) for u in range(N_USERS)]

log = []                                                    # (day, user, invoice)
for _ in range(60_000):                                     # ordinary use
    u = rng.integers(N_USERS)
    log.append((rng.integers(30), u, rng.choice(mine[u])))
for _ in range(40):                                         # typing mistakes
    log.append((rng.integers(30), rng.integers(N_USERS), rng.integers(N_INV)))
for day in range(12, 30):                                   # the attacker: 90 a day
    first = 20_000 + (day - 12) * 90
    log += [(day, 1337, first + i) for i in range(90)]

foreign = [(d, u, i) for d, u, i in log if owner[i] != u]
per_user = {}
for d, u, i in foreign:
    per_user.setdefault(u, set()).add(i)

print(f"{len(log):,} downloads, {len(foreign):,} by someone who is not the owner")
worst = sorted(per_user.items(), key=lambda kv: -len(kv[1]))[:3]
for u, items in worst:
    s = sorted(items)
    steps = np.diff(s)
    print(f"  user {u}: {len(s):,} foreign invoices, "
          f"{(steps == 1).mean() if len(s) > 1 else 0:.0%} consecutive")
stolen = per_user[1337]
print(f"customers affected: {len({owner[i] for i in stolen}):,}")
print(f"busiest day of the attacker: 90 of {len(log) // 30:,} downloads "
      f"({90 / (len(log) / 30):.0%})")
```

```text title="Output"
61,660 downloads, 1,658 by someone who is not the owner
  user 1337: 1,618 foreign invoices, 100% consecutive
  user 1174: 2 foreign invoices, 0% consecutive
  user 2800: 1 foreign invoices, 0% consecutive
customers affected: 1,340
busiest day of the attacker: 90 of 2,055 downloads (4%)
```

One account stands out by three orders of magnitude. The volume alone would never have raised an alarm: 90 downloads on a day with 2,000 look normal. The question "**who asked for things that are not theirs?**" finds it at once.

**Decision.**

1. Save the logs with a hash *before* analysing them.
2. Block account 1337 and investigate it as well. It may be stolen, and then its owner is a victim too.
3. Search for the same address and device in other accounts. Attackers seldom use only one.
4. Inform the 1,340 customers whose 1,618 invoices were taken: what was taken, when, and what to do. Many laws set short deadlines. Under the GDPR, the authority must usually be told within 72 hours of discovery.
5. Turn the query into a **daily alert**: any user with more than 3 foreign objects. The next hole will then be found within a day, not after 30.

**Where the model breaks.** The analysis can only be as good as the log. If it had stored just the path and not the *user*, the honest answer would be "we do not know", and then all 50,000 invoices count as exposed. If logs are kept for 14 days, the first half of the period is lost. Decide what you must be able to answer *before* an incident, and log for that. Also, the log shows that a file was delivered, never what was done with it afterwards.

## Pitfalls

- **Fixing first and saving evidence later.**
- **The commander debugs,** and nobody coordinates.
- **A plan that has never been practised.** Play through one incident every quarter.
- **Backups that attackers can also delete.**
- **Actions without an owner and a date.**

## Interview questions

??? question "Go through a login page with STRIDE."

    Spoofing: stolen passwords, so MFA and limits. Tampering: session fixation, so a new session ID. Repudiation: a login log. Information: messages that reveal accounts. Denial: lockout on purpose. Elevation: a role sent in the request.

??? question "What are the phases of incident response?"

    Prepare, detect and analyse, contain, remove, recover, review.

??? question "You find an AWS key in a public repository. What do you do?"

    Deactivate it at once, check the audit logs for its use, remove anything created, replace reachable secrets, move to short-lived roles, and add scanning.

??? question "Why save evidence before fixing?"

    To learn how far the attacker got, to meet legal duties, and to find the way in. Rebuilding a machine erases it.

??? question "What makes a review blameless, and why does it matter?"

    It looks at conditions and systems, not at persons. People then report openly, and the real causes are found.

??? question "How would you find out whether an access-control bug was exploited?"

    Join the access log with ownership data and list accesses by non-owners. Separate scattered accidents from systematic patterns, then count the affected people.

!!! abstract "On the job"

    Security analysts, security engineers and SREs live in this chapter. Developers increasingly join threat-modelling sessions and incident rotations.
