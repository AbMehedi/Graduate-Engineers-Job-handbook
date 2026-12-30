---
description: Data structure costs, fifteen interview patterns, traced algorithms and sorting, with tested Python.
---

# 5. Data Structures and Algorithms

Most interview problems, and many production performance fixes, come down to one decision: pick the structure whose cheap operations match what you do most often.
{ .lead }

Core for **backend** and **ML / AI** engineers, and for almost every coding interview
{ .meta }

## 5.1 Data structure costs

| Structure | Access by position | Search | Insert | Delete | Use when |
|---|:-:|:-:|:-:|:-:|---|
| Array, Python `list` | $O(1)$ | $O(n)$ | end $O(1)$*, middle $O(n)$ | end $O(1)$, middle $O(n)$ | Indexing and iterating |
| Doubly linked list | $O(n)$ | $O(n)$ | $O(1)$ at a known node | $O(1)$ at a known node | Frequent splicing, LRU caches |
| Stack | top $O(1)$ | n/a | $O(1)$* | $O(1)$ | Undo, DFS, parsing |
| Queue, `deque` | ends $O(1)$ | $O(n)$ | ends $O(1)$ | ends $O(1)$ | BFS, job queues, sliding windows |
| Hash table, `dict` | n/a | $O(1)$ avg | $O(1)$ avg* | $O(1)$ avg | Lookup, counting, deduplication |
| Balanced search tree | $O(\log n)$† | $O(\log n)$ | $O(\log n)$ | $O(\log n)$ | Ordered data, range queries |
| Binary heap, `heapq` | min $O(1)$ | $O(n)$ | $O(\log n)$ | min $O(\log n)$ | Top-k, scheduling, Dijkstra |
| Trie | n/a | $O(L)$ | $O(L)$ | $O(L)$ | Autocomplete, prefix matching |
| B+ tree | n/a | $O(\log n)$ | $O(\log n)$ | $O(\log n)$ | Database and filesystem indexes |

\* Amortised. † Only if each node also stores the size of its subtree. $L$ is the length of the key.

For a graph stored as an adjacency list, adding an edge is $O(1)$, visiting the neighbours of $v$ is $O(\deg v)$ and a full traversal is $O(V + E)$.

### Interface before implementation

An **abstract data type** says *what* you can do. A **data structure** says *how* it is done. "Priority queue" is an interface: add an item, remove the smallest. A binary heap, a sorted list and a plain list all implement it at different costs:

| Priority queue built on | Add | Remove smallest | Good when |
|---|:-:|:-:|---|
| Unsorted list | $O(1)$ | $O(n)$ | Many adds, almost no removals |
| Sorted list | $O(n)$ | $O(1)$ | Few adds, many removals |
| Binary heap | $O(\log n)$ | $O(\log n)$ | A mix of both, the usual case |

So choose in this order: list the operations you need, estimate how often each runs, then pick the structure that makes the frequent ones cheap.

## 5.2 Inside hash tables, trees and heaps

### Hash tables

A hash function turns a key into an integer. The remainder after dividing by the table size picks a bucket.

<figure markdown="span">
![Eight buckets. Bob is in bucket 2, Carol in bucket 4, and Alice and Dave share bucket 7 as a chain](../assets/figures/ch05-hash.svg)
<figcaption>Separate chaining: keys that collide share a bucket as a linked list. The hash value is illustrative.</figcaption>
</figure>

The **load factor** $\alpha = \text{items} / \text{buckets}$ controls speed. If keys spread evenly, a chain holds $\alpha$ items on average, so an unsuccessful lookup examines $\alpha$ entries. Keeping $\alpha$ below a constant keeps lookups at $O(1)$, so the table grows and rehashes when it gets too full.

| | Chaining | Open addressing |
|---|---|---|
| On a collision | Add to the bucket's list | Probe other slots in the same array |
| Used by | Java `HashMap` | Python `dict` and `set` |
| Resizes at about | 0.75 full | 2/3 full |

**Keys must be hashable**, and a key's hash must not change while it is in the table. That is why Python accepts a tuple as a key but not a list. A tuple that contains a list is rejected too.

### Trees: why balance matters

A **binary search tree** keeps smaller keys on the left and larger ones on the right. A search follows one path down, so its cost is the **height** of the tree, not the number of keys.

