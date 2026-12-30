---
description: Caches, pipelines, locality and parallel hardware, with the arithmetic that explains most performance surprises.
---

# 6. Computer Architecture

A CPU runs billions of instructions per second, but memory cannot feed it that fast. Most performance surprises come from that gap.
{ .lead }

Useful for **backend**, **DevOps** and **ML / AI** engineers
{ .meta }

## 6.1 The memory hierarchy

Fast memory is expensive and must sit close to the core, so it is small. Computers therefore use several levels, each larger and slower than the one above.

<figure markdown="span">
![Bar chart on a log scale. L1 cache 1 ns, L2 4 ns, L3 15 ns, main memory 100 ns, SSD read 50 microseconds, data centre round trip 500 microseconds, disk seek 8 milliseconds](../assets/figures/ch06-latency.svg)
<figcaption>Typical access times. Each gridline is ten times slower than the one before. Exact values vary by machine.</figcaption>
</figure>

If an L1 hit took one second, reading main memory would take under two minutes, an SSD read about 14 hours and a disk seek about three months.

| Component | Job |
|---|---|
| Registers | The few values the core is using right now |
| ALU | Integer arithmetic and logic |
| FPU, vector units (SSE, AVX, NEON) | Floating point, and one instruction applied to 4–16 values at once |
| Control unit | Decodes instructions and directs the other parts |
| Program counter | Address of the next instruction |
| Cache | Copies of recently used memory, stored in lines of 64 bytes |
| MMU and TLB | Translate virtual addresses to physical ones ([Chapter 9](09-memory-management.md)) |

### Average memory access time

One formula captures why caches work. If a cache answers in $t_{hit}$ and misses a fraction $m$ of the time, and each miss costs an extra $t_{miss}$:

$$
\text{AMAT} = t_{hit} + m \times t_{miss}
$$

!!! example "Worked example: what is a 2% change in hit rate worth?"

    A cache answers in 1 ns and a miss costs 100 ns.

    $$
    \begin{aligned}
    \text{99\% hits:}\quad & 1 + 0.01 \times 100 = 2 \text{ ns} \\
    \text{97\% hits:}\quad & 1 + 0.03 \times 100 = 4 \text{ ns}
    \end{aligned}
    $$

    The hit rate fell by only 2 points, but memory access became **twice as slow**. Look at the miss rate, not the hit rate: it tripled. The same arithmetic applies to Redis in front of a database or a CDN in front of a server.

## 6.2 Pipelining and prediction

Each instruction passes through stages: fetch (IF), decode (ID), execute (EX), memory (MEM) and write-back (WB). A pipelined core overlaps them, like an assembly line.

| Cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Instruction 1 | IF | ID | EX | MEM | WB | | |
| Instruction 2 | | IF | ID | EX | MEM | WB | |
| Instruction 3 | | | IF | ID | EX | MEM | WB |

With $k$ stages, $n$ instructions take $k + (n - 1)$ cycles instead of $nk$. For large $n$ that approaches one instruction per cycle. Each instruction still takes $k$ cycles: **pipelining improves throughput, not latency.** The same is true of a queue of workers or a CI pipeline.

Modern cores go further:

- **Superscalar**: several pipelines side by side.
- **Out-of-order execution**: later independent instructions run while an earlier one waits for memory.
- **Branch prediction**: the core guesses which way an `if` goes and continues before knowing.

Three things stall the line. A **data hazard** needs a result that is not ready. A **control hazard** is a wrong guess about a branch, which throws away roughly 15–20 cycles of work. A **structural hazard** is two instructions needing the same unit.

!!! warning "Speculation is also a security problem"

    Spectre and Meltdown (2018) leaked secrets through the traces that discarded, speculative work left in the cache.

## 6.3 From source code to machine code

```c title="add.c"
int add(int a, int b) { return a + b; }
```

`gcc -O2 -S add.c -o -` turns the body into two instructions on x86-64:

```asm
leal    (%rdi,%rsi), %eax    # eax = a + b, arguments arrive in registers
ret
```

Python never gets this close to the hardware. `a + b` becomes a bytecode operation that an interpreter executes, with type checks and usually a new object for the result:

```python
import dis

def add(a, b):
    return a + b

print([i.opname for i in dis.get_instructions(add) if "BINARY" in i.opname])
```

