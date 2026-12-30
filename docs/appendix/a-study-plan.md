---
description: A 24-week programme with a deliverable for every block.
---

# A. The 24-Week Study Programme

Plan 15–20 hours a week, about 420 hours in total. Every block ends with something you can show, committed to one repository called `handbook-labs`.
{ .lead }

| Share | Hours a week | For |
|:-:|:-:|---|
| 40% | 6–8 | Theory: read, close the book, explain it aloud |
| 40% | 6–8 | Labs and projects |
| 20% | 3–4 | Interview practice. From week 5, one coding problem a day |

## The programme

| Weeks | Subject | Chapters | What you can show at the end |
|:-:|---|:-:|---|
| 1–2 | Mathematics | 1–2 | Notebook with PCA and gradient descent from scratch, topological sort |
| 3–4 | Probability | 3 | A/B test script with p-value, interval and power |
| 5–6 | Algorithms | 4–5 | 60 solved problems over 15 patterns, LRU cache with tests |
| 7–8 | Computer, OS, concurrency, memory | 6–9 | Measurements: cache locality, threads against processes against asyncio |
| 9–10 | Networks, distributed systems | 10–11 | TCP echo server, consistent hashing, an essay on "what happens when you type a URL" |
| 11–12 | Languages, design | 12–14 | A script rebuilt as a clean service with ports and adapters |
| 13–14 | Databases | 15–16 | A schema with 20 queries, the lost update repaired in three ways |
| 15–16 | APIs, testing, Git, Linux | 17–21 | A FastAPI service with tests and a systemd unit |
| 17–18 | Containers, cloud, delivery | 22–25 | The same service in Docker, with CI, Terraform and metrics |
| 19–20 | Machine learning | 26–27 | A pipeline without leakage on real data, with baselines and a written evaluation |
| 21–22 | Deep learning, NLP, vision | 28–31 | XOR network in NumPy, a fine-tuned model, a small RAG system with a test set |
| 23 | Security | 33–39 | A security review and a STRIDE model of *your own* API |
| 24 | Design, research, review | 32, 40–47 | A design document, an incident review, your score in Chapter 47 |

One week for security is little. It is enough because security is already part of the weeks on APIs, Linux and cloud. If security is your goal, use week 22 for it as well and leave out vision or NLP.

## What builds on what

```mermaid
flowchart TD
    M["Mathematics<br/>1–3"] --> A["Algorithms<br/>4–5"] --> S["Systems<br/>6–11"] --> W["Software<br/>12–19"] --> I["Infrastructure<br/>20–25"]
    M --> L["AI and computing<br/>26–32"]
    S --> C["Security<br/>33–39"]
    W --> C
    I --> P["Design, interviews<br/>40–47"]
    L --> P
    C --> P
```

## If you have less time

| You have | Read first |
|---|---|
| 12 weeks, backend | 4, 5, 7, 8, 10, 11, 15–18, 22, 36, 40, 44, 47 |
| 12 weeks, ML | 1, 3, 4, 5, 15, 26–29, 32, 40, 42, 44, 47 |
| 12 weeks, DevOps or SRE | 7, 9, 10, 11, 20–25, 35, 39, 44, 46, 47 |
| 12 weeks, security | 7, 10, 17, 20, 23, 33–39, 44, 46, 47 |
| 2 weeks before interviews | 47 first, then the chapters where you scored below 2 |

## Staying with it

- **A fixed time each day** works better than "when I have time".
- **Repeat** after 1, 3, 7 and 21 days. Forgetting is normal. Planned repetition is the remedy.
- **Every second Sunday:** what is finished, what was hard, what will you leave out?
- **If you fall behind,** shorten the reading and never the project. Nobody can see what you have read.
- **Learn with one other person.** Explaining to them is the best test there is.
