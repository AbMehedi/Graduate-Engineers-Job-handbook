---
description: Threads, processes and coroutines, race conditions, locks and deadlock, with the odds of a race worked out.
---

# 8. Processes, Threads and Concurrency

Concurrency makes software faster and more responsive. It also creates the hardest bugs to find: races and deadlocks that appear once in a million runs.
{ .lead }

Core for **backend** engineers
{ .meta }

## 8.1 Concurrency and parallelism

- **Concurrency** is structure: tasks that can make progress independently. One cook looks after three pans.
- **Parallelism** is execution: tasks running at the same instant. Three cooks work on three pans.

You can have either without the other. An async web server is concurrent on a single core. A SIMD instruction is parallel inside a single task.

## 8.2 Processes, threads and coroutines

| | Process | Thread | Coroutine |
|---|---|---|---|
| Memory | Separate | Shared within the process | Shared, on one thread |
| Cost to create | High (around a millisecond) | Medium (tens of µs) | Very low |
| Switching | By the kernel, at any moment | By the kernel, at any moment | By the program, only at `await` |
| If one crashes | Others survive | The whole process can die | An unhandled error usually ends only that task |
| Best for | CPU-bound work, isolation | Blocking I/O | Thousands of network waits |
| Python tool | `ProcessPoolExecutor` | `ThreadPoolExecutor` | `asyncio` |

Threads in a process share the heap, global variables and open files, but each has its own stack and registers. Sharing makes communication fast, and it makes shared-state bugs possible.

### How many workers?

For CPU-bound work, use about one worker per core. When tasks also wait, a core can serve others in the meantime:

$$
\text{workers} \approx \text{cores} \times \left(1 + \frac{\text{wait time}}{\text{compute time}}\right)
$$

A request that computes for 10 ms and waits 90 ms for a database, on 4 cores, gives $4 \times (1 + 9) = 40$ threads. Treat this as a starting point and then measure. The database may not accept 40 connections from every server.

## 8.3 Python's GIL

In standard CPython, the **global interpreter lock** lets only one thread run Python bytecode at a time. Threads still help with I/O, because the lock is released while waiting. They do not speed up CPU-bound Python code. For that, use processes, or libraries such as NumPy that release the lock inside compiled loops.

```py
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

def work(n):
    return sum(i * i for i in range(n))

if __name__ == "__main__":
    jobs = [5_000_000] * 4
    for Pool in (ThreadPoolExecutor, ProcessPoolExecutor):
        t = time.perf_counter()
        with Pool(max_workers=4) as pool:
            list(pool.map(work, jobs))
        print(f"{Pool.__name__}: {time.perf_counter() - t:.2f} s")
```

```text title="Example output"
ThreadPoolExecutor: 1.63 s
ProcessPoolExecutor: 0.28 s
```

Since Python 3.13 there is also an optional *free-threaded* build without the GIL. Check that your libraries support it before relying on it.

## 8.4 Race conditions

A **race condition** exists when the result depends on timing. `counter += 1` looks like one step but is three: read, add, write. Two threads can interleave:

| Step | Thread A | Thread B | `counter` |
|:-:|---|---|:-:|
| 1 | reads 5 | | 5 |
| 2 | | reads 5 | 5 |
| 3 | writes 6 | | 6 |
| 4 | | writes 6 | **6**, not 7 |

This is a **lost update**. The code below makes the worst case repeatable. A barrier holds every thread until all 20 have read:

```python
import threading, time

class Counter:
    def __init__(self):
        self.value, self.lock = 0, threading.Lock()
        self.all_have_read = threading.Barrier(20)

    def unsafe(self):
        seen = self.value          # read
        self.all_have_read.wait()  # the other threads run here
        self.value = seen + 1      # write, based on an old value

    def safe(self):
        with self.lock:            # critical section: one thread at a time
            seen = self.value
            time.sleep(0.001)      # a pause does no harm now
            self.value = seen + 1

for method in ("unsafe", "safe"):
    c = Counter()
    threads = [threading.Thread(target=getattr(c, method)) for _ in range(20)]
    for t in threads: t.start()
    for t in threads: t.join()
    print(f"{method}: {c.value} of 20")
```

```text title="Output"
unsafe: 1 of 20
safe: 20 of 20
```

!!! warning "A test that passes proves little"

    In recent CPython versions, a plain `counter += 1` loop across threads often gives the right total, because the interpreter switches threads only at certain points. The code is still wrong. A different version, a free-threaded build or one extra function call can expose it.

