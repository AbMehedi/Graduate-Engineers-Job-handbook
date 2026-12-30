---
description: Design principles, architectural styles and the patterns worth knowing, with the cost of microservices worked out.
---

# 14. Software Architecture and Design Patterns

Architecture is the set of decisions that are expensive to change later: how a system is divided, how the parts talk and where the data lives. Good architecture keeps those decisions few, explicit and reversible.
{ .lead }

Core for **backend** engineers
{ .meta }

## 14.1 Design principles

### Coupling and cohesion

Two ideas sit underneath all the others:

- **Coupling** is how much one part must know about another. Low is better.
- **Cohesion** is how closely the contents of one part belong together. High is better.

A practical test: *when a requirement changes, how many places must I edit?* If one feature always touches five modules, the boundaries are in the wrong place.

### SOLID

| Letter | Principle | One-line test | Warning sign |
|:-:|---|---|---|
| S | Single responsibility | One reason to change | `UserService` also sends email and builds PDFs |
| O | Open/closed | Add behaviour by adding code | A growing `if`/`elif` on a type field |
| L | Liskov substitution | A subtype works wherever its parent does | `Square(Rectangle)` breaks `set_width` |
| I | Interface segregation | Clients see only what they use | A 30-method `Repository` interface |
| D | Dependency inversion | Depend on abstractions, passed in from outside | `OrderService` opens its own database connection |

**Open/closed and dependency inversion** together:

```python
from typing import Protocol

class Channel(Protocol):
    def send(self, msg: str) -> None: ...

class Email:
    def send(self, msg): print("email:", msg)

class Sms:
    def send(self, msg): print("sms:", msg)

class AlertService:
    def __init__(self, channels: list[Channel]):     # passed in, not created here
        self.channels = channels

    def alert(self, msg: str) -> None:
        for c in self.channels:
            c.send(msg)

AlertService([Email(), Sms()]).alert("CPU at 95%")
```

```text title="Output"
email: CPU at 95%
sms: CPU at 95%
```

A Slack channel is now a new class. `AlertService` does not change, and a test can pass in a fake.

**Liskov** is the one people find hardest. A subtype may accept *more* and promise *more*, never less:

```python
class Rectangle:
    def __init__(self, w, h): self.w, self.h = w, h
    def set_width(self, w): self.w = w
    def area(self): return self.w * self.h

class Square(Rectangle):
    def __init__(self, side): super().__init__(side, side)
    def set_width(self, w): self.w = self.h = w      # keeps it square...

def widen(r: Rectangle):
    height = r.h
    r.set_width(10)
    return r.area() == 10 * height                   # true for any rectangle

print(widen(Rectangle(2, 5)), widen(Square(5)))
```

```text title="Output"
True False
```

A square *is* a rectangle in mathematics, but a *mutable* `Square` is not a usable `Rectangle`. Making both immutable removes the problem.

### Other useful rules

- **DRY**: one source of truth for each piece of *knowledge*. Two functions that look alike but change for different reasons are not duplication. A wrong abstraction costs more than a little repetition.
- **KISS** and **YAGNI**: build for today's needs, not for imagined ones.
- **Law of Demeter**: avoid `order.customer.address.city.name`. It ties you to four classes.

## 14.2 Architectural styles

| Style | Shape | Strengths | Weaknesses | Good fit |
|---|---|---|---|---|
| Monolith | One deployable | Simple to build, test and deploy | Ownership blurs in large teams | New products |
| Modular monolith | One deployable, strict inner modules | The same simplicity with clear boundaries | Needs discipline | **The sensible default** |
| Layered | Presentation → business → data | Familiar | One change cuts through every layer | CRUD applications |
| Hexagonal | Domain core with adapters around it | Testable, replaceable infrastructure | More files and indirection | Complex business rules |
| Microservices | Many small deployables | Independent releases and scaling | Network failures, distributed data, operations cost | Many teams |
| Event-driven | Producers emit, consumers react | Decoupled, absorbs bursts | Hard to trace, eventual consistency | Integrations, workflows |
| Serverless | Functions run on demand | No servers, scales to zero | Cold starts, lock-in | Spiky or glue work |

In **hexagonal** architecture, every dependency points inward. The core defines *ports* (interfaces) and the outside supplies *adapters*:

