---
description: Asymptotic notation, recurrences, amortised analysis and NP-completeness, with measured results.
---

# 4. Computational Thinking and Complexity

Complexity analysis predicts how time and memory grow with input size. It tells you, before you deploy, whether code that works on 1,000 rows will survive 100 million.
{ .lead }

Core for **backend**, **ML / AI** and interview preparation in general
{ .meta }

## 4.1 Computational thinking

Four habits turn a vague problem into a program:

1. **Decomposition.** Split the problem into parts that can be solved separately.
2. **Pattern recognition.** Notice that this is a shortest-path problem, or a sliding window.
3. **Abstraction.** Keep only what matters. A road map becomes a weighted graph.
4. **Algorithm design.** Write precise steps, then analyse their cost.

## 4.2 Asymptotic notation

| Notation | Meaning | Informally |
|:-:|---|---|
| $O(g)$ | Upper bound: grows no faster than $g$ | at most |
| $\Omega(g)$ | Lower bound: grows at least as fast as $g$ | at least |
| $\Theta(g)$ | Both at once: a tight bound | exactly this order |

Formally, $f(n) = O(g(n))$ means there are constants $c > 0$ and $n_0$ such that $f(n) \le c\,g(n)$ for every $n \ge n_0$.

!!! example "Worked example: show that 3n² + 50n + 7 is O(n²)"

    For $n \ge 1$ we have $n \le n^2$ and $1 \le n^2$. Therefore

    $$
    3n^2 + 50n + 7 \;\le\; 3n^2 + 50n^2 + 7n^2 = 60n^2
    $$

    so $c = 60$ and $n_0 = 1$ satisfy the definition. This is why constants and lower-order terms are dropped.

!!! warning "Big-O is not the same as worst case"

    Bounds ($O$, $\Omega$, $\Theta$) and cases (best, average, worst) are separate ideas. Insertion sort is $\Theta(n)$ in its best case and $\Theta(n^2)$ in its worst. In interviews, "Big-O" usually means the tight bound on the worst case. Say which case you mean.

<figure markdown="span">
![Log-log chart of growth rates. At one million items log n is about 20, n is a million, n log n is 20 million and n squared is a trillion. Two to the n reaches a trillion at n equals 40](../assets/figures/ch04-growth.svg)
<figcaption>Both axes are logarithmic. Anything well above the dashed line is too slow for a web request.</figcaption>
</figure>

The table assumes $n = 1{,}000{,}000$ and $10^8$ simple operations per second. That is typical of compiled code. Pure Python is often 10 to 100 times slower.

| Complexity | Operations | Time | Typical algorithm |
|:-:|:-:|:-:|---|
| $O(1)$ | 1 | instant | Hash lookup, array index |
| $O(\log n)$ | about 20 | instant | Binary search, B-tree lookup |
| $O(n)$ | $10^6$ | 10 ms | Single scan |
| $O(n \log n)$ | $2 \times 10^7$ | 0.2 s | Merge sort, heap sort |
| $O(n^2)$ | $10^{12}$ | 2.8 hours | Comparing every pair |
| $O(2^n)$ | about $10^{301{,}030}$ | never | Trying every subset |

Exponential algorithms fail much earlier than a million. At this speed, $2^{40}$ operations take about 3 hours and $2^{60}$ take about 365 years.

### What the model leaves out

Big-O counts steps and assumes that each step costs the same. On real hardware, reading memory can cost far more than arithmetic. These are rough orders of magnitude:

| Access | Approximate time | Relative to L1 cache |
|---|:-:|:-:|
| L1 cache | 1 ns | 1 |
| Main memory | 100 ns | 100 |
| SSD random read | 100 µs | 100,000 |
| Round trip inside a data centre | 500 µs | 500,000 |

So two $O(\log n)$ algorithms can differ enormously. To find one row among a billion, a balanced binary tree follows $\log_2 10^9 \approx 30$ links. A B+ tree with 500 children per node needs $\log_{500} 10^9 \approx 3.3$, so 4 levels. If every level is an SSD read, that is 3 ms against 0.4 ms. This is why databases use B+ trees.

Use Big-O to reject designs that cannot scale. Use measurement to choose between those that can.

## 4.3 Analysing code

Three correct answers to "does this list contain a duplicate?":

```python
def has_duplicate_slow(xs):        # O(n²) time, O(1) extra space
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] == xs[j]:
                return True
    return False

def has_duplicate_sort(xs):        # O(n log n) time, O(n) space for the copy
    s = sorted(xs)
    return any(s[i] == s[i + 1] for i in range(len(s) - 1))

def has_duplicate_fast(xs):        # O(n) average time, O(n) space
    seen = set()
    for x in xs:
        if x in seen:
            return True
        seen.add(x)
    return False
```

