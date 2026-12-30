---
description: A process for system design interviews, estimation, a full URL shortener, and a ticket sale that 500,000 people want at once.
---

# 40. System Design

System design interviews test whether you can turn a vague request into a reasoned architecture and defend its trade-offs. There is no single right answer, but there is a right process.
{ .lead }

Core for **backend**, **DevOps** and **ML** engineers
{ .meta }

## 40.1 The process, in 45 minutes

| Step | Time | What you do |
|---|:-:|---|
| 1. Requirements | 5 min | What it does, how large, how fast, how reliable. Say what is *out* of scope |
| 2. Estimates | 5 min | Requests per second, storage, bandwidth, reads against writes |
| 3. API and data | 5 min | Endpoints, main entities, how they are looked up |
| 4. Overview | 10 min | Boxes and arrows for the normal case, from end to end |
| 5. Details | 15 min | Bottlenecks, failures, whatever the interviewer picks |
| 6. Summary | 5 min | Trade-offs, what to monitor, next steps |

The most common mistake is drawing boxes in the first minute. The most convincing sentence is "I choose X over Y **because** of this number".

## 40.2 Estimation

| Useful number | Value |
|---|---|
| Seconds per day | 86,400, roughly $10^5$ |
| 1 million requests per day | about 12 per second |
| Peak | 2–5 times the average, far more for events |
| One application server | hundreds to a few thousand simple requests per second |
| One tuned PostgreSQL primary | thousands of simple writes per second |
| One Redis node | about 100,000 simple operations per second |

Round boldly. The purpose is to find out which *kind* of system you need: one machine, ten or a thousand.

## 40.3 Building blocks

| Need | Block | Chapter |
|---|---|---|
| Spread traffic | Load balancer | [17](../part-3/17-api-design.md), [23](../part-4/23-cloud.md) |
| Fast reads | CDN, Redis, read replicas | [15](../part-3/15-databases.md), [25](../part-4/25-reliability.md) |
| Structured, durable data | Relational database | [15](../part-3/15-databases.md), [16](../part-3/16-transactions.md) |
| Huge scale, simple lookups | Key-value store, sharding | [11](../part-2/11-distributed-systems.md) |
| Slow work, bursts | Queue or log (SQS, RabbitMQ, Kafka) | [11](../part-2/11-distributed-systems.md) |
| Large files | Object storage with a CDN | [23](../part-4/23-cloud.md) |
| Text search | Inverted index (OpenSearch) | [15](../part-3/15-databases.md) |
| Agreement between nodes | etcd, ZooKeeper | [11](../part-2/11-distributed-systems.md) |

### Caching

| Strategy | How | Trade-off |
|---|---|---|
| **Cache-aside** | Read the cache. On a miss, read the database and fill the cache | Simple. Data may be stale |
| Write-through | Write both together | Always fresh, slower writes |
| Write-behind | Write the cache, save later | Fast, but data can be lost |

