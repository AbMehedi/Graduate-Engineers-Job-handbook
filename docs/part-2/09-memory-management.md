---
description: Process layout, virtual memory, paging, garbage collection and memory bugs, ending with a pod that dies every night.
---

# 9. Memory Management

Every process believes it owns a large, private, continuous block of memory. Virtual memory makes that true. Understanding it explains out-of-memory kills, leaks, segmentation faults and buffer-overflow attacks.
{ .lead }

Core for **DevOps / SRE** and **security** engineers
{ .meta }

## 9.1 The layout of a process

| Region (high to low address) | Contents | Notes |
|---|---|---|
| Kernel space | Kernel code and data | Not accessible from user mode |
| Stack | Local variables, return addresses | One per thread, grows **down** |
| Memory-mapped area | Shared libraries, mapped files | |
| Heap | Objects from `malloc`, `new` or a runtime | Grows **up** |
| BSS and data | Global variables | BSS starts as zeros |
| Text | Machine code | Read-only and executable |

`cat /proc/self/maps` shows the real regions of a Linux process.

### Stack and heap

| | Stack | Heap |
|---|---|---|
| Allocation | Automatic: move a pointer on call and return | Explicit, or by the language runtime |
| Speed | Extremely fast | Slower: the allocator must find a free block |
| Size | Small, 8 MB by default for the main thread on Linux | Limited by RAM and swap |
| Lifetime | Ends when the function returns | Until freed or garbage-collected |
| Typical failure | Overflow from deep recursion | Leaks, fragmentation, use after free |

In Python, objects live on the heap. In Go, the compiler uses *escape analysis* to move a value to the heap if it outlives its function. In C and Rust, the programmer decides.

## 9.2 Virtual memory and paging

A program uses **virtual** addresses. The CPU's memory management unit (MMU) translates each one to a **physical** address with page tables that the kernel maintains. Memory is handled in **pages**, usually 4 KB.

```mermaid
flowchart TD
    V["virtual address"] --> T{"in the TLB?"}
    T -->|yes| P["physical address"]
    T -->|no| W["walk the page tables"]
    W --> Q{"page present?"}
    Q -->|yes| P
    Q -->|no| F["page fault:<br/>the kernel decides"]
    F -->|"map a page or read from disk"| P
    F -->|invalid address| S["SIGSEGV"]
```

!!! example "Worked example: translate an address"

    Pages are 4 KB $= 2^{12}$ bytes, so the last 12 bits are the **offset** inside the page and the rest is the **page number**. In hexadecimal, 12 bits are exactly 3 digits.

    $$
    \texttt{0x7A3C4} \;\rightarrow\; \text{page } \texttt{0x7A},\ \text{offset } \texttt{0x3C4}
    $$

    If the page table maps page `0x7A` to frame `0x1F2`, the physical address is `0x1F23C4`. The offset never changes.

**Why page tables form a tree.** A 48-bit address space has $2^{48} / 2^{12} = 2^{36}$ pages. A flat table with 8 bytes per entry would need $2^{39}$ bytes, or 512 GB, for *each process*. A four-level tree stores only the branches in use, usually a few MB or less. The price is up to four extra memory reads per lookup, and the **TLB** cache exists to avoid them.

What this design gives you:

- **Isolation.** The same virtual address in two processes maps to different physical memory.
- **Lazy allocation.** `malloc(1 GB)` returns at once. Physical pages are assigned on first use.
- **Sharing.** One physical copy of a library serves every process.
- **Copy-on-write.** `fork` shares pages until someone writes to them.
- **Swapping.** Pages that are not being used can move to disk.

| Page fault | Cause | Cost |
|---|---|---|
| Minor | Page is in RAM or can be created, but is not mapped yet | Around a microsecond |
| Major | Page must be read from disk | Tens of microseconds on NVMe, milliseconds on a hard disk |
| Invalid | Address not mapped, or access not permitted | `SIGSEGV` |