Three ways to remove a race, best first:

1. **Do not share.** Give each worker its own data and combine at the end.
2. **Do not change.** Immutable data can be read by anyone.
3. **Synchronise.** Protect the whole read-modify-write with a lock or an atomic operation.

## 8.5 Synchronisation tools

| Tool | Guarantee | Typical use |
|---|---|---|
| Mutex, `Lock` | One holder at a time | Counters, caches, files |
| Reentrant lock, `RLock` | The holder may acquire it again | Methods that call each other |
| `Semaphore(n)` | At most $n$ holders | Limiting database connections or API calls |
| Condition variable | Sleep until something becomes true | Building queues |
| Read-write lock | Many readers or one writer | Configuration that rarely changes |
| Atomic operation (compare-and-swap) | An indivisible read-modify-write | Lock-free counters |
| Thread-safe queue | Safe hand-over between threads | Worker pools |

Passing messages through a queue is usually easier to get right than sharing state. A **bounded** queue also gives back-pressure: a producer that is too fast has to wait, so memory cannot grow without limit.

```python
import queue

q = queue.Queue(maxsize=10)              # bounded
done = []

def producer():
    for i in range(20):
        q.put(i)                         # blocks while the queue is full
    q.put(None)                          # sentinel: no more work

def consumer():
    while (item := q.get()) is not None:
        done.append(item * item)

t = threading.Thread(target=producer)
t.start(); consumer(); t.join()
print(len(done), done[:5])
```

```text title="Output"
20 [0, 1, 4, 9, 16]
```

## 8.6 Deadlock

A **deadlock** is a group of threads each waiting for something another one holds. It needs all four **Coffman conditions** at once:

| Condition | Meaning | How to break it |
|---|---|---|
| Mutual exclusion | The resource cannot be shared | Use immutable data or copies |
| Hold and wait | Hold one resource while asking for another | Acquire everything at once |
| No preemption | A resource cannot be taken away | Time out, release and retry |
| Circular wait | A waits for B and B waits for A | **Always lock in the same order** |

```mermaid
flowchart LR
    T1["Thread 1"] -->|holds| A[("Account A")]
    T1 -->|wants| B[("Account B")]
    T2["Thread 2"] -->|holds| B
    T2 -->|wants| A
```

A global lock order prevents the cycle. If every thread locks the lower ID first, whoever holds the highest-numbered lock in use can never be waiting for a lower one, so someone can always proceed.

```python
class Account:
    def __init__(self, id, balance):
        self.id, self.balance, self.lock = id, balance, threading.Lock()

def transfer(src, dst, amount):
    if src is dst:                       # locking the same lock twice would hang
        return
    first, second = sorted((src, dst), key=lambda a: a.id)
    with first.lock, second.lock:
        if src.balance < amount:
            raise ValueError("insufficient funds")
        src.balance -= amount
        dst.balance += amount

a, b = Account(1, 1000), Account(2, 1000)
jobs = [threading.Thread(target=transfer, args=pair)
        for pair in [(a, b, 5), (b, a, 5)] * 50]
for t in jobs: t.start()
for t in jobs: t.join()
print(a.balance, b.balance)
```

```text title="Output"
1000 1000
```

Related failures are **livelock** (threads keep reacting to each other without progress), **starvation** (one thread never gets its turn) and **priority inversion** (a low-priority thread holds a lock that a high-priority one needs).

## 8.7 Async I/O

An **event loop** runs many coroutines on one thread. When a coroutine reaches `await`, the loop switches to another while the operating system watches the sockets. This is how Node.js, nginx and FastAPI hold tens of thousands of mostly idle connections cheaply.

```python
import asyncio

async def fetch(i):
    await asyncio.sleep(0.2)             # stands in for a network call
    return i

async def main():
    start = time.perf_counter()
    results = await asyncio.gather(*(fetch(i) for i in range(1000)))
    print(f"{len(results)} calls of 0.2 s took under 1 s:",
          time.perf_counter() - start < 1)

asyncio.run(main())
```

```text title="Output"
1000 calls of 0.2 s took under 1 s: True
```

**The one rule: never block the event loop.** A `time.sleep(5)` or a long calculation inside `async def` freezes every other request. Move such work out with `await asyncio.to_thread(fn)` or a process pool.

## 8.8 Real problem: the concert that sold too many seats

