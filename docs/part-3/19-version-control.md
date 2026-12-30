---
description: Git's data model, merge and rebase, pull requests that get reviewed, and finding one bad commit among a thousand.
---

# 19. Version Control and Collaborative Engineering

Git is a database of snapshots linked into a graph. Once you see commits as nodes and branches as movable labels, merges, rebases and "lost" work stop being frightening.
{ .lead }

Core for **every** role
{ .meta }

## 19.1 Git's data model

Git stores objects and names each one by the hash of its contents:

| Object | Contents |
|---|---|
| Blob | The contents of one file |
| Tree | A directory: names pointing to blobs and other trees |
| Commit | One tree, its parent commits, author, date and message |

```mermaid
%%{init: {'themeVariables': {'git0': '#257de0', 'git1': '#f47230', 'gitBranchLabel0': '#ffffff', 'gitBranchLabel1': '#ffffff'}}}%%
gitGraph
    commit id: "A"
    commit id: "B"
    branch feature
    commit id: "D"
    commit id: "E"
    checkout main
    commit id: "C"
```

Every commit points back to its parent. A **branch** is a small file holding one commit hash, which is why creating one is instant. `HEAD` says where you are now.

You can compute an object's name yourself. Git hashes a short header followed by the contents:

```python
import hashlib

def blob_id(content: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()

print(blob_id(b"hello\n"))      # same as: echo hello | git hash-object --stdin
print(blob_id(b"hello!\n"))
```

```text title="Output"
ce013625030ba8dba906f756967f9e9ca394464a
4effa19f4f75f846c3229b9dbdbad14eff362f32
```

Three useful things follow. Identical files are stored once. Changing any old file changes its hash, and therefore every later commit hash, so tampering is visible. And commits are never edited: `--amend` and `rebase` create **new** commits.

## 19.2 The three areas

```mermaid
flowchart TD
    W["Working directory"] -->|git add| I["Staging area"]
    I -->|git commit| R["Repository"]
    R -->|git push| O["Remote"]
    I -->|git restore --staged| W
    O -->|git fetch| R
```

The staging area lets you build a commit deliberately, even if your working directory contains two unrelated changes. `git add -p` stages one piece at a time and makes you review your own work.

## 19.3 Everyday commands

```bash
git switch -c feature/order-pagination      # new branch
git status && git diff                      # what changed?
git add -p                                  # stage piece by piece
git commit -m "feat(orders): add cursor pagination"
git fetch origin && git rebase origin/main  # replay your work on the latest main
git push -u origin feature/order-pagination
git log --oneline --graph --all             # see the graph
```

| Task | Command |
|---|---|
| Discard unstaged changes to a file | `git restore file.py` (cannot be undone) |
| Unstage a file | `git restore --staged file.py` |
| Fix the last commit, before pushing | `git commit --amend` |
| Undo a pushed commit | `git revert <sha>` adds a new, opposite commit |
| Move the branch back, keep the changes | `git reset --soft HEAD~1` |
| Throw away local commits and changes | `git reset --hard origin/main` (dangerous) |
| Put work aside | `git stash`, `git stash pop` |
| Recover "lost" commits | `git reflog`, then `git switch -c rescue <sha>` |
| Find who changed a line, and why | `git blame -L 40,60 file.py` |
| Copy one commit here | `git cherry-pick <sha>` |

`reflog` remembers where `HEAD` has been, normally for 90 days, or 30 for commits no branch can reach. Committed work is hard to lose. Work that was never committed is easy to lose, so commit often.

## 19.4 Merge and rebase

**Merge** joins two histories with a commit that has two parents:

```mermaid
%%{init: {'themeVariables': {'git0': '#257de0', 'git1': '#f47230', 'gitBranchLabel0': '#ffffff', 'gitBranchLabel1': '#ffffff'}}}%%
gitGraph
    commit id: "A"
    commit id: "B"
    branch feature
    commit id: "D"
    commit id: "E"
    checkout main
    commit id: "C"
    merge feature id: "M"
```

**Rebase** replays your commits on top of the new base. The history is a straight line, but `D'` and `E'` are *new* commits:

```mermaid
%%{init: {'themeVariables': {'git0': '#257de0', 'git1': '#f47230', 'gitBranchLabel0': '#ffffff', 'gitBranchLabel1': '#ffffff'}}}%%
gitGraph
    commit id: "A"
    commit id: "B"
    commit id: "C"
    branch feature
    commit id: "D'"
    commit id: "E'"
```

!!! warning "The golden rule"

    Never rebase commits that other people have already pulled. Rebase your own feature branch freely, then merge it through a pull request. If you must force-push your own branch, use `git push --force-with-lease`. It refuses if someone else has pushed in the meantime.

### Conflicts

```text
<<<<<<< HEAD
TIMEOUT_SECONDS = 30
=======
TIMEOUT_SECONDS = 10
>>>>>>> feature/faster-timeouts
```

Git uses a **three-way merge**: it compares both sides with their common ancestor. If only one side changed a line, that change wins. If both did, you decide, and the right answer may be neither. During a *rebase* the labels are the reverse of what you may expect: `HEAD` is the branch you are rebasing **onto**. Edit, remove the markers, run the tests, then `git add` and `git rebase --continue`.

A merge without conflicts can still be wrong. If one branch renames a function and another adds a new call to the old name, Git merges both happily and the program breaks. Only tests catch this.

## 19.5 Branching strategies

| Strategy | How | Best for |
|---|---|---|
| Trunk-based | Branches live hours to two days. Feature flags hide unfinished work | Continuous delivery |
| GitHub flow | Branch, pull request, review, merge, deploy | Most web teams |
| Git flow | `develop`, `release/*` and `hotfix/*` branches | Versioned releases, such as mobile apps |

!!! example "Worked example: why long branches hurt"

    Suppose two active branches have a 2% chance of touching the same lines for each day they both stay open. With $b$ branches there are $b(b-1)/2$ pairs. For 8 branches, that is 28 pairs:

    $$
    \begin{aligned}
    \text{open for 1 day:}\quad & 28 \times 0.02 \approx 0.6 \text{ conflicts expected} \\
    \text{open for 10 days:}\quad & 28 \times (1 - 0.98^{10}) \approx 5.1
    \end{aligned}
    $$

    The 2% is only an assumption. The shape is the point: conflicts grow with the *square* of the number of branches and with their age.

## 19.6 Commits and pull requests that reviewers love

**Conventional commits** follow `type(scope): summary`, with types such as `feat`, `fix`, `docs`, `refactor`, `test`, `perf` and `chore`. The body says **why**. The diff already shows what.

```text
fix(payments): make the charge endpoint idempotent

Clients retried after gateway timeouts and created duplicate charges.
Store the Idempotency-Key under a unique constraint and return the
original response on replay.

Closes #482
```

A good pull request description:

```markdown
## What
Adds cursor pagination to GET /v1/orders.

## Why
Offset pagination timed out for merchants with over 1M orders (#471).

## How
- Keyset query on (created_at, id) with a new composite index
- `next_cursor` in the response

## Testing
- Unit tests for cursor encoding
- Integration test with 50k rows (p95 18 ms)

## Risks and rollout
`offset` still works for 90 days and is logged as deprecated.
```

Keep pull requests small, below about 400 changed lines. Reviewers approve large ones without really reading them.

## 19.7 Code review

As a **reviewer**, check in this order: correctness, security, tests, design and readability, performance. Leave style to tools. Ask questions or make suggestions, and mark small points as "nit". Approve when the change makes the code better, not when it is perfect.

As an **author**, review your own diff first, answer every comment, and remember that the review is about the code and not about you.

## 19.8 Repository hygiene

- Put build output, virtual environments, `.env` files and large data in `.gitignore`.
- **Never commit secrets.** If you do, **rotate the secret at once**. Removing it from history is not enough, because clones, forks and automated scanners may already have it.
- Store large binaries and datasets in Git LFS, DVC or object storage.
- Protect `main`: require a review and a passing build.

```yaml title=".pre-commit-config.yaml"
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: ""        # run `pre-commit autoupdate` to fill in current versions
    hooks: [{id: ruff}, {id: ruff-format}]
  - repo: https://github.com/gitleaks/gitleaks
    rev: ""
    hooks: [{id: gitleaks}]
```

## 19.9 Real problem: one bad commit among a thousand

