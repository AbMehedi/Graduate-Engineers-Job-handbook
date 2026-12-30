---
description: The chapter layout, a six-stage study method, lab setup and a map from job roles to chapters.
---

# How to use this book

Frameworks change every few years. Processes, memory, networks, data structures, probability and threat models do not. This book teaches the second group well enough to reason about the first.
{ .lead }

## Who it is for

- Final-year students and graduates aiming for software, backend, ML, DevOps/SRE or security roles
- Self-taught developers who can build things but freeze on "why" questions
- Researchers moving into industry who need systems and engineering fluency

## Choose your track

You do not need every chapter at the same depth.

| Target role | Must master | Know well | Survey |
|---|---|---|---|
| Backend / software engineer | 4, 5, 8, 10, 12–19, 40 | 6, 7, 9, 11, 20–25, 36 | 26–32 |
| ML / AI engineer | 1, 3, 4, 5, 27–32 | 8, 15, 17, 18, 22, 25 | 33–39 |
| DevOps / SRE / cloud | 7–11, 20–25, 40 | 5, 15–17, 35, 38 | 26–32 |
| Security engineer | 7, 9, 10, 33–39 | 12, 15, 17, 20–23 | 26–32 |
| Research engineer | 1, 3, 27–32, 42 | 4, 5, 8, 18, 19 | 33–39 |

## How a chapter works

| Part | What it gives you | How to use it |
|---|---|---|
| Core concepts | The theory, stated precisely | Read, close the page and explain it again |
| Figures | The idea as a picture | Redraw it from memory |
| Worked examples | A concrete problem solved step by step | Try it before reading the solution |
| Derivations | Where a formula comes from | Optional on a first read. Click to open |
| Code | Short examples with real output | Type it, run it, then break it on purpose |
| Real problem | A realistic situation taken from model to decision | Write your own decision before reading the last part |
| Pitfalls | What beginners get wrong | Check your own projects for each one |
| Interview questions | What you will be asked | Answer aloud in under two minutes, then click to check |

## The six-stage study method

1. **Understand.** Read the theory and list the five to ten main ideas.
2. **Explain.** Teach it aloud or in writing without the book.
3. **Derive.** Work through the maths, trace the algorithm, predict the behaviour.
4. **Compare.** For every technique, name an alternative and the trade-off.
5. **Apply.** Connect it to a system you have built or will build.
6. **Evaluate.** Answer the interview questions cold, then check.

## Set up your lab

The code targets Python 3.11 or later on Linux. On Windows, use WSL2 or a virtual machine.

```bash
python3 -m venv ~/handbook-env
source ~/handbook-env/bin/activate
pip install numpy scipy scikit-learn fastapi httpx hypothesis pytest \
    cryptography pyjwt
```

That is enough for every example with an output block. The PyTorch examples in Chapters 28 and 30 also need `pip install torch torchvision`.

On Debian or Ubuntu, also install the system tools used in later chapters:

```bash
sudo apt install -y git sqlite3 docker.io strace htop net-tools dnsutils curl
```

Keep one Git repository, `handbook-labs/`, with a folder per chapter. By the end it is also a portfolio that shows you did the work.
