---
description: Agents, search, game playing, reasoning and planning, and why a ten-step AI agent fails more often than you expect.
---

# 26. Foundations of Artificial Intelligence

AI studies agents that perceive, decide and act to reach goals. Statistical learning dominates today, but search, knowledge representation and planning remain the backbone of route planners, game engines, schedulers and LLM agents.
{ .lead }

Core for **ML / AI** engineers
{ .meta }

## 26.1 The agent view

```mermaid
flowchart LR
    E["Environment"] -->|"percepts: text, sensors, tool results"| A["Agent<br/>state, goal, decision rule"]
    A -->|"actions: moves, answers, tool calls"| E
```

How hard the problem is depends on the environment:

| Property | Easier | Harder | Example of hard |
|---|---|---|---|
| Observability | Everything visible | Partly hidden | Poker, driving |
| Determinism | Same action, same result | Random results | Trading |
| Episodes | Decisions are separate | Earlier choices matter later | Chess, dialogue |
| Dynamics | Waits for you | Changes while you think | Traffic |
| Space | Discrete | Continuous | Robotics |
| Agents | One | Several, perhaps hostile | Markets, games |

## 26.2 Two traditions

| | Symbolic AI | Statistical AI |
|---|---|---|
| Knowledge | Written by hand: rules, logic | Learned from data as numbers |
| Strengths | Precise, explainable, checkable | Handles noise, images, language, scale |
| Weaknesses | Brittle, and rules are slow to collect | Needs data and compute, hard to explain, can be confidently wrong |
| Examples | Rule engines, solvers, planners | Neural networks, LLMs, boosted trees |

Many modern systems combine them. A model **proposes**, and a symbolic tool (a calculator, SQL engine, type checker or solver) **verifies or executes**. This works because checking an answer is often far easier than finding it, as [Chapter 4](../part-1/04-complexity.md) showed.

## 26.3 Search

A search problem has a start state, actions, a goal test and a cost for each step.

| Algorithm | Expands next | Finds the best path? | Memory | Use when |
|---|---|:-:|---|---|
| Breadth-first | Oldest node | Yes, if all steps cost the same | $O(b^d)$ | Shallow goals |
| Depth-first | Newest node | No | $O(bm)$ | Memory is tight |
| Iterative deepening | Depth-first with growing limits | Yes, if all steps cost the same | $O(bd)$ | Depth unknown |
| Uniform cost (Dijkstra) | Smallest cost so far, $g$ | Yes | Large | Weighted, no estimate available |
| Greedy best-first | Smallest estimate to go, $h$ | No | Varies | Fast, approximate |
| **A\*** | Smallest $f = g + h$ | Yes, if $h$ never overestimates | Varies | A good estimate exists |

Here $b$ is the number of choices per step, $d$ the depth of the nearest goal and $m$ the maximum depth.

??? abstract "Why is repeating the work in iterative deepening acceptable?"

    It searches to depth 1, then 2, then 3, and starts again each time. But most nodes of a tree are on the deepest level. With $b = 10$ and $d = 5$, breadth-first visits 111,110 nodes below the root and iterative deepening visits 123,450. That is only 11% more, in exchange for memory proportional to $d$, not to $10^d$.

### A\* and admissible heuristics

$$
f(n) = \underbrace{g(n)}_{\text{cost so far}} + \underbrace{h(n)}_{\text{estimated cost to go}}
$$

A heuristic is **admissible** if it never overestimates. Then A\* finds an optimal path.

??? abstract "Proof"

    Let the best path cost $C^*$. Suppose A\* were about to return a worse goal $G$ with $g(G) > C^*$. At a goal $h = 0$, so $f(G) = g(G) > C^*$. Some node $n$ on the best path is still waiting in the queue, with the correct $g(n)$. Because $h$ does not overestimate, $f(n) = g(n) + h(n) \le C^*$. So $f(n) < f(G)$, and A\* would have taken $n$ first. Contradiction.

