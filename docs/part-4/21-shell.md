---
description: Pipes, redirection, text tools, signals and safe scripts, with a traffic spike investigated in five commands.
---

# 21. Shell and Process Management

The shell is a language for combining small tools through pipes. Fluency turns an hour of reading logs into one line.
{ .lead }

Core for **DevOps / SRE**, daily use for **backend** engineers
{ .meta }

## 21.1 How the shell runs a command

```bash
grep ERROR app.log | sort | uniq -c > counts.txt
```

1. **Parse** the line. Expand variables (`$HOME`), wildcards (`*.log`) and command substitutions (`$(date)`).
2. **Plumb**: create two pipes and open `counts.txt` for writing.
3. **Fork** three children and connect their inputs and outputs.
4. Each child **execs** its program.
5. The shell **waits**. `$?` holds the exit status of the last command.

<figure markdown="span">
![The file app.log goes to grep, which picks lines, then through pipes to sort and uniq -c, and the result is written to counts.txt](../assets/figures/ch21-pipe.svg)
<figcaption>Each program does one small job and passes its output on.</figcaption>
</figure>

All three run **at the same time**. A pipe holds a small buffer (64 KB on Linux), so a fast producer waits for a slow consumer. That is why `grep` on a 100 GB file needs almost no memory. (`sort` must see everything before it prints, and spills to temporary files.)

The shell expands wildcards *before* the program starts. `rm *.log` never sees an asterisk, only a list of names. The redirection `> file` is also set up first, so `sort data > data` empties the file before `sort` reads it.

## 21.2 Streams and redirection

| Syntax | Meaning |
|---|---|
| `cmd > out.txt` | Output to a file, overwriting it |
| `cmd >> out.txt` | Append |
| `cmd 2> err.txt` | Errors to a file |
| `cmd > all.log 2>&1` | Both to the same file |
| `cmd < in.txt` | Input from a file |
| `cmd > /dev/null 2>&1` | Discard everything |
| `diff <(cmd1) <(cmd2)` | Treat the output of a command as a file |

To write to a file *and* keep piping, use `tee`.

**Order matters.** `2>&1` means "send errors to where output goes *right now*". In `cmd 2>&1 > all.log`, output still went to the terminal at that moment, so errors stay on the screen.

## 21.3 The text toolkit

| Tool | Job | Example |
|---|---|---|
| `grep` | Keep matching lines | `grep -n ERROR app.log` |
| `cut` | Pick columns | `cut -d, -f2 users.csv` |
| `awk` | Work with columns | `awk '{print $9}' access.log` |
| `sed` | Edit a stream | `sed 's/DEBUG/INFO/g' config.ini` |
| `sort`, `uniq -c` | Sort, count neighbours that are equal | `sort names.txt` then `uniq -c` |
| `head`, `tail -f` | Start, follow the end | `tail -f app.log` |
| `wc -l` | Count lines | `wc -l *.py` |
| `find` | Locate files | `find . -name "*.py" -mtime -1` |
| `xargs` | Turn input into arguments | see below |
| `jq` | Query JSON | `jq '.items[].name' resp.json` |

`uniq` compares only **neighbouring** lines, so you almost always need `sort` first. The pattern `sort | uniq -c | sort -rn | head` answers "which are the most common?" for anything.

File names may contain spaces. Separate them with null bytes, or let `find` do the work:

```bash
find . -name "*.pyc" -print0 | xargs -0 rm --
find . -name "*.pyc" -delete                       # simpler
```

Slow endpoints from JSON logs:

```bash
jq -r 'select(.duration_ms > 1000) | "\(.duration_ms) \(.path)"' app.jsonl | sort -rn | head
```

## 21.4 Processes and signals

```bash
ps aux --sort=-%mem | head        # largest memory users
ps -ef --forest                   # process tree
pgrep -af uvicorn                 # find by name
kill 4321                         # SIGTERM: please stop
kill -KILL 4321                   # cannot be caught: last resort
```

| Signal | Number | Default | Meaning |
|---|:-:|---|---|
| `SIGHUP` | 1 | Terminate | Terminal closed. Many daemons reload their config |
| `SIGINT` | 2 | Terminate | Ctrl+C |
| `SIGKILL` | 9 | Terminate, uncatchable | No cleanup possible |
| `SIGSEGV` | 11 | Core dump | Invalid memory access |
| `SIGTERM` | 15 | Terminate | Shut down cleanly |
| `SIGCHLD` | 17 | Ignored | A child has exited |
| `SIGCONT`, `SIGSTOP` | 18, 19 | Resume, pause | Ctrl+Z sends the catchable `SIGTSTP` |

