---
description: Files, permissions, services and system inspection on Linux, ending with a disk that is full for no visible reason.
---

# 20. Linux System Architecture

Linux runs most of the world's servers, containers, clouds and Android phones. Every engineering role expects you to be comfortable with its files, permissions, processes, services and logs.
{ .lead }

Core for **DevOps / SRE**, **backend** and **security** engineers
{ .meta }

## 20.1 What "Linux" is

Strictly, Linux is the **kernel**. A **distribution** adds everything else: an init system (usually systemd), standard tools, a package manager and sensible defaults.

| Layer | Examples |
|---|---|
| Applications | nginx, PostgreSQL, your service |
| Shell and utilities | bash, coreutils, grep, ssh |
| System libraries | glibc or musl, OpenSSL |
| System call interface | The border described in [Chapter 7](../part-2/07-operating-systems.md) |
| Kernel | Scheduler, memory, file systems, networking, drivers, namespaces, cgroups |

| Family | Package manager | Examples |
|---|---|---|
| Debian | `apt`, `.deb` | Debian, Ubuntu |
| Red Hat | `dnf`, `.rpm` | RHEL, Fedora, Rocky, Amazon Linux |
| Alpine | `apk` | Alpine: tiny, uses musl, popular in containers |

Alpine's musl library is not glibc. Python packages with compiled parts may have no ready-made build for it, so a "small" image can turn into a slow build. `slim` Debian images are often the easier choice.

## 20.2 Everything is a file

Ordinary files, directories, devices (`/dev/sda`), pipes, sockets and even kernel state (`/proc`, `/sys`) are used through the same calls: open, read, write, close. A **file descriptor** is the small number a process uses for something it has open. Three exist from the start: 0 is standard input, 1 standard output and 2 standard error.

An **inode** stores a file's metadata and the location of its data, but not its name. A directory is a list that maps names to inodes.

- A **hard link** is a second name for the same inode.
- A **symbolic link** is a small file that contains a path.

```python
import os, tempfile

folder = tempfile.mkdtemp()
path = lambda n: os.path.join(folder, n)
with open(path("a.txt"), "w") as f: f.write("data")
os.link(path("a.txt"), path("hard.txt"))
os.symlink(path("a.txt"), path("soft.txt"))
print("names for this inode:", os.stat(path("a.txt")).st_nlink)

os.remove(path("a.txt"))                       # removes one NAME, not the data
print("hard link still reads:", open(path("hard.txt")).read())
print("symbolic link works:", os.path.exists(path("soft.txt")))
```

```text title="Output"
names for this inode: 2
hard link still reads: data
symbolic link works: False
```

The data is freed only when no name **and** no open file descriptor refers to it. Section 20.7 turns that detail into a production incident.

## 20.3 The file system layout

| Directory | Contains | Example |
|---|---|---|
| `/etc` | System configuration | `/etc/nginx/nginx.conf`, `/etc/hosts` |
| `/var` | Data that changes | `/var/log`, `/var/lib/postgresql` |
| `/home`, `/root` | Users' files, root's files | `~/.ssh/authorized_keys` |
| `/usr` | Installed software | `/usr/bin/python3` |
| `/usr/local`, `/opt` | Software you added | Manually installed tools |
| `/tmp` | Temporary files, often cleared at boot | Scratch space |
| `/dev` | Devices | `/dev/null`, `/dev/urandom` |
| `/proc`, `/sys` | Live kernel state, not on disk | `/proc/meminfo`, `/sys/fs/cgroup` |
| `/boot` | Kernel and bootloader | `vmlinuz` |
| `/mnt`, `/media` | Mount points | Attached volumes |

## 20.4 Users, groups and permissions

```text
-rwxr-x--- 1 deploy www-data 4096 Oct 20 10:00 deploy.sh
│└┬┘└┬┘└┬┘    owner  group
│ │  │  └─ others: ---   nothing
│ │  └──── group:  r-x   read and execute
│ └─────── owner:  rwx   everything
└───────── type:   - file, d directory, l symbolic link
```