!!! example "Worked example: why a little swapping ruins performance"

    A memory access takes 100 ns and a major fault takes 100 µs. If only 1 access in 1,000 faults:

    $$
    100 \text{ ns} + 0.001 \times 100{,}000 \text{ ns} = 200 \text{ ns}
    $$

    A fault rate of 0.1% makes the program **twice as slow**. When the memory a program actively uses (its *working set*) no longer fits in RAM, the fault rate climbs and the machine spends its time moving pages. This is **thrashing**.

If memory runs out completely, Linux's **OOM killer** picks a process, often the largest, and kills it. In Docker and Kubernetes this shows as exit code 137.

**Huge pages** (2 MB or 1 GB) let one TLB entry cover far more memory, which helps databases and other programs with large working sets.

## 9.3 Managing the heap

| Strategy | How it works | Used by | Trade-off |
|---|---|---|---|
| Manual | The programmer calls `free` | C | Fast and error-prone |
| Ownership (RAII) | Freed when the owner goes out of scope | Rust, C++ smart pointers | Safe and predictable, takes practice |
| Reference counting | Freed when the count reaches 0 | Python, Swift | Immediate, but cycles need extra help |
| Tracing garbage collection | Find everything reachable, free the rest | Java, Go, C#, JavaScript | Convenient, with pauses and spare memory |

Python combines two of these. Reference counting frees most objects at once, and a cycle collector handles objects that refer to each other:

```python
import gc, weakref

class Node:
    pass

gc.disable()                       # keep the demonstration predictable

lone = Node()
seen_lone = weakref.ref(lone)      # lets us check without keeping it alive
del lone
print("no cycle, after del:  freed =", seen_lone() is None)

x, y = Node(), Node()
x.other, y.other = y, x            # each keeps the other's count at 1
seen_x = weakref.ref(x)
del x, y
print("cycle, after del:     freed =", seen_x() is None)
gc.collect()
print("cycle, after collect: freed =", seen_x() is None)
gc.enable()
```

```text title="Output"
no cycle, after del:  freed = True
cycle, after del:     freed = False
cycle, after collect: freed = True
```

??? abstract "Why generational collectors work"

    Most objects die young: a temporary string, a request object, a loop variable. A tracing collector's cost depends mainly on the objects that **survive**, not on the garbage. So collectors keep new objects in a small *young generation* and check it often. If 95% of a 100 MB young generation is dead, a collection copies only 5 MB. Objects that survive several rounds move to an old generation that is checked rarely.

## 9.4 Memory bugs

| Bug | Example | Consequence |
|---|---|---|
| Leak | A cache that only grows, listeners never removed | Memory grows until the process is killed |
| Buffer overflow | Writing 100 bytes into a 64-byte array | Corruption, possible code execution |
| Use after free | Reading through a stale pointer | Crashes, exploits |
| Double free | Freeing the same block twice | Allocator corruption |
| Null dereference | Following a null pointer | Segmentation fault |
| Stack overflow | Unlimited recursion | Crash |

```c title="overflow.c"
void greet(const char *name) {
    char buf[16];
    strcpy(buf, name);   // no length check: a long name runs past buf
}                        // and can overwrite the saved return address

// Fix: snprintf(buf, sizeof buf, "%s", name);
```

Because the stack holds return addresses, an attacker who controls the overflow may control where the program jumps next. Modern systems add stack canaries, non-executable stacks and address randomisation. They make attacks harder but do not remove the bug.

Microsoft and the Chrome team have each reported that about 70% of their serious security bugs are memory-safety issues. This is why industry and governments now recommend memory-safe languages for new code.

## 9.5 Real problem: the pod that dies every night

**Situation.** A Python API runs in Kubernetes with a 512 MB limit. Every night one or two pods restart with exit code 137. After a restart memory is about 180 MB. The team's fix so far is to raise the limit, and the restarts come back a few days later.

**Model.** Exit code 137 is `SIGKILL`, here from the kernel enforcing the memory limit. Memory that grows steadily with traffic is a leak, and a leak has a rate:

$$
t_{\text{crash}} = \frac{\text{limit} - \text{baseline}}{\text{growth per hour}}
$$

