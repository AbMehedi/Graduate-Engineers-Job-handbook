---
description: Fifteen core questions with model answers, a practical checklist and a rapid-fire round to test yourself.
---

# 47. Graduate Engineer Readiness Assessment

You are ready when you can answer each question here aloud in about two minutes, without notes, and then go one level deeper. The answers are hidden so that you can try first.
{ .lead }

For **every role**
{ .meta }

## 47.1 How to use this page

1. Answer **aloud** or in writing *before* opening the answer. Use a clock.
2. Give yourself points:

    | Points | Meaning |
    |:-:|---|
    | 0 | Could not begin |
    | 1 | Partly right or vague |
    | 2 | Correct and in order |
    | 3 | Correct, and could go deeper with an example |

3. Read the linked chapter for everything below 2.
4. Repeat after two weeks.

**Your goal:** an average of 2 or more, and 3 on the questions for your role.

!!! tip "Why aloud?"

    Reading an answer and nodding feels like knowing it. It is not. Only recalling it without help shows whether you can, and the attempt itself is what makes you remember.

## 47.2 Fifteen core questions

??? question "1. What happens from the moment a program is started until it ends?"

    The shell creates a child process with `fork`. The child calls `execve`, and the kernel replaces its memory with the program: it reads the ELF file, maps code and data, prepares the stack with arguments and environment, and lets the dynamic linker load shared libraries. Then execution begins. With Python, the interpreter starts, compiles the source to bytecode and runs that.

    While running, the process is scheduled on CPUs, requests memory, causes page faults that the kernel resolves, and uses system calls for I/O. At the end it returns an exit code. The kernel frees its resources, and the process remains a zombie until its parent collects the code.

    *Chapters [7](../part-2/07-operating-systems.md), [9](../part-2/09-memory-management.md), [12](../part-3/12-programming-languages.md). Deeper: copy-on-write after `fork`, exit code 137.*

??? question "2. How does an operating system manage processes and memory?"

    Each process has a control block with its state, registers, open files and rights. The scheduler shares the CPUs, interrupts processes by timer and switches between them.

    Each process sees its own virtual address space. Page tables and the MMU translate it into physical memory, and the TLB remembers recent translations. Pages are assigned on first use, shared after `fork`, and protected. An illegal access causes a segmentation fault. If memory runs out, the OOM killer ends a process.

    *Chapters [7](../part-2/07-operating-systems.md), [9](../part-2/09-memory-management.md). Deeper: the cost of a context switch, virtual against resident memory.*

??? question "3. What happens when you enter a URL into a browser?"

    The browser checks its cache and HSTS list. DNS finds the address through browser, system, resolver and authoritative servers. Packets go to the gateway, whose hardware address ARP provides. TCP opens a connection with three messages, or QUIC is used for HTTP/3. TLS checks the certificate and agrees on keys.

    The request passes through CDN, load balancer, application and database. The browser reads the HTML, loads further files, builds the DOM and styles, runs JavaScript, calculates the layout and paints.

    *Chapters [10](../part-2/10-computer-networks.md), [34](../part-6/34-cryptography.md). Deeper: count the round trips and say how each can be saved.*

??? question "4. Why is TCP reliable, and what does that cost?"

    It numbers every byte, expects acknowledgements, sends lost segments again, checks checksums and restores the order. Flow control protects the receiver, congestion control the network.

    The price is a round trip before the first data, state per connection, and **head-of-line blocking**: one lost packet stops everything behind it. Video calls therefore usually prefer UDP, and HTTP/3 uses QUIC with independent streams.

    *Chapter [10](../part-2/10-computer-networks.md). Deeper: slow start, bandwidth–delay product.*

??? question "5. How does a database stay consistent under concurrent transactions?"

    The write-ahead log gives atomicity and durability. Constraints protect rules. Isolation comes from locks, or from snapshots with several versions of each row (MVCC), at a chosen level.

    Weaker levels allow anomalies such as lost updates and write skew. Serialisable prevents them and may abort transactions, which must then be repeated. In code: conditional `UPDATE`, `SELECT … FOR UPDATE`, or a version number.

    *Chapter [16](../part-3/16-transactions.md). Deeper: construct a write skew with two doctors on call.*