```python
import heapq

def search(grid, start, goal, h):
    rows, cols = len(grid), len(grid[0])
    queue, g, parent, expanded = [(h(start), 0, start)], {start: 0}, {start: None}, 0
    while queue:
        _, cost, node = heapq.heappop(queue)
        if cost > g[node]:
            continue                                # an old entry, already improved
        expanded += 1
        if node == goal:
            path = []
            while node is not None:
                path.append(node); node = parent[node]
            return path[::-1], expanded
        r, c = node
        for nxt in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
            if 0 <= nxt[0] < rows and 0 <= nxt[1] < cols and grid[nxt[0]][nxt[1]] != "#":
                if cost + 1 < g.get(nxt, float("inf")):
                    g[nxt], parent[nxt] = cost + 1, node
                    heapq.heappush(queue, (cost + 1 + h(nxt), cost + 1, nxt))
    return None, expanded

grid = ["....#...", ".##.#.#.", "....#.#.", ".#....#.", "...##..."]
goal = (0, 7)
manhattan = lambda p: abs(p[0] - goal[0]) + abs(p[1] - goal[1])
path, _ = search(grid, (0, 0), goal, manhattan)
print(len(path) - 1, "steps")

field = ["." * 60] * 60                             # a large open area
goal = (30, 59)
for name, h in (("Dijkstra, h = 0", lambda p: 0), ("A*, Manhattan", manhattan)):
    path, n = search(field, (30, 20), goal, h)
    print(f"{name:16s} {len(path) - 1} steps, {n:5,} nodes expanded")
```

```text title="Output"
13 steps
Dijkstra, h = 0  39 steps, 2,539 nodes expanded
A*, Manhattan    39 steps,    40 nodes expanded
```

Both find a shortest path. The heuristic only tells A\* where *not* to look. Knowledge about the problem replaces computation, an idea that returns throughout AI.

## 26.4 Playing against an opponent

In two-player zero-sum games, **minimax** picks the move with the best result, assuming the opponent also plays perfectly. **Alpha-beta pruning** skips branches that cannot change the decision:

```python
from math import inf

def minimax(node, alpha=-inf, beta=inf, maximise=True):
    if isinstance(node, int):
        seen.append(node)
        return node
    best = -inf if maximise else inf
    for child in node:
        value = minimax(child, alpha, beta, not maximise)
        if maximise: best = max(best, value); alpha = max(alpha, best)
        else:        best = min(best, value); beta = min(beta, best)
        if beta <= alpha:
            break                       # the opponent would never allow this
    return best

seen = []
tree = [[3, 12, 8], [2, 4, 6], [14, 5, 2]]     # three moves, three replies each
print("value:", minimax(tree), " leaves examined:", seen)
```

```text title="Output"
value: 3  leaves examined: [3, 12, 8, 2, 14, 5, 2]
```

In the second branch, the first reply is worth 2. We already have a move worth 3, so the 4 and the 6 do not matter. With good move ordering, pruning reduces about $b^d$ positions to $b^{d/2}$, so the search can go **twice as deep** in the same time. AlphaGo and its successors replaced the hand-written evaluation with neural networks and used Monte Carlo tree search.

## 26.5 Knowledge and reasoning

- **Logic**: facts and rules, with conclusions derived automatically.
- **Knowledge graphs**: facts as triples, such as (Dhaka, capital of, Bangladesh). Used in search engines and retrieval systems.
- **Rule engines**: decisions that must be auditable, such as eligibility or fraud rules.
- **Constraint satisfaction**: variables, possible values and restrictions. Used for timetables, Sudoku and resource allocation.
- **Probabilistic models**: Bayesian networks and hidden Markov models, for reasoning under uncertainty.

## 26.6 Planning and decisions

A **Markov decision process** describes decisions with uncertain results: states, actions, transition probabilities, rewards and a discount $\gamma$ for later rewards. The best achievable value of a state satisfies the **Bellman equation**:

$$
V^*(s) = \max_a \sum_{s'} P(s' \mid s, a)\,\bigl[R(s, a, s') + \gamma V^*(s')\bigr]
$$

In words: the value of now is the best action's reward plus the discounted value of where it leads. When $P$ and $R$ are unknown, an agent can learn from experience, which is **reinforcement learning** ([Chapter 27](27-machine-learning.md#2710-reinforcement-learning)).

!!! example "Worked example: repair now or wait?"

    A machine earns 10 a day while it runs. Each day it breaks with probability 0.2 if not maintained, and a breakdown costs 60. Maintenance costs 5 a day and lowers the probability to 0.02. Compare one day:

    $$
    \begin{aligned}
    \text{wait:}\quad & 10 - 0.2 \times 60 = -2 \\
    \text{maintain:}\quad & 10 - 5 - 0.02 \times 60 = 3.8
    \end{aligned}
    $$

    Maintaining wins although it costs money every day.

## 26.7 LLM agents through this lens