**Situation.** A ticket site sells the last seats of a popular show. The handler reads `seats_left`, checks that it is above zero, then writes the new value. In testing it is perfect. On launch day 14 people buy the same last seat.

**Model.** The gap between the read and the write is a **race window** of length $w$. If other requests arrive at random at rate $\lambda$, the number that land inside the window follows a Poisson distribution with mean $\lambda w$. From [Chapter 3](../part-1/03-probability-statistics.md#33-distributions-to-recognise):

$$
P(\text{at least one collision}) = 1 - e^{-\lambda w}
$$

**Analysis.** Suppose the read, the check and the write take $w = 50$ ms.

| Traffic | $\lambda w$ | Chance the last seat is oversold | Expected extra buyers |
|---|:-:|:-:|:-:|
| Testing: 1 request per minute | 0.0008 | 0.08% | about 0 |
| Normal day: 2 per second | 0.1 | 10% | 0.1 |
| Launch: 300 per second | 15 | over 99.99% | 15 |

The bug was always there. Traffic made it certain. This is why races survive testing, and why "I could not reproduce it" is not evidence of safety. Making the code twice as fast halves $w$ and still leaves 7 or 8 extra buyers.

```python
class Show:
    def __init__(self, seats): self.seats, self.sold = seats, 0

    async def buy_racy(self):
        if self.seats > 0:                       # check
            await asyncio.sleep(0.05)            # payment service, database...
            self.seats -= 1; self.sold += 1      # act on an old check

    async def buy_atomic(self):
        if self.seats > 0:                       # check and reserve together,
            self.seats -= 1                      # with no await in between
            await asyncio.sleep(0.05)
            self.sold += 1

async def launch(method, buyers=300):
    show = Show(seats=1)
    async def arrive(i):
        await asyncio.sleep(i / 300)             # 300 requests per second
        await getattr(show, method)()
    await asyncio.gather(*(arrive(i) for i in range(buyers)))
    return show.sold

for m in ("buy_racy", "buy_atomic"):
    sold = asyncio.run(launch(m))
    print(m, "-> oversold" if sold > 1 else f"-> sold exactly {sold}")
```

```text title="Output"
buy_racy -> oversold
buy_atomic -> sold exactly 1
```

**Decision.** Make the check and the update one indivisible step. The real site runs on several servers, so an in-process lock is not enough. Let the shared database decide:

```sql
UPDATE shows SET seats_left = seats_left - 1
WHERE id = 42 AND seats_left > 0;
-- 1 row updated: the seat is yours. 0 rows: sold out.
```

Reserve the seat first, then take payment, and release the seat if payment fails or times out.

**Where the model breaks.** Launch traffic comes in bursts, so real collisions are worse than the Poisson estimate. One very popular row also becomes a queue, because the database serialises updates to it. At extreme demand, sites put buyers in a waiting room first. [Chapter 16](../part-3/16-transactions.md) covers the database side.

## Pitfalls

- **Assuming one line of code is atomic.**
- **Holding a lock during I/O.** Everyone else waits for your network call.
- **Calling blocking libraries inside `async def`**, such as `requests` or a synchronous database driver.
- **Unbounded queues.** They hide overload until memory runs out.
- **Fixing a multi-server race with a `threading.Lock`.** It protects one process only.

## Interview questions

??? question "What is the difference between a process and a thread?"

    A process has its own address space, so it is isolated but communicates more slowly. Threads share an address space, so communication is cheap but mistakes in one can corrupt or crash all.

??? question "What is a race condition and how do you fix it?"

    A result that depends on the timing of concurrent operations. Fix it by removing shared mutable state, or by making the whole read-modify-write atomic with a lock, an atomic instruction or a database constraint.

??? question "Name the four conditions for deadlock and one way to prevent it."

    Mutual exclusion, hold and wait, no preemption, circular wait. Acquiring locks in one global order removes circular wait.

??? question "When would you use asyncio, threads and processes in Python?"

    `asyncio` for many network waits with async libraries, threads for blocking I/O libraries, processes for CPU-bound Python code.

??? question "What does the GIL prevent, and what does it not prevent?"

    It prevents two threads from running Python bytecode in parallel. It does not prevent race conditions, because a switch can happen between the steps of an operation.

!!! abstract "On the job"

    Web servers, background workers and data pipelines all depend on this. So does any payment or stock-keeping code, where a lost update costs money.
