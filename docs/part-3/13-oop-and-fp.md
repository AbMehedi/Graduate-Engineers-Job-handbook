---
description: The four principles of OOP, composition, immutability and pure functions, and how to combine the two styles.
---

# 13. Object-Oriented and Functional Programming

Object-oriented code groups state with the behaviour that protects it. Functional code passes immutable data through pure functions. Good production code uses both: objects at the edges, pure functions in the core.
{ .lead }

Core for **backend** engineers
{ .meta }

## 13.1 The four principles of OOP

| Principle | Idea | What you gain |
|---|---|---|
| Encapsulation | Hide state behind methods | Nobody outside can break the rules |
| Abstraction | Show *what*, hide *how* | Callers depend on a small contract |
| Inheritance | Extend an existing class | Reuse, best kept shallow |
| Polymorphism | One interface, many implementations | Swap behaviour without touching callers |

```python
from abc import ABC, abstractmethod

class Wallet:
    def __init__(self, owner: str):
        self.owner = owner
        self._balance = 0                      # encapsulation: change via methods

    @property
    def balance(self) -> int:
        return self._balance

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("amount must be positive")
        self._balance += amount

class PaymentMethod(ABC):                      # abstraction: a contract
    @abstractmethod
    def pay(self, amount: int) -> str: ...

class Card(PaymentMethod):                     # inheritance: fulfils the contract
    def pay(self, amount): return f"charged {amount} to card"

class MobileWallet(PaymentMethod):
    def pay(self, amount): return f"sent {amount} from mobile wallet"

def checkout(method: PaymentMethod, amount: int) -> str:
    return method.pay(amount)                  # polymorphism: any method works

for m in (Card(), MobileWallet()):
    print(checkout(m, 500))
```

```text title="Output"
charged 500 to card
sent 500 from mobile wallet
```

The real purpose of encapsulation is to protect an **invariant**, a statement that is always true. Here it is "the balance only changes by a valid operation". A class with a getter and setter for every field protects nothing.

## 13.2 Composition over inheritance

Inheritance ties a subclass to the *details* of its parent, not only to its public methods. A harmless change in the parent can break children. This is the **fragile base class** problem:

```python
class Basket:
    def __init__(self): self.items = []
    def add(self, x): self.items.append(x)
    def add_all(self, xs):
        for x in xs: self.add(x)               # an internal detail

class CountingBasket(Basket):
    def __init__(self): super().__init__(); self.count = 0
    def add(self, x): self.count += 1; super().add(x)
    def add_all(self, xs): self.count += len(xs); super().add_all(xs)

b = CountingBasket()
b.add_all(["pen", "book"])
print("items:", len(b.items), " counted:", b.count)
```

```text title="Output"
items: 2  counted: 4
```

Each item is counted twice, because the parent's `add_all` calls the child's `add`. Nothing in the parent's public interface warned about it.

With **composition**, an object *has* parts and talks to them only through their interface:

```python
class ApiClient:
    def __init__(self, log, attempts: int):    # parts are passed in
        self.log, self.attempts = log, attempts

    def get(self, url: str) -> None:
        self.log(f"GET {url}, up to {self.attempts} attempts")

ApiClient(log=print, attempts=3).get("/orders")
```

```text title="Output"
GET /orders, up to 3 attempts
```

Use inheritance for a true "is a" relationship with a stable parent, such as exception types or framework base classes. Use composition for the rest.

## 13.3 Modern OOP in Python

```python
from dataclasses import dataclass
from enum import Enum

class Status(Enum):
    PENDING = "pending"
    PAID = "paid"

@dataclass(frozen=True)                        # immutable, with == and repr
class Money:
    minor: int                                 # poisha or cents, never floats
    currency: str = "BDT"

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("currency mismatch")
        return Money(self.minor + other.minor, self.currency)

print(Money(1000) + Money(250), Money(5) == Money(5))
```

```text title="Output"
Money(minor=1250, currency='BDT') True
```

`Money` is a **value object**: two of them with equal contents are equal. An `Order` is an **entity**: it has an identity and remains the same order when its contents change. (Raise a real exception for bad input. An `assert` disappears when Python runs with `-O`.)

