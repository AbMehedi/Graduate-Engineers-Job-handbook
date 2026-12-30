---
description: Kernel and user space, system calls, process lifecycle, scheduling and signals, with a container shutdown bug traced to its cause.
---

# 7. Operating Systems

The operating system stands between programs and hardware. It gives each process the illusion of its own CPU and memory, and it enforces who may touch what.
{ .lead }

Core for **DevOps / SRE** and **security** engineers
{ .meta }

## 7.1 What the operating system provides

| Responsibility | The illusion it creates | Linux mechanism |
|---|---|---|
| Process management | "I have my own CPU" | Scheduler (EEVDF since kernel 6.6, CFS before), `fork`, `exec` |
| Memory management | "I have my own memory" | Virtual memory, page tables |
| File systems | "Data lives in named files" | VFS, ext4, XFS, Btrfs |
| Devices | "Most devices look like files" | Drivers, `/dev` |
| Networking | "I can talk to other machines" | Sockets, TCP/IP stack |
| Security | "Others cannot read my data" | Users, permissions, capabilities, SELinux, AppArmor |

## 7.2 Kernel space and user space

```mermaid
flowchart TD
    U["User space, restricted<br/>bash, python, nginx, postgres"]
    K["Kernel space, full access<br/>scheduler, memory, file systems, network, drivers"]
    H["Hardware<br/>CPU, RAM, disk, network card"]
    U -->|"system calls: the only door"| K
    K --> H
    H -->|interrupts| K
```

The CPU enforces the boundary with privilege levels. If a user program tries a privileged instruction, the CPU traps to the kernel, which normally ends the program with a signal. A bug in a user program crashes that program. A bug in the kernel or a driver can crash the machine.

| Kernel design | Idea | Examples | Trade-off |
|---|---|---|---|
| Monolithic | Drivers, file systems and networking run in the kernel | Linux (with loadable modules) | Fast, but a driver bug can bring down everything |
| Microkernel | Minimal kernel, the rest are user processes | seL4, QNX, MINIX 3 | Strong isolation, more message passing |
| Hybrid | A mix | Windows NT, macOS XNU | A compromise |

## 7.3 System calls

A **system call** is the controlled way into the kernel. The program puts a call number and arguments in registers and executes a special instruction (`syscall` on x86-64). The CPU switches to kernel mode, the kernel checks the arguments and does the work, then control returns.

| Category | Examples |
|---|---|
| Process | `clone`, `execve`, `wait4`, `exit`, `kill` |
| File | `openat`, `read`, `write`, `close`, `lseek` |
| Memory | `mmap`, `munmap`, `brk` |
| Network | `socket`, `bind`, `listen`, `accept`, `connect` |
| Waiting on many things | `poll`, `epoll_wait`, `io_uring_enter` |

A system call costs far more than a function call, so programs **buffer**: they collect small writes and send them together.

!!! example "Worked example: why unbuffered output is slow"

    A program writes a 10 MB log one 100-byte line at a time. Assume about 0.5 µs of fixed overhead per call.

    $$
    \begin{aligned}
    \text{unbuffered:}\quad & 10^7 / 100 = 100{,}000 \text{ calls} \approx 50 \text{ ms of overhead} \\
    \text{8 KB buffer:}\quad & 10^7 / 8192 \approx 1{,}221 \text{ calls} \approx 0.6 \text{ ms}
    \end{aligned}
    $$

    The price of buffering is risk: lines still in the buffer are lost if the program is killed.

```python
import io

class CountingFile(io.RawIOBase):
    calls = 0
    def writable(self): return True
    def write(self, data):
        self.calls += 1                  # stands in for one write() system call
        return len(data)

line = b"x" * 99 + b"\n"
raw = CountingFile()
for _ in range(100_000): raw.write(line)

target = CountingFile()
with io.BufferedWriter(target, buffer_size=8192) as f:
    for _ in range(100_000): f.write(line)
    f.flush()
    print("unbuffered:", raw.calls, " buffered:", target.calls)
```

```text title="Output"
unbuffered: 100000  buffered: 1235
```

The buffered count is slightly above 1,221 because only 81 whole lines fit into each 8 KB buffer.

To see the calls a real program makes:

```bash
strace -c ls /tmp > /dev/null                         # count calls by type
strace -f -e trace=openat,execve python3 -c 'print("hi")'
```

## 7.4 Processes and their lifecycle

A **process** is a running program: its code, memory, open files, credentials and CPU state. The kernel tracks it in a process control block (`task_struct` in Linux).

