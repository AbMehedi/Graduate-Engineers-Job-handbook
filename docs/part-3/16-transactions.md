---
description: ACID, anomalies, isolation levels, locking and MVCC, ending with a double-booked clinic appointment.
---

# 16. Database Transactions and Concurrency

A transaction makes several operations succeed or fail as one. Isolation levels decide how much simultaneous transactions may see of each other. Together they separate a correct bank from one that occasionally creates money.
{ .lead }

Core for **backend** engineers, a favourite topic in **fintech** interviews
{ .meta }

## 16.1 ACID

| Property | Promise | How databases deliver it |
|---|---|---|
| **A**tomicity | All or nothing | Undo information and the write-ahead log |
| **C**onsistency | Constraints hold before and after | Constraints, plus your own logic |
| **I**solation | Simultaneous transactions do not corrupt each other | Locks, row versions (MVCC) |
| **D**urability | Committed data survives a crash | The log is flushed to disk before commit returns |

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE accounts (id INTEGER PRIMARY KEY, balance INT CHECK (balance >= 0));
INSERT INTO accounts VALUES (1, 500), (2, 100);""")

def transfer(src, dst, amount):
    with db:                                  # commit, or roll back on an error
        db.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, dst))
        db.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (amount, src))

def balances():
    return db.execute("SELECT balance FROM accounts ORDER BY id").fetchall()

transfer(1, 2, 200); print("after 200: ", balances())
try:
    transfer(1, 2, 9999)                      # the credit runs, then the debit fails
except sqlite3.IntegrityError as e:
    print("refused:   ", e)
print("after 9999:", balances())
```

```text title="Output"
after 200:  [(300,), (300,)]
refused:    CHECK constraint failed: balance >= 0
after 9999: [(300,), (300,)]
```

The second transfer had already credited account 2 when the debit broke the rule. The rollback removed the credit too.

### The write-ahead log

Changes are first appended to a sequential log and flushed, and only later written to the tables. After a crash, the database **redoes** committed work found in the log and discards the rest. This is safe *and* fast, because one sequential append replaces many scattered writes. The same log feeds replication and point-in-time recovery.

## 16.2 What can go wrong

| Anomaly | What happens | Example |
|---|---|---|
| Dirty read | You read uncommitted data | You see a transfer that is later rolled back |
| Non-repeatable read | The same row changes between two reads | A balance changes in the middle of a report |
| Phantom read | The same query returns new rows | A second `COUNT` finds one more order |
| Lost update | Two read-modify-write cycles overwrite each other | Two clerks add stock, one addition vanishes |
| Write skew | Two transactions read the same data, write **different** rows and together break a rule | Two doctors both go off call, leaving nobody |

## 16.3 Isolation levels

| Level | Dirty read | Non-repeatable read | Phantom | Notes |
|---|:-:|:-:|:-:|---|
| Read uncommitted | Possible | Possible | Possible | PostgreSQL treats it as read committed |
| Read committed | No | Possible | Possible | Default in PostgreSQL and Oracle |
| Repeatable read | No | No | Possible in the standard | Default in MySQL InnoDB. PostgreSQL's snapshot also prevents phantoms |
| Serializable | No | No | No | As if run one at a time. May abort, and you must retry |

The standard's table does not mention the two anomalies that cost companies the most:

| Level in PostgreSQL | Lost update | Write skew |
|---|:-:|:-:|
| Read committed | **Possible** | **Possible** |
| Repeatable read | Detected, one transaction aborts | **Possible** |
| Serializable | Prevented | Prevented |

Level names do not mean the same thing in every product. Check the documentation of the database you use.

## 16.4 The lost update and its fixes

```mermaid
sequenceDiagram
    participant T1
    participant DB as stock = 10
    participant T2
    T1->>DB: SELECT stock (10)
    T2->>DB: SELECT stock (10)
    T1->>DB: UPDATE stock = 9, COMMIT
    T2->>DB: UPDATE stock = 9, COMMIT
    Note over DB: two sold, but stock says 9
```

**Fix 1: one atomic statement.** Use this whenever the change fits in one statement.

```sql
UPDATE products SET stock = stock - 1 WHERE id = 7 AND stock > 0;
-- 0 rows affected means sold out
```

**Fix 2: pessimistic locking.** Lock the row while you decide.

```sql
BEGIN;
SELECT stock FROM products WHERE id = 7 FOR UPDATE;   -- others wait here
UPDATE products SET stock = 9 WHERE id = 7;
COMMIT;
```

**Fix 3: optimistic locking.** Take no lock, but detect the conflict with a version number.

```python
db.executescript("""
CREATE TABLE products (id INTEGER PRIMARY KEY, stock INT, version INT);
INSERT INTO products VALUES (7, 10, 1);""")

def read():
    return db.execute("SELECT stock, version FROM products WHERE id = 7").fetchone()

def write(stock, version):
    with db:
        return db.execute("""UPDATE products SET stock = ?, version = version + 1
                             WHERE id = 7 AND version = ?""", (stock, version)).rowcount

(s1, v1), (s2, v2) = read(), read()           # both clerks see 10, version 1
print("clerk 1 wrote", write(s1 - 1, v1), "row")
print("clerk 2 wrote", write(s2 - 1, v2), "rows, so must re-read")
s2, v2 = read()
print("clerk 2 wrote", write(s2 - 1, v2), "row; stock is", read()[0])
```

```text title="Output"
clerk 1 wrote 1 row
clerk 2 wrote 0 rows, so must re-read
clerk 2 wrote 1 row; stock is 8
```

| Approach | Best when | Cost |
|---|---|---|
| Atomic statement | The change fits in one statement | Almost none: use it by default |
| Pessimistic lock | Conflicts are likely | Waiting, risk of deadlock |
| Optimistic version | Conflicts are rare, or a person is editing a form | Retries |
| Serializable | The rule spans several rows | Aborted transactions to retry |

!!! example "Worked example: when does optimistic locking stop working?"

    Suppose each attempt conflicts with probability $c$. The number of attempts until success follows a geometric distribution with mean $1/(1-c)$.

    | Conflict chance $c$ | 5% | 50% | 90% |
    |---|:-:|:-:|:-:|
    | Average attempts | 1.05 | 2 | 10 |

    With rare conflicts it is nearly free. On a hot row each write does ten times the work, and those retries raise the conflict rate further. Switch to a lock or an atomic update there.

## 16.5 How isolation is implemented

**Two-phase locking.** A transaction collects locks as it goes and, in the common strict form, holds them until it ends. Reads take shared locks and writes take exclusive ones. It is correct, but readers and writers block each other.

**Multi-version concurrency control (MVCC)** is used by PostgreSQL, InnoDB and Oracle. An update keeps the old version of the row for as long as someone may need it. Each transaction reads from a consistent **snapshot**:

| Version of row 7 | Created by | Replaced by | Transaction 115 sees | Transaction 130 sees |
|---|:-:|:-:|:-:|:-:|
| stock = 10 | tx 100 | tx 120 | this one | |
| stock = 9 | tx 120 | | | this one |

Transaction 115 took its snapshot before 120 committed, so it still reads 10. **Readers do not block writers, and writers do not block readers.** Two *writers* of the same row still wait for each other.

The price is old versions that must be cleaned up. PostgreSQL's `VACUUM` does this, and one transaction left open for hours prevents it. Tables then grow and slow down, which is a frequent production incident.

## 16.6 Deadlocks

```text
T1: UPDATE accounts … WHERE id = 1    (locks row 1)
T2: UPDATE accounts … WHERE id = 2    (locks row 2)
T1: UPDATE accounts … WHERE id = 2    waits for T2
T2: UPDATE accounts … WHERE id = 1    waits for T1 → deadlock
```

The database finds the cycle and aborts one of them. Prevent it as in [section 8.6](../part-2/08-concurrency.md#86-deadlock): always touch rows in the same order, for example by ascending ID. Keep transactions short and retry the aborted one.

## 16.7 Transactions across services

One database transaction cannot span two services with separate databases.

- **Two-phase commit**: a coordinator asks everyone to prepare, then to commit. It is correct, but participants hold their locks if the coordinator dies at the wrong moment.
- **Saga**: a chain of local transactions, each with a compensating action. Book the flight, book the hotel, charge the card. If the charge fails, cancel the hotel and the flight.
- **Transactional outbox**: save the business row and an event row together, and let a relay publish the event.

```sql
BEGIN;
INSERT INTO orders (id, customer_id, total) VALUES (501, 1, 4300);
INSERT INTO outbox (aggregate_id, event_type, payload)
VALUES (501, 'OrderPlaced', '{"total": 4300}');
COMMIT;   -- both rows or neither
```

The relay may publish an event twice after a crash, so consumers must be idempotent.

A saga is not isolated. Between its steps, other users can see a booked flight without a hotel. Design states such as *pending* so that this is meaningful.

## 16.8 Real problem: two patients, one appointment

**Situation.** A clinic's booking system checks for overlapping appointments and then inserts the new one, all inside a transaction. Twice a week two patients still arrive for the same time. The developer insists: "It is in a transaction, so it cannot happen."

```sql
BEGIN;
SELECT count(*) FROM appointments
WHERE doctor_id = 5 AND starts < '10:30' AND ends > '10:00';   -- 0: free
INSERT INTO appointments (doctor_id, starts, ends, patient_id)
VALUES (5, '10:00', '10:30', 81);
COMMIT;
```

**Model.** Name the anomaly before choosing a fix. Both transactions read the same condition ("no overlap"), then write **different new rows**. No row is updated twice, so this is **write skew**, not a lost update.

**Analysis.** Test each familiar tool against it:

| Tool | Does it help? |
|---|---|
| Transaction at read committed | No. Neither transaction sees the other's uncommitted row |
| `SELECT … FOR UPDATE` on the appointments | No. When the slot is free, there is **no row to lock** |
| Repeatable read (PostgreSQL) | No. It allows write skew |
| `UNIQUE (doctor_id, starts)` | Partly. It catches 10:00 and 10:00, but not 10:00–10:30 and 10:15–10:45 |
| Serializable, with retries | Yes |
| Lock the *doctor* row first | Yes. Bookings for one doctor then run one at a time |
| Exclusion constraint | Yes, enforced by the database for every program |

Two intervals overlap when each starts before the other ends: $s_1 < e_2$ and $s_2 < e_1$. PostgreSQL can enforce exactly that:

```sql
CREATE EXTENSION btree_gist;
ALTER TABLE appointments ADD CONSTRAINT no_overlap
EXCLUDE USING gist (doctor_id WITH =, tsrange(starts, ends) WITH &&);
```

If all appointments use a fixed grid, there is a version for any database: store one row per 15-minute slot and let a primary key decide.

```python
db.executescript("""
CREATE TABLE slots (doctor INT, slot INT, patient TEXT, PRIMARY KEY (doctor, slot));""")

def is_free(doctor, start, end):              # minutes since midnight
    return not db.execute("SELECT 1 FROM slots WHERE doctor = ? AND slot >= ? AND slot < ?",
                          (doctor, start, end)).fetchone()

def book(doctor, start, end, patient):
    try:
        with db:                              # all slots or none
            db.executemany("INSERT INTO slots VALUES (?, ?, ?)",
                           [(doctor, s, patient) for s in range(start, end, 15)])
        return "booked"
    except sqlite3.IntegrityError:
        return "slot just taken, please choose another"

a_sees, b_sees = is_free(5, 600, 630), is_free(5, 615, 645)   # both check first
print("both saw a free slot:", a_sees and b_sees)
print("A 10:00-10:30:", book(5, 600, 630, "A"))
print("B 10:15-10:45:", book(5, 615, 645, "B"))
print("slots held:", db.execute("SELECT count(*) FROM slots").fetchone()[0])
```

```text title="Output"
both saw a free slot: True
A 10:00-10:30: booked
B 10:15-10:45: slot just taken, please choose another
slots held: 2
```

B's insert failed on the shared 10:15 slot, and the rollback also released 10:30.

**Decision.** Add the exclusion constraint, because it protects the data even from scripts and future services. Keep the check as well: it gives a friendly message in the common case. Before adding the constraint, find and resolve existing overlaps, or the command will fail.

**Where the model breaks.** Real schedules have cancelled appointments, breaks and doctors at two locations. Add a `WHERE (status <> 'cancelled')` clause to the constraint and store times with a time zone.

## Pitfalls

- **Read-modify-write in application code** at the default isolation level.
- **Calling an external API inside a transaction.** Locks are held for as long as that service takes to answer.
- **Assuming the ORM wraps each request in a transaction.** Check the settings.
- **Not retrying** deadlocks and serialization failures. They are normal, not bugs.

## Interview questions

??? question "How does a database stay consistent under concurrent transactions?"

    Isolation through locks or row versions, constraints that every transaction must satisfy, and a write-ahead log for atomicity and durability. The application adds atomic updates, locks or version checks where the default level is too weak.

??? question "Explain each isolation level and what it prevents."

    Read committed prevents dirty reads. Repeatable read also prevents a row changing between two reads. Serializable prevents every anomaly, as if transactions ran one after another. Mention that lost updates remain possible at read committed.

??? question "What is MVCC, and why does it help read-heavy workloads?"

    The database keeps several versions of a row and each transaction reads from a snapshot. Readers and writers do not block each other. Old versions must be cleaned up.

??? question "Two users buy the last ticket at the same moment. Design the fix."

    `UPDATE … SET seats = seats - 1 WHERE id = ? AND seats > 0` and check the row count. For numbered seats, a unique constraint on (show, seat).

??? question "How do you keep data consistent across two services?"

    A saga with compensating actions, an outbox for reliable events, and idempotent consumers. Reconcile regularly.

??? question "What is write skew? Give an example."

    Two transactions read the same condition and write different rows, and together break a rule. Two doctors each see that the other is on call and both sign off. Use serializable isolation, lock a common row or add a constraint.

!!! abstract "On the job"

    Payments, stock, bookings and any other code that moves money or limited resources depend on this chapter.
