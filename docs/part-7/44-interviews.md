---
description: The interview pipeline, a method for coding problems, STAR stories, a CV that works, and the arithmetic of applying.
---

# 44. Technical Interviews and Problem Solving

Interviews measure how you think under mild pressure, not only what you know. Candidates who explain a clear process, test their work and use hints well beat candidates who silently produce a perfect answer.
{ .lead }

Core for **everyone looking for a job**
{ .meta }

## 44.1 The pipeline

| Stage | What is judged | How to prepare |
|---|---|---|
| CV and portfolio | Relevant skills, proof that you build things | One page with results, 2–3 strong projects |
| Online test | 2–3 coding problems against the clock | Patterns of [Chapter 5](../part-1/05-data-structures.md), timed practice |
| Recruiter call | Motivation, communication | "About me" in 60 seconds, why this company |
| Technical call | One problem and basic questions | Talk while coding |
| Main round | Coding, design or your field, behaviour | This book and mock interviews |
| Take-home task | A small realistic project | Clean code, tests, README, trade-offs |
| Offer | | Know usual salaries, negotiate politely |

## 44.2 A method for every problem

**UMPIRE:**

1. **Understand.** Repeat the problem. Ask about size, value ranges, duplicates, empty input, output.
2. **Match.** Which pattern does this look like?
3. **Plan.** The simple solution and its cost, then a better one. Get agreement *before* writing.
4. **Implement.** Clear names, small functions, explain decisions.
5. **Review.** Follow one small example line by line. Then the edge cases.
6. **Evaluate.** Time, memory, what could be improved.

### A complete example

> **Interviewer:** Given intervals such as `[1,3], [2,6], [8,10], [15,18]`, merge those that overlap.
>
> **You, understanding:** Are they sorted? Do `[1,4]` and `[4,5]` count as overlapping? Can the list be empty? *(Not sorted, yes, yes.)*
>
> **You, planning:** Comparing all pairs costs O(n²). If I sort by start, overlapping intervals become neighbours and one pass is enough: O(n log n). Shall I write that?

```python
def merge(intervals: list[list[int]]) -> list[list[int]]:
    merged: list[list[int]] = []
    for start, end in sorted(intervals):                 # a copy: input stays unchanged
        if merged and start <= merged[-1][1]:            # overlaps or touches
            merged[-1][1] = max(merged[-1][1], end)      # max: one may contain the other
        else:
            merged.append([start, end])
    return merged

for case in ([[8, 10], [1, 3], [15, 18], [2, 6]], [[1, 4], [4, 5]],
             [[1, 10], [2, 3]], [[5, 6]], []):
    print(case, "->", merge(case))
```

```text title="Output"
[[8, 10], [1, 3], [15, 18], [2, 6]] -> [[1, 6], [8, 10], [15, 18]]
[[1, 4], [4, 5]] -> [[1, 5]]
[[1, 10], [2, 3]] -> [[1, 10]]
[[5, 6]] -> [[5, 6]]
[] -> []
```

> **You, reviewing:** The cases cover unsorted, touching, contained, single and empty input. Sorting costs O(n log n), the output O(n).

??? abstract "Why is sorting by start enough?"

    After sorting, let $M$ be the last merged interval, and let the next one start at $s$.

    If $s$ is greater than the end of $M$, then every *later* interval starts at or after $s$, so none of them can touch $M$. It is finished and never needs another look. If $s$ is not greater, the two overlap, because $s$ is also at least the start of $M$. So each interval needs to be compared only with the last one. $\blacksquare$

    Being able to give this argument is what separates "I remember the solution" from "I understand it".

### When you are stuck

- Say what you have: "The simple solution works. The slow part is the repeated search."
- Try a smaller example by hand and watch what *you* do.
- Ask which data structure makes the slow step fast.
- Take hints openly. Using a hint well is a good sign, not a bad one.

## 44.3 Knowledge questions: answer in layers