In the slow version the inner loop runs $n-1$, then $n-2$, down to 0 times:

$$
(n-1) + (n-2) + \dots + 1 + 0 = \frac{n(n-1)}{2} = \Theta(n^2)
$$

Interviewers want to hear the trade-off said aloud: "I can trade memory for time with a hash set."

**Rules of thumb**

- Blocks in sequence **add**: $O(n) + O(n^2) = O(n^2)$.
- Nested loops **multiply**: $n$ iterations inside $m$ iterations is $O(nm)$.
- Halving the problem with **constant work** per step is $O(\log n)$. Halving it with **linear work** per step is $O(n)$, because $n + \frac n2 + \frac n4 + \dots < 2n$.
- Watch for hidden loops: `x in some_list`, `list.pop(0)` and slicing are all $O(n)$. Building a string with repeated `+=` can be $O(n^2)$, so use `"".join(parts)`.

### Space, including the space you do not see

Count extra memory the same way as time, and include the call stack. A recursion that goes $d$ levels deep holds $d$ frames at once, even if it stores nothing else. Recursive `sum_to(n)` from Chapter 2 therefore uses $O(n)$ space, while a loop uses $O(1)$.

Time and space often trade against each other. A cache or an index spends memory to save time. Streaming a file line by line spends nothing extra but gives up random access.

### Lower bounds: when to stop optimising

An **upper bound** comes from an algorithm. A **lower bound** is a statement about the problem itself: no algorithm can do better.

Finding the maximum of $n$ unsorted numbers needs at least $n - 1$ comparisons. Every number except the winner must lose at least one comparison, or you could not rule it out, and each comparison produces only one loser. The simple scan uses exactly $n - 1$, so it is optimal and there is nothing left to improve.

Knowing the bound saves effort. If your solution matches it, look for savings in constants, caching or parallelism, or change the problem, for example by accepting an approximate answer.

### Recurrences

A recursive algorithm that makes $a$ calls on inputs of size $n/b$ and does $\Theta(n^d)$ other work satisfies

$$
T(n) = a\,T(n/b) + \Theta(n^d)
$$

The **Master Theorem** compares $d$ with $\log_b a$:

| Condition | Result | Example |
|---|:-:|---|
| $d < \log_b a$ | $\Theta(n^{\log_b a})$ | Karatsuba multiplication: $3T(n/2) + \Theta(n)$ gives $\Theta(n^{1.585})$ |
| $d = \log_b a$ | $\Theta(n^d \log n)$ | Merge sort: $2T(n/2) + \Theta(n)$ gives $\Theta(n \log n)$ |
| $d > \log_b a$ | $\Theta(n^d)$ | $T(n/2) + \Theta(n)$ gives $\Theta(n)$ |

!!! example "Worked example: merge sort without the theorem"

    Draw the calls as a tree and add up the merging work level by level:

    | Level | Subproblems | Size of each | Work on this level |
    |:-:|:-:|:-:|:-:|
    | 0 | 1 | $n$ | $cn$ |
    | 1 | 2 | $n/2$ | $2 \cdot c\frac n2 = cn$ |
    | 2 | 4 | $n/4$ | $4 \cdot c\frac n4 = cn$ |
    | … | … | … | … |
    | $\log_2 n$ | $n$ | 1 | $cn$ |

    Every level costs $cn$ and there are $\log_2 n + 1$ levels, so the total is $cn(\log_2 n + 1) = \Theta(n \log n)$.

## 4.4 Amortised analysis

Appending to a dynamic array is usually one write. When the array is full, everything is first copied into a larger one, which costs $O(n)$. Even so, append is **O(1) amortised**.

<figure markdown="span">
![Bar chart of 128 appends. Almost all cost one write, with spikes of 2, 3, 5, 9, 17, 33 and 65. The average is 1.99](../assets/figures/ch04-append.svg)
<figcaption>A textbook array that doubles when full. The spikes grow, but they become rarer at the same rate.</figcaption>
</figure>

**Why it averages out.** With doubling, the copies made during $n$ appends total at most

$$
1 + 2 + 4 + \dots + 2^{k} < 2n \qquad \text{where } 2^k < n
$$

Adding the $n$ ordinary writes gives fewer than $3n$ writes in total, or fewer than 3 per append. Any constant growth **factor** gives $O(1)$. Growing by a constant **amount** does not: it makes $n$ appends cost $O(n^2)$.

Python's `list` grows by roughly one eighth each time, plus a small constant:

```python
import sys

xs, last = [], 0
for _ in range(64):
    xs.append(None)
    size = sys.getsizeof(xs)
    if size != last:
        print(f"len={len(xs):2d}  bytes={size}")
        last = size
```

```text title="Example output"
len= 1  bytes=88
len= 5  bytes=120
len= 9  bytes=184
len=17  bytes=248
len=25  bytes=312
len=33  bytes=376
len=41  bytes=472
len=53  bytes=568
```

Amortised is not the same as average case. It is a guarantee about any sequence of operations, with no assumption about the input. A single append can still be slow, which matters in real-time systems.

## 4.5 Measuring instead of guessing

Double the input and compare the times. If the running time is roughly $n^k$, then

$$
k \approx \log_2 \frac{T(2n)}{T(n)}
$$

```python
import random, timeit
from math import log2

random.seed(0)

def best(func, data, runs):
    """Fastest of three timings, in milliseconds."""
    times = timeit.repeat(lambda: func(data), number=runs, repeat=3)
    return min(times) / runs * 1e3

old = None
for n in (500, 2_000, 8_000):             # n grows by a factor of 4
    data = random.sample(range(n * 10), n)   # no duplicates: the worst case
    slow = best(has_duplicate_slow, data, runs=1)
    fast = best(has_duplicate_fast, data, runs=100)
    print(f"n={n:6d}  slow={slow:7.1f} ms  fast={fast:.3f} ms", end="")
    if old:
        k_slow, k_fast = log2(slow / old[0]) / 2, log2(fast / old[1]) / 2
        print(f"  slow k={k_slow:.1f}  fast k={k_fast:.1f}", end="")
    print()
    old = slow, fast
```

```text title="Example output"
n=   500  slow=    5.2 ms  fast=0.025 ms
n=  2000  slow=   69.0 ms  fast=0.067 ms  slow k=1.9  fast k=0.7
n=  8000  slow=  953.5 ms  fast=0.333 ms  slow k=1.9  fast k=1.2
```

The code multiplies $n$ by 4, which is two doublings, so it divides the logarithm by 2. The wider spacing makes the estimate less sensitive to noise. The last row uses the largest inputs, so it is the most reliable. An exponent near 2 confirms quadratic growth and one near 1 confirms linear growth. This works on code you did not write.

## 4.6 Hard problems

- **P**: problems that can be solved in polynomial time, such as sorting and shortest paths.
- **NP**: problems where a proposed "yes" answer can be **checked** in polynomial time, such as a completed Sudoku grid.
- **NP-hard**: at least as hard as everything in NP.
- **NP-complete**: both in NP and NP-hard. Examples are SAT, graph colouring and the decision versions of the travelling salesman and knapsack problems. A polynomial algorithm for one would give a polynomial algorithm for all of NP.
- **Undecidable**: no algorithm exists at all. The halting problem is the best-known example.

Whether P equals NP is an open question. Most researchers believe they differ.

An NP-hard problem at work, such as route planning, timetabling or packing containers onto nodes, still needs an answer. Your options are:

| Approach | What you give up | Example |
|---|---|---|
| Approximation algorithm | Optimality, within a proven bound | First-fit decreasing for bin packing |
| Heuristic | Any guarantee | Greedy, local search, simulated annealing |
| Solver | Predictable running time | OR-Tools, SAT and integer programming solvers |
| Exploit structure | Generality | Dynamic programming when the numbers are small |

### Reductions: how to recognise a hard problem

To show that problem $B$ is hard, show that a fast solver for $B$ would also solve a problem $A$ that is already known to be hard. The direction matters: translate the **known hard problem into yours**.

**Example: placing containers on nodes.** In the *partition* problem, which is NP-complete, you ask whether a list of numbers can be split into two halves with equal sums. Take any such list with total $S$. Turn each number into a container needing that much memory, and take two nodes with $S/2$ memory each. The containers fit **exactly when** the list can be split evenly. A fast exact placement algorithm would therefore solve partition, so exact placement is NP-hard.

This is a useful result at work. It tells you to stop searching for a perfect scheduler and to pick a good heuristic, which is what Kubernetes does.

## 4.7 Real problem: the six-minute loading screen