A tree of height $h$ holds at most $2^{h+1} - 1$ keys, so the best possible height is about $\log_2 n$. Nothing forces a simple tree to reach it. Insert keys in sorted order and each goes to the right of the last, giving a linked list of height $n - 1$.

| 1,000,000 keys | Steps in the worst case |
|---|:-:|
| Simple tree, sorted inserts | 1,000,000 |
| AVL tree (height at most about $1.44\log_2 n$) | about 29 |
| Perfectly balanced | 20 |

Sorted input is common in practice (timestamps, auto-increment IDs), which is why libraries use self-balancing trees.

### Heaps: a tree stored in an array

A **binary heap** keeps one rule: every parent is less than or equal to its children. This is weaker than full sorting and cheaper to maintain, yet the smallest item is always at the root. No pointers are needed. The children of index $i$ are at $2i + 1$ and $2i + 2$, and its parent is at $\lfloor (i-1)/2 \rfloor$.

```mermaid
flowchart TD
    a["1<br/>index 0"] --> b["3<br/>index 1"]
    a --> c["2<br/>index 2"]
    b --> d["7<br/>index 3"]
    b --> e["4<br/>index 4"]
    c --> f["5<br/>index 5"]
```

Stored as an array this is `[1, 3, 2, 7, 4, 5]`. Adding or removing an item moves it along one path between root and leaf, which costs $O(\log n)$.

??? abstract "Derivation: building a heap takes O(n), not O(n log n)"

    `heapify` starts from the bottom and sinks each node into place. A node at height $h$ sinks at most $h$ levels, and there are at most about $n/2^{h+1}$ nodes at that height. Half of all nodes are leaves and do no work.

    $$
    \sum_{h \ge 0} \frac{n}{2^{h+1}}\,h = \frac n2 \sum_{h \ge 0} \frac{h}{2^h} = \frac n2 \cdot 2 = n
    $$

    The many nodes near the bottom move a little, and only the few near the top move far.

## 5.3 Fifteen interview patterns

Most coding questions are variations on a small set of patterns. Learn to recognise the trigger.

| Pattern | Trigger in the problem | Typical cost |
|---|---|:-:|
| Hash map counting | "pair", "duplicate", "anagram", "frequency" | $O(n)$ |
| Two pointers | "sorted array", "pair summing to", "palindrome" | $O(n)$ |
| Sliding window | "longest / shortest contiguous …" | $O(n)$ |
| Prefix sums | "sum of a subarray", "range sum queries" | $O(n)$ build, $O(1)$ query |
| Binary search | "sorted", "smallest value that satisfies …" | $O(\log n)$ checks |
| Stack, monotonic stack | "next greater element", "valid parentheses" | $O(n)$ |
| BFS | "shortest path" with equal costs, "levels" | $O(V + E)$ |
| DFS, backtracking | "all combinations / permutations / paths" | exponential, pruned |
| Topological sort | "order with prerequisites" | $O(V + E)$ |
| Union-find | "connected components", "are these linked?" | nearly $O(1)$ amortised |
| Heap, top-k | "k largest", "merge k sorted lists" | $O(n \log k)$ |
| Intervals | "merge", "overlap", "meeting rooms" | $O(n \log n)$ |
| Dynamic programming | "count ways", "min cost", "max value" | states × work per state |
| Greedy | "most non-overlapping", provably safe local choice | often $O(n \log n)$ |
| Dijkstra | "shortest path", non-negative weights | $O((V + E)\log V)$ |

## 5.4 Worked examples

### Two-sum with a hash map

For each number, ask whether its partner has already been seen.

```python
def two_sum(nums: list[int], target: int) -> tuple[int, int] | None:
    seen = {}                            # value -> index
    for i, x in enumerate(nums):
        if target - x in seen:           # look before storing x itself
            return seen[target - x], i
        seen[x] = i
    return None

print(two_sum([2, 7, 11, 15], 18))
```

```text title="Output"
(1, 2)
```

This is $O(n)$ time and $O(n)$ space. Checking every pair is $O(n^2)$ time and $O(1)$ space.

### Sliding window: longest substring without repeats

```python
def longest_unique(s: str) -> int:
    last, start, best = {}, 0, 0
    for i, ch in enumerate(s):
        if last.get(ch, -1) >= start:    # the repeat is inside the window
            start = last[ch] + 1
        last[ch] = i
        best = max(best, i - start + 1)
    return best

assert longest_unique("abcabcbb") == 3
assert longest_unique("abba") == 2   # catches a start that moves backwards
```