**Analysis.** The memory graph rises 40 MB per hour:

$$
\frac{512 - 180}{40} = 8.3 \text{ hours}
\qquad\text{with a 1 GB limit: } \frac{1024 - 180}{40} \approx 21 \text{ hours}
$$

Raising the limit only moves the crash. The next question is what is growing. `tracemalloc` compares two snapshots and names the line:

```python
import tracemalloc

cache = {}

def handle(request_id):
    cache[request_id] = f"user {request_id:06d} " * 170    # 2 KB, never removed

tracemalloc.start()
before = tracemalloc.take_snapshot()
for i in range(5_000):
    handle(i)
after = tracemalloc.take_snapshot()
tracemalloc.stop()

worst = after.compare_to(before, "lineno")[0]
print(f"line grew by {worst.size_diff / 1e6:.0f} MB in {worst.count_diff:,} objects")
```

```text title="Example output"
line grew by 11 MB in 5,001 objects
```

The rate agrees: 40 MB per hour at 2 KB per entry is 20,000 new keys per hour. The cache was meant to make the service faster, but nobody gave it a size.

**How large should it be?** A few users are very active and most are rare, so a small cache can catch most requests. Simulate it with a skewed (Zipf-like) pattern:

```python
from functools import lru_cache
import numpy as np

rng = np.random.default_rng(0)
users = 1 / np.arange(1, 200_001) ** 1.1
requests = rng.choice(200_000, size=300_000, p=users / users.sum()).tolist()

for size in (1_000, 10_000, 50_000, None):
    load = lru_cache(maxsize=size)(lambda user: user)
    for user in requests:
        load(user)
    info = load.cache_info()
    print(f"max {size or 'none':>6}: hit rate {info.hits / len(requests):.0%}, "
          f"memory {info.currsize * 2 / 1000:.0f} MB")
```

```text title="Output"
max   1000: hit rate 64%, memory 2 MB
max  10000: hit rate 81%, memory 20 MB
max  50000: hit rate 86%, memory 84 MB
max   none: hit rate 86%, memory 84 MB
```

**Decision.** Use a least-recently-used cache with 10,000 entries. It keeps most of the benefit and its memory has a fixed ceiling of about 20 MB. Add a time limit so that old profiles are refreshed, and an alert on memory growth, not only on restarts.

**Where the model breaks.** Real access patterns differ, so measure your own hit rate. Not all growth is a leak either: Python and its allocator may keep freed memory for reuse, which looks like a plateau, not a steady climb.

## Pitfalls

- **Reading VIRT in `top` as memory use.** It counts reserved address space. Look at RES, or PSS when pages are shared.
- **Setting a container limit below the application's peak** and then being puzzled by exit code 137.
- **Loading a 20 GB CSV into pandas.** Read it in chunks or use a columnar format.
- **Caches without a maximum size or an expiry time.** That is a leak with a better name.

## Interview questions

??? question "What is virtual memory and why do we need it?"

    Each process gets its own address space, which the MMU maps to physical memory. It provides isolation, sharing, lazy allocation and the ability to use disk as overflow.

??? question "What happens on a page fault?"

    The MMU finds no valid mapping and traps to the kernel. The kernel creates or finds the page and maps it, reads it from disk, or sends `SIGSEGV` if the access is not allowed. Then the instruction is retried.

??? question "What is the difference between stack and heap?"

    The stack holds function frames, allocated and released automatically in last-in, first-out order. The heap holds objects whose lifetime is not tied to one function call.

??? question "How can a program leak memory in a garbage-collected language?"

    The collector frees only unreachable objects. Anything still referenced stays: a global cache, a registered listener, a closure or a forgotten background task.

??? question "Why is a buffer overflow a security issue?"

    It overwrites neighbouring memory. If that includes a return address or function pointer, an attacker can redirect execution.

!!! abstract "On the job"

    You will use this to diagnose OOM-killed pods, size instances, profile services and understand a whole class of vulnerabilities.
