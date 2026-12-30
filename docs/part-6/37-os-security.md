---
description: Permissions, privilege escalation, exploit mitigations, hardening and sandboxing, with a service that must open hostile files.
---

# 37. Operating System Security

The operating system is the last barrier between one compromised process and everything else on the machine. OS security limits what each process can do, makes exploits hard, and notices attempts.
{ .lead }

Core for **DevOps** and **security** roles
{ .meta }

## 37.1 The security model

| Mechanism | What it enforces | On Linux |
|---|---|---|
| User and kernel mode | Applications cannot touch hardware | System calls ([Chapter 7](../part-2/07-operating-systems.md)) |
| Process isolation | No reading of other processes' memory | Virtual memory ([Chapter 9](../part-2/09-memory-management.md)) |
| Discretionary access control (DAC) | *Owners* decide about their files | `rwx` bits, ACLs |
| Mandatory access control (MAC) | A *system* policy that even root's services must obey | SELinux, AppArmor |
| Capabilities | Root's power, divided into parts | `CAP_NET_BIND_SERVICE` |
| Sandboxing | Fewer system calls and resources | seccomp, namespaces, cgroups |
| Secure boot | Only trusted code starts | UEFI Secure Boot, signed modules |
| Auditing | A record of important events | auditd, journald |

!!! example "Worked example: reading permission bits"

    A file shows `-rw-r-----  root shadow  /etc/shadow`.

    $$
    \underbrace{rw-}_{4 + 2 = 6}\;\underbrace{r--}_{4}\;\underbrace{---}_{0} = 640
    $$

    The owner (root) reads and writes, the group (shadow) reads, everyone else gets nothing. With mode 644, any user could copy the password hashes and attack them at leisure.

## 37.2 Privilege escalation

Attackers usually arrive as a user with few rights, through a web application or a phishing email. Then they try to become root.

| Path | Example | Prevention |
|---|---|---|
| Kernel flaw | Dirty Pipe, CVE-2022-0847 | Quick updates, and reboots |
| Generous sudo rules | `sudo` for `vim`, `less`, `find` or `python`, each of which can open a shell | Few, narrow rules |
| SUID programs | A custom SUID program with a bug | Look for them regularly |
| Writable scripts | Root's cron job runs a file anyone can edit | Correct owner and mode |
| Credentials on disk | Passwords in shell history or configuration | A secret manager |
| Services as root | A web server with too much power | An own user for each service |
| Container escape | `--privileged`, or a mounted Docker socket | Never for untrusted workloads |

```bash
# a quick self-check of a Linux host
sudo -l                                                  # what may I run as root?
find / -perm -4000 -type f 2>/dev/null                   # SUID programs
find /etc -writable -type f 2>/dev/null                  # should print nothing for normal users
ss -tlnp                                                 # listening services
```

!!! warning "The Docker group is root"

    Anyone who may talk to the Docker socket can start a container that mounts the entire host disk. Treat membership of the `docker` group like a root password.

## 37.3 Exploit mitigations

Memory errors ([Chapter 9](../part-2/09-memory-management.md)) are much harder to exploit today, thanks to several layers:

| Mitigation | Hinders |
|---|---|
| **ASLR**, random memory layout | Knowing where code and data are |
| **NX**, data pages cannot be executed | Running injected code |
| **Stack canaries** | Overwriting a return address unnoticed |
| **CFI, shadow stacks** | Redirecting calls and returns |
| RELRO, PIE | Overwriting tables, fixed addresses |
| **Memory-safe languages** | The whole class of errors |

```bash
gcc -O2 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fPIE -pie \
    -Wl,-z,relro,-z,now app.c -o app
checksec --file=./app
```

!!! example "Worked example: how much does ASLR help?"

    With 28 random bits, one guess succeeds with probability $2^{-28}$, about 1 in 268 million. On a 32-bit system with only 8 random bits, it is 1 in 256.

    If a server restarts the crashed process each time and an attacker tries 10 times per second:

    $$
    \begin{aligned}
    \text{8 bits:}\quad & 256 / 10 \approx 26 \text{ seconds} \\
    \text{28 bits:}\quad & 2^{28} / 10 \approx 311 \text{ days}
    \end{aligned}
    $$

    So 256 crashes in a row are a security event, not only a stability problem. Alert on them. A single leaked address defeats ASLR at once, which is why attackers combine an information leak with the actual exploit.

