---
description: The relational model, SQL you must write fluently, normalisation, and how indexes work and when they fail.
---

# 15. Database Systems

A database stores data durably and answers questions about it quickly and correctly while many people use it at once. SQL and indexing are the most consistently tested skills across backend, data and ML interviews.
{ .lead }

Core for **backend**, **data** and **ML / AI** engineers
{ .meta }

## 15.1 The relational model

Data lives in tables of rows with typed columns. **Keys** connect them:

- A **primary key** identifies a row.
- A **foreign key** points to a primary key in another table, and the database checks that it exists.
- A **natural key** is any real-world attribute that is unique, such as an email address.
- **Constraints** (`NOT NULL`, `UNIQUE`, `CHECK`) let the database guard your rules, whichever program writes the data.

```mermaid
erDiagram
    customers ||--o{ orders : places
    orders ||--|{ order_items : contains
    products ||--o{ order_items : "appears in"
    customers { int id PK
        text name
        text city }
    orders { int id PK
        int customer_id FK
        date placed }
    order_items { int order_id PK
        int product_id PK
        int qty }
    products { int id PK
        text name
        int price }
```

One customer has many orders. Orders and products are many-to-many, so a table in the middle, `order_items`, connects them.

## 15.2 A lab you can run

SQLite ships with Python, so no server is needed:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys = ON")           # off by default in SQLite
db.executescript("""
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT);
CREATE TABLE products  (id INTEGER PRIMARY KEY, name TEXT NOT NULL,
                        price INTEGER NOT NULL CHECK (price >= 0));
CREATE TABLE orders    (id INTEGER PRIMARY KEY, placed TEXT NOT NULL,
                        customer_id INTEGER NOT NULL REFERENCES customers(id));
CREATE TABLE order_items (
    order_id   INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    qty        INTEGER NOT NULL CHECK (qty > 0),
    PRIMARY KEY (order_id, product_id));

INSERT INTO customers VALUES (1,'Ayesha','Dhaka'), (2,'Rafi','Chattogram'),
                             (3,'Nadia','Dhaka');
INSERT INTO products  VALUES (1,'Keyboard',2500), (2,'Mouse',900),
                             (3,'Monitor',18000);
INSERT INTO orders    VALUES (1,'2026-10-01',1), (2,'2026-10-15',1),
                             (3,'2026-10-20',2);
INSERT INTO order_items VALUES (1,1,1), (1,2,2), (2,3,1), (3,2,1);
""")

def show(sql, *args):
    for row in db.execute(sql, args):
        print(*row, sep=" | ")