```mermaid
flowchart LR
    A["REST API"] --> P["Use cases"]
    B["Command line"] --> P
    C["Queue consumer"] --> P
    subgraph core [Application core]
        P --> D["Domain rules"]
        P --> R["Port: OrderRepo"]
        P --> G["Port: PaymentGateway"]
    end
    X["PostgreSQL adapter"] -.->|implements| R
    F["In-memory fake for tests"] -.->|implements| R
    Y["Payment provider adapter"] -.->|implements| G
```

**Conway's law** explains much of what you see in real companies: systems come to resemble the communication structure of the organisations that build them. Three teams asked to write a compiler will produce a three-pass compiler. Changing the architecture without changing the teams rarely works.

## 14.3 Patterns that matter in practice

| Pattern | Problem it solves | Where you have met it |
|---|---|---|
| Factory | Create objects without naming the class | `logging.getLogger`, storage backend from config |
| Builder | Assemble a complex object in steps | SQLAlchemy queries |
| Singleton | Exactly one instance | A Python module already is one. Prefer passing it in |
| Adapter | Make an unsuitable interface fit | Wrapping an SMS provider behind your `Channel` |
| Decorator | Add behaviour, same interface | `@retry`, `@cache`, middleware |
| Facade | A simple front for a complex subsystem | `requests` over `urllib3` |
| Proxy | Control access | Lazy ORM relationships |
| Strategy | Swap algorithms at run time | Pricing rules, retry policies |
| Observer, pub/sub | Notify many listeners | Django signals, Kafka |
| Command | Turn a request into an object | Undo, task queues |
| Repository | Hide storage behind a collection | `users.get(id)` |
| Unit of work | Commit a set of changes together | SQLAlchemy `Session` |

**Strategy with a factory.** In Python, a strategy is often just a function:

```python
PRICING = {
    "regular": lambda total: total,
    "eid": lambda total: total * 75 // 100,
    "bulk": lambda total: total - 500 if total > 10_000 else total,
}

def pricing(name: str):
    try:
        return PRICING[name]
    except KeyError:
        raise ValueError(f"unknown pricing {name!r}") from None

print(pricing("eid")(2000), pricing("bulk")(12_000))
```

```text title="Output"
1500 11500
```

**Repository with an adapter.** The business rule does not know whether it talks to PostgreSQL or to a dictionary:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class User:
    id: int
    email: str

class UserRepo(Protocol):
    def by_email(self, email: str) -> User | None: ...
    def add(self, user: User) -> None: ...

class InMemoryUsers:
    def __init__(self): self.rows = {}
    def by_email(self, email): return self.rows.get(email)
    def add(self, user): self.rows[user.email] = user

class PostgresUsers:
    def __init__(self, conn): self.conn = conn
    def by_email(self, email):
        row = self.conn.execute(
            "SELECT id, email FROM users WHERE email = %s", (email,)).fetchone()
        return User(*row) if row else None
    def add(self, user):
        self.conn.execute("INSERT INTO users (id, email) VALUES (%s, %s)",
                          (user.id, user.email))

def register(repo: UserRepo, user_id: int, email: str) -> User:
    email = email.strip().lower()
    if repo.by_email(email):
        raise ValueError("email already registered")
    user = User(user_id, email)
    repo.add(user)
    return user

repo = InMemoryUsers()
print(register(repo, 1, " A@B.com "))
try:
    register(repo, 2, "a@b.com")
except ValueError as e:
    print(e)