Mitigations raise the price of an attack. They do not remove the bug.

## 37.4 Hardening a server

1. **Update automatically** and reboot on a schedule for kernel fixes.
2. **Remove** unused packages, services and open ports.
3. **Accounts:** no shared ones, SSH keys or certificates only, no root login, MFA for administrators, prompt removal of people who leave.
4. **Least privilege:** one user per service, few sudo rules, logged.
5. **Firewall:** incoming traffic blocked by default ([Chapter 35](35-network-security.md)).
6. **Keep SELinux or AppArmor on.** Fix the policy when something breaks. Do not switch it off.
7. **File systems:** mount `/tmp` with `noexec,nosuid,nodev`, check modes on keys and configuration.
8. **Send logs elsewhere,** so an intruder cannot delete them.
9. **Watch important files** (AIDE) and processes (EDR).
10. **Measure** against the CIS Benchmarks with Lynis or OpenSCAP.

Do this once, in an image or in Ansible, not by hand on each server. A rebuilt server should come up hardened.

## 37.5 Sandboxing

A few lines in a systemd unit give strong isolation at no cost:

```ini
[Service]
User=appsvc
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
PrivateDevices=true
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
SystemCallFilter=@system-service
ReadWritePaths=/var/lib/orders
```

`systemd-analyze security orders-api.service` scores the result and explains each setting.

For containers:

```bash
docker run --read-only --tmpfs /tmp --cap-drop=ALL \
  --security-opt=no-new-privileges --user 10001:10001 \
  --memory=512m --pids-limit=200 orders-api:1.0
```

Containers share the host's kernel, so a kernel flaw breaks the wall. For code or files from strangers, use a stronger one:

```mermaid
flowchart LR
    A["process<br/>own user"] --> B["container<br/>seccomp, no capabilities"] --> C["gVisor<br/>own user-space kernel"] --> D["microVM, VM<br/>own kernel, hardware wall"]
```

Isolation grows from left to right, and so does the cost of starting.

## 37.6 Windows in brief

Accounts and groups, NTFS permissions, User Account Control, Defender, BitLocker, Group Policy, and **Active Directory** with Kerberos, a frequent target (Kerberoasting, pass-the-hash). Send event logs to a SIEM. Event 4624 is a successful login and 4625 a failed one. Sysmon adds details about processes.

## 37.7 What to watch

New users or sudo rules, new SUID files, unexpected listening ports, connections to unusual destinations, new cron jobs or services, deleted logs. The clearest sign of all is a **web server that starts a shell**.

```bash
# record every program started by the web server's user, and changes to sudo rules
sudo auditctl -a always,exit -F arch=b64 -S execve -F uid=www-data -k web_exec
sudo auditctl -w /etc/sudoers -p wa -k sudoers_change
sudo ausearch -k web_exec --start recent
```

## 37.8 Real problem: a service that opens strangers' files

**Situation.** A job portal lets applicants upload a CV or a photo and makes a preview. The converter is a large library written in C that supports 200 formats. It runs inside the main application, which holds the database password. A security notice announces a flaw in that library. Updating fixes this one. What about the next?

**Model.** You cannot prove that the library is free of bugs. So assume that one day a file will take control of the process, and ask what the attacker then **has**. The *blast radius* is everything that process can reach:

| Today, inside the application | Reachable? |
|---|:-:|
| Database with 200,000 CVs | Yes |
| Secrets in the environment | Yes |
| Internal network | Yes |
| Other customers' uploads | Yes |

**Analysis.** An attack need not even use a bug. A small file can expand enormously:

```python
import zlib

bomb = zlib.compress(bytes(100_000_000), 9)               # 100 MB of zeros
print(f"{len(bomb):,} bytes expand to 100,000,000: factor {1e8 / len(bomb):,.0f}")

def bounded(data, limit=5_000_000):                       # stop early, not afterwards
    d = zlib.decompressobj()
    out = d.decompress(data, limit)
    if d.unconsumed_tail:
        raise ValueError(f"more than {limit:,} bytes")
    return out

try: bounded(bomb)
except ValueError as e: print("rejected:", e)
```