show("SELECT name, price FROM products WHERE price > ? ORDER BY price", 1000)
```

```text title="Output"
Keyboard | 2500
Monitor | 18000
```

## 15.3 SQL you must write fluently

You write a query in one order. The database evaluates it in another:

```text
FROM / JOIN → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY → LIMIT
```

This explains why standard SQL does not let you use a `SELECT` alias in `WHERE`, and why `WHERE` filters rows while `HAVING` filters groups.

### Joins

| Join | Returns |
|---|---|
| `INNER JOIN` | Only rows with a match on both sides |
| `LEFT JOIN` | Every left row, with `NULL` where nothing matches |
| `RIGHT`, `FULL OUTER JOIN` | Every right row, every row from both |
| `CROSS JOIN` | Every combination |
| Self join | A table joined to itself, such as employee to manager |

Revenue per customer, including those who never ordered:

```python
show("""
SELECT c.name, COALESCE(SUM(oi.qty * p.price), 0) AS revenue
FROM customers c
LEFT JOIN orders o       ON o.customer_id = c.id
LEFT JOIN order_items oi ON oi.order_id = o.id
LEFT JOIN products p     ON p.id = oi.product_id
GROUP BY c.id, c.name
ORDER BY revenue DESC""")
```

```text title="Output"
Ayesha | 22300
Rafi | 900
Nadia | 0
```

Two mistakes would lose Nadia: an inner join, or a condition such as `WHERE o.placed > '2026-10-01'`, which drops rows where `o.placed` is `NULL`. Conditions on the optional side belong in the `ON` clause.

### Window functions

A window function computes across related rows **without collapsing them**:

```python
show("""
WITH order_totals AS (
    SELECT o.id, o.customer_id, o.placed, SUM(oi.qty * p.price) AS total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.id
    JOIN products p     ON p.id = oi.product_id
    GROUP BY o.id)
SELECT customer_id, placed, total,
       SUM(total)   OVER (PARTITION BY customer_id ORDER BY placed) AS running,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY placed DESC) AS recency
FROM order_totals
ORDER BY customer_id, placed""")
```

```text title="Output"
1 | 2026-10-01 | 4300 | 4300 | 2
1 | 2026-10-15 | 18000 | 22300 | 1
2 | 2026-10-20 | 900 | 900 | 1
```

The `WITH` part is a **common table expression**. It names a step, so a long query reads from top to bottom.

### Queries to practise

| Question | Tool |
|---|---|
| Second-highest salary | `DENSE_RANK()` |
| Top $n$ in each group | `ROW_NUMBER()` in a CTE, then filter |
| Customers with no orders | `NOT EXISTS`, or `LEFT JOIN … IS NULL` |
| Duplicates | `GROUP BY … HAVING COUNT(*) > 1` |
| Month-over-month growth | `LAG()` |

```python
show("""
SELECT name FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)""")
```

```text title="Output"
Nadia
```

## 15.4 Normalisation

Start with a spreadsheet-style table:

| order_id | customer | customer_city | products | prices |
|:-:|---|---|---|---|
| 1 | Ayesha | Dhaka | Keyboard, Mouse | 2500, 900 |
| 2 | Ayesha | Dhaka | Monitor | 18000 |

It invites three problems. **Update anomaly**: if Ayesha moves, every row must change. **Insert anomaly**: a product cannot exist until someone orders it. **Delete anomaly**: deleting an order can delete the only record of a customer.

| Normal form | Rule | Fix here |
|---|---|---|
| 1NF | One value per cell, no repeating groups | One row per (order, product) |
| 2NF | 1NF, and every non-key column depends on the **whole** key | Price depends only on the product, so move it to `products` |
| 3NF | 2NF, and no non-key column depends on another non-key column | City depends on the customer, so move it to `customers` |
| BCNF | Every column set that determines others is a key | Settles rare remaining cases |

The memory aid: every non-key column depends on *the key, the whole key, and nothing but the key*.

!!! warning "The price at the time of sale"

    Our schema reads the price from `products`. When the keyboard's price rises next month, last month's revenue changes too. A real shop stores `unit_price` in `order_items`. That is not duplication. "Current price" and "price paid" are different facts.

**Denormalisation** copies data on purpose to make reads faster, for example an `order_total` column. You take on the job of keeping the copies equal. Analytics warehouses do this systematically with a **star schema**: one large fact table surrounded by dimension tables.

## 15.5 Indexes

Without an index, `WHERE email = ?` reads every row. A **B+ tree** index keeps keys sorted in a shallow, very wide tree, and its leaves are linked so that ranges can be read in order.

!!! example "Worked example: how deep is the tree?"

    An 8 KB page holding entries of about 25 bytes has room for roughly 300 children. The number of levels for $n$ keys is about $\lceil \log_{300} n \rceil$:

    $$
    \begin{aligned}
    300^2 &= 90{,}000 \\
    300^3 &= 27 \text{ million} \\
    300^4 &= 8.1 \text{ billion}
    \end{aligned}
    $$

    So 100 million rows need only **4 levels**, and the top ones are normally in memory. Compare that with scanning 100 million rows.

```python
db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, created TEXT)")
db.executemany("INSERT INTO users (email, created) VALUES (?, ?)",
               ((f"user{i}@mail.com", f"2026-{i % 12 + 1:02d}-01")
                for i in range(200_000)))

def plan(sql):
    print(db.execute("EXPLAIN QUERY PLAN " + sql).fetchone()[3])

