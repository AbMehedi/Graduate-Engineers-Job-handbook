---
description: REST conventions, pagination, a complete FastAPI service, and the arithmetic behind an export that never finishes.
---

# 17. API Design and Web Architecture

An API is a contract that other people build on. The qualities that matter most are predictability, backward compatibility and clear errors.
{ .lead }

Core for **backend** engineers
{ .meta }

## 17.1 A typical web architecture

```mermaid
flowchart TD
    C["Browser or mobile app"] -->|HTTPS| D["CDN: static files, cached answers"]
    D --> L["Load balancer or gateway<br/>TLS, routing, rate limits"]
    L --> A["Application servers × N<br/>stateless"]
    A --> R[("Cache")]
    A --> P[("Primary database")]
    P -->|replication| Q[("Read replicas")]
    A --> M["Message queue"] --> W["Workers: email, images, ML"]
    A --> O[("Object storage")]
```

**Stateless application servers** make this scale. If any server can answer any request, you add capacity by adding servers. Keep sessions in a shared store such as Redis or in signed tokens, never in process memory.

## 17.2 REST conventions

REST models the domain as **resources** with URLs and acts on them with standard HTTP methods.

| Method | Purpose | Safe | Idempotent | Example |
|---|---|:-:|:-:|---|
| GET | Read | Yes | Yes | `GET /orders/42` |
| POST | Create, or trigger an action | No | No | `POST /orders` |
| PUT | Replace the whole resource | No | Yes | `PUT /orders/42` |
| PATCH | Change part of it | No | Not guaranteed | `PATCH /orders/42` |
| DELETE | Remove | No | Yes | `DELETE /orders/42` |

*Safe* means no side effects. *Idempotent* means repeating it has the same effect as doing it once, so proxies and clients may retry it. `PATCH {"status": "shipped"}` is idempotent. `PATCH {"add_quantity": 1}` is not.

| Good | Poor | Why |
|---|---|---|
| `GET /users/42/orders` | `GET /getOrdersForUser?id=42` | Nouns in the path, the method is the verb |
| `201 Created` with a `Location` header | `200` for everything | Status codes carry meaning |
| `GET /orders?status=paid&limit=20` | Returning all 2 million orders | Filter and paginate from day one |
| `/v1/orders` | Changing fields in place | Clients need stability |
| `/payment-methods` | `/PaymentMethod` | Consistent plural, lower case, hyphens |

| Code | Use it for |
|---|---|
| 200, 201, 204 | Success, created, success without a body |
| 400, 422 | Malformed input, or well-formed but invalid |
| 401 | Not authenticated: we do not know who you are |
| 403 | Authenticated but not allowed |
| 404 | Not found, or hiding that it exists |
| 409 | Conflict: old version, duplicate key |
| 429 | Too many requests, with `Retry-After` |
| 500, 502, 503, 504 | Our bug, bad upstream, overloaded, upstream timeout |

Return errors in one shape everywhere. RFC 9457 defines a standard one:

```json
{
  "type": "https://api.example.com/errors/insufficient-stock",
  "title": "Insufficient stock",
  "status": 409,
  "detail": "Only 2 units of product 7 remain.",
  "instance": "/orders/attempts/8f3c"
}
```

Clients should act on `type`, never on the wording of `detail`.

## 17.3 Pagination

| Style | Request | Strength | Weakness |
|---|---|---|---|
| Offset | `?limit=20&offset=4000` | Simple, can jump to page *n* | Slow on deep pages. Skips or repeats rows when data changes |
| Cursor (keyset) | `?limit=20&after=<cursor>` | Equally fast at any depth, stable | No jumping to a page |

```sql
-- Keyset pagination, using an index on (created_at, id)
SELECT * FROM orders
WHERE (created_at, id) < ('2026-10-15 10:00', 501)
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

The `id` breaks ties between orders created in the same instant. Without it, rows can be skipped. Give clients an opaque cursor, so that you can change its contents later.

## 17.4 A complete FastAPI service

```python title="app.py"
import secrets, threading
from datetime import datetime, timezone
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Orders API", version="1.0.0")
API_KEY = "dev-secret"                       # demo only: load real keys from a vault

class OrderIn(BaseModel):
    customer_email: str = Field(min_length=3, max_length=254)
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)

class OrderOut(OrderIn):
    id: int
    created_at: datetime

ORDERS: dict[int, OrderOut] = {}
SEEN: dict[str, tuple[OrderIn, int]] = {}    # idempotency key -> request, order id
LOCK = threading.Lock()                      # FastAPI runs `def` routes in threads

def require_key(x_api_key: str = Header(default="")):
    if not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(401, "invalid API key")

