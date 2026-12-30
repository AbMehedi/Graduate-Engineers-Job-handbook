---
description: Eight public incidents with their causes, checked against primary sources, and the arithmetic of a staged rollout.
---

# 46. Engineering Case Studies

The fastest way to gain engineering judgement is to study real failures. Each case here is a well-documented public incident, with its causes linked to the chapters that would have prevented or limited it.
{ .lead }

For **every role**, excellent material for **SRE**, **DevOps** and **security** interviews
{ .meta }

## 46.1 Overview

| Year | Organisation | What failed | Main lesson | Chapters |
|:-:|---|---|---|---|
| 2012 | Knight Capital | An incomplete deployment woke old code. Loss above \$460 million | Verify deployments, delete dead code, have a stop switch | 24, 25 |
| 2017 | AWS S3 | A mistyped command removed too many servers | Tools with limits, smaller failure units | 11, 25 |
| 2017 | GitLab | Production database deleted, backups did not work | Test restoring | 20, 25 |
| 2017 | Equifax | A known flaw was not patched. 147 million people | Inventory, patches, working detection | 33, 36, 39 |
| 2019 | Capital One | SSRF reached cloud credentials. About 106 million people | Least privilege, SSRF defence | 36, 38 |
| 2019 | Cloudflare | A regular expression occupied every CPU | Complexity, staged rollout | 4, 24 |
| 2021 | Log4Shell | A logging library executed text from strangers | Know your dependencies | 33, 36 |
| 2024 | CrowdStrike | A faulty update stopped 8.5 million computers | Staged rollout for *everything* | 24, 37 |

<figure markdown="span">
![Duration of six incidents on a logarithmic scale: Cloudflare 27 minutes, Knight Capital 45 minutes, CrowdStrike 78 minutes, Amazon S3 4 hours 17 minutes, GitLab 18 hours, Equifax 76 days](../assets/figures/ch46-duration.svg)
<figcaption>How long the fault was active, on a logarithmic scale. Faults that break things are noticed in minutes. An intruder who breaks nothing stayed for 76 days.</figcaption>
</figure>

For CrowdStrike, the bar shows how long the faulty update was being sent. Repairing the computers took days.

## 46.2 Knight Capital, 2012: the eighth server

**What happened.** A trading firm installed new code on its order router by hand. A technician missed one of the eight servers, and nobody checked. The release reused an old **flag**. On seven servers it started the new function. On the eighth, it started test code that had been unused for years and had never been deleted. In 45 minutes this server sent millions of unwanted orders. The firm lost [more than \$460 million](https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf).

It gets worse. While searching for the fault, the team removed the *new* code from the seven correct servers. Now all eight ran the old code.

```mermaid
flowchart LR
    A["Dead code<br/>left in place"] --> E["Millions of<br/>wrong orders"]
    B["Flag reused"] --> E
    C["One server missed"] --> E
    D["Nobody checks"] --> C
    E --> F["No stop switch"] --> G["45 minutes,<br/>$460 million"]
```

**Lessons.** Automatic deployment with a check afterwards that *all* machines run the same version. Delete dead code. Never give an old flag a new meaning. Limits that stop the system by themselves. And under pressure, know exactly which state you are returning *to*.

## 46.3 AWS S3, 2017: one wrong parameter