Each end of the window only moves forward, so the total work is $O(n)$.

### Binary search with the invariant spelled out

```python
def first_at_least(xs: list[int], target: int) -> int:
    """Index of the first element >= target, or len(xs) if there is none."""
    lo, hi = 0, len(xs)                  # invariant: the answer is in [lo, hi]
    while lo < hi:
        mid = (lo + hi) // 2
        if xs[mid] < target:
            lo = mid + 1                 # mid is too small
        else:
            hi = mid                     # mid might be the answer
    return lo

assert first_at_least([1, 3, 5, 7, 9, 11], 8) == 4
```

Trace for `target = 8`:

| `lo` | `hi` | `mid` | `xs[mid]` | Decision |
|:-:|:-:|:-:|:-:|---|
| 0 | 6 | 3 | 7 | 7 < 8, so `lo = 4` |
| 4 | 6 | 5 | 11 | 11 ≥ 8, so `hi = 5` |
| 4 | 5 | 4 | 9 | 9 ≥ 8, so `hi = 4` |
| 4 | 4 | | | Stop. The answer is index 4 |

**Why it is correct.** The invariant holds at the start, because $[0, n]$ covers every possible answer. Each branch discards only positions that cannot be the answer. Since `mid < hi`, the range shrinks every time and the loop ends. When `lo == hi`, one candidate is left.

### BFS: shortest path in a grid

<figure markdown="span">
![A four by four grid with walls. Cells show their BFS distance from the top left, and the exit at the bottom right is 6 steps away](../assets/figures/ch05-bfs.svg)
<figcaption>Shaded cells form one shortest path. BFS finds it because it explores in order of distance.</figcaption>
</figure>

```python
from collections import deque

def shortest_path(grid: list[str]) -> int:
    """Steps from the top-left to the bottom-right cell, or -1. '#' is a wall."""
    rows, cols = len(grid), len(grid[0])
    if grid[0][0] == "#":
        return -1
    queue, seen = deque([(0, 0, 0)]), {(0, 0)}
    while queue:
        r, c, d = queue.popleft()
        if (r, c) == (rows - 1, cols - 1):
            return d
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if (0 <= nr < rows and 0 <= nc < cols
                    and grid[nr][nc] != "#" and (nr, nc) not in seen):
                seen.add((nr, nc))       # mark when queued, not when popped
                queue.append((nr, nc, d + 1))
    return -1

print(shortest_path(["..#.",
                     "#...",
                     "...#",
                     ".#.."]))
```

```text title="Output"
6
```

### Dynamic programming: fewest coins

Dynamic programming applies when a problem has **optimal substructure** (the best answer is built from best answers to smaller problems) and **overlapping subproblems** (the same smaller problems keep coming up).

**State.** Let $D(a)$ be the fewest coins that make amount $a$.
**Recurrence.** Try each coin last and keep the best:

$$
D(0) = 0
\qquad
D(a) = 1 + \min_{\substack{c \in \text{coins} \\ c \le a}} D(a - c)
$$

For coins $\{1, 5, 11\}$ the table fills from left to right:

| $a$ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| $D(a)$ | 0 | 1 | 2 | 3 | 4 | 1 | 2 | 3 | 4 | 5 | 2 | 1 | 2 | 3 | 4 | **3** |

$$
D(15) = 1 + \min\{D(14),\ D(10),\ D(4)\} = 1 + \min\{4, 2, 4\} = 3
$$

```python
def min_coins(coins: list[int], amount: int) -> int:
    INF = float("inf")
    best = [0] + [INF] * amount          # best[a] = fewest coins that make a
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                best[a] = min(best[a], best[a - c] + 1)
    return best[amount] if best[amount] != INF else -1

assert min_coins([1, 5, 11], 15) == 3    # 5 + 5 + 5
assert min_coins([5], 3) == -1           # impossible
```

The cost is $O(\text{amount} \times \text{number of coins})$. A greedy approach takes the largest coin first and gets $11 + 1 + 1 + 1 + 1$, which is five coins. **Greedy needs a proof. DP needs a recurrence.**

### Dijkstra: weighted shortest paths