plan("SELECT * FROM users WHERE email = 'user777@mail.com'")
db.execute("CREATE INDEX users_email ON users (email)")
plan("SELECT * FROM users WHERE email = 'user777@mail.com'")
plan("SELECT email FROM users WHERE email = 'user777@mail.com'")
plan("SELECT * FROM users WHERE lower(email) = 'user777@mail.com'")
```

```text title="Output"
SCAN users
SEARCH users USING INDEX users_email (email=?)
SEARCH users USING COVERING INDEX users_email (email=?)
SCAN users
```

Read the last two lines closely. A **covering index** holds every column the query needs, so the table is never touched. A **function** on the column makes the index useless, because the tree is sorted by `email`, not by `lower(email)`.

| Rule | Reason |
|---|---|
| Index columns used in `WHERE`, `JOIN` and `ORDER BY` | That is where lookups happen |
| An index on `(a, b)` serves `a`, and `a` with `b`, but not `b` alone | It is sorted like a phone book: surname, then first name |
| Put equality columns before range columns | `(status, created_at)` for `status = ? AND created_at > ?` |
| Do not index everything | Each index slows every write and takes space |
| A yes/no column rarely deserves its own index | Too many rows match. A partial index may help |

!!! example "Worked example: why the planner ignores your index"

    A table has 1 million rows, 100 to a page, so 10,000 pages. A query matches 20% of the rows.

    - **Full scan**: 10,000 pages, read in sequence.
    - **Index**: 200,000 matching rows scattered over the table, so up to 200,000 page visits in random order.

    The scan wins easily. If the query matches 50 rows, the index needs about 53 page visits and wins by a factor of about 190. An index pays off when a query is **selective**.

In PostgreSQL, `EXPLAIN ANALYZE` runs the query and shows the real plan and timings. Learn to recognise `Seq Scan`, `Index Scan`, `Bitmap Heap Scan`, `Nested Loop`, `Hash Join` and `Sort`. A large gap between estimated and actual rows is usually the first clue.

## 15.6 The N+1 query problem

```py
for order in session.query(Order).all():          # 1 query
    print(order.customer.name)                    # + 1 query per order

for order in session.query(Order).options(joinedload(Order.customer)):
    print(order.customer.name)                    # 1 query in total
```

ORMs make this easy to write and hard to see. Log the SQL in development, and count queries per request in tests.

## 15.7 Beyond relational

| Type | Examples | Use when | Avoid when |
|---|---|---|---|
| Relational | PostgreSQL, MySQL, SQLite | **The default** for business data | Extreme write volume with simple access |
| Key-value | Redis, DynamoDB | Caches, sessions, counters | Ad-hoc questions |
| Document | MongoDB, Firestore | Nested data read as one unit | Many joins across documents |
| Wide-column | Cassandra, ScyllaDB | Very high write throughput, known queries | Joins, changing queries |
| Graph | Neo4j, Neptune | Many-step relationships | Simple tables |
| Search | Elasticsearch, OpenSearch | Full text and logs | Being the source of truth |
| Time series | Prometheus, TimescaleDB, InfluxDB | Metrics, sensors | General business data |
| Vector | pgvector, Qdrant, Milvus | Semantic search | Exact relational queries |
| Columnar | ClickHouse, BigQuery, Snowflake, DuckDB | Aggregates over billions of rows | Frequent single-row updates |

**OLTP** systems handle many small reads and writes and store rows together. **OLAP** systems scan huge tables for totals and store columns together, for the reason shown in [section 6.7](../part-2/06-computer-architecture.md#67-real-problem-a-report-that-takes-10-seconds). Most companies run both and copy data across.

## 15.8 Real problem: the orders page that takes five seconds

**Situation.** The page "your latest 50 orders" loaded instantly at launch. Two years and one million orders later it takes five seconds. Someone suggests moving to a NoSQL database.

**Model.** Page time is the sum over all queries of round trip plus execution:

$$
T = \sum_{i=1}^{q} \left(t_{\text{network}} + t_{\text{execute},i}\right)
$$

So there are two separate questions: **how many** queries, and **how much work** does each do?

**Analysis.** The SQL log shows 51 queries for one page: one for the list, then one per order for its items. Neither `orders.customer_id` nor `items.order_id` has an index. Reproduce it with realistic data:

```python
import time

db.executescript("""
CREATE TABLE o (id INTEGER PRIMARY KEY, customer_id INT, placed INT);
CREATE TABLE i (order_id INT, sku INT, qty INT);
WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 200000)
INSERT INTO o SELECT x, x * 7919 % 2000, x FROM n;
INSERT INTO i SELECT id, id % 500, 1 FROM o UNION ALL SELECT id, id % 700, 2 FROM o;
""")
LIST = "SELECT id FROM o WHERE customer_id = 42 ORDER BY placed DESC LIMIT 50"