**Situation.** For years, *GTA Online* took minutes to load on PC. In 2021 an outside developer, known as t0st, [profiled the game without its source code](https://nee.lv/2021/02/28/How-I-cut-GTA-Online-loading-times-by-70/). On that machine, loading took about 6 minutes. Most of the time went on reading a single 10 MB JSON file with about 63,000 shop items.

**Model.** Reading 63,000 items should be linear and take well under a second. A step that is far slower than its input size suggests is a sign of hidden quadratic work. There were two cases.

**Analysis.**

*1. Measuring the string again and again.* The parser read each value with `sscanf`, which first called `strlen` on the **entire remaining text**. With about $n = 63{,}000$ items and a file of $B = 10$ MB, and at least one call per item:

$$
\text{bytes scanned} \approx n \times \frac B2 = 63{,}000 \times 5 \text{ MB} = 315 \text{ GB}
$$

*2. Checking for duplicates in a list.* Each new item was compared with every item stored so far:

$$
0 + 1 + 2 + \dots + (n-1) = \frac{n(n-1)}{2} \approx 2 \text{ billion comparisons}
$$

All the items were unique, so none of these comparisons found anything.

The same two mistakes in Python, counting work instead of time:

```python
def load_slow(items):
    text = ",".join(items)
    seen, scanned, compared = [], 0, 0
    pos = 0
    while pos < len(text):
        scanned += len(text) - pos               # strlen on everything left
        end = text.find(",", pos)
        end = len(text) if end == -1 else end
        item = text[pos:end]
        compared += len(seen)                    # linear search, never a match
        seen.append(item)
        pos = end + 1
    return scanned, compared

def load_fast(items):
    text = ",".join(items)
    seen, scanned, lookups = set(), len(text), 0 # each character read once
    for item in text.split(","):
        lookups += 1                             # one hash lookup
        seen.add(item)
    return scanned, lookups

for n in (1_000, 2_000, 4_000):
    items = [f"item{i:06d}" for i in range(n)]
    print(f"n={n}  slow: {load_slow(items)}  fast: {load_fast(items)}")
```

```text title="Output"
n=1000  slow: (5504500, 499500)  fast: (10999, 1000)
n=2000  slow: (22009000, 1999000)  fast: (21999, 2000)
n=4000  slow: (88018000, 7998000)  fast: (43999, 4000)
```

Each time $n$ doubles, both slow counts grow about four times and both fast counts only double.

**Decision.** Remember the string length instead of measuring it again, and replace the list check with a hash lookup or remove it. The published measurements:

| Version | Load time |
|---|:-:|
| Original | 6 min 00 s |
| Duplicate check fixed | 4 min 30 s |
| Parser fixed | 2 min 50 s |
| Both fixed | **1 min 50 s** |

That is a 69% reduction. The developer reports that Rockstar released an official fix about two weeks later and paid a \$10,000 bounty.

**What to take from it.**

- Neither mistake is visible with a small test file. Test with production-sized data.
- Library calls have a complexity too. `strlen` is a loop.
- Profile first. Guesses about slow networks or old hardware would have missed it.

## Pitfalls

- **Quoting the average case as the worst case.** Hash lookups are $O(1)$ on average but $O(n)$ if keys collide. Hash-flooding attacks exploit this, which is why Python randomises string hashes in each process.
- **Ignoring memory.** An $O(n)$ algorithm that needs 40 GB of RAM will not run on a 16 GB machine.
- **Ignoring constants when $n$ is small.** Insertion sort beats merge sort on short arrays, so real libraries switch to it for small runs.
- **Using one variable for two inputs.** Joining $n$ users to $m$ orders with nested loops is $O(nm)$, not $O(n^2)$.

## Interview questions

??? question "What is the cost of looking up a key in a Python dict?"

    $O(1)$ on average and $O(n)$ in the worst case, when many keys collide.

??? question "Why is binary search O(log n)?"

    Each comparison halves the range. After $k$ steps $n/2^k$ elements remain. That reaches 1 when $k = \log_2 n$.

??? question "Explain amortised O(1) for appending to a dynamic array."

    Capacity grows geometrically, so the copies over $n$ appends form a geometric series that sums to $O(n)$. Spread over $n$ appends, that is constant per append.

??? question "What does NP-complete mean, and what would you do if your task were NP-complete?"

    It is in NP and at least as hard as every problem in NP, with no known polynomial algorithm. I would check the real input sizes first, then choose a solver, an approximation, a heuristic or an exact method that exploits structure.

??? question "An endpoint is fast in development and slow in production. Where do you look first?"

    At what grows with the data: an accidental $O(n^2)$ loop, N+1 queries or a missing index. Then confirm with a profiler or the query plan before changing anything.

??? question "Two solutions are both O(n log n). How do you choose?"

    By what Big-O hides: constant factors, memory use, cache behaviour, stability and worst case. Measure on realistic data. For data on disk or across a network, count reads or round trips instead of CPU steps.

!!! abstract "On the job"

    "This is quadratic in the number of users" is a complexity argument made in code review. So is choosing a database index or deciding whether to add a cache.