```text title="Output"
['BINARY_OP']
```

That one `BINARY_OP` can cost tens of machine instructions. NumPy avoids this by running one compiled loop over a raw block of numbers, which is why it is often 10 to 100 times faster than a Python loop.

## 6.4 Locality: the most practical idea here

- **Temporal locality**: data used now will probably be used again soon, so keep it in the cache.
- **Spatial locality**: data near it will probably be used soon, so the cache loads a full 64-byte line.

!!! example "Worked example: rows or columns first?"

    A $4096 \times 4096$ array of 4-byte integers is stored row by row (the default in C and NumPy). One 64-byte line holds $64 / 4 = 16$ integers.

    **Row by row**: one miss loads 16 useful values. Total misses are about $4096^2 / 16 \approx 1$ million.

    **Column by column**: each step jumps $4096 \times 4 = 16$ KB to a different line. In the worst case every access misses, giving about $4096^2 \approx 16.8$ million.

    The arithmetic is identical, but the second loop can cause **16 times more cache misses**.

```python
import time
import numpy as np

x = np.random.default_rng(0).random((4000, 4000))   # stored row by row

def seconds(f):
    f()                                             # warm up
    t = time.perf_counter(); f()
    return time.perf_counter() - t

rows = seconds(lambda: sum(x[i, :].sum() for i in range(4000)))
cols = seconds(lambda: sum(x[:, j].sum() for j in range(4000)))
print(f"rows {rows * 1e3:.0f} ms, columns {cols * 1e3:.0f} ms, "
      f"ratio {cols / rows:.0f}x")
```

```text title="Example output"
rows 21 ms, columns 36 ms, ratio 2x
```

The measured gap is smaller than 16 because the CPU spots regular patterns and fetches lines ahead of time, and because part of the time is spent on arithmetic. It varies between machines.

The same principle explains why arrays beat linked lists for iteration and why analytical databases store data by column.

## 6.5 Parallel hardware and Amdahl's law

| Level | Mechanism | Who uses it |
|---|---|---|
| Instruction | Pipelining, superscalar, out-of-order | Automatic: compiler and CPU |
| Data (SIMD) | AVX and NEON vector instructions | NumPy, compilers |
| Thread | Several cores, simultaneous multithreading | Threads and processes ([Chapter 8](08-concurrency.md)) |
| Accelerator | GPU with thousands of simple cores, TPU | CUDA, PyTorch |

If a fraction $p$ of a job can run in parallel on $N$ cores, only that part gets faster:

$$
S(N) = \frac{1}{(1 - p) + \dfrac pN}
\qquad
\lim_{N \to \infty} S(N) = \frac{1}{1 - p}
$$

<figure markdown="span">
![Speedup against cores. With 50 percent parallel work it flattens at 2, with 90 percent near 10, and with 99 percent it reaches about 39 at 64 cores](../assets/figures/ch06-amdahl.svg)
<figcaption>Amdahl's law. The serial part sets a ceiling that no number of cores can break.</figcaption>
</figure>

!!! example "Worked example: is a 64-core machine worth it?"

    A nightly job takes 10 hours. Profiling shows that 90% can run in parallel.

    $$
    S(16) = \frac{1}{0.1 + 0.9/16} = 6.4
    \qquad
    S(64) = \frac{1}{0.1 + 0.9/64} = 8.8
    $$

    Going from 16 to 64 cores costs four times as much and cuts the job only from 1.6 to 1.1 hours. Halving the serial part instead gives $S(16) = 1/(0.05 + 0.95/16) = 9.1$, which is better than 64 cores.

**Gustafson's law** is the optimistic counterpart. If you use extra cores to solve a *bigger* problem in the same time, the serial part becomes a smaller share, and the speedup is $(1 - p) + pN$. Amdahl describes finishing sooner. Gustafson describes doing more.

## 6.6 Numbers to know in an interview

| Operation | Approximate time |
|---|:-:|
| L1 cache | 1 ns |
| L2 cache | 4 ns |
| Branch mispredict | 5 ns |
| Main memory | 100 ns |
| Read 1 MB from memory | 10–50 µs |
| SSD random read | 10–100 µs |
| Read 1 MB from SSD | 0.2–1 ms |
| Round trip inside a data centre | 0.5 ms |
| Disk seek | 5–10 ms |
| Round trip Dhaka to Singapore | 50–70 ms |
| Round trip Europe to US west coast | 150 ms |

