---
description: Sets, logic, proof, counting and graphs, with the birthday bound derived and the SQL equivalents tested.
---

# 2. Discrete Mathematics and Logic

Discrete mathematics studies separate, countable things: sets, truth values, arrangements and networks. It underlies databases, access control, hashing and dependency graphs.
{ .lead }

Useful for **every** role track
{ .meta }

## 2.1 Sets and relations

A **set** is an unordered collection of distinct elements. SQL's set operators follow the same algebra.

| Operation | Notation | SQL | Python |
|---|:-:|---|---|
| Union | $A \cup B$ | `UNION` | `a.union(b)` |
| Intersection | $A \cap B$ | `INTERSECT` | `a & b` |
| Difference | $A \setminus B$ | `EXCEPT` | `a - b` |
| Cartesian product | $A \times B$ | `CROSS JOIN` | `itertools.product(a, b)` |
| Subset | $A \subseteq B$ | `A EXCEPT B` returns no rows | `a <= b` |

!!! warning "A join is not an intersection"

    `INNER JOIN` keeps one row per matching **pair**, so duplicates multiply. `INTERSECT` removes duplicates. They agree only when the join key is unique on both sides.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE a(id); INSERT INTO a VALUES (1), (2), (2);
    CREATE TABLE b(id); INSERT INTO b VALUES (2), (2), (3);