Special methods connect your objects to the language: `__repr__`, `__eq__`, `__hash__`, `__len__`, `__iter__`, `__enter__` and `__exit__`. If you define `__eq__`, think about `__hash__` too, because equal objects must have equal hashes to work in sets and dictionaries.

## 13.4 Functional principles

| Principle | Meaning | Why it helps |
|---|---|---|
| Pure function | Same input, same output, no side effects | Easy to test, cache and run in parallel |
| Immutability | Create a new version instead of changing data | No races on shared state |
| Higher-order function | Takes or returns functions | Reusable behaviour |
| Composition | Build large functions from small ones | Readable pipelines |
| Referential transparency | A call can be replaced by its value | Safe refactoring |

```python
from functools import reduce

orders = [
    {"id": 1, "total": 1200, "status": "paid"},
    {"id": 2, "total": 300,  "status": "cancelled"},
    {"id": 3, "total": 4500, "status": "paid"},
]

paid = filter(lambda o: o["status"] == "paid", orders)
by_reduce = reduce(lambda acc, o: acc + o["total"], paid, 0)

idiomatic = sum(o["total"] for o in orders if o["status"] == "paid")
print(by_reduce, idiomatic)
```

```text title="Output"
5700 5700
```

The second form is how Python programmers write it.

!!! note "Why associativity matters at scale"

    `sum` can be split across machines because addition is **associative**: $(a + b) + (c + d) = a + (b + (c + d))$. MapReduce and Spark rely on this. An average is not associative: the average of averages is wrong when groups differ in size. Carry the pair (sum, count) instead, and divide at the end.

A **decorator** is a higher-order function in daily use. It wraps one function with extra behaviour:

```python
import functools

def retry(attempts):
    def decorate(fn):
        @functools.wraps(fn)                   # keep the name and docstring
        def wrapper(*args, **kwargs):
            for i in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except ConnectionError:
                    if i == attempts - 1:
                        raise
        return wrapper
    return decorate

calls = []

@retry(3)
def fetch():
    calls.append(1)
    if len(calls) < 3:
        raise ConnectionError
    return "ok"

print(fetch(), "after", len(calls), "calls;", fetch.__name__)
```

```text title="Output"
ok after 3 calls; fetch
```

## 13.5 Functional core, imperative shell

Keep decisions in pure functions. Keep databases, clocks, networks and randomness in a thin outer layer.

```mermaid
flowchart LR
    I["request"] --> S1["Shell: load data"]
    S1 --> C["Core: pure rules<br/>pricing, validation, state changes"]
    C --> S2["Shell: save and send"]
    S2 --> O["response"]
```

```python
def apply_discount(total: int, coupon: str | None, first_order: bool) -> int:
    """Pure core: no database, no clock."""
    percent = 10 if first_order else 0
    if coupon == "EID25":
        percent = max(percent, 25)
    return total * (100 - percent) // 100

def checkout_handler(request, db):
    """Shell: reads, asks the core, writes."""
    user = db.get_user(request.user_id)
    total = apply_discount(request.total, request.coupon, user.order_count == 0)
    db.save_order(user.id, total)
    return {"total": total}

print(apply_discount(1000, "EID25", True), apply_discount(1000, None, True))
```

```text title="Output"
750 900
```

The core is tested with hundreds of fast tests and no mocks. The shell needs only a few integration tests, because it makes no decisions.

## 13.6 Which style, when?

| Situation | Lean towards |
|---|---|
| Things with identity and a life cycle (user, order) | OOP |
| Data pipelines, feature engineering | Functional |
| Heavy concurrency | Functional, because immutable data is safe to share |
| Plug-ins and frameworks | OOP interfaces |
| Business rules and calculations | Pure functions |

The two also differ in what is easy to change, known as the **expression problem**. With classes, adding a new *type* is easy and adding a new *operation* touches every class. With functions over plain data, it is the other way round. Ask which one your project will add more often.

## 13.7 Real problem: the delivery-fee classes that multiplied

**Situation.** A delivery company started with `BikeDelivery` and `VanDelivery`. Then came express, then fragile goods, then a night rate. The code now has classes such as `ExpressFragileNightVanDelivery`. Adding a cargo-bike option took a week and broke two existing prices.