**What happened.** An engineer at work on a billing problem ran a command from an approved procedure with [one wrong input](https://aws.amazon.com/message/41926/). It removed far more servers than intended, including those of two central subsystems. They had not been fully restarted for years, and it took longer than expected. The service was impaired from 9:37 to 13:54. Many other services depended on it, and even the public status page could not be updated.

**Lessons.** Amazon did not blame the person. It changed the *tool*: capacity is now removed slowly and never below a minimum. Practise restarting. Divide systems into cells. And your monitoring must not depend on what it monitors.

## 46.4 GitLab, 2017: five backups, none ready

**What happened.** Late in the evening, during a replication problem, an engineer deleted a database directory. It was on the *primary*, not on the secondary as intended. Then it emerged that the regular backups had been failing for some time. Warning emails had been sent and rejected by the mail system, so nobody knew. GitLab restored a copy that somebody had made six hours earlier by chance. It was down for [about 18 hours](https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/) and lost several hours of data, affecting roughly 5,000 projects.

GitLab broadcast the repair live and published an honest report. It is remembered today as a model of openness.

**Lessons.** A backup exists only once it has been **restored**. Alert when a success message is *missing*, not only on errors. Make production look different on screen. Tired people should not work alone on dangerous tasks.

## 46.5 Equifax, 2017: the known flaw

**What happened.** On 7 March 2017, a critical flaw in Apache Struts was made public together with a fix. One of the company's systems was not updated. From mid-May, attackers used it for [76 days](https://oversight.house.gov/report/committee-releases-report-revealing-new-information-on-equifax-data-breach). A device that inspects network traffic could have seen them, but its certificate had expired **19 months** earlier, and since then it had seen nothing. When the certificate was renewed, suspicious traffic appeared immediately. Data of [147 million people](https://www.ftc.gov/enforcement/refunds/equifax-data-breach-settlement) had been taken.

**Lessons.** You cannot patch what you do not know you have, so keep an inventory. Set deadlines for critical fixes. Separate networks. Above all: **a silent alarm system looks exactly like a safe one**. Test regularly that it still sees.

## 46.6 Capital One, 2019: a chain of small doors

**What happened.** An attacker used a misconfigured web application firewall to make requests on its behalf (SSRF, [Chapter 36](../part-6/36-web-security.md)). They reached the cloud's internal address for credentials. The role behind them was allowed to list and read a large number of storage buckets. [About 100 million people in the US and 6 million in Canada](https://www.capitalone.com/digital/facts2019/) were affected.

```mermaid
flowchart LR
    A["SSRF"] --> B["credentials of<br/>the machine"] --> C["role with too<br/>many rights"] --> D["106 million<br/>records"]
```

**Lessons.** Each arrow could have been cut: SSRF defence, IMDSv2, and a role that needs no storage at all. This is defence in depth, seen from the other side.

## 46.7 Cloudflare, 2019: a full stop and a star

**What happened.** A new firewall rule contained a regular expression with `.*(?:.*=.*)`. It was sent to all machines worldwide [within seconds](https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019/). Every processor that handled web traffic went to 100%. For 27 minutes, many of the websites behind Cloudflare returned errors.

**Why?** With `.*.*=.*`, the engine must decide how to divide the text between the first two `.*`. If a division fails, it goes back and tries the next. The report gives the number of steps for the text `x=` followed by $n$ letters: 23, 33, 45 for $n = 1, 2, 3$, and 555 for $n = 20$.

!!! example "Worked example: which complexity class is this?"

    **Step 1.** The differences between 23, 33 and 45 are 10 and 12. They grow by 2 each time, which indicates a quadratic function $an^2 + bn + c$ with $a = 2/2 = 1$.

    **Step 2.** From $n = 1$ and $n = 2$: $1 + b + c = 23$ and $4 + 2b + c = 33$. Subtracting gives $3 + b = 10$, so $b = 7$ and $c = 15$.

    **Step 3.** Test it on the fourth value: $20^2 + 7 \times 20 + 15 = 555$. ✓

    The step count is **quadratic**, $n^2 + 7n + 15$. It is often described as exponential, which is incorrect. Quadratic was enough: multiplied by millions of requests, it filled every core.

Truly exponential expressions exist as well. `^(a+)+$` has nested repetitions:

```python
import re, time

def seconds(pattern, text):
    start = time.perf_counter()
    re.match(pattern, text)
    return time.perf_counter() - start

print(" n   ^(a+)+$      ^a+$")
for n in (18, 20, 22, 24):
    text = "a" * n + "!"                            # nearly fits, so all paths are tried
    print(f"{n:2d}  {seconds(r'^(a+)+$', text):7.3f} s  {seconds(r'^a+$', text):9.6f} s")
```

```text title="Example output"
 n   ^(a+)+$      ^a+$
18    0.010 s   0.000028 s
20    0.042 s   0.000004 s
22    0.169 s   0.000006 s
24    0.676 s   0.000013 s
```

Two more letters take four times as long. Both expressions accept exactly the same texts.

<figure markdown="span">
![Steps against text length on a logarithmic scale. A linear expression needs 40 steps at 40 characters, the Cloudflare expression about 1,900, and an exponential one about 550 billion](../assets/figures/ch46-regex.svg)
<figcaption>Three ways to match a text. The middle curve stopped a large part of the web for 27 minutes.</figcaption>
</figure>

**Lessons.** Use engines with guaranteed linear time (RE2, Rust) for input from strangers. That was Cloudflare's plan too. A rule is code, so roll it out in stages. Limit the CPU time of each request.

## 46.8 Log4Shell, 2021: the logger that listened

**What happened.** Log4j, a Java library found in countless products, evaluated special text inside log messages. Whoever got `${jndi:ldap://…}` into a log, through a user name or a browser header, could make the server load and run foreign code. The rating was [10.0](https://nvd.nist.gov/vuln/detail/CVE-2021-44228), the highest possible. For many companies, the hardest part was not the fix but the question "**where** do we use this?".

**Lessons.** Data from strangers reaches surprising places, including logs. A library should not do more than you expect. An SBOM answers "are we affected?" in minutes. Servers that cannot make outgoing connections ([Chapter 35](../part-6/35-network-security.md)) were much harder to attack.

## 46.9 CrowdStrike, 2024: not code, "only" content

**What happened.** On 19 July 2024 at 04:09 UTC, a security company sent a configuration file to its Windows software, which runs in the kernel. The file caused an [out-of-bounds memory read](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/). In an ordinary program that ends one process. In the kernel it stops the machine, and here it did so again at every start. The update was withdrawn at 05:27, but [8.5 million computers](https://blogs.microsoft.com/blog/2024/07/20/helping-our-customers-through-the-crowdstrike-outage/) were affected. Airlines, hospitals and banks stopped. Many machines had to be repaired by hand.

**Lessons.** Program versions went through staged rollouts. This *content* did not, because it was "only" configuration. Whatever can stop a machine deserves the same care. Code in the kernel must check every input. Customers need control over when critical machines are updated.

## 46.10 Patterns

1. **Change is the most frequent trigger:** deployments, configuration, manual commands. Make change *safe*, not rare.
2. **Causes come in chains.** Knight needed four mistakes at once. Cutting any one of them would have been enough.
3. **The size of the failure unit decides the damage.**
4. **Recovery is a feature.** It must be built and practised.
5. **Safety systems fail silently:** backups, alarms, certificates. Test them by using them.
6. **People act sensibly within the system they are given.** Improve the system.

## 46.11 Real problem: how large should the first stage be?

**Situation.** Your team distributes an agent to 1 million computers. After reading about CrowdStrike, management wants a staged rollout but fears delay: "Security updates must be fast. How slow does it have to be?"

**Model.** Two quantities pull in opposite directions. The **damage** is the number of machines reached before you notice the fault. The **delay** is the time until everybody has the update.

If a fault affects a share $f$ of machines, a stage of $n$ machines reveals it (at least one failure) with probability

$$
P(\text{noticed}) = 1 - (1 - f)^n
$$

**Analysis.** First: how large must stage 1 be?

```python
import math

print("machines needed to see the fault with 99% certainty")
for f in (1.0, 0.05, 0.01, 0.001):
    n = 1 if f == 1 else math.ceil(math.log(0.01) / math.log(1 - f))
    print(f"  fault affects {f:6.1%} of machines: {n:,}")

FLEET, WAIT = 1_000_000, 30                      # minutes to observe each stage
plans = {"all at once": [1.0],
         "two stages": [0.01, 1.0],
         "four stages": [0.001, 0.01, 0.1, 1.0]}
print(f"{'plan':13s} {'total time':>10s} {'hit if fault affects all':>26s} {'if 0.1%, seen at 3+':>22s}")
for name, stages in plans.items():
    time = WAIT * (len(stages) - 1)
    rare = next((s for s in stages if s * FLEET * 0.001 >= 3), 1.0)
    print(f"{name:13s} {time:7d} min {stages[0] * FLEET:22,.0f} pc {rare * FLEET * 0.001:18,.0f} pc")
```

```text title="Output"
machines needed to see the fault with 99% certainty
  fault affects 100.0% of machines: 1
  fault affects   5.0% of machines: 90
  fault affects   1.0% of machines: 459
  fault affects   0.1% of machines: 4,603
plan          total time   hit if fault affects all    if 0.1%, seen at 3+
all at once         0 min              1,000,000 pc              1,000 pc
two stages         30 min                 10,000 pc                 10 pc
four stages        90 min                  1,000 pc                 10 pc
```

A fault that stops *every* machine needs just **one** test machine. A rare one that affects 1 in 1,000 (a certain driver, a certain language) needs thousands. So the stages must *grow*: the first catches severe faults cheaply, the later ones catch rare faults.

Four stages cost 90 minutes. In exchange, the worst case falls from 1,000,000 machines to 1,000.

**Decision.**

1. Stage 0: your own computers. Then 0.1%, 1%, 10%, 100%, with 30 minutes between.
2. Choose the machines at random **across** Windows versions, countries and customer types. A first stage of identical test machines finds only the faults of test machines.
3. **Stop automatically.** The signal is not "errors reported". A crashed machine reports *nothing*. Count the machines that **stop responding**.
4. For an attack in progress, a faster path with two stages (10 minutes) and two people who approve it. An emergency justifies shorter waiting, never *no* test.
5. The agent starts safely: after two failed starts it returns to the last working content.

**Where the model breaks.** Some faults appear only after hours (memory leaks) or on a certain date. Thirty minutes will not reveal them. The random choice also assumes that every customer accepts being in the first stage. A hospital should be able to choose the last one.

## Exercise

Choose one case. Write a one-page review with the template of [Chapter 39](../part-6/39-threat-modelling.md): timeline, effect, causes, and five actions, each marked *prevents*, *detects* or *limits*. Link each action to a chapter. Being able to discuss one incident fluently is excellent preparation for interviews.

## Interview questions

??? question "Describe a public incident and what you learned from it."

    Choose one, in one minute: what happened, the chain of causes, the effect, one lesson for the technology and one for the process. Then say what you would check in your own system tomorrow.

??? question "Why did GitLab's backups fail without anyone noticing?"

    The jobs failed, and the warning emails were rejected. Nobody tested a restore. You must alert on the absence of success.

??? question "Why was CrowdStrike's update so much worse than an ordinary bug?"

    It ran in the kernel, reached all machines at once, and repeated at every start, so many needed repair by hand.

??? question "How can a regular expression stop a server?"

    Engines that backtrack may try very many ways to divide the text. With input from strangers, use an engine with linear time and limit CPU time.

??? question "How do you choose the stages of a rollout?"

    From the smallest fault you want to see. Small first for severe faults, growing for rare ones, chosen at random, with an automatic stop and enough waiting time.

!!! abstract "On the job"

    "Tell me about an outage" is a favourite question for SRE, DevOps and security roles. A calm, precise account without blame is the best answer.