def n_plus_1():
    for (oid,) in db.execute(LIST).fetchall():
        db.execute("SELECT * FROM i WHERE order_id = ?", (oid,)).fetchall()

def one_query():
    db.execute(f"SELECT * FROM i WHERE order_id IN ({LIST})").fetchall()

def ms(f):
    t = time.perf_counter(); f()
    return (time.perf_counter() - t) * 1e3

print(f"no index:   N+1 {ms(n_plus_1):7.1f} ms   one query {ms(one_query):6.1f} ms")
db.execute("CREATE INDEX o_customer ON o (customer_id, placed)")
db.execute("CREATE INDEX i_order ON i (order_id)")
print(f"with index: N+1 {ms(n_plus_1):7.1f} ms   one query {ms(one_query):6.1f} ms")
```

```text title="Example output"
no index:   N+1   758.7 ms   one query   48.6 ms
with index: N+1     0.4 ms   one query    0.1 ms
```

SQLite runs inside the program, so there is no network here. Add a 1 ms round trip to a real database server and the N+1 version carries at least 51 ms even with perfect indexes.

| Fix | What it removes |
|---|---|
| Index on `items(order_id)` | 50 full scans, the largest cost by far |
| Index on `orders(customer_id, placed)` | The first scan **and** the sort, because the index is already in date order |
| One query instead of 51 | 50 network round trips |

**Decision.** Add both indexes, then remove the N+1. In PostgreSQL use `CREATE INDEX CONCURRENTLY`, so that writes are not blocked while it builds. Add a test that fails if this page runs more than a few queries. A new database would have cost months and would need the same indexes.

**Where the model breaks.** The planner may still choose a scan for a customer with a huge share of the orders. Indexes also slow writes, so check insert times after adding them. If the page stays slow with a good plan, look at the volume of data sent and at waiting for locks.

## Pitfalls

- **`NULL` logic.** `NULL = NULL` is not true, so use `IS NULL`. `COUNT(col)` skips nulls and `COUNT(*)` does not. `NOT IN` with a `NULL` in the list returns nothing at all.
- **Building SQL from strings**, which allows SQL injection ([Chapter 36](../part-6/36-web-security.md)). Always pass parameters.
- **Money in a `FLOAT` column.** Use `NUMERIC` or whole minor units.
- **Foreign keys without an index.** PostgreSQL does not create one for you, and deletes and joins become slow.

## Interview questions

??? question "Write a query for the top 3 products by revenue in each month."

    ```sql
    WITH monthly AS (
        SELECT date_trunc('month', o.placed) AS month, p.name,
               SUM(oi.qty * p.price) AS revenue
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN products p     ON p.id = oi.product_id
        GROUP BY 1, 2),
    ranked AS (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY month ORDER BY revenue DESC) AS r
        FROM monthly)
    SELECT month, name, revenue FROM ranked WHERE r <= 3;
    ```

    Mention ties: `RANK()` would keep products that share third place.

??? question "What is the difference between WHERE and HAVING?"

    `WHERE` filters rows before grouping. `HAVING` filters groups afterwards, so it can use aggregates.

??? question "How does an index speed up a query, and what does it cost?"

    A B+ tree finds a key in three or four page reads instead of scanning the table. It costs disk space, and extra work on every insert, update and delete.

??? question "Explain 1NF, 2NF and 3NF."

    One value per cell. Every non-key column depends on the whole key. No non-key column depends on another non-key column. See [section 15.4](#154-normalisation) for an example.

??? question "When would you choose MongoDB or Cassandra over PostgreSQL?"

    MongoDB when data is naturally one nested document and rarely joined. Cassandra for very high write rates with queries known in advance by partition key. Otherwise start with PostgreSQL, which also stores JSON.

??? question "What is the N+1 problem?"

    One query fetches a list and then one more runs for every item. Fix it with a join or a batched `IN` query.

??? question "You added an index and the query is still slow. Why might that be?"

    The query matches too many rows, a function or type cast hides the column, the index has the wrong column order, statistics are out of date, or the time is spent elsewhere, for example waiting for a lock. `EXPLAIN ANALYZE` tells them apart.

!!! abstract "On the job"

    Schema design and slow queries appear in every backend and data role. SQL screening is common even for ML positions.