**Model.** Every independent choice *multiplies* the number of subclasses. With composition, choices *add*. For dimensions with $n_1, n_2, \dots$ options:

$$
\text{inheritance: } \prod_i n_i
\qquad
\text{composition: } \sum_i n_i
$$

**Analysis.** The company has 4 vehicles, 3 speeds, 3 handling types and 2 time bands:

$$
4 \times 3 \times 3 \times 2 = 72 \text{ classes}
\qquad
4 + 3 + 3 + 2 = 12 \text{ parts}
$$

A fifth vehicle needs **18 new classes** in the first design and **one line** in the second.

<figure markdown="span">
![As independent options grow from one to five dimensions of three choices each, subclasses rise from 3 to 243 while parts rise from 3 to 15](../assets/figures/ch13-explosion.svg)
<figcaption>Each new dimension with three options triples the number of subclasses but adds only three parts.</figcaption>
</figure>

Each rule becomes a small pure function from fee to fee, and a delivery is a list of rules:

```python
from typing import Callable
Rule = Callable[[int], int]                    # a fee in, a fee out

VEHICLE = {"bike": 60, "van": 150, "truck": 400, "cargo-bike": 90}
SPEED: dict[str, Rule] = {"standard": lambda f: f,
                          "express": lambda f: f * 150 // 100,
                          "same-hour": lambda f: f * 2}
HANDLING: dict[str, Rule] = {"normal": lambda f: f,
                             "fragile": lambda f: f + 40,
                             "cold": lambda f: f + 80}
TIME: dict[str, Rule] = {"day": lambda f: f, "night": lambda f: f + 50}

def fee(vehicle, speed="standard", handling="normal", time="day") -> int:
    rules = (SPEED[speed], HANDLING[handling], TIME[time])
    return functools.reduce(lambda total, rule: rule(total), rules, VEHICLE[vehicle])

print(fee("van", "express", "fragile", "night"))    # 150 * 1.5 + 40 + 50
print(fee("cargo-bike"))
```

```text title="Output"
315
90
```

**Decision.** Use the table of rules. Prices become data, so the business team can review them in one place and they can later move to a database. To migrate safely, compute all 72 combinations with the old classes first and save them. The new code must reproduce every number before the old classes go.

**Where the model breaks.** The rules are not fully independent. Order matters: adding 40 and then multiplying by 1.5 gives a different fee. Some combinations may be impossible, such as cold goods on a bike. Write the order down and test it, and check combinations explicitly. If most of your rules are exceptions to each other, a decision table is clearer than composed functions.

## Pitfalls

- **Anaemic classes**: fields with getters and setters while the rules live elsewhere.
- **God objects** that know and do everything.
- **Inheriting only to reuse a method.** Pass the helper in instead.
- **Chaining `map`, `filter`, `reduce` and lambdas until nobody can read it.**
- **Storing money as a float.**

## Interview questions

??? question "Explain the four pillars of OOP with an example."

    Encapsulation: a wallet whose balance changes only through `deposit`. Abstraction: a `PaymentMethod` contract. Inheritance: `Card` implements it. Polymorphism: `checkout` works with any payment method.

??? question "Why prefer composition over inheritance?"

    Parts connect only through their interfaces, can be combined and swapped at run time, and avoid both the fragile base class problem and a class for every combination.

??? question "What is a pure function and why is it easier to test?"

    Its output depends only on its input and it has no side effects. A test needs no setup, mocks or cleanup, and always gives the same result.

??? question "What does functools.wraps do?"

    It copies the wrapped function's name, docstring and other metadata onto the wrapper, so that debugging and documentation tools still work.

??? question "How are immutability and concurrency related?"

    A race needs shared data that changes. If data never changes, any number of threads can read it without locks.

??? question "Why can you not average averages?"

    Averaging ignores group sizes. Averages of 10 from 1 item and 20 from 99 items give 15, but the true mean is 19.9. Combine sums and counts, then divide.

!!! abstract "On the job"

    This appears in code review, in designing services that can be tested, and in every framework: Django models, React components and PyTorch modules.