Use these to justify caches, batching and data placement. The ratios matter more than the exact values.

## 6.7 Real problem: a report that takes 10 seconds

**Situation.** An orders table has 100 million rows of about 200 bytes each. A dashboard query, `SELECT SUM(amount) FROM orders`, takes over 10 seconds. The team wants a faster CPU. Will that help?

**Model.** The query touches every row, so its cost is the larger of two times: reading the bytes and adding the numbers.

**Analysis.** Adding 100 million numbers at one per nanosecond takes about 0.1 s. Reading is different. PostgreSQL and MySQL store whole rows together, so reading `amount` (8 bytes) drags in the other 192:

$$
10^8 \times 200 \text{ B} = 20 \text{ GB}
\qquad
\frac{20 \text{ GB}}{2 \text{ GB/s SSD}} = 10 \text{ s}
$$

The CPU is idle about 99% of the time. A faster one changes nothing. Only $8/200 = 4\%$ of the bytes read are useful, which is a locality problem.

| Option | Bytes read | Read time |
|---|:-:|:-:|
| Row storage, today | 20 GB | 10 s |
| Row storage, twice the SSD speed | 20 GB | 5 s |
| Column storage | 0.8 GB | 0.4 s |
| Column storage, compressed 4× | 0.2 GB | 0.1 s |
| Daily totals kept in a summary table | a few KB | under 1 ms |

```python
ROWS, ROW_BYTES, SSD = 100_000_000, 200, 2e9

def scan_seconds(bytes_per_row):
    read = ROWS * bytes_per_row / SSD
    add = ROWS * 1e-9
    return max(read, add), read, add

for name, width in [("row store", ROW_BYTES), ("column store", 8), ("compressed", 2)]:
    total, read, add = scan_seconds(width)
    limit = "reading" if read > add else "CPU"
    print(f"{name:13s} {total:5.2f} s, limited by {limit}")
```

```text title="Output"
row store     10.00 s, limited by reading
column store   0.40 s, limited by reading
compressed     0.10 s, limited by CPU
```

**Decision.** If the dashboard always shows the same totals, keep a summary table. If analysts ask many different questions, copy the data to a columnar store such as Parquet files, ClickHouse or BigQuery. Keep the row store for the application itself, because fetching or updating one whole order is exactly what it is good at.

**Where the model breaks.** If the table is already in memory, reads run at tens of GB/s and the gap narrows. Compression ratios depend on the data. Measure with `EXPLAIN (ANALYZE, BUFFERS)` before moving anything.

## Pitfalls

- **Optimising arithmetic when memory or I/O is the bottleneck.** Profile first.
- **Adding cores to a job dominated by its serial part.** Amdahl's law tells you the ceiling in advance.
- **False sharing.** Two threads writing different variables in the same 64-byte line keep taking the line away from each other.
- **Benchmarking once.** The first run fills the caches. Warm up, repeat, then compare.

## Interview questions

??? question "Why can looping over a 2-D array by column be much slower than by row?"

    In row-major storage, neighbours in a row share a cache line. Going down a column touches a new line each step, so almost every access can miss.

??? question "Why does sorting the data sometimes make a loop faster?"

    A branch such as `if x > 128` becomes predictable: false for a long run, then true. Fewer wrong predictions means fewer pipeline flushes.

??? question "Why are GPUs better than CPUs for neural networks?"

    Training is mostly large matrix multiplication, which splits into many identical independent operations. A GPU has thousands of simple cores and very high memory bandwidth. A CPU spends its area on making one serial thread fast.

??? question "State Amdahl's law and give an example."

    Speedup is $1 / ((1-p) + p/N)$. With 90% parallel work, no number of cores gives more than 10×.

??? question "What is the memory hierarchy and why does it exist?"

    A series of memories from small and fast to large and slow. Programs reuse data and touch neighbouring data, so a small fast cache can serve most accesses.

!!! abstract "On the job"

    You will use this when profiling a slow service, choosing between row and column storage, sizing GPU work and explaining why vectorised code is faster.