""")
for name, sql in {
    "INTERSECT ": "SELECT id FROM a INTERSECT SELECT id FROM b",
    "INNER JOIN": "SELECT a.id FROM a JOIN b ON a.id = b.id",
    "EXCEPT    ": "SELECT id FROM a EXCEPT SELECT id FROM b",
}.items():
    print(name, [row[0] for row in db.execute(sql)])
```

```text title="Output"
INTERSECT  [2]
INNER JOIN [2, 2, 2, 2]
EXCEPT     [1]
```

The join returns four rows because two copies of `2` on the left each match two copies on the right: $2 \times 2 = 4$.

A **relation** from $A$ to $B$ is any subset of $A \times B$. A **function** is a relation in which every element of $A$ is paired with exactly one element of $B$. Relations on a single set are described by these properties:

| Property | Meaning | Example |
|---|---|---|
| Reflexive | $a \mathrel R a$ always | "is in the same component as" |
| Symmetric | $a \mathrel R b$ implies $b \mathrel R a$ | "is connected to" |
| Antisymmetric | $a \mathrel R b$ and $b \mathrel R a$ imply $a = b$ | $\le$ |
| Transitive | $a \mathrel R b$ and $b \mathrel R c$ imply $a \mathrel R c$ | "is an ancestor of" |

Reflexive, symmetric and transitive together make an **equivalence relation**, which splits a set into groups. Reflexive, antisymmetric and transitive make a **partial order**, which is what a dependency graph describes.

### One-to-one, onto and reversible functions

| Kind of function | Meaning | Engineering example |
|---|---|---|
| Injective (one-to-one) | Different inputs give different outputs | A primary key: no two rows share one |
| Surjective (onto) | Every output is reached | A shard function that leaves no shard empty |
| Bijective | Both, so it can be reversed exactly | Encryption with a fixed key, lossless encoding |

A hash function is **not** injective, because it maps a large set into a small one. So two equal hashes do not prove that the inputs are equal. A hash table must still compare the keys, and a system that identifies files by hash relies on collisions being improbable, not impossible.

## 2.2 Propositional and predicate logic

| $p$ | $q$ | $\lnot p$ | $p \land q$ | $p \lor q$ | $p \to q$ | $p \leftrightarrow q$ |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| T | T | F | T | T | T | T |
| T | F | F | F | T | **F** | F |
| F | T | T | F | T | **T** | F |
| F | F | T | F | F | **T** | T |

The column people get wrong is $p \to q$. It is false only when $p$ is true and $q$ is false. "If the user is an admin, show the panel" makes no promise about non-admins, so a non-admin seeing the panel does not break the rule. If you meant "only admins", you need the reverse: "if the panel is shown, the user is an admin".

Two forms are worth keeping apart:

- The **contrapositive** $\lnot q \to \lnot p$ is equivalent to $p \to q$.
- The **converse** $q \to p$ is not.

**De Morgan's laws** let you push a negation inside a condition safely:

$$
\lnot(p \land q) \equiv \lnot p \lor \lnot q
\qquad
\lnot(p \lor q) \equiv \lnot p \land \lnot q
$$

```python
from itertools import product

for active, verified in product([True, False], repeat=2):
    before = not (active and verified)      # one negated condition
    after = not active or not verified      # two clear reasons to refuse
    assert before == after
```

**Predicate logic** adds quantifiers: $\forall$ (for all) and $\exists$ (there exists). Python's `all()` and `any()` are the same idea. Negation swaps them:

$$
\lnot \forall x\, P(x) \equiv \exists x\, \lnot P(x)
$$

"Not every test passed" means "some test failed". One consequence surprises people: `all([])` is `True`, because an empty collection contains no counterexample. A check such as `all(is_valid(x) for x in items)` therefore passes on empty input.

## 2.3 Proof techniques you will use

| Technique | Method | Where it appears |
|---|---|---|
| Direct proof | Start from the premises and derive the conclusion | Correctness of a formula |
| Contradiction | Assume the opposite and derive something impossible | Undecidability of the halting problem |
| Induction | Prove a base case, then show case $k$ implies case $k+1$ | Recursive functions |
| Loop invariant | A statement true before and after every iteration | Correctness of loops |

!!! example "Worked example: induction and recursion are the same argument"

    **Claim:** $1 + 2 + \dots + n = \dfrac{n(n+1)}{2}$ for every $n \ge 1$.

    **Base case**, $n = 1$: the left side is 1 and the right side is $\frac{1 \cdot 2}{2} = 1$.

    **Inductive step.** Assume the claim holds for $k$. Then

    $$
    \begin{aligned}
    1 + 2 + \dots + k + (k+1)
    &= \frac{k(k+1)}{2} + (k+1) \\[6pt]
    &= \frac{k(k+1) + 2(k+1)}{2} \\[6pt]
    &= \frac{(k+1)(k+2)}{2}
    \end{aligned}
    $$

    which is the formula with $n = k + 1$. The claim holds for all $n \ge 1$.

```python
def sum_to(n: int) -> int:
    if n == 1:                    # base case
        return 1
    return sum_to(n - 1) + n      # inductive step: trust the smaller case

assert all(sum_to(n) == n * (n + 1) // 2 for n in range(1, 500))
```

A **loop invariant** is induction applied to a loop. To use one, show three things: it holds before the first iteration, each iteration preserves it, and when the loop stops it gives you the answer. [Chapter 5](05-data-structures.md#binary-search-with-the-invariant-spelled-out) does this for binary search.

## 2.4 Combinatorics

Count the possibilities before writing code that enumerates them.

| Question | Formula | Example |
|---|:-:|---|
| Ordered, repetition allowed | $n^k$ | 8-character passwords from 62 symbols: $62^8 \approx 2.2 \times 10^{14}$ |
| Ordered, no repetition | $\dfrac{n!}{(n-k)!}$ | Podium of 3 from 10 runners: $10 \cdot 9 \cdot 8 = 720$ |
| Unordered, no repetition | $\dbinom nk = \dfrac{n!}{k!\,(n-k)!}$ | Choose 2 of 5 features: 10 |
| All subsets | $2^n$ | Subsets of 30 features: $2^{30} \approx 10^9$ |

The **pigeonhole principle**: put $n+1$ items into $n$ boxes and some box holds at least two. This is why a hash function with more possible inputs than outputs must have collisions, and why no lossless compressor can shrink every file.

### The birthday bound

Pick $k$ items at random from $N$ equally likely values. How soon does a repeat become likely?

**Step 1.** Compute the chance of no repeat. Each new item must avoid all the earlier ones:

$$
P(\text{no repeat}) = \prod_{i=0}^{k-1}\left(1 - \frac iN\right)
$$

**Step 2.** For small $t$, $1 - t \approx e^{-t}$, and the exponents add:

$$
P(\text{no repeat}) \approx \exp\left(-\frac{0 + 1 + \dots + (k-1)}{N}\right) = e^{-k(k-1)/2N}
$$

The sum in the exponent is the formula proved by induction above.

**Step 3.** Set this to $\tfrac12$ and solve for $k$:

$$
\frac{k^2}{2N} \approx \ln 2
\;\Longrightarrow\;
k \approx \sqrt{2 \ln 2}\,\sqrt N \approx 1.18\sqrt N
$$

For $N = 365$ this gives $k \approx 22.5$, so 23 people are enough.

<figure markdown="span">
![A curve rising steeply from 0. It passes 50.7 percent at 23 people and 97 percent at 50 people](../assets/figures/ch02-birthday.svg)
<figcaption>Collisions become likely at about the square root of the number of possible values.</figcaption>
</figure>

```python
import math

def p_collision(k: float, bits: int) -> float:
    """Chance of at least one repeat among k random IDs of the given size."""
    return -math.expm1(-k * (k - 1) / (2 * 2**bits))   # accurate for tiny values

for bits in (32, 64, 122):
    print(f"{bits:3d} random bits: even odds at {1.1774 * 2**(bits / 2):.1e} IDs, "
          f"chance after a billion IDs = {p_collision(1e9, bits):.1e}")
```

```text title="Output"
 32 random bits: even odds at 7.7e+04 IDs, chance after a billion IDs = 1.0e+00
 64 random bits: even odds at 5.1e+09 IDs, chance after a billion IDs = 2.7e-02
122 random bits: even odds at 2.7e+18 IDs, chance after a billion IDs = 9.4e-20
```

- **32 bits** collide after tens of thousands of items.
- **64 bits** carry a few percent risk at a billion items and reach even odds at about five billion.
- **122 bits**, the random part of a version 4 UUID, are safe at any practical scale.

### Modular arithmetic

Two integers are **congruent** modulo $m$ when they leave the same remainder: $a \equiv b \pmod m$. You can reduce at any point without changing the result:

$$
\begin{aligned}
(a + b) \bmod m &= \bigl((a \bmod m) + (b \bmod m)\bigr) \bmod m \\
(a \cdot b) \bmod m &= \bigl((a \bmod m)\,(b \bmod m)\bigr) \bmod m
\end{aligned}
$$

This keeps numbers small in hash functions, checksums and RSA. It also explains a common scaling surprise.

!!! example "Worked example: adding a fifth cache server"

    Keys are assigned to servers by `hash(key) % N`. You grow from 4 servers to 5. What share of keys moves?

    A key with hash $h$ stays only if $h \bmod 4 = h \bmod 5$. Since 4 and 5 share no factors, the pair of remainders repeats every $4 \times 5 = 20$ values. Within one cycle, only $h = 0, 1, 2, 3$ give equal remainders.

    $$
    P(\text{stays}) = \frac{4}{20} = 20\%
    $$

    So **80% of the cache is lost at once**, and the database behind it takes the load. The ideal is to move only the fifth of the keys that the new server should own. **Consistent hashing** achieves roughly that by placing servers and keys on a ring, so a new server takes over only the keys next to it.

```python
hashes = range(100_000)
moved = sum(h % 4 != h % 5 for h in hashes) / len(hashes)
print(f"modulo hashing moves {moved:.0%} of keys; the ideal is {1 / 5:.0%}")
```

```text title="Output"
modulo hashing moves 80% of keys; the ideal is 20%
```

## 2.5 Graph theory

A **graph** $G = (V, E)$ is a set of vertices and a set of edges between them. It models networks, dependencies, state machines, road maps and attack paths.

```mermaid
flowchart LR
    A((A)) --- B((B))
    A --- C((C))
    B --- D((D))
    C --- D
```

The same graph can be stored in two ways:

=== "Adjacency list"

    ```python
    graph = {
        "A": ["B", "C"],
        "B": ["A", "D"],
        "C": ["A", "D"],
        "D": ["B", "C"],
    }
    ```

    Space is $O(V + E)$. Listing neighbours is fast. Use this for sparse graphs, which covers most real ones.

=== "Adjacency matrix"

    | | A | B | C | D |
    |:-:|:-:|:-:|:-:|:-:|
    | **A** | 0 | 1 | 1 | 0 |
    | **B** | 1 | 0 | 0 | 1 |
    | **C** | 1 | 0 | 0 | 1 |
    | **D** | 0 | 1 | 1 | 0 |

    Space is $O(V^2)$. Checking whether one edge exists is $O(1)$. Use this for small or dense graphs. It is symmetric because the graph is undirected.

A quick check: the degrees are $2 + 2 + 2 + 2 = 8$, twice the 4 edges. This is the **handshake lemma**, $\sum_v \deg(v) = 2\lvert E\rvert$, and it holds because every edge has two ends.

| Term | Meaning | Engineering example |
|---|---|---|
| Directed | Edges have a direction | Followers, web links |
| Weighted | Edges carry a cost | Network latency, road distance |
| DAG | Directed with no cycles | Build systems, Airflow pipelines, Git history |
| Tree | Connected, no cycles, exactly $V - 1$ edges | File systems, the DOM |
| Bipartite | Two groups, edges only between them | Users and products |
| Connected component | A maximal set of mutually reachable vertices | Clusters of compromised hosts |

### Topological sort

A topological order places every task after its dependencies. It exists exactly when the graph has no cycle.

```mermaid
flowchart LR
    fetch --> build --> test --> deploy
    fetch --> lint --> deploy
```

**Kahn's algorithm** repeatedly takes a node with no unmet dependencies and removes it.

| Step | Ready queue | Take | Newly ready |
|:-:|---|---|---|
| 1 | fetch | fetch | build, lint |
| 2 | build, lint | build | test |
| 3 | lint, test | lint | none (deploy still waits for test) |
| 4 | test | test | deploy |
| 5 | deploy | deploy | none |

```python
from collections import defaultdict, deque

def topo_sort(deps: dict[str, list[str]]) -> list[str]:
    """Order tasks so that every dependency runs first. O(V + E)."""
    waiting = defaultdict(int)          # task -> number of unmet dependencies
    unlocks = defaultdict(list)         # task -> tasks that depend on it
    for task, reqs in deps.items():
        waiting[task] += 0
        for r in reqs:
            waiting[r] += 0
            waiting[task] += 1
            unlocks[r].append(task)

    ready = deque(t for t, n in waiting.items() if n == 0)
    order = []
    while ready:
        task = ready.popleft()
        order.append(task)
        for t in unlocks[task]:
            waiting[t] -= 1
            if waiting[t] == 0:
                ready.append(t)
    if len(order) != len(waiting):      # leftover tasks all wait on each other
        raise ValueError("cycle detected")
    return order

print(topo_sort({"build": ["fetch"], "lint": ["fetch"],
                 "test": ["build"], "deploy": ["test", "lint"]}))
```

```text title="Output"
['fetch', 'build', 'lint', 'test', 'deploy']
```

## 2.6 Real problem: how long should a short link be?

**Situation.** You are building a URL shortener. Links look like `sho.rt/aZ3k9Qp`, using 62 characters (a–z, A–Z, 0–9). You expect 100 million links in the first year and 1 billion within five. Someone proposes 7 random characters because "that is 3.5 trillion codes, we will never collide". Check the claim.

**Model.** Codes are drawn uniformly from $N = 62^7 \approx 3.52 \times 10^{12}$ possibilities. This is the birthday problem.

**Analysis.** Three separate questions hide in the claim.

*1. Will any collision happen?* Even odds arrive at

$$
1.18\sqrt N \approx 2.2 \text{ million links}
$$

That is about eight days into the first year. The claim is false.

*2. How many collisions?* There are about $k^2/2$ pairs of links, and each pair matches with probability $1/N$:

$$
\mathbb E[\text{collisions}] \approx \frac{k^2}{2N} = \frac{(10^8)^2}{2 \times 3.52 \times 10^{12}} \approx 1{,}420 \text{ in year one}
$$

Without a check, about 1,420 people would find that their link opens someone else's page.

*3. Is that expensive to handle?* With 1 billion links stored, a new code is already taken with probability $10^9 / N \approx 0.03\%$. A unique constraint plus a retry costs almost nothing.

The formula is easy to test at a smaller scale:

```python
import random

random.seed(1)
N, k = 62**4, 100_000
runs = [k - len({random.randrange(N) for _ in range(k)}) for _ in range(20)]
print(f"predicted {k * k / (2 * N):.0f} collisions, "
      f"simulated average {sum(runs) / len(runs):.0f}")
```

```text title="Output"
predicted 338 collisions, simulated average 337
```

There is a fourth question nobody asked: **can links be guessed?** With 1 billion live links, a random guess succeeds once in about $N / 10^9 \approx 3{,}500$ tries. A script finds private documents within minutes.

| Design | Collisions | Guessable? | Length |
|---|---|---|:-:|
| Counter written in base 62 | None | Yes, just count upwards | up to 6 |
| 7 random characters + unique constraint | Retried | 1 in 3,500 guesses | 7 |
| 11 random characters + unique constraint | 1% chance of even one | 1 in 52 billion guesses | 11 |

**Decision.** Use 7 random characters with a unique constraint and a retry for public links. Use 11 or more for anything private, and add access control, because a secret URL is not a permission check.

**Where the model breaks.** It assumes uniform randomness. A weak generator, or codes made by truncating a hash of similar inputs without a check, can do worse. Letting users pick custom names also removes the randomness.

## Pitfalls

- **Writing `not a and b` when you mean `not (a and b)`.** `not` binds tighter than `and`. Mistakes like this cause real authorisation bugs.
- **Assuming random IDs never collide.** Do the birthday arithmetic for your expected volume.
- **Using `NOT IN` with a subquery that can return `NULL`.** The comparison becomes unknown and the query returns no rows. Prefer `NOT EXISTS`.
- **Using an adjacency matrix for a large sparse graph.** A million vertices need $10^{12}$ cells.

## Interview questions

??? question "Why do hash collisions become likely long before the output space is used up?"

    The number of pairs grows as $k^2/2$, and each pair collides with probability $1/N$. Collisions become likely when $k^2/2$ is comparable to $N$, so at around $\sqrt N$ items.

??? question "How do you detect a cycle in a dependency graph?"

    Run a depth-first search with three colours (unvisited, in progress, done) and look for an edge to an in-progress node. Or run Kahn's algorithm and check whether any node is left unprocessed. Both are $O(V + E)$.

??? question "State the loop invariant of binary search."

    If the target is present, it lies within the current search range.

??? question "What is the SQL equivalent of set difference?"

    `EXCEPT`. A `LEFT JOIN … WHERE b.id IS NULL` or `NOT EXISTS` returns the same members but keeps duplicates from the left table.

??? question "You shard by hash(key) % N and add one server. What happens?"

    Most keys move: going from $N$ to $N + 1$ servers, only about $1/(N+1)$ of them stay. For a cache this causes a surge of misses on the database. Consistent hashing or a fixed number of virtual partitions moves only about $1/(N+1)$ of the keys instead.

!!! abstract "On the job"

    Topological sort orders the steps in a CI pipeline or package manager. Simplifying logic prevents access-control bugs. Graph traversal finds lateral-movement paths in security work.