```text title="Output"
97,209 bytes expand to 100,000,000: factor 1,029
rejected: more than 5,000,000 bytes
```

An image of 50,000 × 50,000 pixels needs $50{,}000^2 \times 3 = 7.5$ GB in memory, whatever the size of the file. Checking the upload size does not help.

The operating system can enforce limits even when the library cannot. Here, a child process tries to take too much memory, then too much time:

```python
import resource, subprocess, sys

def limits():
    resource.setrlimit(resource.RLIMIT_AS, (300_000_000,) * 2)     # memory: 300 MB
    resource.setrlimit(resource.RLIMIT_CPU, (1, 1))                # processor: 1 s
    resource.setrlimit(resource.RLIMIT_FSIZE, (10_000_000,) * 2)   # files: 10 MB

def convert(code):                                        # stands in for the converter
    r = subprocess.run([sys.executable, "-I", "-c", code], preexec_fn=limits, env={},
                       capture_output=True, text=True, timeout=10)
    last = r.stderr.strip().splitlines()[-1:] or [r.stdout.strip()]
    return r.returncode, last[0]

print("normal file:  ", convert("print('preview made')"))
print("memory bomb:  ", convert("x = bytearray(10**9)"))
print("endless loop: ", convert("while True: pass"))
```

```text title="Output"
normal file:   (0, 'preview made')
memory bomb:   (1, 'MemoryError')
endless loop:  (-9, '')
```

The first ended normally, the second with an error, and the third was killed by the kernel (a negative code is a signal). In each case the main application went on working, and `env={}` meant there were no secrets to steal.

**Decision.** Move the conversion out of the application, into a worker with nothing worth stealing:

```mermaid
flowchart LR
    U["upload"] --> Q[("quarantine storage")]
    Q --> W["converter<br/>no network, no secrets,<br/>read-only, own user,<br/>1 file, then deleted"]
    W --> P[("clean previews")]
    A["application<br/>and database"] --> P
```

1. **No network, no credentials.** The worker reads one file and writes one file. This matters more than all other settings together.
2. **One fresh sandbox per file**, so an attacker cannot wait for the next customer's CV.
3. gVisor or a microVM as the wall, with limits on memory, time and output.
4. **Fewer formats.** Accept PDF, JPEG and PNG and switch off the other 197. Most flaws sit in formats nobody uses.
5. **Re-encode** the image. The preview is a new file, not the attacker's.
6. Serve files from a separate domain, so that a disguised HTML file cannot act on your site.

After this, a new flaw in the library is an update for next week, not an emergency tonight.

**Where the model breaks.** The sandbox itself has flaws, though far fewer. The *output* still comes from an attacker and must be treated as untrusted. And a harmless-looking PDF can still attack the recruiter who downloads and opens the original, so offer the preview first.

## Pitfalls

- **`chmod 777` to make an error go away.**
- **`setenforce 0`,** then forgetting it.
- **Containers as root,** or with the Docker socket mounted.
- **Hardening by hand,** with every server a little different.

## Interview questions

??? question "What is privilege escalation? Give two Linux examples."

    Gaining more rights than you were given. Examples: a `sudo` rule for a program that can open a shell, a script run by root that anyone can edit, or a kernel flaw.

??? question "What is the difference between DAC and MAC?"

    With DAC, a file's owner decides. With MAC, a system policy applies to every process whatever the owner wants.

??? question "What do ASLR and NX each prevent?"

    ASLR hides where things are in memory. NX stops data from being run as code. Attackers bypass them with a leaked address and by reusing existing code (ROP).

??? question "How would you harden a new Linux server?"

    Updates, minimal services, key-only SSH without root, firewall, an own user for each service, SELinux or AppArmor on, logs sent away, and a benchmark check. All of it automated.

??? question "Why is it dangerous to mount the Docker socket into a container?"

    It controls the Docker daemon, which runs as root. The container can start another one with full access to the host.

??? question "How would you process files uploaded by strangers?"

    In a separate sandbox without network or secrets, one per file, with limits on memory and time, few formats, and re-encoded output.

!!! abstract "On the job"

    Hardening, CIS compliance, container reviews and host monitoring are core DevSecOps and SOC tasks.