**Situation.** Checkout has become twice as slow since the last release. That release contained 1,000 commits from 30 people. Building and testing one version takes 6 minutes. Nobody admits to changing anything relevant.

**Model.** The commits are in order, and there is one point where "fast" becomes "slow". That is a sorted sequence of good, good, …, bad, bad, so use binary search from [Chapter 4](../part-1/04-complexity.md):

$$
\text{steps} = \lceil \log_2 1000 \rceil = 10
$$

**Analysis.** Testing every version costs up to $1000 \times 6$ minutes, which is 100 hours. Bisecting costs $10 \times 6 = 60$ minutes, and Git can do it unattended:

```bash
git bisect start
git bisect bad HEAD                  # slow
git bisect good v2.3.0               # fast
git bisect run ./check_speed.sh      # exit 0 = good, 1 = bad, 125 = cannot test
git bisect reset
```

*But performance tests are noisy.* Suppose the check has a 20% chance of calling a slow version fast. One wrong answer sends the search into the wrong half for good. About half the steps land on bad commits, so roughly 5 answers are at risk:

$$
P(\text{correct}) \approx 0.8^5 \approx 33\%
$$

Repeat the check three times at each step and call the version slow if *any* run is slow. A miss now needs three failures in a row, $0.2^3 = 0.8\%$:

$$
P(\text{correct}) \approx 0.992^5 \approx 96\%
\qquad \text{for 3 hours instead of 1}
$$

```python
import random

def bisect_commits(n, first_bad, miss, repeats):
    good, bad, steps = 0, n, 0               # commit 0 is good, commit n is bad
    while bad - good > 1:
        mid = (good + bad) // 2
        steps += 1
        slow = mid >= first_bad and any(random.random() > miss for _ in range(repeats))
        good, bad = (good, mid) if slow else (mid, bad)
    return bad == first_bad, steps

random.seed(1)
for repeats in (1, 3):
    runs = [bisect_commits(1000, random.randint(1, 1000), 0.2, repeats)
            for _ in range(20_000)]
    print(f"{repeats} run(s) per step: correct {sum(ok for ok, _ in runs) / len(runs):.0%}, "
          f"at most {max(s for _, s in runs)} steps")
```

```text title="Output"
1 run(s) per step: correct 35%, at most 10 steps
3 run(s) per step: correct 96%, at most 10 steps
```

The simulation is a little better than the estimate because it averages over all positions of the bad commit, and some need fewer risky answers.

**Decision.** Write a script that runs the slow path several times and compares with a threshold halfway between the fast and slow timings. Run `git bisect run` over lunch. Confirm the result by reverting that one commit on the current version. If the time recovers, you have both the cause and the fix.

**Where the model breaks.** Bisect assumes one switch from good to bad. If the problem appeared, was fixed and came back, or if two commits each add half of the slowdown, the answer can mislead. It also needs commits that build. A history of small, working commits is what makes this tool so powerful, and it is the best practical argument for the habits in section 19.6.

## Pitfalls

- **Commits called "fix" or "changes".** They make `blame` and `bisect` useless.
- **`git push --force` on a shared branch.**
- **`git add .` without looking**, which is how secrets and data files get committed.
- **Mixing a refactoring with a behaviour change.** Reviewers cannot see the change that matters.

## Interview questions

??? question "When would you use merge, and when rebase?"

    Rebase a private branch to keep it current with a clean history. Merge shared branches. Never rewrite history that others have pulled.

??? question "You pushed a commit that broke production. How do you undo it?"

    `git revert` it, deploy, and then fix the problem calmly in a new change. A reset would rewrite shared history.

??? question "You accidentally committed an API key. What now?"

    Rotate the key immediately and check its usage logs. Then clean the history and add a secret scanner. Cleaning alone is not enough.

??? question "What is git reflog for?"

    It records where `HEAD` and branches pointed, so you can recover commits after a bad reset, rebase or deleted branch.

??? question "How do you find the commit that introduced a regression?"

    `git bisect` with a test script. It is a binary search, so 1,000 commits need about 10 tests.

??? question "What is actually stored in a Git branch?"

    Only the hash of its latest commit. The history comes from following parent links.

!!! abstract "On the job"

    Many interviewers look at your GitHub history first. Clean commits and well-described pull requests are visible evidence of professional habits.