| Symbol | On a file | On a directory | Value |
|:-:|---|---|:-:|
| `r` | Read contents | List names | 4 |
| `w` | Change contents | Create, delete and rename entries | 2 |
| `x` | Run it | Enter it and reach what is inside | 1 |

Each octal digit is a sum. `750` means $7 = 4+2+1$ for the owner, $5 = 4+1$ for the group and $0$ for others.

!!! example "Worked example: what does umask 027 do?"

    New files start from 666 and new directories from 777. The **umask** removes bits:

    $$
    \begin{aligned}
    \text{file:}\quad & 666 \text{ without } 027 = 640 \;(\texttt{rw-r-----}) \\
    \text{directory:}\quad & 777 \text{ without } 027 = 750 \;(\texttt{rwxr-x---})
    \end{aligned}
    $$

    It clears bits, it does not subtract. With umask 033, a file becomes 644, not $666 - 033 = 633$.

Two rules surprise people. Deleting a file needs write permission on its **directory**, not on the file. And the first matching class decides: an owner with `---` is refused even if "others" may read.

```bash
chmod 750 deploy.sh                # numeric form
chmod u+x,g-w script.py            # symbolic form
chown deploy:www-data app/
chmod 600 ~/.ssh/id_ed25519        # ssh refuses keys that others can read
```

**Special bits.** *Setuid* runs a program as its owner (`passwd` needs this), which makes a buggy setuid program a classic route to root. *Setgid* on a directory makes new files inherit its group. The *sticky bit* on `/tmp` lets only a file's owner delete it.

**Least privilege.** Run each service as its own unprivileged user, use `sudo` for single commands, and disable root login over SSH:

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin appsvc
sudo -l                            # what may I run with sudo?
```

Beyond this basic model there are access control lists (`setfacl`), **capabilities** (grant only `CAP_NET_BIND_SERVICE` to open port 80, not full root), and mandatory access control with SELinux or AppArmor.

## 20.5 Boot and services

```mermaid
flowchart LR
    A["Firmware (UEFI)"] --> B["Bootloader (GRUB)"] --> C["Kernel and initramfs"] --> D["systemd, PID 1"] --> E["Your services"]
```

systemd starts services, restarts them and collects their logs. A unit file describes one service:

```ini title="/etc/systemd/system/orders-api.service"
[Unit]
Description=Orders API
After=network-online.target
Wants=network-online.target

[Service]
User=appsvc
WorkingDirectory=/opt/orders
EnvironmentFile=/etc/orders/env
ExecStart=/opt/orders/venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/var/lib/orders

[Install]
WantedBy=multi-user.target
```

It listens on `127.0.0.1` because a reverse proxy such as nginx normally stands in front. The last four lines of `[Service]` limit the damage if the application is compromised.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now orders-api      # start now and at every boot
systemctl status orders-api
journalctl -u orders-api -f --since "10 min ago"
```

## 20.6 Inspecting a running system

| Question | Command |
|---|---|
| CPU, memory and load at a glance | `htop`, `uptime` |
| Memory in detail | `free -h` |
| Disk space, and inodes | `df -h`, `df -i` |
| What uses the disk? | `du -xh / --max-depth=2` piped to `sort -h` |
| Is the disk busy? | `iostat -x 1` |
| Which ports are open, and by whom? | `ss -tlnp` |
| Files a process has open | `lsof -p <pid>` |
| Kernel messages, including OOM kills | `dmesg -T` |
| Kernel and distribution | `uname -a`, `cat /etc/os-release` |

In `free -h`, read **available**, not *free*. Linux uses spare memory to cache files and gives it back when programs need it, so low "free" memory is normal.

**Load average** counts tasks that are running, ready or stuck waiting for I/O, averaged over 1, 5 and 15 minutes. Compare it with the number of cores (`nproc`). A load of 8 on 4 cores means work is queueing.

!!! warning "Works in my terminal, fails as a service"

    A service does not read your `.bashrc`. Its environment, `PATH` and working directory come from the unit file. Use absolute paths and set variables there.

## 20.7 Real problem: the disk that is full of nothing

**Situation.** At 03:10 an alert says that the orders API is returning errors. The log shows `No space left on device`. A colleague already deleted the biggest log file, 38 GB, and the disk is *still* 100% full.