```mermaid
stateDiagram-v2
    direction TB
    [*] --> Ready: created
    Ready --> Running: scheduled
    Running --> Ready: time slice used
    Running --> Waiting: needs I/O
    Waiting --> Ready: I/O done
    Running --> Zombie: exits
    Zombie --> [*]: parent collects status
```

A process that is *waiting* uses no CPU. Linux's load average counts processes that are running, ready **or** in uninterruptible I/O wait, so a high load with an idle CPU usually points to a slow disk.

### fork and exec

Linux starts programs in two steps. `fork` clones the current process. `exec` replaces the clone's program with a new one. The gap between them is where a shell sets up pipes and redirections.

```py
import os

pid = os.fork()                              # two processes continue from here
if pid == 0:                                 # child
    os.execvp("ls", ["ls", "-l", "/tmp"])    # never returns if it succeeds
else:                                        # parent
    _, status = os.waitpid(pid, 0)           # collect the exit status
    print("child exited with", os.waitstatus_to_exitcode(status))
```

`fork` does not copy all memory. Parent and child share pages marked **copy-on-write**, and a page is copied only when one of them changes it.

- A **zombie** has exited, but its parent has not collected the status. It uses no memory beyond a table entry, but the table can fill up.
- An **orphan** has lost its parent. It is adopted by PID 1 (or a designated "subreaper"), which should collect it.

### Signals

A signal is a small asynchronous message to a process.

| Signal | Default effect | Can be caught? | Typical source |
|---|---|:-:|---|
| `SIGTERM` (15) | Terminate | Yes | `kill`, `docker stop`, Kubernetes |
| `SIGINT` (2) | Terminate | Yes | Ctrl+C |
| `SIGKILL` (9) | Terminate at once | **No** | `kill -9`, the out-of-memory killer |
| `SIGHUP` (1) | Terminate | Yes | Terminal closed. Often reused to mean "reload config" |
| `SIGSEGV` (11) | Terminate, dump core | Yes, rarely useful | Invalid memory access |

A process killed by signal $n$ is reported with exit code $128 + n$. So 137 means `SIGKILL` and 143 means `SIGTERM`.

## 7.5 CPU scheduling

| Algorithm | Rule | Strength | Weakness |
|---|---|---|---|
| First come, first served | Run in arrival order | Simple | Short jobs wait behind long ones |
| Shortest job first | Run the shortest | Lowest average wait | Needs job lengths. Long jobs can starve |
| Priority | Run the most important | Expresses urgency | Starvation, fixed by ageing |
| Round robin | Each job gets a time slice $q$ | Responsive and fair | Large $q$ behaves like FCFS, tiny $q$ wastes time switching |
| Multilevel feedback queue | CPU-heavy jobs sink, interactive jobs rise | Adapts without knowing lengths | Hard to tune |
| Fair share (CFS, EEVDF) | Run whoever has had the least CPU time | Proportional fairness | More complex |

<figure markdown="span">
![Timelines of the same three jobs. First come first served makes the short jobs wait 24 and 27 units. Shortest first makes them wait 0 and 3](../assets/figures/ch07-schedule.svg)
<figcaption>The convoy effect. The total work is the same, but the average wait falls from 17 to 3.</figcaption>
</figure>

!!! example "Worked example: average waiting time"

    Three jobs arrive together with lengths $P_1 = 24$, $P_2 = 3$, $P_3 = 3$.

    $$
    \text{FCFS: } \frac{0 + 24 + 27}{3} = 17
    \qquad
    \text{SJF: } \frac{0 + 3 + 6}{3} = 3
    $$

??? abstract "Proof: shortest first minimises the average wait"

    Suppose some schedule runs a job of length $a$ directly before one of length $b$, with $a > b$. Swap them. Jobs before and after the pair are unaffected, because the pair still takes $a + b$ in total. Inside the pair, the job that goes second now waits $b$ instead of $a$, so the total wait falls by $a - b > 0$. Any schedule that is not sorted by length can therefore be improved, so the sorted one is optimal. This is called an **exchange argument**, and it is the standard way to prove that a greedy algorithm is correct.

```python
def average_wait(lengths):
    clock = total = 0
    for n in lengths:
        total += clock
        clock += n
    return total / len(lengths)

print(average_wait([24, 3, 3]), average_wait(sorted([24, 3, 3])))
```

```text title="Output"
17.0 3.0
```

A **context switch** saves one task's registers and loads another's. The direct cost is a few microseconds. The indirect cost is often larger, because the new task starts with cold caches. With a 4 ms slice and 5 µs per switch the overhead is about 0.1%. With a 50 µs slice it is about 9%.

## 7.6 Interrupts and I/O