??? question "6. Why does a distributed system have partial failures?"

    Its parts fail independently, and the network between them is unreliable. After a timeout, the caller **cannot know** whether the request was lost, was processed, or only the answer was lost.

    So we use timeouts, retries with backoff and jitter, idempotency keys, replication, quorums, consensus, circuit breakers and degradation. During a partition, a system must choose between consistency and availability.

    *Chapter [11](../part-2/11-distributed-systems.md). Deeper: why R + W > N works.*

??? question "7. What is the difference between compiling and interpreting?"

    A compiler translates before execution, to machine code (C, Rust, Go) or bytecode (Java). An interpreter executes a program step by step at run time. CPython does both: it compiles to bytecode and then interprets it. A JIT compiler translates frequently used parts to machine code while running (JVM, V8).

    Compiled code is fast and finds many mistakes early. Interpreted code is flexible and quick to try. It is a property of the *implementation*, not of the language.

    *Chapter [12](../part-3/12-programming-languages.md). Deeper: why NumPy is fast although Python is slow.*

??? question "8. Why do some algorithms scale better than others?"

    Their work grows more slowly with the input. For a million items, O(n log n) means about 20 million steps and O(n²) a trillion: under a second against roughly a quarter of an hour or more.

    The data structure often decides, such as a set in place of a list for membership tests. Constants, cache locality and I/O matter too, so analyse *and* measure.

    *Chapters [4](../part-1/04-complexity.md), [5](../part-1/05-data-structures.md). Deeper: the GTA Online loading time.*

??? question "9. How does gradient descent train a neural network?"

    A forward pass computes predictions and the loss for a mini-batch. Backpropagation applies the chain rule from the end to the beginning and yields the gradient of the loss for every parameter. The optimiser moves each parameter a small step against its gradient, $\theta \leftarrow \theta - \eta \nabla L$, often with momentum and scaling (Adam). This repeats many times.

    If the learning rate is too large, training diverges. If too small, it crawls.

    *Chapters [1](../part-1/01-mathematics.md), [28](../part-5/28-deep-learning.md). Deeper: derive the gradient for one neuron.*

??? question "10. What are accuracy, precision and recall?"

    Accuracy is the share of all predictions that are right. **Precision** is TP / (TP + FP): how many alarms are real? **Recall** is TP / (TP + FN): how many real cases are found?

    With rare classes accuracy misleads: "never fraud" may be 99.9% accurate. Choose precision when false alarms are expensive, recall when misses are expensive, and set the threshold from the costs.

    *Chapters [3](../part-1/03-probability-statistics.md), [27](../part-5/27-machine-learning.md). Deeper: calculate the best threshold from two costs.*

??? question "11. How does a container differ from a virtual machine?"

    A VM runs a full operating system on virtual hardware from a hypervisor: strong isolation, larger, slower to start. A container is a **process** whose view is restricted by namespaces and whose resources are limited by cgroups. It shares the host's kernel, starts in well under a second and is small, but its isolation depends on that kernel.

    *Chapter [22](../part-4/22-containers.md). Deeper: gVisor and microVMs lie between them.*

??? question "12. How does TLS protect communication?"

    Both sides exchange temporary Diffie–Hellman keys. The server proves its identity with a certificate chain and a signature over the handshake. From the shared secret, both derive symmetric keys and protect all data with authenticated encryption.

    This gives confidentiality, integrity, server authentication and forward secrecy.

    *Chapter [34](../part-6/34-cryptography.md). Deeper: what would go wrong without the signature?*

??? question "13. What makes an architecture scalable?"

    Stateless services behind a load balancer, caching at several levels, slow work through queues, data divided and replicated according to how it is used, no single bottleneck, clear module boundaries, limits and back-pressure, and measurements that show the *next* bottleneck.

    *Chapters [11](../part-2/11-distributed-systems.md), [14](../part-3/14-software-architecture.md), [25](../part-4/25-reliability.md), [40](../part-7/40-system-design.md). Deeper: what does Amdahl's law say about your design?*