For "What happens when you type a URL?" or "How does an index work?", give a 30-second summary first. Then offer depth: "I can go into DNS or into the TLS handshake. Which interests you more?" [Chapter 47](../part-8/47-readiness.md) has the questions to practise.

## 44.4 Rounds by role

| Role | Expect | Chapters |
|---|---|---|
| Backend | API design, SQL, transactions, caching, concurrency, design | 8, 11, 15–18, 40 |
| ML / AI | Bias and variance, metrics, leakage, training loop, ML systems | 3, 27–32 |
| DevOps, SRE | Linux and network faults, containers, CI/CD, incidents, SLOs | 7, 10, 20–25 |
| Security | Web flaws, cryptography, threat models, logs | 33–39 |
| Data | SQL windows, modelling, pipelines, statistics, A/B tests | 3, 15, 32 |

## 44.5 Behaviour: STAR

**Situation, Task, Action, Result.** Spend most of the time on *your* actions. End with a number and a lesson.

!!! example "A story that works"

    *Tell me about a difficult technical problem.*

    **S:** In our final-year project, a Bangla news classifier reached 92% in testing, but users reported obvious mistakes. **T:** I was responsible for the evaluation. **A:** I compared training and live texts and found near-identical articles in both the training and test data. I split again by source and date, ran all baselines with five seeds and added a step that removes duplicates. **R:** The honest score was 84%, which matched what users saw. With more data for the weak topics we reached 88%. I now design the split before I train anything.

The story is good *because* the number went down first. It shows judgement and honesty.

Prepare 6–8 stories: a hard problem, a failure, a disagreement, leading without authority, a deadline, learning something quickly, criticism you received, and a project you are proud of. Say "I" for what you did and "we" for what the team did.

## 44.6 CV and portfolio

| Weak | Strong |
|---|---|
| Worked on backend with Python | Built an order service with FastAPI and PostgreSQL. Cursor pagination cut p95 for large accounts from 2.1 s to 80 ms |
| Knowledge of machine learning | Trained a Bangla news classifier (macro-F1 0.84, 5 seeds) with splits by source, and published the dataset card |
| Good team player | Introduced code review in a team of four. Bugs found after release fell from 9 to 3 per month |

The pattern: **what you did, with what, with which measurable result**.

- One page. Every skill must survive a deep question.
- Two or three complete projects with tests, README and a demo beat ten tutorials ([Appendix B](../appendix/b-projects.md)).
- Never invent a number. If you did not measure, go back and measure. It is your project.

## 44.7 Your questions for them

How is work planned? What do the first three months look like for a graduate? How do code review and on-call work? What would success look like after six months? What is the team's hardest technical problem this year?

## 44.8 Eight weeks

| Week | Coding, 1 hour a day | Knowledge | Also |
|:-:|---|---|---|
| 1 | Arrays, hashing, two pointers | Complexity (4) | First CV |
| 2 | Sliding window, prefix sums, stacks | OS, concurrency (7–8) | Choose 2 projects |
| 3 | Binary search, linked lists | Networks (10) | Write STAR stories |
| 4 | Trees, BFS, DFS | Databases (15–16) | First mock interview |
| 5 | Graphs, topological sort, union–find | APIs, testing (17–18) | Improve READMEs |
| 6 | Heaps, intervals, greedy | Your field | 2 system designs |
| 7 | Dynamic programming | Security (33–36) | 2 mock interviews |
| 8 | Mixed, with a clock. Repeat what failed | Assessment (47) | Apply |

Repeat failed problems after 1, 3 and 7 days. Solving a problem again without help teaches more than reading three new solutions.

## 44.9 On the day

Sleep. Test camera, microphone and editor. Have water and paper ready. Think aloud. Test without being asked. If you do not know something, say so and reason: "I have not used Kafka. I would expect a log to keep order within each partition, because …" That earns more than bluffing.

## 44.10 Real problem: 60 applications and no offer

**Situation.** A graduate sent 60 applications in two months. Results: 3 first calls, 1 technical round, 0 offers. They conclude: "I am not good enough at algorithms", and plan two months of coding problems. Is this the right conclusion?

