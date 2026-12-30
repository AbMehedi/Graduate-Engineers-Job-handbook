---
description: Partial failure, idempotency, replication, consistency, consensus and sharding, ending with a customer who was charged twice.
---

# 11. Distributed Systems

A distributed system is many computers cooperating over an unreliable network. Its defining problem is **partial failure**: some parts work, some do not, and often you cannot tell which.
{ .lead }

Core for **DevOps / SRE**, important for **backend** engineers
{ .meta }

## 11.1 Why distribute at all?

- **Scale**: one machine cannot hold the data or serve the traffic.
- **Availability**: survive the loss of a machine, rack or region.
- **Latency**: keep data close to users.
- **Organisation**: let teams release independently.

The price is complexity. Use one well-sized machine, plus a backup, until you have evidence that you need more.

### Availability arithmetic

Components that must **all** work multiply their availability, so a chain is weaker than any of its links. **Redundant** copies multiply their *failure* probabilities:

$$
A_{\text{series}} = \prod_i A_i
\qquad
A_{\text{parallel}} = 1 - \prod_i (1 - A_i)
$$

!!! example "Worked example: ten services at 99.9%"

    A request passes through 10 services, each available 99.9% of the time:

    $$
    0.999^{10} \approx 0.990
    $$

    Allowed downtime grows from about 43 minutes to about **7 hours** per 30-day month. Two independent copies of one service give $1 - 0.001^2 = 99.9999\%$. As [Chapter 3](../part-1/03-probability-statistics.md#31-the-rules) showed, real copies are never fully independent: a bad deployment takes down both.

### The eight fallacies

New engineers tend to assume that the network is reliable, latency is zero, bandwidth is infinite, the network is secure, the topology never changes, there is one administrator, transport is free and the network is uniform. All eight are false, and each causes its own class of bug.

## 11.2 Partial failure

Service A calls service B and gets a timeout. What happened?

| Possibility | Did B do the work? |
|---|:-:|
| The request was lost | No |
| B failed before finishing | Perhaps partly |
| B finished, then failed before replying | **Yes** |
| The reply was lost | **Yes** |
| B is only slow | Not yet, but it will |

A **cannot tell these apart**. If it gives up, work may be missing. If it retries, work may be done twice. Everything else in this chapter follows from that.

## 11.3 Idempotency and retries

An operation is **idempotent** if doing it twice has the same effect as doing it once: $f(f(x)) = f(x)$. Setting a name is idempotent. Adding 10 to a balance is not, and neither is `POST /payments`, unless you give each attempt the same **idempotency key** and let the server remember it.

Retries need three limits:

- **Exponential backoff**: wait longer after each failure, for example 0.1, 0.2, 0.4 seconds.
- **Jitter**: add randomness, or thousands of clients retry at the same instant and knock the service over again.
- **A budget**: stop after a few attempts, and retry only errors that may be temporary.

```python
import random

def backoff(attempt, base=0.1, cap=10.0):
    """Full jitter: anywhere between 0 and the exponential limit."""
    return random.uniform(0, min(cap, base * 2 ** attempt))

random.seed(0)
print([round(backoff(i), 2) for i in range(6)])
```

```text title="Output"
[0.08, 0.15, 0.17, 0.21, 0.82, 1.3]
```

!!! example "Worked example: retries that multiply"

    A request passes through three layers and each makes up to 3 attempts. When the database at the bottom fails, one user click becomes

    $$
    3 \times 3 \times 3 = 27 \text{ database calls}
    $$

    An overloaded database now receives 27 times its normal load. **Retry at one layer only**, and use a circuit breaker that stops calling a service that keeps failing.

### Delivery guarantees

| Guarantee | Meaning | How |
|---|---|---|
| At most once | May be lost, never repeated | Send once |
| At least once | Never lost, may be repeated | Retry until acknowledged |
| Exactly-once **effect** | Counted once | At least once, plus deduplication or idempotent processing |

Exactly-once *delivery* over an unreliable network is not possible in general, because of section 11.2. When a product advertises "exactly once", ask where its boundary is.

## 11.4 Replication

| Strategy | How writes work | Strength | Weakness |
|---|---|---|---|
| Single leader | The leader accepts writes and followers copy them | Simple, no write conflicts | The leader is a bottleneck, and failover is delicate |
| Multi-leader | Several nodes accept writes and sync later | Fast local writes in each region | Conflicts must be resolved |
| Leaderless | Write to $W$ of $N$ copies, read from $R$ | Tolerates slow or dead nodes | Stale reads, repair work |

**Quorums.** If $W + R > N$, every read set shares at least one node with every write set.

??? abstract "Proof of the overlap"

    Suppose a write set and a read set share no node. Together they contain $W + R$ distinct nodes. But only $N$ nodes exist, and $W + R > N$. This is a contradiction, so they share at least one. It is the pigeonhole principle from [Chapter 2](../part-1/02-discrete-mathematics.md#24-combinatorics).

With $N = 3$, choosing $W = 2, R = 2$ survives one failed node for both reads and writes. The overlap means a read *meets* the newest completed write. Concurrent writes and failed partial writes still need version numbers and care, so a quorum alone does not make the system linearizable.

**Replication lag** is what users notice. Someone posts a comment, refreshes and it is gone, because the read went to a follower that is a second behind. The usual fix is *read-your-own-writes*: send a user's reads to the leader for a short time after they write.

## 11.5 Consistency and CAP

| Model | Promise | Example |
|---|---|---|
| Linearizable (strong) | Behaves like a single copy | etcd, Spanner |
| Causal | A reply never appears before what it replies to | Comment threads |
| Read-your-writes | You always see your own changes | Profile pages |
| Eventual | Copies agree once writes stop | DNS, CDN caches |

**CAP.** When the network splits, nodes on the two sides cannot coordinate. Each side must either refuse some requests (choose **consistency**) or answer with possibly stale or conflicting data (choose **availability**).

```mermaid
flowchart TD
    P["Network partition"] --> C["CP: the minority side refuses<br/>locks, leader election, ledgers"]
    P --> A["AP: both sides answer<br/>carts, feeds, DNS"]
    A --> R["Merge conflicts afterwards"]
```

Partitions will happen, so "CA" is not a real option for a system spread over a network. **PACELC** adds the everyday case: *else*, with no partition, you still trade latency against consistency, because strong consistency has to wait for other nodes.

## 11.6 Consensus

Consensus lets a group agree on one value, such as who leads or what the next log entry is, even if some members crash. **Raft** (etcd, Consul, CockroachDB) and **Paxos** (Chubby, Spanner) are the classic algorithms. Raft in brief:

1. Every node is a follower, candidate or leader. The leader sends regular heartbeats.
2. A follower that hears nothing for a randomised time becomes a candidate, starts a new numbered **term** and asks for votes.
3. A candidate with votes from a **majority** becomes leader. Each node votes once per term.
4. The leader appends commands to its log and copies them out. An entry is committed once a majority has stored it.

Any two majorities overlap, so two leaders cannot be elected in the same term. Tolerating $f$ failures takes $2f + 1$ nodes:

| Nodes | Majority | Failures tolerated |
|:-:|:-:|:-:|
| 3 | 2 | 1 |
| 4 | 3 | 1 |
| 5 | 3 | 2 |
| 7 | 4 | 3 |

A fourth node adds cost without adding tolerance, which is why clusters have odd sizes.

## 11.7 Time and order

Clocks on different machines drift, and time synchronisation can move them backwards. Do not order events across machines by wall-clock time alone.

- **Lamport clocks** attach a counter to each event. If one event could have caused another, its number is smaller. The reverse is not guaranteed.
- **Vector clocks** also detect when two events were concurrent, which reveals conflicts.
- **Spanner** uses GPS and atomic clocks to bound the uncertainty, then waits it out.

On one machine, measure durations with a monotonic clock (`time.monotonic()`), never with the wall clock.

## 11.8 Partitioning (sharding)

| Method | How | Good for | Risk |
|---|---|---|---|
| Range | A–M here, N–Z there | Range scans | Hot spots: all of today's data hits one shard |
| Hash | `hash(key) % n` | Even spread | Range queries touch every shard. Changing `n` moves most keys |
| Consistent hashing | Keys and nodes on a ring | Adding nodes | Needs virtual nodes to stay balanced |

```python
import bisect, hashlib
from collections import Counter

class Ring:
    def __init__(self, nodes, vnodes=200):
        self.points = sorted((self.h(f"{n}#{i}"), n)
                             for n in nodes for i in range(vnodes))
        self.hashes = [p for p, _ in self.points]

    @staticmethod
    def h(s):
        return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], "big")

    def node(self, key):
        i = bisect.bisect(self.hashes, self.h(key)) % len(self.points)
        return self.points[i][1]              # first point clockwise from the key

keys = [f"user:{i}" for i in range(20_000)]
four, five = Ring("ABCD"), Ring("ABCDE")
print("share per node:", {n: f"{c / len(keys):.0%}" for n, c in
                          sorted(Counter(map(four.node, keys)).items())})
moved = sum(four.node(k) != five.node(k) for k in keys) / len(keys)
print(f"adding a fifth node moves {moved:.0%} of keys")
```

```text title="Output"
share per node: {'A': '24%', 'B': '28%', 'C': '25%', 'D': '23%'}
adding a fifth node moves 19% of keys
```

Compare this with the 80% moved by modulo hashing in [Chapter 2](../part-1/02-discrete-mathematics.md#modular-arithmetic).

## 11.9 Resilience patterns

| Pattern | Problem it solves |
|---|---|
| Timeout on every call | One slow dependency ties up all your threads |
| Retry with backoff and jitter | Brief failures |
| Circuit breaker | Repeated calls to a service that is already down |
| Bulkhead | One bad dependency using up every shared resource |
| Load shedding | Overload: refuse some requests quickly instead of failing all slowly |
| Queue between services | Bursts |
| Saga | A business transaction across services, undone by compensating steps |
| Outbox | Updating a database and publishing an event as one unit |

The **outbox** deserves a note. Writing to a database and then publishing to a queue can fail in between. Instead, write the event to a table *in the same transaction*, and let a separate process publish from that table.

## 11.10 Real problem: the customer who was charged twice

**Situation.** Your checkout calls a payment service. If the call times out, the code retries, and success rates went up when this was added. Now support receives a steady stream of complaints about double charges.

**Model.** By section 11.2, a timeout does not mean failure. Let $N$ be payments per day, $t$ the timeout rate and $q$ the share of timed-out calls where the charge went through:

$$
\text{double charges per day} = N \times t \times q
$$

**Analysis.** With 1,000,000 payments a day, 0.1% timeouts and $q = 40\%$:

$$
10^6 \times 0.001 \times 0.4 = 400 \text{ customers per day}
$$

A success rate of 99.9% hides this completely. Removing the retry is no answer, because then the other 600 customers a day see a failure for an order they wanted. The retry has to be made safe.

The client creates one key per **purchase**, not per attempt. The server stores the key and the result under a unique constraint, in the same transaction as the charge record:

```python
import sqlite3, uuid

class Payments:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE charges (key TEXT PRIMARY KEY, amount INT)")

    def charge(self, key, amount, lose_reply=False):
        with self.db:                                    # one transaction
            new = self.db.execute(
                "INSERT INTO charges VALUES (?, ?) ON CONFLICT (key) DO NOTHING",
                (key, amount)).rowcount == 1
        stored, = self.db.execute(
            "SELECT amount FROM charges WHERE key = ?", (key,)).fetchone()
        if stored != amount:
            raise ValueError("key reused for a different payment")
        if lose_reply:
            raise TimeoutError                           # the work is already done
        return "charged" if new else "already charged"

def checkout(service, key_for_attempt, amount=500):
    for attempt in range(3):
        try:
            return service.charge(key_for_attempt(), amount, lose_reply=attempt == 0)
        except TimeoutError:
            continue
    raise RuntimeError("payment status unknown")

def total(service):
    return service.db.execute("SELECT SUM(amount) FROM charges").fetchone()[0]

naive, safe = Payments(), Payments()
checkout(naive, lambda: str(uuid.uuid4()))               # new key every attempt
one_key = str(uuid.uuid4())
print(checkout(safe, lambda: one_key))                   # same key every attempt
print("billed for a 500 purchase:", total(naive), "without a stable key,", total(safe), "with one")
```

```text title="Output"
already charged
billed for a 500 purchase: 1000 without a stable key, 500 with one
```

**Decision.** Require an idempotency key on every payment request and keep keys at least as long as any client might retry (24 hours is common). Reject a reused key with a different amount. Run a daily reconciliation against the payment provider, because some failure will still slip through.

**Where the model breaks.** The example treats the charge as one database row. A real charge happens at an outside provider, so your database and theirs can still disagree if you crash between the two. Pass the same key on to the provider, record the attempt as *pending* before calling, and resolve pending attempts by asking the provider for their status.

## Pitfalls

- **Check-then-insert deduplication.** Two concurrent retries can both find nothing. Let a unique constraint decide.
- **Retrying at every layer**, which multiplies the load during an outage.
- **Using timestamps from different machines to decide which write is newer.**
- **Splitting into microservices early.** Every function call that becomes a network call gains all the failures in this chapter.

## Interview questions

??? question "Why can a distributed system fail partially, and how do you design for it?"

    Components and network links fail independently, and a timeout does not say which one failed. Use timeouts, limited retries with jitter, idempotent operations, redundancy and a degraded mode that still serves something useful.

??? question "Explain CAP with a concrete example."

    During a partition, a ledger refuses transfers on the minority side so that balances stay correct (CP). A shopping cart accepts additions on both sides and merges them later (AP).

??? question "How does Raft elect a leader?"

    A follower that misses heartbeats for a randomised timeout starts a new term and requests votes. A majority makes it leader. Random timeouts make repeated split votes unlikely.

??? question "How would you make a payment API safe to retry?"

    The client sends one idempotency key per purchase. The server stores it under a unique constraint together with the result, and returns that stored result on a repeat.

??? question "What is consistent hashing and why use it?"

    Nodes and keys are placed on a ring and each key belongs to the next node clockwise. Adding or removing a node moves only about $1/n$ of the keys, where modulo hashing moves most of them.

??? question "Why do consensus clusters have an odd number of nodes?"

    A cluster of $2f+1$ nodes tolerates $f$ failures. One extra node raises the majority size without raising the number of failures tolerated.

!!! abstract "On the job"

    Microservices, message consumers, caches and database replicas all raise these questions. So does every incident that involves a "flaky" dependency.