| Exit code | Meaning |
|---|---|
| 0 | Success |
| 1–125 | Failure defined by the program |
| 126, 127 | Found but not executable, command not found |
| $128 + n$ | Killed by signal $n$: 137 is `SIGKILL`, 143 is `SIGTERM` |

[Section 7.7](../part-2/07-operating-systems.md) shows how to handle `SIGTERM` in Python so that a service finishes its work before it stops.

## 21.5 Long-running and scheduled work

```bash
long_task &                       # run in the background
jobs; fg %1                       # list, bring back. Ctrl+Z then bg to resume
tmux new -s train                 # a session that survives logout
tmux attach -t train              # come back to it (detach with Ctrl+b d)
```

Use systemd for anything that must run reliably, not `nohup`. For schedules, use a systemd timer or cron:

```text
# min hour day month weekday   command
  30  2    *   *     *         /opt/backup/run.sh >> /var/log/backup.log 2>&1
  */5 *    *   *     *         flock -n /tmp/health.lock /opt/health/check.sh
```

Three cron traps: it has a minimal `PATH`, a `%` in the command must be written `\%`, and a job that takes longer than its interval starts a second copy. `flock -n` prevents the last one.

## 21.6 Safe scripts

```bash title="backup.sh"
#!/usr/bin/env bash
set -euo pipefail

readonly BACKUP_DIR="${BACKUP_DIR:-/var/backups/db}"
readonly KEEP_DAYS="${KEEP_DAYS:-7}"

log() { printf '%s %s\n' "$(date -Is)" "$*" >&2; }

tmpfile=""
trap 'rm -f -- "$tmpfile"' EXIT              # runs on success and on failure

main() {
  local db="${1:?usage: backup.sh <database>}"
  mkdir -p -- "$BACKUP_DIR"
  tmpfile="$(mktemp -- "$BACKUP_DIR/.partial.XXXXXX")"
  log "dumping $db"
  pg_dump -- "$db" | gzip > "$tmpfile"
  gzip -t -- "$tmpfile"                      # is the archive readable?
  mv -- "$tmpfile" "$BACKUP_DIR/${db}_$(date +%F).sql.gz"
  find "$BACKUP_DIR" -name "${db}_*.sql.gz" -mtime +"$KEEP_DAYS" -delete
  log "done"
}

main "$@"
```

Two details are deliberate. The temporary file is created **in the destination directory**, because `mv` is atomic only within one file system. So a half-written backup never has a real backup's name. And old backups are deleted only **after** the new one succeeds.

| Setting | Effect | Without it |
|---|---|---|
| `set -e` | Stop at the first failed command | The script carries on after an error |
| `set -u` | An unset variable is an error | A typo becomes an empty string |
| `set -o pipefail` | A pipeline fails if any stage fails | `pg_dump` fails, `gzip` succeeds, and you keep an empty backup |

`set -e` has gaps. It does not act inside an `if` condition or on the left of `&&` and `||`. Also, `grep` returns 1 when it finds nothing, which can stop a script that is working correctly.

!!! warning "Quoting does not protect you from an empty variable"

    `rm -rf "$dir"/` looks careful. If `dir` is empty, it becomes `rm -rf /`. GNU `rm` refuses that exact command, but not `rm -rf "$dir"/*`. Make the shell stop instead:

    ```bash
    rm -rf -- "${dir:?dir is not set}"/*
    ```

    `${var:?message}` aborts when the variable is unset **or** empty. `set -u` catches only the unset case.

Other rules: quote every variable, pass arguments on with `"$@"`, use `[[ … ]]` in bash, and run `shellcheck` in CI. When a script passes about 100 lines or needs real data structures, rewrite it in Python.

## 21.7 Real problem: who is hammering the site?

**Situation.** At 10:20 the shop slows down and errors rise. You have SSH access and an nginx access log, and no dashboard. You need to know what is happening within a few minutes.

**Model.** Every line of the log is a row: *who, when, what, result*. An investigation is a series of "group by, count, sort". Ask in the order that removes the most possibilities:

1. **When** did it start?
2. **What** is failing?
3. **Who** is asking for it?
4. Is it **one cause or many**?

**Analysis.** The commands below use the default nginx format, where field 1 is the address, 4 the time, 7 the path and 9 the status.

```text
203.0.113.77 - - [15/Oct/2026:10:20:03 +0600] "GET /search?q=a&page=412 HTTP/1.1" 504 0
```

*When?* Requests and errors per minute:

```bash
awk '{ m = substr($4, 14, 5); n[m]++; if ($9 >= 500) bad[m]++ }
     END { for (m in n) print m, n[m], bad[m] + 0 }' access.log | sort
```

```text title="Output"
10:14 120 0
10:15 126 0
10:16 123 0
10:17 125 0
10:18 417 0
10:19 404 191
10:20 420 188
10:21 408 175
10:22 403 207
10:23 419 198
```

Traffic jumps between 10:17 and 10:18, and errors follow. So the errors are probably a *result* of the extra load.

*What?* Failing paths, ignoring the query string:

```bash
awk '$9 >= 500 { split($7, p, "?"); print p[1] }' access.log | sort | uniq -c | sort -rn | head -3
```

```text title="Output"
    949 /search
      3 /
      2 /checkout
```

*Who?* The busiest addresses since 10:18:

```bash
awk 'substr($4, 14, 5) >= "10:18" { print $1 }' access.log | sort | uniq -c | sort -rn | head -4
```

```text title="Output"
   1740 203.0.113.77
     17 198.51.100.81
     16 198.51.100.58
     16 198.51.100.12
```

*One or many?* The first address stands out. What exactly does it do?

```bash
grep '^203\.0\.113\.77 ' access.log | awk '{ print $7 }' | head -3
```

```text title="Output"
/search?q=a&page=381
/search?q=a&page=382
/search?q=a&page=383
```

One client is walking through every page of the search results. Pages this deep are slow because of the offset problem in [section 17.7](../part-3/17-api-design.md#177-real-problem-the-export-that-never-finishes). Its share of the load is larger than its share of requests.

**Decision.**

1. **Now:** rate-limit that address, or block it if it ignores the limit. Watch the same per-minute command to confirm that errors fall.
2. **Today:** add a rate limit per client to `/search`, and cap the page number.
3. **Afterwards:** build a dashboard for these three questions, so that nobody has to do this by hand again.

Check before blocking. The address may belong to a partner, a monitoring service or an office where hundreds of customers share one IP. The user agent and a reverse DNS lookup help.

**Where the model breaks.** Behind a load balancer, field 1 is the balancer's own address. Log the forwarded client address, and trust that header only from your own proxy. A distributed attack has no single busy address, so group by path, user agent or network instead. And a request that never finished may not be in the log at all.

## Pitfalls

- **Parsing the output of `ls`.** Use `find` or wildcards.
- **`cat file | grep x`** when `grep x file` does the same.
- **Testing a destructive command directly.** Replace `rm` with `echo rm` first, or `-delete` with `-print`.
- **Secrets on the command line.** Other users can see them in `ps`, and the shell saves them in its history.

## Interview questions

??? question "What happens when you run cmd1 | cmd2?"

    The shell creates a pipe and forks two children. The first has its output connected to the pipe, the second its input. Both then exec their programs and run at the same time.

??? question "What is the difference between SIGTERM and SIGKILL?"

    A process can catch `SIGTERM` and clean up. `SIGKILL` cannot be caught, blocked or ignored.

??? question "A container exits with code 137. What happened?"

    $137 - 128 = 9$: `SIGKILL`. Usually the memory limit was exceeded, or it did not stop within the grace period.

??? question "Write a one-liner for the five most common error messages in a log."

    `grep ERROR app.log | sort | uniq -c | sort -rn | head -5`. If each line begins with a timestamp, remove it first (for example with `cut`), or every line will be unique.

??? question "What does set -euo pipefail do?"

    Stops on errors, treats unset variables as errors, and makes a pipeline fail if any stage fails. Mention its gaps, such as commands inside `if`.

??? question "Why might a script work by hand and fail in cron?"

    Cron has a different `PATH`, environment, working directory and user, and no terminal.

!!! abstract "On the job"

    Log investigation during incidents, CI scripts, Dockerfile `RUN` lines and scheduled jobs all use this chapter.
