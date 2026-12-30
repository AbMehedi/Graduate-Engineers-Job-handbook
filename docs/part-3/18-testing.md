---
description: The test pyramid, pytest, test doubles and property-based testing, plus the arithmetic of flaky tests.
---

# 18. Software Testing and Quality Assurance

Tests are executable specifications that let you change code without fear. The goal is not maximum coverage. It is fast, trustworthy feedback about the behaviour that matters.
{ .lead }

Core for **backend** engineers, expected in every role
{ .meta }

## 18.1 The test pyramid

| Level | How many | Scope | Speed | Example |
|---|---|---|---|---|
| End-to-end | Few | The whole system, as a user | Minutes | Sign up, buy, get a receipt |
| Integration | Some | Your code with a real database or HTTP | Seconds | A repository reads and writes PostgreSQL |
| Unit | Many | One function or class, no I/O | Milliseconds | `apply_discount` gives 750 |

Push each test down as far as it will go. If a unit test can catch a bug, do not rely on an end-to-end test for it. The higher levels remain necessary, because they find what units cannot: wrong configuration, wrong SQL and mismatched assumptions between parts.

Other useful kinds:

| Type | Question it answers | Tools |
|---|---|---|
| Contract | Do consumer and provider agree? | Pact |
| Property-based | Does a rule hold for *any* input? | Hypothesis |
| Load | Is p95 below 300 ms at 500 requests per second? | k6, Locust |
| Security | Known vulnerabilities? | Static analysis, dependency scanning |

## 18.2 pytest essentials

```python title="pricing.py"
def apply_discount(total: int, coupon: str | None, first_order: bool) -> int:
    if total < 0:
        raise ValueError("total must be non-negative")
    percent = 10 if first_order else 0
    if coupon == "EID25":
        percent = max(percent, 25)
    return total * (100 - percent) // 100
```

```py title="test_pricing.py"
import pytest
from pricing import apply_discount

@pytest.mark.parametrize("total, coupon, first, expected", [
    (1000, None,    False, 1000),
    (1000, None,    True,  900),     # first order: 10%
    (1000, "EID25", True,  750),     # the best discount wins, they do not stack
    (0,    "EID25", True,  0),       # boundary
    (999,  "EID25", False, 749),     # 749.25 rounds down
])
def test_discounts(total, coupon, first, expected):
    assert apply_discount(total, coupon, first) == expected

def test_negative_total_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        apply_discount(-1, None, False)
```

Structure each test as **arrange, act, assert**. Name it after the behaviour, such as `test_best_discount_wins`, not after the method.

### Choosing test cases

You cannot test every input, so divide inputs into groups that should behave alike (**equivalence classes**), take one from each, and add the **boundaries** between them. Bugs gather at the edges, where `<` was written instead of `<=`. For a quantity allowed from 1 to 100, test 0, 1, 50, 100 and 101.

**Fixtures** provide setup and cleanup:

```py
import sqlite3, pytest

@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE)")
    yield conn                         # the test runs here
    conn.close()                       # cleanup, even if the test failed

def test_email_is_unique(db):
    db.execute("INSERT INTO users (email) VALUES ('a@b.com')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO users (email) VALUES ('a@b.com')")
```

## 18.3 Test doubles

| Double | What it does | Use for |
|---|---|---|
| Dummy | Fills a parameter, never used | Satisfying a signature |
| Stub | Returns prepared answers | "The exchange rate is 120" |
| Fake | A simple working version | In-memory repository |
| Mock | Records calls so you can check them | "An email was sent" |
| Spy | The real object, with recording | Partial checks |

```python
from unittest.mock import Mock

def place_order(repo, mailer, email, total):
    order_id = repo.save(email, total)
    mailer.send(email, f"Order {order_id} confirmed")
    return order_id

repo, mailer = Mock(), Mock()
repo.save.return_value = 42                         # stub: a prepared answer
assert place_order(repo, mailer, "a@b.com", 900) == 42
mailer.send.assert_called_once_with("a@b.com", "Order 42 confirmed")   # mock
print("confirmation sent once")
```

```text title="Output"
confirmation sent once
```

Replace things at boundaries **you own**, such as your repository or mailer interface. Do not mock the insides of a third-party library. A mock repeats your assumptions, so a heavily mocked suite can pass while production is broken. Use real infrastructure for integration tests. Testcontainers can start a PostgreSQL in Docker for the length of a test run.