??? question "14. How can data leakage ruin an ML experiment?"

    Information that is not available at prediction time enters training or selection: scaling fitted on all data, features derived from the target, random splits of time series, the same person or near-duplicates on both sides, or tuning on the test set. Offline the model shines, and in production it fails.

    Prevention: pipelines inside cross-validation, splits by time and group, removing duplicates, and a test set that is used once.

    *Chapters [27](../part-5/27-machine-learning.md), [32](../part-5/32-experimental-design.md). Deeper: how would you *detect* leakage in someone else's result?*

??? question "15. What makes an experiment reproducible?"

    Each result can be traced to versioned data, code (commit), settings, pinned dependencies, seeds and a documented evaluation. Scripts, not notebooks run by hand, create the numbers. The spread over several seeds is reported, and the materials are shared.

    *Chapters [32](../part-5/32-experimental-design.md), [42](../part-7/42-research.md). Deeper: reproducible and replicable are different.*

## 47.3 Practical checklist

Tick an item only when you have really done it. (The ticks are not saved.)

- [ ] Solved a medium coding problem in 30 minutes while explaining it aloud
- [ ] Written SQL with a JOIN, GROUP BY and a window function from memory
- [ ] Built and tested a small REST API with validation, login and pagination
- [ ] Written a multi-stage Dockerfile without root, and a compose file with a database
- [ ] Set up a CI pipeline with linting, types, tests and an image
- [ ] Found a slow query with `EXPLAIN` and repaired it with an index
- [ ] Found the fault in a broken service using logs, `ss`, `curl` and `strace`
- [ ] Trained a model without leakage, with cross-validation and a suitable metric
- [ ] Written a PyTorch training loop and explained each line
- [ ] Found and repaired SQL injection, XSS and a missing ownership check
- [ ] Made a STRIDE threat model for one feature
- [ ] Presented the design of a URL shortener in 35 minutes
- [ ] Restored a database from a backup
- [ ] Told three STAR stories fluently

## 47.4 Rapid fire

One sentence each. Cover the right-hand column.

| Question | Answer |
|---|---|
| Process or thread? | Separate address spaces, or threads that share one |
| Stack or heap? | Automatic memory per call, or flexible lifetime |
| What is a deadlock? | Threads wait for each other in a circle |
| 401 or 403? | Not logged in, or not allowed |
| Hash or encryption? | One-way fingerprint, or reversible with a key |
| What is an index? | An additional sorted structure that finds rows without reading all of them |
| CAP in one line? | During a partition, choose consistency or availability |
| What is overfitting? | Learning the noise, and failing on new data |
| Why ReLU? | A cheap non-linearity whose gradient does not shrink for positive input |
| What is idempotency? | Doing it twice has the same effect as doing it once |
| SIGTERM or SIGKILL? | A request that can be handled, or an end that cannot |
| Blue-green or canary? | Switch everything at once, or a small share first |
| What is an SLO? | A target for a measured quality over a period |
| Least privilege? | Only the necessary access, only as long as necessary |
| What is an ablation? | Remove one part to measure its contribution |
| p-value? | How probable data at least this extreme would be if there were no effect |
| Why a salt? | So that equal passwords have different hashes |
| Why jitter? | So that retries do not all arrive together |

## 47.5 Reading your result

| Average | What to do |
|---|---|
| Below 1 | Follow the [study plan](../appendix/a-study-plan.md) from the beginning |
| 1 to 2 | You know the topics. Practise *saying* them: 3 questions a day, aloud |
| 2 to 2.5 | Apply now, and work on the questions of your role |
| Above 2.5 | More reading helps little. Mock interviews and projects help more |

Nobody has 3 everywhere, and nobody expects it. Interviewers look for solid foundations, honesty about gaps and a way of thinking they would like to have beside them.

!!! abstract "On the job"

    Return here after your first year. Questions that were theory will have become stories, and stories are what you bring to the next interview.