Caching works because popularity is uneven. If the item of rank $r$ is requested in proportion to $1/r$ (**Zipf's law**), then the $k$ most popular of $N$ items receive this share of the requests:

$$
\text{hit rate} = \frac{H_k}{H_N} \approx \frac{\ln k + 0.58}{\ln N + 0.58}
\qquad\text{where } H_n = 1 + \tfrac12 + \dots + \tfrac1n
$$

<figure markdown="span">
![Share of requests answered by a cache against its size, for 10 million links with Zipf popularity. Holding 10,000 links gives 59 percent, holding one million gives 86 percent](../assets/figures/ch40-cache.svg)
<figcaption>With 10 million links, a cache for only 0.1% of them already answers 59% of requests.</figcaption>
</figure>

A small cache goes a long way, and each further step costs ten times more memory.

!!! warning "Cache stampede"

    When a very popular entry expires, thousands of requests miss together and strike the database. Let *one* request reload while the others wait, add random variation to lifetimes, or refresh before expiry.

### Availability of a chain

Parts that are all needed multiply. Redundant parts multiply their *failures*:

$$
\text{in series: } A_1 \times A_2 \times \dots
\qquad
\text{redundant: } 1 - (1 - A)^n
$$

Five components of 99.9% in series give $0.999^5 = 99.5\%$, about 3.6 hours of downtime per month. Two independent copies of a 99% server give $1 - 0.01^2 = 99.99\%$. The word *independent* carries that calculation: two copies with the same bug fail together.

## 40.4 Worked example: a URL shortener

### Step 1: requirements

- **Does:** create a short link, redirect, optional custom name and expiry, simple click counts.
- **Quality:** redirects almost always available, below 50 ms at p99 from the edge, codes that cannot be guessed, links that are never lost.
- **Not now:** user interface, spam detection in depth. Mention both.

### Step 2: estimates

$$
\begin{aligned}
\text{writes} &= \frac{100 \times 10^6 \text{ per month}}{2.6 \times 10^6 \text{ s}} \approx 40 \text{ per second} \\[6pt]
\text{reads} &= 100 \times 40 = 4{,}000 \text{ per second, peak } 20{,}000 \\[2pt]
\text{links in 5 years} &= 100 \times 10^6 \times 60 = 6 \times 10^9 \\[2pt]
\text{storage} &= 6 \times 10^9 \times 500 \text{ B} = 3 \text{ TB} \\[2pt]
\text{codes of 7 characters} &= 62^7 \approx 3.5 \times 10^{12}
\end{aligned}
$$

**Conclusion:** writes are modest and storage fits on one machine. The challenge is *fast, reliable reads*.

### Step 3: API and data

```http
POST /v1/urls      {"long_url": "https://...", "alias": "eid-sale", "expires_at": "..."}
                   201 {"code": "aZ3kP9q", "short_url": "https://sho.rt/aZ3kP9q"}
GET  /{code}       302 Location: https://...      (404 unknown, 410 expired)
GET  /v1/urls/{code}/stats
```

```sql
CREATE TABLE urls (
  code       VARCHAR(16) PRIMARY KEY,
  long_url   TEXT NOT NULL,
  owner_id   BIGINT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at TIMESTAMPTZ
);
```

All reads are lookups by key, so a key-value store would also work. Start with PostgreSQL: it carries this load with replicas and a cache, and the team knows it.

### Step 4: overview

```mermaid
flowchart TD
    B["Browser"] --> C["CDN, edge"] -->|miss| L["Load balancer"] --> R["Redirect service"]
    R --> K[("Redis")]
    R -->|miss| D[("Read replicas")]
    R -.->|click event| Q["Queue"] --> A["Analytics workers"] --> S[("Column store")]
    W["Client"] -->|create| L2["Write service"] --> P[("Primary")] -->|replicates| D
```

### Step 5: details

**How are codes made?**

| Method | For | Against |
|---|---|---|
| Start of a hash of the URL | Same URL, same code | Collisions, users share codes |
| Counter in base 62 | Short, no collisions | Guessable, one central counter |
| Blocks of a counter per server | No coordination per request | The order must be hidden |
| **Random, 7 characters** | Cannot be guessed, no coordination | Rare collisions, solved by the primary key |

Choose random. Even after five years, the chance that a new code is taken is

$$
\frac{6 \times 10^9}{3.5 \times 10^{12}} \approx 0.17\%
$$

so about 1 in 590 creations needs a second try.

```python
import secrets, string

ALPHABET = string.digits + string.ascii_letters             # base 62

def new_code(n=7):
    return "".join(secrets.choice(ALPHABET) for _ in range(n))

def create(store: dict, long_url: str, make=new_code, tries=5):
    for _ in range(tries):
        code = make()
        if store.setdefault(code, long_url) is long_url:    # like INSERT ... ON CONFLICT
            return code
    raise RuntimeError("no free code found")

store = {"taken00": "https://old.example"}
attempts = iter(["taken00", "free000"])                     # force one collision
print(create(store, "https://new.example", make=lambda: next(attempts)))
print(store["taken00"], "is unchanged")
print("retries expected after 5 years:", f"{6e9 / 62 ** 7:.2%}")
```

```text title="Output"
free000
https://old.example is unchanged
retries expected after 5 years: 0.17%
```

**301 or 302?** A 301 is permanent. Browsers remember it, which saves load, but you no longer see repeat clicks and cannot change the target. A 302 sends each click through you. Choose 302 if you need analytics or the power to block a harmful link, and say why.

**Analytics** must not slow the redirect. Send an event to a queue and count later.

**When something fails:**

| Failure | Effect | Response |
|---|---|---|
| Redis | All reads reach the database | Replicas sized for this, small cache in each process |
| Primary | No new links. Redirects continue | Automatic failover, 503 for creation |
| Queue | Clicks not counted | Short local buffer. Accept some loss |
| Region | Redirects stop | Copies in a second region |

**Abuse.** Limit creation per user, check targets against lists of harmful sites, allow removal.

### Step 6: summary

"It is read-heavy, so I use random codes with a unique constraint, several cache layers and asynchronous counting. It degrades in steps instead of failing at once. I would watch redirect p99, cache hit rate, 404s and creation errors."

## 40.5 Other classics and their core

| Question | The interesting part |
|---|---|
| Rate limiter | Token bucket or sliding window, shared counters ([Chapter 5](../part-1/05-data-structures.md)) |
| News feed | Prepare feeds when writing or when reading, celebrities |
| Chat | WebSockets, order within a conversation, offline messages |
| Ride sharing | Search by location (geohash, H3), matching |
| Video streaming | Transcoding, adaptive quality, CDN |
| Key-value store | Consistent hashing, replication, quorums |
| Notifications | Queues, retries, no duplicates, user preferences |
| Payments | Idempotency, double-entry ledger, reconciliation |
| Web crawler | Politeness, duplicates, priorities |
| Autocomplete | Top results stored per prefix, latency budget |

!!! example "Worked example: the news feed decision"

    A user follows 200 people and opens the app 10 times a day. Each person posts once every 2 days.

    - **Fan-out on read:** gather 200 lists at each opening: $10 \times 200 = 2{,}000$ reads per user and day.
    - **Fan-out on write:** copy each post to every follower's feed. An average user causes $0.5 \times 200 = 100$ writes per day, and each opening is 1 read.

    Writing is about 20 times cheaper, *until* somebody with 20 million followers posts: 20 million writes for one post. So combine them: fan-out on write for ordinary users, and add celebrities' posts when reading.

## 40.6 Real problem: half a million people, 30,000 tickets

**Situation.** Eid train tickets go on sale at 8:00. There are 30,000 seats, and 500,000 people are waiting. Last year the site collapsed within seconds, people refreshed for an hour, and seats were *still* unsold at 9:00. Management asks for "more servers".

**Model.** The site can answer 2,000 requests per second. People refresh about every 5 seconds:

$$
\frac{500{,}000}{5 \text{ s}} = 100{,}000 \text{ requests per second}
\quad\Rightarrow\quad
P(\text{answered}) = \frac{2{,}000}{100{,}000} = 2\%
$$

A purchase needs 4 successful steps: search, reserve, pay, confirm. A reserved seat is held for 10 minutes.

**Analysis.** Why did seats stay unsold although everyone wanted them?

```python
from scipy.stats import binom

p, gap = 2_000 / 100_000, 5                     # success per try, seconds between tries
print(f"all four steps at the first try: {p ** 4:.0e}")
print(f"average wait per step: {gap / p:.0f} s, for four steps: {4 * gap / p / 60:.0f} min")

tries = 600 // gap                              # tries while the seat is held
finish = binom.sf(1, tries, p)                  # needs at least 2 more successes
print(f"reserved seats that get paid in 10 minutes: {finish:.0%}")
```

```text title="Output"
all four steps at the first try: 2e-07
average wait per step: 250 s, for four steps: 17 min
reserved seats that get paid in 10 minutes: 69%
```

About 3 in 10 reserved seats return unpaid after 10 minutes, taken by people who *wanted* to pay and could not get through. Then the same happens again. The servers are fully busy and most of their work is wasted. This is **congestion collapse**: load rises and useful work falls.

Would more servers help? To answer everyone you would need 50 times as many, for a few minutes a year. And the database, which must make sure each seat is sold once, cannot be multiplied that way.

The better question is: why let 500,000 people in, when at most 30,000 can succeed?

```mermaid
flowchart LR
    U["500,000 people"] --> C["Waiting page<br/>static, on a CDN"]
    C -->|"300 per second"| S["Shop<br/>2,000 requests/s"]
    S --> D[("Seats")]
    C -->|"place too far back"| N["honest answer at once"]
```

```python
SEATS, BUY, ADMIT = 30_000, 0.80, 300           # 80% of admitted people really buy

free, admitted, minute, rounds = SEATS, 0, 0.0, []
while free >= 1:
    admitted += free
    minute += free / ADMIT / 60                 # time to let them in
    rounds.append((round(minute, 1), round(SEATS - free * (1 - BUY))))
    free = free * (1 - BUY)                     # unpaid seats return...
    minute += 5                                 # ...after a 5-minute hold
print("minute, seats sold:", rounds[:4])
print(f"people admitted: {admitted:,.0f}, load on the shop: {ADMIT * 4:,} requests/s")
```

```text title="Output"
minute, seats sold: [(1.7, 24000), (7.0, 28800), (12.1, 29760), (17.1, 29952)]
people admitted: 37,500, load on the shop: 1,200 requests/s
```

**Decision.**

1. **A waiting room.** Everybody who arrives before 8:00 gets a *random* place, so a fast connection or a script brings no advantage. The page is static and costs almost nothing.
2. **Admit 300 people per second**, which is 1,200 requests per second and 60% of capacity. Each request now succeeds the first time.
3. **Tell people the truth.** About 37,500 will be admitted. Someone at place 200,000 hears "practically no chance" at 8:01 and need not refresh for an hour. That is the greatest improvement for 460,000 people.
4. Hold seats for 5 minutes instead of 10. Payment now works, so nobody needs longer.
5. A signed token proves admission, so the shop refuses anyone who skips the queue.
6. Test it at full size a week earlier.

The first round sells 24,000 seats within the first few minutes, on the servers they already have.

**Where the model breaks.** People do not refresh evenly, and bots will take many places. Tie each place to a verified phone number or identity card and limit tickets per person. If payment runs through an external provider, *its* limit may be lower than yours, so ask beforehand. And the waiting page is now the most important page in the country: serve it from a CDN, separate from everything else.

## Pitfalls

- **Naming technologies in place of reasons.** "Kafka" is not an answer. "A log, because three teams read the same events" is.
- **Designing for a billion users** when the estimate says 40 writes per second.
- **Silence.** The interviewer can only judge what you say aloud.
- **Only the normal case.** Always ask "what if this box disappears?"

## Interview questions

??? question "Design a URL shortener."

    Follow section 40.4: requirements, estimates, API, overview, details, summary.

??? question "How do you choose between SQL and NoSQL?"

    By how data is accessed, by the need for transactions and relationships, by scale, and by what the team knows. Relational is a sensible default.

??? question "Fan-out on write or on read for a news feed?"

    Write for ordinary users, because reads are far more frequent. Read for accounts with millions of followers. Most systems combine both.

??? question "How do you make a system highly available?"

    Redundancy at each level, no single point of failure, health checks and failover, several zones, and graceful degradation. Then test it by switching parts off.

??? question "What would you monitor?"

    Latency, traffic, errors and saturation per service, cache hit rate, queue delay, replication delay and the error budget.

??? question "A site collapses when tickets go on sale. Would you add servers?"

    Not first. If demand is 50 times capacity, retries waste nearly all work. Limit admission with a waiting room so that every admitted request succeeds.

!!! abstract "On the job"

    Design rounds are standard for mid-level roles and increasingly appear for strong graduates. Practise one design a week, aloud, on paper.