## 18.4 Testing an API

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()

class Quote(BaseModel):
    total: int = Field(ge=0)
    coupon: str | None = None

@app.post("/v1/quotes")
def quote(q: Quote):
    return {"to_pay": apply_discount(q.total, q.coupon, False)}

client = TestClient(app)

def test_coupon_is_applied():
    r = client.post("/v1/quotes", json={"total": 1000, "coupon": "EID25"})
    assert (r.status_code, r.json()) == (200, {"to_pay": 750})

def test_negative_total_is_a_client_error():
    assert client.post("/v1/quotes", json={"total": -5}).status_code == 422

test_coupon_is_applied(); test_negative_total_is_a_client_error()
print("API tests passed")
```

```text title="Output"
API tests passed
```

## 18.5 Property-based testing

Do not list examples. State a rule that must *always* hold, and let the tool look for a counterexample. The first rule below holds. The second finds a bug in code that splits a bill:

```python
from hypothesis import given, settings, strategies as st

amounts = st.integers(min_value=0, max_value=10**9)

@settings(database=None)
@given(amounts, st.sampled_from([None, "EID25"]), st.booleans())
def test_discount_never_raises_the_price(total, coupon, first):
    assert 0 <= apply_discount(total, coupon, first) <= total

test_discount_never_raises_the_price()
print("discount rule holds")