@app.post("/v1/orders", status_code=201, dependencies=[Depends(require_key)])
def create_order(body: OrderIn,
                 idempotency_key: str | None = Header(default=None)) -> OrderOut:
    with LOCK:
        if idempotency_key in SEEN:
            earlier, order_id = SEEN[idempotency_key]
            if earlier != body:
                raise HTTPException(422, "key reused with a different body")
            return ORDERS[order_id]          # a safe retry
        order = OrderOut(id=len(ORDERS) + 1, created_at=datetime.now(timezone.utc),
                         **body.model_dump())
        ORDERS[order.id] = order
        if idempotency_key:
            SEEN[idempotency_key] = (body, order.id)
        return order

@app.get("/v1/orders/{order_id}", dependencies=[Depends(require_key)])
def get_order(order_id: int) -> OrderOut:
    if order_id not in ORDERS:
        raise HTTPException(404, "order not found")
    return ORDERS[order_id]

@app.get("/v1/orders", dependencies=[Depends(require_key)])
def list_orders(limit: int = Query(20, ge=1, le=100), after_id: int = 0) -> list[OrderOut]:
    ids = sorted(i for i in ORDERS if i > after_id)[:limit]
    return [ORDERS[i] for i in ids]

@app.get("/healthz")
def health():
    return {"status": "ok"}
```

Run it with `uvicorn app:app --reload` and open `http://127.0.0.1:8000/docs` for generated documentation. Here a test client calls it directly:

```python
from fastapi.testclient import TestClient

client = TestClient(app)
key = {"X-API-Key": "dev-secret"}
order = {"customer_email": "a@b.com", "product_id": 7, "quantity": 2}

first = client.post("/v1/orders", json=order, headers=key | {"Idempotency-Key": "7d1e"})
again = client.post("/v1/orders", json=order, headers=key | {"Idempotency-Key": "7d1e"})
print(first.status_code, "ids:", first.json()["id"], again.json()["id"])
print(client.post("/v1/orders", json=order).status_code, "without a key")
print(client.post("/v1/orders", json=order | {"quantity": 0}, headers=key).status_code,
      "for quantity 0")
print(client.get("/v1/orders/99", headers=key).status_code, "for an unknown id")
```

```text title="Output"
201 ids: 1 1
401 without a key
422 for quantity 0
404 for an unknown id
```

This small service already shows schema validation, deliberate status codes, authentication as a dependency, safe retries, cursor pagination and a health check. In production, replace the dictionaries with a database, where a unique constraint on the idempotency key replaces the lock.

## 17.5 REST and its alternatives

| Style | Strengths | Weaknesses | Typical use |
|---|---|---|---|
| REST with JSON | Universal, cacheable, simple tools | Too much or too little data per call | Public APIs |
| GraphQL | Client picks the fields | Caching, N+1 resolvers, limiting query cost | Rich front ends |
| gRPC | Fast, typed, streaming | Not native to browsers, binary | Service to service |
| WebSocket, SSE | Server pushes in real time | Long-lived connections to manage | Chat, live dashboards |
| Webhook | Push without polling | Needs retries and signature checks | Payment notifications |
| Message broker | Decoupling, buffering | Eventual consistency, harder tracing | Pipelines, integrations |

## 17.6 Production concerns

- **Rate limiting**: return `429` with `Retry-After`. [Section 5.7](../part-1/05-data-structures.md) builds the token bucket.
- **Caching**: `Cache-Control` for freshness. With `ETag` and `If-None-Match`, an unchanged resource costs a small `304` answer.
- **Timeouts** on every outbound call, and circuit breakers for unreliable dependencies.
- **CORS**: browsers stop scripts on other sites from *reading* your responses unless you allow their origin. It is not an authentication mechanism, and `curl` ignores it.
- **Compatibility**: adding an optional field is safe. Removing or renaming a field, or making one required, breaks clients.
- **Observability**: pass a request ID through every service, write structured logs, and measure latency and errors per endpoint.

**Cache-aside** is the most common server-side cache: look in the cache, and on a miss read the database and store the result with an expiry time. Its two classic problems are stale data after a write (delete the key when you write) and a **stampede**, when a popular key expires and a thousand requests all go to the database. Let one request rebuild the value while the others wait.

## 17.7 Real problem: the export that never finishes

**Situation.** Your API lists orders with `limit` and `offset`. Small merchants are happy. A large merchant with one million orders syncs them every night, 100 at a time. The job used to take minutes. Now it runs for hours, the database is at 100% CPU, and some orders are missing from their copy.