```mermaid
flowchart LR
    A((A)) -->|4| B((B))
    A -->|1| C((C))
    C -->|2| B
    B -->|1| D((D))
    C -->|7| D
```

```python
import heapq

def dijkstra(graph: dict[str, list[tuple[str, int]]], src: str) -> dict[str, int]:
    dist = {src: 0}
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:                  # stale: a shorter route was found earlier
            continue
        for v, w in graph.get(u, []):
            if d + w < dist.get(v, float("inf")):
                dist[v] = d + w
                heapq.heappush(heap, (dist[v], v))
    return dist

g = {"A": [("B", 4), ("C", 1)], "C": [("B", 2), ("D", 7)], "B": [("D", 1)]}
print(dijkstra(g, "A"))
```

```text title="Output"
{'A': 0, 'B': 3, 'C': 1, 'D': 4}
```

| Pop | Action | A | B | C | D |
|:-:|---|:-:|:-:|:-:|:-:|
| (0, A) | Reach B at 4 and C at 1 | 0 | 4 | 1 | ∞ |
| (1, C) | Improve B to 1 + 2, reach D at 1 + 7 | 0 | **3** | 1 | 8 |
| (3, B) | Improve D to 3 + 1 | 0 | 3 | 1 | **4** |
| (4, B) | Stale, skip | 0 | 3 | 1 | 4 |
| (4, D) | No outgoing edges | 0 | 3 | 1 | 4 |
| (8, D) | Stale, skip | 0 | 3 | 1 | 4 |

Once a node is popped with its current distance, that distance is final, because every other route is at least as long already. A negative edge would break that argument. Use Bellman-Ford if weights can be negative.

### LRU cache: two structures combined

A least-recently-used cache needs $O(1)$ lookup **and** $O(1)$ reordering. A hash map gives the first and a doubly linked list gives the second.

```mermaid
flowchart LR
    subgraph Hash map
        k1["key a"]
        k2["key b"]
        k3["key c"]
    end
    subgraph Doubly linked list
        old["b (oldest, evict next)"] <--> mid["a"] <--> new["c (newest)"]
    end
    k1 --> mid
    k2 --> old
    k3 --> new
```

```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key, default=None):
        if key not in self.data:
            return default
        self.data.move_to_end(key)           # now the most recently used
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)    # evict the least recently used

cache = LRUCache(2)
cache.put("a", 1); cache.put("b", 2)
cache.get("a")                               # "b" is now the oldest
cache.put("c", 3)
print(list(cache.data))
```

```text title="Output"
['a', 'c']
```

??? abstract "The version interviewers usually ask for: without OrderedDict"

    Two sentinel nodes remove every special case for an empty list.

    ```python
    class Node:
        __slots__ = ("key", "value", "prev", "next")

        def __init__(self, key=None, value=None):
            self.key, self.value = key, value

    class LinkedLRU:
        def __init__(self, capacity: int):
            self.capacity, self.nodes = capacity, {}
            self.old, self.new = Node(), Node()         # sentinels at both ends
            self.old.next, self.new.prev = self.new, self.old

        def _unlink(self, n):
            n.prev.next, n.next.prev = n.next, n.prev

        def _append(self, n):                           # insert just before `new`
            n.prev, n.next = self.new.prev, self.new
            n.prev.next = self.new.prev = n

        def get(self, key, default=None):
            if key not in self.nodes:
                return default
            n = self.nodes[key]
            self._unlink(n); self._append(n)
            return n.value

        def put(self, key, value):
            if key in self.nodes:
                self._unlink(self.nodes[key])
            self.nodes[key] = n = Node(key, value)
            self._append(n)
            if len(self.nodes) > self.capacity:
                oldest = self.old.next
                self._unlink(oldest)
                del self.nodes[oldest.key]

    import random
    random.seed(0)
    x, y = LRUCache(5), LinkedLRU(5)
    for _ in range(10_000):                             # both versions must agree
        k = random.randrange(12)
        if random.random() < 0.5:
            assert x.get(k) == y.get(k)
        else:
            v = random.random()
            x.put(k, v); y.put(k, v)
    ```

## 5.5 Sorting algorithms compared