An LLM agent is the classic loop: **perceive** (prompt and tool results), **decide** (the model writes a plan or a tool call), **act** (run the tool), update the state and repeat until the goal test passes. The old lessons still apply. It needs a clear goal test, a limit on steps, awareness of cost, checks on its actions, and hard limits on what it may do.

## 26.8 Real problem: the agent that works in the demo

**Situation.** Your team built an agent that handles refund emails. It reads the message, finds the order, checks the policy, calculates the amount, updates the system and replies: 10 steps in all. In the demo it worked. In a trial with 200 real emails it completes only 60%. The proposal is to wait for a better model.

**Model.** If each step succeeds with probability $p$ independently, and one error spoils the task, then

$$
P(\text{task}) = p^n
$$

**Analysis.** A 60% success rate over 10 steps means

$$
p = 0.60^{1/10} \approx 0.95
$$

Each step is already 95% reliable. Small errors compound:

<figure markdown="span">
![Task success against number of steps. At 99 percent per step it falls to 82 percent after 20 steps, at 95 percent to 36 percent, and at 90 percent to 12 percent](../assets/figures/ch26-agent.svg)
<figcaption>Chance of finishing the whole task. Reliability per step matters far more than it seems to.</figcaption>
</figure>

What are the options? Suppose a check can detect a bad step with probability $d$, after which the step is tried once more. A step now succeeds if it works the first time, or if it fails, is caught and then works:

$$
p' = p + (1 - p)\, d\, p
$$

```python
def task(p, steps, detect=0.0):
    step = p + (1 - p) * detect * p
    return step ** steps

print(f"today                        {task(0.95, 10):.0%}")
print(f"better model, 97% per step   {task(0.97, 10):.0%}")
print(f"verify steps, catch 80%      {task(0.95, 10, detect=0.8):.0%}")
print(f"only 4 steps use the model   {task(0.95, 4):.0%}")
print(f"4 model steps and verifying  {task(0.95, 4, detect=0.8):.0%}")
```

```text title="Output"
today                        60%
better model, 97% per step   74%
verify steps, catch 80%      89%
only 4 steps use the model   81%
4 model steps and verifying  95%
```

**Decision.**

1. **Remove steps from the model.** Looking up an order and calculating an amount are ordinary code. Leave the model only what needs language: understanding the email, choosing the policy category and writing the reply.
2. **Verify what remains.** Does the order belong to this sender? Is the amount at most what was paid? These checks are cheap, exact and written in plain code.
3. **Limit the damage.** Refunds above a set amount go to a person. The agent's credentials should not *allow* more than that, whatever a customer's email tells it to do.
4. **Measure every step separately** on the 200 emails, so that you improve the weakest one.

Waiting for a better model gives 74%. Redesigning gives 95%, using today's model.

**Where the model breaks.** Errors are not independent: a confusing email causes trouble at several steps. A verifier made from the same model shares its blind spots, which is another reason to prefer checks in code. Also, not all failures are equal. A task that stops and asks for help is far better than one that confidently refunds the wrong customer, so count the two separately.

## Pitfalls

- **Using a heuristic that overestimates** and still claiming the path is optimal.
- **Applying machine learning where a rule or a solver would be exact.**
- **Agents without a step limit, a spending limit or a goal test.**
- **Judging a system by a demo** instead of a fixed set of realistic cases.

## Interview questions

??? question "What are the strengths of symbolic and statistical AI?"

    Symbolic methods are exact, explainable and need little data. Statistical methods handle noise and perception and scale with data. Combining them lets a model propose and a tool verify.

??? question "When is A* optimal?"

    When the heuristic never overestimates the remaining cost. If it is also *consistent* ($h(n) \le \text{cost}(n, n') + h(n')$), no node has to be expanded twice.

??? question "Compare BFS, DFS and iterative deepening."

    BFS finds the shallowest goal but stores a whole level. DFS uses little memory but may miss the best goal or never end. Iterative deepening combines the memory of DFS with the guarantee of BFS, for a small amount of repeated work.

??? question "What does alpha-beta pruning do?"

    It skips branches that cannot affect the minimax decision. The result is the same, and with good ordering the search can go about twice as deep.

??? question "What is a Markov decision process?"

    States, actions, transition probabilities, rewards and a discount factor, where the next state depends only on the current state and action. Its solution is a policy: which action to take in each state.

??? question "How would you make an LLM agent more reliable?"

    Fewer model steps, checks in code after each one, limited retries, restricted permissions, a person for high-risk actions, and evaluation per step.

!!! abstract "On the job"

    Routing and logistics, scheduling, games and LLM agent design all draw on these ideas.