**Model.** Two tools measure different things. `df` asks the file system how many blocks are used. `du` walks the directory tree and adds up files it can **name**. The gap between them is data without a name:

$$
\text{hidden space} = \text{df used} - \text{du total}
$$

**Analysis.** Work from general to specific:

```bash
df -h /                    # 50G size, 50G used, 100%
df -i /                    # inodes: 12% used, so not too many small files
sudo du -xsh /             # 12G    ← 38G is missing
sudo lsof +L1              # open files with no remaining name
# COMMAND   PID   USER   FD   SIZE/OFF  NLINK  NAME
# uvicorn  4321 appsvc   3w      38.0G      0  /var/log/orders/app.log (deleted)
```

$50 - 12 = 38$ GB, exactly the deleted log. `rm` removed the *name*, but the service still holds the file open, so the kernel keeps the data. The service is still writing to a file nobody can see. You can reproduce the effect safely:

```python
f = open(path("app.log"), "wb")
f.write(b"x" * 5_000_000); f.flush()
os.remove(path("app.log"))

print("file has a name:", os.path.exists(path("app.log")))
print("bytes still held:", f"{os.fstat(f.fileno()).st_size:,}")
os.truncate(f.fileno(), 0)                 # empty it through the descriptor
print("after truncating:", os.fstat(f.fileno()).st_size)
f.close()
```

```text title="Output"
file has a name: False
bytes still held: 5,000,000
after truncating: 0
```

*How long do we have next time?* The log grew to 38 GB in 19 days, or 2 GB per day. With an alert at 80% of 50 GB:

$$
\frac{0.2 \times 50 \text{ GB}}{2 \text{ GB/day}} = 5 \text{ days of warning}
$$

An alert at 95% gives only 30 hours, which a weekend can swallow.

**Decision.**

1. **Now:** free the space without losing requests: `sudo truncate -s 0 /proc/4321/fd/3`. A restart also works, but drops connections.
2. **Today:** set up `logrotate` to rotate daily, compress, keep 14 files, and tell the service to reopen its log. Better still, log to standard output and let journald or the platform handle rotation.
3. **This week:** alert at 80%, or better, on the *predicted* time until full. Ask why the service writes 2 GB a day. Debug logging was probably left on.

And the lesson for the runbook: **never `rm` a log that is in use. Truncate it.**

**Where the model breaks.** `du` and `df` also disagree when a disk is mounted over a directory that already contained files, or with snapshots on Btrfs and ZFS. If `df -i` shows 100%, there is space but no inodes left. Millions of tiny files, often sessions or caches, are then the cause.

## Pitfalls

- **`chmod 777` to "fix" a permission error.** Find the right owner or group instead.
- **Running services as root.**
- **Editing files on the server by hand.** The next deployment overwrites them, or worse, does not.
- **Changing SSH or firewall settings without keeping a second session open.** You can lock yourself out.

## Interview questions

??? question "What does chmod 755 mean?"

    The owner can read, write and execute. The group and others can read and execute.

??? question "What is the difference between a hard link and a symbolic link?"

    A hard link is another name for the same inode. It survives the removal of the original name, but cannot cross file systems and normally cannot point to a directory. A symbolic link stores a path and breaks if the target disappears.

??? question "How do you find what is listening on port 8080?"

    `ss -tlnp 'sport = :8080'`, or `sudo lsof -i :8080`.

??? question "The disk is full, but du does not add up. Why?"

    Usually a deleted file that a process still has open. Find it with `lsof +L1`, then truncate it through `/proc` or restart the process.

??? question "How would you run a Python service so that it restarts after a crash and starts at boot?"

    A systemd unit with `Restart=on-failure`, its own user, and `systemctl enable --now`.

??? question "Memory looks almost full in free -h. Is that a problem?"

    Not by itself. Look at the *available* column, because the page cache can be reclaimed. Worry when available is low, swap is active or `dmesg` shows OOM kills.

!!! abstract "On the job"

    Working on servers over SSH, writing Dockerfiles, debugging CI runners and responding to incidents all assume this chapter.