def split_bill(total, people):
    return [total // people] * people

@settings(database=None, derandomize=True)
@given(amounts, st.integers(min_value=1, max_value=20))
def test_shares_add_up(total, people):
    global example
    example = (total, people)
    assert sum(split_bill(total, people)) == total

try:
    test_shares_add_up()
except AssertionError:
    print("split_bill fails for (total, people) =", example)
```

```text title="Output"
discount rule holds
split_bill fails for (total, people) = (1, 2)
```

A bill of 1 split between 2 people loses the 1. The usual fix gives the remainder to the first few people.

Good properties to look for:

- **Round trip**: `decode(encode(x)) == x`.
- **Invariant**: a sorted list has the same items as the input.
- **Same answer as a simple version**: the fast algorithm agrees with the obvious slow one.
- **Idempotence**: cleaning twice equals cleaning once.

When Hypothesis finds a failure, it *shrinks* it to a small example that is easy to debug.

## 18.6 Test-driven development

1. **Red**: write a small failing test.
2. **Green**: write the simplest code that passes.
3. **Refactor**: clean up with the test as a safety net.

This works best for business rules and bug fixes. For a bug, first write the test that reproduces it. Seeing it fail proves that the test can detect the bug, and it stops the bug from quietly returning.

## 18.7 Coverage and quality gates

```bash
pytest --cov=. --cov-branch --cov-report=term-missing --cov-fail-under=80
```

Coverage says which lines **ran**, not which were **checked**. A test without assertions can give 100%:

```python
def test_nothing():
    apply_discount(1000, "EID25", True)        # runs the code, checks nothing

test_nothing()
print("passes, and would pass if the discount were wrong")
```

```text title="Output"
passes, and would pass if the discount were wrong
```

**Mutation testing** (for example `mutmut`) measures quality directly. It makes small breaking changes, such as `max` to `min`, and counts how many your tests notice.

A typical CI gate runs a formatter, a linter, a type checker, unit tests, integration tests, a coverage threshold and a dependency scan, cheapest first.

## 18.8 What makes a good test

- **Fast**: the unit suite takes seconds.
- **Deterministic**: no dependence on the clock, the network, random numbers or test order.
- **Isolated**: each test creates its own data.
- **Focused on behaviour**: it survives a refactoring.
- **Readable**: the name of a failing test tells you what broke.

To control time, pass the clock in:

```python
from datetime import datetime, timedelta

def is_expired(created: datetime, now: datetime) -> bool:
    return now - created >= timedelta(hours=24)

t0 = datetime(2026, 1, 1)
print(is_expired(t0, t0 + timedelta(hours=23, minutes=59)),
      is_expired(t0, t0 + timedelta(hours=24)))
```

```text title="Output"
False True
```

## 18.9 Real problem: the build that is always red

**Situation.** A company has 1,000 tests. Each is very reliable and fails by accident only once in 1,000 runs. Yet most builds are red. Developers press "re-run" without looking, and last month a real bug went out that way.

**Model.** A build is green only if **every** test passes. If tests fail by accident independently with probability $f$:

$$
P(\text{green}) = (1 - f)^n \approx e^{-fn}
$$

**Analysis.** With $n = 1000$ and $f = 0.001$:

$$
0.999^{1000} \approx 0.368
$$

**63% of builds fail with nothing wrong.** Each test is 99.9% reliable and the suite is worse than a coin toss.

<figure markdown="span">
![Chance of a green build against number of tests. At a flake rate of 1 in 10,000 it stays above 80 percent at 2,000 tests. At 1 in 1,000 it falls to 14 percent. At 1 in 100 it is near zero after 400](../assets/figures/ch18-flaky.svg)
<figcaption>Chance of a green build when nothing is broken, for three accidental failure rates per test.</figcaption>
</figure>

To keep 95% of builds green with 1,000 tests, the rate must satisfy $1000 f \le -\ln 0.95 \approx 0.051$. So each test may flake at most once in about 20,000 runs.

*What about retrying each failed test once?* An accident must then happen twice in a row, so $f$ becomes $f^2 = 10^{-6}$ and 99.9% of builds are green. But look at what happens to a *real* intermittent bug, one that shows itself in 20% of runs. With one retry, it is reported only when both runs fail: $0.2^2 = 4\%$. The retry hides it 5 times better.

```python
import math

def green(n, f): return (1 - f) ** n
print(f"green builds:        {green(1000, 1e-3):.1%}")
print(f"with one retry:      {green(1000, 1e-6):.1%}")
print(f"needed per test:     1 in {1 / (-math.log(0.95) / 1000):,.0f}")

runs = math.ceil(math.log(0.05) / math.log(1 - 0.05))
print(f"runs to catch a 5% flake with 95% confidence: {runs}")
```

```text title="Output"
green builds:        36.8%
with one retry:      99.9%
needed per test:     1 in 19,496
runs to catch a 5% flake with 95% confidence: 59
```

**Decision.**

1. **Record, then retry.** Allow one automatic retry, but log every test that passed only the second time. The information is what matters.
2. **Quarantine the worst.** Usually a handful of tests cause most of the noise. Move them out of the blocking suite with an owner and a deadline.
3. **Fix causes, not symptoms.** Most flakes come from four places: time, test order, shared state and waiting with a fixed `sleep`.
4. **Prove the fix.** To be 95% sure that a test with a 5% flake rate is fixed, it must pass 59 times in a row. Running it three times shows very little.

**Where the model breaks.** Flakes are not independent. A slow network fails many tests at once, so real builds are green more often than the formula says, and red in clusters. Some flaky *tests* are really flaky *products*: a race that a test hits 1% of the time also hits 1% of your users.

## Pitfalls

- **Testing implementation details**, so that every refactoring breaks the tests.
- **Sharing data between tests.** They pass alone and fail together.
- **Chasing a coverage number.**
- **Deleting or skipping a failing test to get a release out.**

## Interview questions

??? question "What is the difference between unit, integration and end-to-end tests?"

    A unit test checks one piece without I/O. An integration test checks your code together with real infrastructure. An end-to-end test uses the whole system as a user would. Have many of the first and few of the last.

??? question "What is the difference between a mock, a stub and a fake?"

    A stub returns prepared answers. A mock records calls so that you can assert on them. A fake is a simple working implementation, such as an in-memory repository.

??? question "Is 100% coverage a good target?"

    No. Coverage shows what ran, not what was checked, and the last few percent are expensive. Aim for thorough tests of critical paths and check quality with mutation testing.

??? question "How do you test code that depends on the current time?"

    Pass the time or a clock object in as a parameter. For code you cannot change, use a library such as `time-machine`.

??? question "A test fails once in 20 runs in CI. What do you do?"

    Reproduce it by running it many times and in random order. Look for shared state, time, async races and external calls. Quarantine it if it blocks others, fix the cause, and confirm with enough runs: about 59 passes for a 5% rate.

??? question "How would you test a function that has no obvious expected output?"

    Test properties instead: invariants, round trips, or agreement with a slower and simpler implementation.

!!! abstract "On the job"

    Each pull request you open is judged partly by its tests. Strong testing habits are one of the clearest signs of a junior engineer who will grow quickly.