| Algorithm | Best | Average | Worst | Extra space | Stable | Note |
|---|:-:|:-:|:-:|:-:|:-:|---|
| Insertion sort | $O(n)$ | $O(n^2)$ | $O(n^2)$ | $O(1)$ | Yes | Great for tiny or nearly sorted data |
| Merge sort | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ | Yes | Predictable. Basis of on-disk sorting |
| Quicksort | $O(n \log n)$ | $O(n \log n)$ | $O(n^2)$ | $O(\log n)$ avg | No | Fast in practice with random pivots |
| Heapsort | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(1)$ | No | In place with a guaranteed bound |
| Timsort | $O(n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ | Yes | Python's `sorted`, Java objects |
| Counting sort | $O(n + k)$ | $O(n + k)$ | $O(n + k)$ | $O(n + k)$ | Yes | Integer keys in a range of size $k$ |
| Radix sort | $O(d(n + k))$ | $O(d(n + k))$ | $O(d(n + k))$ | $O(n + k)$ | Yes | $d$ digits in base $k$ |

**Stable** means equal keys keep their original order. It lets you sort by date and then by name, and still have each name's entries in date order.

??? abstract "Why no comparison sort can beat n log n"

    There are $n!$ possible orderings of the input. A yes/no comparison can at best halve the number still possible, so telling them all apart needs at least $\log_2(n!)$ comparisons in the worst case. The largest $n/2$ factors of $n!$ are each at least $n/2$, so

    $$
    \log_2(n!) \ge \frac n2 \log_2 \frac n2 = \Omega(n \log n)
    $$

    Counting and radix sort avoid the limit by not comparing elements.

## 5.6 Solving a problem in an interview

1. **Clarify.** Input size, value ranges, duplicates, empty input, output format.
2. **Work examples.** One small case and one edge case, by hand.
3. **State the brute force** and its complexity in one sentence.
4. **Optimise.** Name the bottleneck and match it to a pattern from section 5.3.
5. **Code.** Clear names, small functions, and talk as you type.
6. **Test.** Trace your example, then the edge cases: empty, one element, all equal, negative.
7. **Analyse.** Give the final time and space complexity.

The constraints often hint at the intended complexity:

| Largest $n$ | Complexity that usually passes |
|:-:|:-:|
| 20 | $O(2^n)$ |
| 500 | $O(n^3)$ |
| 5,000 | $O(n^2)$ |
| $10^6$ | $O(n)$ or $O(n \log n)$ |
| $10^9$ and above | $O(\log n)$ or $O(1)$ |

**Practice plan.** Solve 150 problems across the 15 patterns, about 10 each, timed at 30 to 45 minutes. Repeat any you failed after 3 days and again after 2 weeks.

## 5.7 Real problem: design a rate limiter

**Situation.** Your public API must allow each user at most 100 requests in any 60 seconds. There are 1 million active users. The check runs on every request, so it must be fast and small. This is also a common system design interview question.

**Model.** The operations needed are: add a request at time $t$, forget requests older than $t - 60$, and count what remains. Requests arrive in time order, so the oldest is always the next to expire. That is a **queue**.

**Analysis.** Three designs, from exact to cheap:

| Design | Stored per user | Raw memory, 1M users | Time | Accuracy |
|---|---|:-:|:-:|---|
| **Log**: queue of timestamps | up to 100 × 8 bytes | 800 MB | $O(1)$ amortised | Exact |
| **Fixed window**: counter per clock minute | window number, count: 16 bytes | 16 MB | $O(1)$ | Up to 2× over the limit |
| **Sliding counter**: this window and the last | window number, 2 counts: 24 bytes | 24 MB | $O(1)$ | Close estimate |

The fixed window looks attractive until you try the boundary. A user sends 100 requests at second 59 and another 100 at second 60:

<figure markdown="span">
![Two bursts of 100 requests, at second 59 and second 60, fall in different clock windows but within the same 60-second span](../assets/figures/ch05-window.svg)
<figcaption>Each clock window sees 100 requests and allows them. The real 60-second span contains 200.</figcaption>
</figure>

The sliding counter fixes this cheaply. It assumes that last window's requests were spread evenly and counts only the part that still overlaps:

$$
\text{estimate} = \text{current} + \text{previous} \times \left(1 - \frac{\text{seconds into current window}}{60}\right)
$$

At second 60 the overlap is complete, so the estimate is $0 + 100 \times 1 = 100$ and the next request is refused. At second 75 it is $100 \times 0.75 = 75$, so 25 more are allowed.

```python
from collections import deque

class Log:
    def __init__(self, limit=100, window=60):
        self.limit, self.window, self.times = limit, window, deque()

    def allow(self, t):
        while self.times and self.times[0] <= t - self.window:
            self.times.popleft()                 # each entry leaves only once
        if len(self.times) >= self.limit:
            return False
        self.times.append(t)
        return True

class Fixed:
    def __init__(self, limit=100, window=60):
        self.limit, self.window, self.current, self.count = limit, window, 0, 0

    def allow(self, t):
        w = t // self.window
        if w != self.current:
            self.current, self.count = w, 0
        if self.count >= self.limit:
            return False
        self.count += 1
        return True

class Sliding:
    def __init__(self, limit=100, window=60):
        self.limit, self.window = limit, window
        self.current, self.count, self.previous = 0, 0, 0

    def allow(self, t):
        w = t // self.window
        if w != self.current:
            self.previous = self.count if w == self.current + 1 else 0
            self.current, self.count = w, 0
        overlap = 1 - (t % self.window) / self.window
        if self.count + self.previous * overlap >= self.limit:
            return False
        self.count += 1
        return True

burst = [59] * 100 + [60] * 100                  # 200 requests in two seconds
for limiter in (Log(), Fixed(), Sliding()):
    allowed = sum(limiter.allow(t) for t in burst)
    print(f"{type(limiter).__name__:8s} allowed {allowed} of {len(burst)}")
```

```text title="Output"
Log      allowed 100 of 200
Fixed    allowed 200 of 200
Sliding  allowed 100 of 200
```

**Decision.** Use the sliding counter for general API protection. It needs about 3% of the log's memory and closes the boundary loophole. Choose the log where the limit must be exact and small, such as 5 login attempts per 15 minutes, because then it stores only 5 timestamps.

**Where the model breaks.**

- The sliding counter assumes an even spread, so it can be slightly too strict or too lenient after a burst.
- The memory figures count raw data. Python objects or Redis keys add overhead, often several times more.
- With several API servers, the counts must live in shared storage and be updated atomically. Otherwise two servers can both read 99 and both allow a request.

## Pitfalls

- **Memorising solutions instead of patterns.** A small twist then leaves you stuck.
- **Off-by-one errors in binary search.** Decide whether `hi` is inclusive or exclusive, and say so.
- **Deep recursion in Python.** The default limit is 1,000 frames. Convert deep recursion to a loop with an explicit stack.
- **Mutable default arguments.** In `def f(x, memo={})` the same dictionary is shared by every call. Use `memo=None` or `functools.cache`.
- **Marking BFS nodes as seen when they are popped.** They can then be queued many times.

## Interview questions

??? question "Implement an LRU cache with O(1) get and put."

    A hash map from key to node, plus a doubly linked list ordered by recency. See the [worked example](#lru-cache-two-structures-combined).

??? question "When is BFS better than DFS?"

    For shortest paths when all edges cost the same, and for processing level by level. DFS often uses less memory on wide graphs and suits cycle detection, topological ordering and backtracking.

??? question "Why is quicksort's worst case O(n²), and how do you avoid it?"

    A bad pivot leaves one side with $n - 1$ elements, so the cost is $n + (n-1) + \dots + 1 = O(n^2)$. Always choosing the first or last element does this on sorted input. A random pivot makes it very unlikely, and introsort switches to heapsort if recursion gets too deep.

??? question "Find the k most frequent words in a large file."

    Count with a hash map, then keep a min-heap of size $k$ over the $u$ distinct words: $O(n + u \log k)$ time and $O(u)$ space. In Python this is `Counter(words).most_common(k)`. If the counts do not fit in memory, partition the words by hash and process each partition.

??? question "What makes a problem suitable for dynamic programming?"

    Optimal substructure and overlapping subproblems. Without overlap, plain divide and conquer is enough.

??? question "Why does Python's heapq use a list and not a tree of nodes?"

    A heap is always a complete tree, filled level by level, so positions can be computed from the index. A list needs no pointers, uses less memory and keeps nearby nodes close together in cache.

!!! abstract "On the job"

    You will rarely write a heap by hand, but you will often choose between a list and a set, spot a hidden quadratic loop or explain why an index makes a query fast.