Hardware gets the CPU's attention with an **interrupt**: a packet arrived, a disk read finished, a timer fired. The timer interrupt is what lets the kernel take the CPU back from a program stuck in an endless loop. For bulk transfers, devices use **DMA** to write directly to memory without the CPU copying each byte.

## 7.7 Real problem: the container that takes 10 seconds to stop

**Situation.** Each deployment of your service is slow, and every `docker stop` takes exactly 10 seconds. Some users see dropped requests during a release. The application stops instantly when you press Ctrl+C on your laptop. The Dockerfile ends with `CMD python server.py`.

**Model.** Ten seconds *exactly* is a timeout, not slow work. `docker stop` sends `SIGTERM`, waits 10 seconds by default, then sends `SIGKILL`. So the real question is: why does the application never react to `SIGTERM`?

**Analysis.** Look inside the container:

```bash
docker exec app ps -o pid,ppid,args
#   PID  PPID  COMMAND
#     1     0  /bin/sh -c python server.py
#     7     1  python server.py
```

`CMD python server.py` is the *shell form*, so Docker starts `/bin/sh -c`, and the shell becomes PID 1. Two rules then combine:

1. `docker stop` signals only PID 1, and `sh` does not pass signals on to its child.
2. The kernel protects PID 1 inside a container: a signal it has no handler for is **ignored**, not given its default effect.

The shell ignores `SIGTERM`, Python never hears about it, and after 10 seconds everything is killed in the middle of requests. (Some shells replace themselves with a single simple command, which hides the problem on some images.)

The cost adds up. A rolling release that replaces 30 containers one at a time wastes $30 \times 10 = 300$ seconds, and each kill drops whatever was in progress.

**Decision.** Use the *exec form* so that Python itself is PID 1, and handle the signal:

```dockerfile
CMD ["python", "server.py"]
```

```python
import signal

class Server:
    def __init__(self):
        self.stopping, self.in_progress = False, 3
        signal.signal(signal.SIGTERM, self.on_term)

    def on_term(self, signum, frame):
        self.stopping = True                 # stop accepting, do not exit yet

    def run(self):
        signal.raise_signal(signal.SIGTERM)  # pretend `docker stop` was called
        while self.in_progress:              # finish the work already accepted
            self.in_progress -= 1
        print("stopping:", self.stopping, " unfinished requests:", self.in_progress)

Server().run()
signal.signal(signal.SIGTERM, signal.SIG_DFL)
```

```text title="Output"
stopping: True  unfinished requests: 0
```

If the application starts child processes, also run a small init such as `tini` (`docker run --init`) to pass on signals and collect zombies.

**Where the model breaks.** Kubernetes waits 30 seconds by default, not 10. It also removes the pod from the load balancer at about the same time as it sends the signal, so a few requests can still arrive afterwards. A short `preStop` delay covers that gap.

## Pitfalls

- **Starting thousands of threads for I/O-bound work.** Use a pool or async I/O.
- **Not collecting child processes**, which leaves zombies.
- **Reaching for `kill -9` first.** It gives the program no chance to flush buffers or release locks. Try `SIGTERM` and wait.
- **Reading load average as CPU use.** On Linux it includes tasks waiting for disk.

## Interview questions

??? question "What happens when you run ls in a shell?"

    The shell parses the line, finds `/usr/bin/ls` through `PATH` and forks. The child calls `execve`, and the kernel loads the program and its libraries. `ls` opens and reads the directory with system calls, writes to file descriptor 1 and exits. The shell, waiting for the child, collects the exit status and prints a prompt.

??? question "What is the difference between user mode and kernel mode?"

    A privilege level enforced by the CPU. Only kernel mode can run privileged instructions and reach hardware directly. User programs ask for such work through system calls.

??? question "What is a zombie process, and how do you remove one?"

    A process that has exited but whose parent has not read its status. You cannot kill it because it is already dead. Fix the parent so that it waits, or end the parent so that PID 1 adopts and collects the zombie.

??? question "Why is a context switch expensive?"

    Registers and memory mappings must be saved and restored, and the new task then runs with cold caches and TLB.

??? question "Compare round robin with shortest job first."

    Round robin is responsive and needs no knowledge of job lengths. Shortest job first gives the lowest average wait but needs predictions and can starve long jobs.

??? question "A container exits with code 137. What does that tell you?"

    $137 = 128 + 9$, so it was ended by `SIGKILL`. The usual causes are the out-of-memory killer or a stop timeout running out.

!!! abstract "On the job"

    You will use this to debug hung services with `strace`, to make containers shut down cleanly, to choose worker counts and to read `top` correctly.