```

```text title="Output"
User(id=1, email='a@b.com')
email already registered
```

With a real database, keep a unique constraint on `email` as well. Two simultaneous registrations can both pass the check.

## 14.4 Anti-patterns

- **Big ball of mud**: no recognisable structure.
- **Distributed monolith**: services that must be released together and call each other in chains. You pay for microservices and get none of the benefits.
- **Shared database between services**: every schema change can break someone else.
- **Golden hammer**: one favourite tool for every problem.
- **Premature abstraction**: an interface with one implementation, "just in case".

## 14.5 Recording decisions

Write a short **architecture decision record** (ADR) for each significant choice: context, decision, alternatives, consequences. It takes twenty minutes and saves weeks of "why did we do this?" [Chapter 41](../part-7/41-documentation.md) has a template.

## 14.6 Real problem: should a team of six adopt microservices?

**Situation.** A start-up with six engineers has a two-year-old monolith. Releases are weekly and stressful, and the image-processing code sometimes slows the whole site. An engineer proposes splitting it into 12 microservices "like Netflix". You are asked for an opinion.

**Model.** Write down what each design costs in availability, latency and operations, and check whether the proposal cures the actual complaints.

**Analysis.** Suppose a checkout request passes through 6 of the services in sequence.

*Availability.* The monolith is up 99.9% of the time. If each service manages the same:

$$
0.999^6 \approx 99.4\%
\quad\Rightarrow\quad
\text{downtime rises from about 0.7 to 4.3 hours per month}
$$

*Slow requests.* If each call is slow 1% of the time, the user is slow whenever *any* of them is:

$$
1 - 0.99^6 \approx 5.9\%
$$

What was a 1-in-100 problem now affects about 1 request in 17. This is **tail latency amplification**.

*Operations.* Twelve services each need a pipeline, dashboards, alerts, secrets and dependency updates. At an assumed half a day per service per month, that is 6 engineer-days, or about 5% of the team's 120 working days, before any feature is built.

```python
def month(services_in_path, services_total, a=0.999, slow=0.01, engineers=6):
    down = (1 - a ** services_in_path) * 30 * 24
    slow_requests = 1 - (1 - slow) ** services_in_path
    upkeep = services_total * 0.5 / (engineers * 20)
    return f"{down:4.1f} h down, {slow_requests:4.1%} slow, {upkeep:4.1%} upkeep"

print("monolith        ", month(1, 1))
print("monolith+worker ", month(1, 2))
print("12 microservices", month(6, 12))
```

```text title="Output"
monolith          0.7 h down, 1.0% slow, 0.4% upkeep
monolith+worker   0.7 h down, 1.0% slow, 0.8% upkeep
12 microservices  4.3 h down, 5.9% slow, 5.0% upkeep
```

*Do the complaints go away?*

| Complaint | Real cause | Cheapest cure |
|---|---|---|
| Stressful weekly releases | Large batches, few automated tests | CI, small daily releases, feature flags |
| Images slow down the site | CPU-heavy work inside web requests | A queue and one separate worker |
| Unclear code ownership | No module boundaries | Enforce boundaries inside the monolith |

None of the three needs twelve services.

**Decision.** Keep a **modular monolith** and extract **one** component, the image worker, because it has a clearly different resource profile. It talks through a queue, so the site stays up when the worker is down. Write an ADR and state what would change the decision: more than about three teams, a module that needs a different release rhythm, or one that needs very different scaling.

**Where the model breaks.** Services do not fail independently, and good timeouts, caches and fallbacks recover much of the lost availability. The upkeep figure is an assumption, and a mature internal platform lowers it a lot. That is the point: large companies can afford microservices because they have already paid for that platform.

## Pitfalls

- **Choosing an architecture from a famous company's blog.** Their constraints are not yours.
- **Naming patterns instead of solving problems.** A pattern is a name for a solution you already need.
- **Drawing layers and then letting every module import every other.** Check boundaries automatically in CI.

## Interview questions

??? question "Explain SOLID with a real example from your code."

    Prepare one story. For instance: "Our notification function had a branch per channel. We defined a `Channel` interface and passed implementations in. Adding WhatsApp was then a new class with no change to the service, and tests used a fake." This covers O and D, and S follows from it.

??? question "Monolith or microservices for a new start-up?"

    A modular monolith. The boundaries of the business are still unclear, the team is small and in-process calls are simple and reliable. Extract a service when a module has a clearly different scaling need, release rhythm or owning team.

??? question "What is the difference between Adapter, Facade and Decorator?"

    An adapter *changes* an interface to fit. A facade *simplifies* a subsystem. A decorator *keeps* the interface and adds behaviour.

??? question "Why is Singleton often considered an anti-pattern?"

    It is hidden global state. Dependencies become invisible and tests influence each other. Create one instance at start-up and pass it in.

??? question "What makes an architecture scalable?"

    Stateless services, horizontal scaling, caching, asynchronous work through queues, partitioned data, clear boundaries, and enough monitoring to find the next bottleneck.

??? question "What is tail latency amplification?"

    When one request depends on many calls, it is slow if any of them is slow. With 100 parallel calls that are each slow 1% of the time, 63% of requests are slow.

!!! abstract "On the job"

    Design reviews, refactoring old code and the system design interview all rest on this chapter.