**Model.** Applying is a **funnel**. An offer needs success at each stage:

$$
P(\text{offer}) = P(\text{call}) \times P(\text{technical} \mid \text{call}) \times P(\text{main} \mid \text{technical}) \times P(\text{offer} \mid \text{main})
$$

With $n$ independent applications, $P(\text{at least one}) = 1 - (1 - P(\text{offer}))^n$.

**Analysis.** Compare the results with rough expectations (illustrative figures, since they differ by country and year):

| Stage | Theirs | A healthy funnel | |
|---|--:|--:|---|
| Application to call | 3 of 60 = 5% | 15% | **Weak** |
| Call to technical | 1 of 3 | 50% | Too few to say |
| Technical to main round | 0 of 1 | 40% | Too few to say |

The only stage with enough data is the first, and it is the CV that fails there, not algorithms. Now compare two ways to spend the next weeks:

```python
import math

def funnel(call, technical=0.5, main=0.4, offer=0.35):
    p = call * technical * main * offer
    for_80 = math.log(0.2) / math.log(1 - p)          # applications for an 80% chance
    return p, 1 - (1 - p) ** 60, for_80

for name, rates in (("today", dict(call=0.05)),
                    ("better at coding", dict(call=0.05, technical=0.6, main=0.6)),
                    ("better CV, targeted", dict(call=0.15)),
                    ("both", dict(call=0.15, technical=0.6, main=0.6))):
    p, chance, need = funnel(**rates)
    print(f"{name:20s} per application {p:.2%}, "
          f"after 60: {chance:.0%}, for an 80% chance: {need:,.0f}")
```

```text title="Output"
today                per application 0.35%, after 60: 19%, for an 80% chance: 459
better at coding     per application 0.63%, after 60: 32%, for an 80% chance: 255
better CV, targeted  per application 1.05%, after 60: 47%, for an 80% chance: 152
both                 per application 1.89%, after 60: 68%, for an 80% chance: 84
```

At today's rates, 60 applications without an offer is the **normal** result, with a probability of about 81%. It says little about the person. A better CV triples every later number, because each stage multiplies.

**Decision.**

1. **Repair the first stage first.** Two excellent projects, a CV with results, and a version for each *type* of job.
2. **Do not only send forms.** A recommendation from a former student or a contact from a meetup has a far higher rate of first calls than an anonymous form.
3. Continue with *some* coding daily, so that you are ready when calls come.
4. **Keep a table:** date, company, stage, result, CV version. After 40 applications you can see which version works.
5. Ask for feedback after each rejection, and write down each question you could not answer.

**Where the model breaks.** Applications are not independent. The same weak CV fails everywhere for the same reason, so more of the same does not help as much as the formula says. Three calls out of 60 is itself uncertain: the true rate may lie anywhere between about 1% and 14%. And a job is not a lottery ticket. Ten carefully chosen applications can be worth more than a hundred copies.

## Pitfalls

- **Silence while thinking.** Say what you are considering.
- **Code before the plan is agreed.**
- **Memorised solutions.** One small change exposes them.
- **Criticising a former team or teacher.**
- **Taking a rejection as a judgement of your worth.** Many good candidates are turned down for reasons they never learn.

## Interview questions

??? question "How do you approach a new coding problem?"

    Understand with questions and an example, name the pattern, give the simple solution, improve it, agree, write, test, state the cost.

??? question "Tell me about yourself in 60 seconds."

    Present, then one or two highlights with results, then why this role. Not your whole life in order.

??? question "Which technical decision would you make differently today?"

    A real one: what you knew then, what happened, what you learned, how you decide now.

??? question "What is your greatest weakness?"

    A real one that does not disqualify you, with what you do about it and evidence of progress.

??? question "You are stuck and ten minutes remain. What do you do?"

    Say where you are stuck, produce a correct simple solution, and describe the improvement you would make with its cost.

!!! abstract "On the job"

    This chapter turns everything else in the book into offers.