**Model.** To serve `OFFSET 500000 LIMIT 100`, the database walks past 500,000 rows and discards them. Page $k$ of size $p$ therefore reads $kp$ rows. Over all $N/p$ pages:

$$
\text{offset: } \sum_{k=1}^{N/p} kp \approx \frac{N^2}{2p}
\qquad
\text{keyset: } N
$$

Offset pagination is **quadratic** in the size of the export.

**Analysis.**

$$
\frac{(10^6)^2}{2 \times 100} = 5 \times 10^9 \text{ rows read, to return } 10^6
$$

That is 5,000 times more work than needed. A merchant with ten times the orders costs a hundred times as much.

<figure markdown="span">
![Rows the database must read to export all orders. With offset pagination the curve rises steeply to 5 billion at one million orders, while keyset stays at the bottom](../assets/figures/ch17-pagination.svg)
<figcaption>Rows read during a full export, 100 per page. The keyset line is there, but it is too low to see.</figcaption>
</figure>

```python
import sqlite3, time

db = sqlite3.connect(":memory:")
db.executescript("""CREATE TABLE orders (id INTEGER PRIMARY KEY, total INT);
WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 200000)
INSERT INTO orders SELECT x, x % 900 FROM n;""")

def by_offset(page=100):
    rows = 0
    while got := db.execute("SELECT id FROM orders ORDER BY id LIMIT ? OFFSET ?",
                            (page, rows)).fetchall():
        rows += len(got)
    return rows

def by_keyset(page=100):
    rows = last = 0
    while got := db.execute("SELECT id FROM orders WHERE id > ? ORDER BY id LIMIT ?",
                            (last, page)).fetchall():
        rows, last = rows + len(got), got[-1][0]
    return rows

for f in (by_offset, by_keyset):
    t = time.perf_counter(); n = f()
    print(f"{f.__name__}: {n:,} rows in {time.perf_counter() - t:.2f} s")
```

```text title="Example output"
by_offset: 200,000 rows in 1.67 s
by_keyset: 200,000 rows in 0.04 s
```

*The missing orders* have the same cause. If an order on an earlier page is deleted while the export runs, everything after it moves up by one. The next offset then skips a row that was never sent. A cursor points at a **row**, not at a position, so nothing shifts.

**Decision.**

1. Add `after` and return `next_cursor` in the response. This is an additive change, so existing clients keep working.
2. Cap `offset`, for example at 10,000, with an error message that explains cursors. Announce it, log who still uses deep offsets, and contact them before enforcing it.
3. For nightly syncs, add an `updated_since` filter. If 1% of orders change in a day, the job reads 10,000 rows instead of a million.

**Where the model breaks.** Keyset needs an index that matches the sort order, and it cannot jump to page 500. A person browsing a results page rarely needs that. If they do, keep offset for the first pages only. Rows committed late with an older timestamp can also be missed by `updated_since`, so overlap each sync by a few minutes and let the client drop duplicates.

## Pitfalls

- **Returning 200 with an error inside the body.** Monitoring and clients will not notice.
- **Exposing database rows directly.** Your schema becomes a public contract.
- **Lists without a maximum size.**
- **Accepting any object ID without checking its owner.** This is the most common serious API flaw ([Chapter 36](../part-6/36-web-security.md)).

## Interview questions

??? question "Design the REST API for a library with books, members and loans."

    `GET /books?query=…&after=…`, `POST /members`, `POST /loans` with a member and a copy, `POST /loans/{id}/return`. Return 409 when the copy is already on loan, enforced by a constraint. Mention authentication, pagination and one error format.

??? question "Which of PUT, PATCH, POST and DELETE are idempotent?"

    PUT and DELETE are. POST is not, unless you add an idempotency key. PATCH depends on the change it describes.

??? question "What is the difference between 401 and 403?"

    401: we do not know who you are, so log in. 403: we know, and you are not allowed.

??? question "Compare offset and cursor pagination."

    Offset is simple and can jump to a page, but deep pages are slow and shifting data causes gaps. A cursor stays fast and stable, but only moves forwards or backwards.

??? question "How would you enforce one rate limit across 10 servers?"

    Keep the bucket in a shared store such as Redis and update it atomically with a script, or enforce the limit at the gateway. Decide what happens when the store is down.

??? question "When would you choose gRPC over REST?"

    For internal calls that need low overhead, typed contracts or streaming. Keep REST for browsers and public clients.

??? question "How do you change an API without breaking clients?"

    Make additive changes only. For a breaking change, run the old and new versions side by side, announce a date, measure who still uses the old one, then remove it.

!!! abstract "On the job"

    Nearly every backend task touches an API: designing endpoints, writing OpenAPI files, reviewing breaking changes and debugging client integrations.
