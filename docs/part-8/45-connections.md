---
description: One image upload traced through every layer of the book, with a working miniature and a fault that hides in the arithmetic.
---

# 45. How Everything Connects

"Upload an image and get a prediction" sounds like one feature. It touches nearly every chapter of this book. Following one request from end to end shows why broad foundations matter and where each specialist fits.
{ .lead }

For **every role**
{ .meta }

## 45.1 The system

<figure markdown="span">
![The AI image service. On top, a request goes from browser through CDN and load balancer to the images API, which stores the image and writes a job and an event to PostgreSQL in one transaction. Below, the event passes through a queue to a GPU worker, which fetches the image from object storage and writes the result back to PostgreSQL](../assets/figures/ch45-system.svg)
<figcaption>The top row answers the user in milliseconds with a job number. The bottom row does the slow work and saves the result.</figcaption>
</figure>

Underneath everything run Linux containers on Kubernetes, delivered by CI/CD from Terraform ([Chapters 20–24](../part-4/20-linux.md)). Metrics, logs and traces watch it ([25](../part-4/25-reliability.md)). Identity, TLS and a threat model protect it ([33–39](../part-6/33-security-fundamentals.md)).

| Step | What happens | Knowledge | Chapters |
|:-:|---|---|---|
| 1 | The browser finds the address, opens TCP and TLS, sends `POST /v1/images` | DNS, TCP, TLS, HTTP | [10](../part-2/10-computer-networks.md), [34](../part-6/34-cryptography.md) |
| 2 | CDN, WAF and load balancer choose a healthy copy | Load balancing, network security | [23](../part-4/23-cloud.md), [35](../part-6/35-network-security.md) |
| 3 | The API checks token, permission and rate limit | Authentication, token bucket | [5](../part-1/05-data-structures.md), [38](../part-6/38-iam.md) |
| 4 | It checks type and size and stores the image under a random key | Input validation, storage | [36](../part-6/36-web-security.md), [37](../part-6/37-os-security.md) |
| 5 | It writes a job **and** an event in one transaction and returns `202` | Transactions, outbox | [16](../part-3/16-transactions.md), [17](../part-3/17-api-design.md) |
| 6 | A worker receives the event, perhaps twice | Queues, idempotency | [8](../part-2/08-concurrency.md), [11](../part-2/11-distributed-systems.md) |
| 7 | It resizes the image and runs the model on a GPU | Linear algebra, CNNs, precision | [1](../part-1/01-mathematics.md), [28](../part-5/28-deep-learning.md), [30](../part-5/30-computer-vision.md), [31](../part-5/31-numerical-methods.md) |
| 8 | It saves the result once | Conditional update | [15](../part-3/15-databases.md), [16](../part-3/16-transactions.md) |
| 9 | The client asks for the result | Polling, caching | [17](../part-3/17-api-design.md) |
| 10 | Each step reports metrics, logs and traces | Observability | [25](../part-4/25-reliability.md) |
| 11 | New versions roll out in stages | CI/CD, canaries | [24](../part-4/24-cicd-iac.md) |
| 12 | Model quality is watched and compared | Evaluation | [27](../part-5/27-machine-learning.md), [32](../part-5/32-experimental-design.md) |
| 13 | Images are deleted after their purpose is served | Privacy, ethics | [39](../part-6/39-threat-modelling.md), [43](../part-7/43-ethics.md) |

## 45.2 Why asynchronous?

The model needs half a second on an expensive GPU. Inside the HTTP request, it would occupy a connection the whole time, and a sudden crowd would turn into timeouts. The queue separates a fast, cheap front from slow, costly workers:

!!! example "Worked example: a burst of 600 images in 10 seconds"

    Normal traffic is 10 images per second, and the workers can process 16 per second.

    **Without a queue:** 60 images per second arrive and 16 are processed. After a few seconds, about 73% of the requests time out.

    **With a queue:** during the burst the backlog grows to $(60 - 16) \times 10 = 440$ jobs. Afterwards it shrinks by $16 - 10 = 6$ per second, so it is gone after about 73 seconds. The last person in the queue waits

    $$
    \frac{440}{16} \approx 28 \text{ s}
    $$

    Nobody receives an error. The queue turns *failure* into *waiting*.

## 45.3 A working miniature

The essence fits on one page. SQLite plays the database, a list plays the queue, and the queue delivers every message **twice** to show that this does no harm:

```python
import sqlite3

db = sqlite3.connect(":memory:", isolation_level=None)
db.executescript("""
  CREATE TABLE jobs   (id INTEGER PRIMARY KEY, owner TEXT, image TEXT,
                       status TEXT DEFAULT 'queued', label TEXT);
  CREATE TABLE outbox (job_id INTEGER, sent INT DEFAULT 0);
""")
storage, queue, dead, model_runs = {}, [], [], 0

def upload(owner, image: bytes):                       # the API
    key = f"uploads/{owner}/{len(storage)}"
    storage[key] = image
    db.execute("BEGIN")                                # job and event: both or neither
    job = db.execute("INSERT INTO jobs (owner, image) VALUES (?, ?)", (owner, key)).lastrowid
    db.execute("INSERT INTO outbox (job_id) VALUES (?)", (job,))
    db.execute("COMMIT")
    return 202, job

def relay():                                           # outbox to queue
    for (job,) in db.execute("SELECT job_id FROM outbox WHERE sent = 0").fetchall():
        queue.extend([{"job": job, "tries": 0}] * 2)   # duplicates do happen
        db.execute("UPDATE outbox SET sent = 1 WHERE job_id = ?", (job,))

def model(image):
    global model_runs
    model_runs += 1
    if image == b"broken": raise ValueError("cannot decode")
    return "cat" if b"cat" in image else "dog"

def work():                                            # the worker
    while queue:
        m = queue.pop(0)
        key, status = db.execute("SELECT image, status FROM jobs WHERE id = ?",
                                 (m["job"],)).fetchone()
        if status != "queued": continue                # already finished: skip
        try:
            db.execute("UPDATE jobs SET status = 'done', label = ? "
                       "WHERE id = ? AND status = 'queued'", (model(storage[key]), m["job"]))
        except ValueError:
            if m["tries"] < 2: queue.append({**m, "tries": m["tries"] + 1})
            else:
                db.execute("UPDATE jobs SET status = 'failed' WHERE id = ?", (m["job"],))
                dead.append(m["job"])

def result(job, user):                                 # the API again
    row = db.execute("SELECT status, label FROM jobs WHERE id = ? AND owner = ?",
                     (job, user)).fetchone()
    return row or 404

for owner, img in (("alice", b"a cat"), ("bob", b"a dog"), ("bob", b"broken")):
    print(owner, upload(owner, img))
print("before the worker:", result(1, "alice"))
relay(); work()
print("after the worker: ", [result(j, u) for j, u in ((1, "alice"), (2, "bob"), (3, "bob"))])
print("alice asks for bob's job:", result(2, "alice"))
print("messages delivered: 6, model runs:", model_runs, " given up:", dead)
```

```text title="Output"
alice (202, 1)
bob (202, 2)
bob (202, 3)
before the worker: ('queued', None)
after the worker:  [('done', 'cat'), ('done', 'dog'), ('failed', None)]
alice asks for bob's job: 404
messages delivered: 6, model runs: 7  given up: [3]
```

Find these ideas in the code: the outbox (one transaction), at-least-once delivery, the idempotent worker, limited retries with a dead-letter list, and the ownership check that answers 404. In production, the parts are named PostgreSQL, SQS or Kafka, S3 and PyTorch. The logic stays the same.

## 45.4 One symptom, many layers

*"Predictions take 5 minutes instead of 5 seconds."*

| Possible cause | How to check | Chapter |
|---|---|---|
| More work arrives than the workers can do | Queue length and age | [11](../part-2/11-distributed-systems.md), [25](../part-4/25-reliability.md) |
| Workers crash on large images | `kubectl get pods`, exit code 137 | [9](../part-2/09-memory-management.md), [22](../part-4/22-containers.md) |
| No new GPU machines | Events of waiting pods, cloud quota | [22](../part-4/22-containers.md), [23](../part-4/23-cloud.md) |
| The new model is slower, or runs on the CPU | Time per model version | [28](../part-5/28-deep-learning.md) |
| Storage or database is slow | Trace of one request | [25](../part-4/25-reliability.md) |
| One bad message is retried for ever | Retry counts, dead-letter queue | [11](../part-2/11-distributed-systems.md) |

## 45.5 Who is responsible for what

| Role | Owns |
|---|---|
| Backend | API, data model, transactions, life of a job |
| ML | Model, preprocessing, evaluation, drift |
| Platform, SRE | Clusters, delivery, scaling, monitoring, SLOs |
| Security | Threat model, login design, uploads, incidents |
| Data | Event pipelines, analytics, data quality |
| **Everybody** | Reading each other's dashboards and documents |

## 45.6 Real problem: half a per cent of the images

**Situation.** On Tuesday, predictions suddenly take minutes. The queue grows. CPU and GPU are *less* busy than usual. The number of uploads is normal. On Monday, an app update allowed "photos in original quality". Someone proposes to double the number of workers.

**Model.** There are 8 workers, 10 images arrive per second, and each takes 0.5 s. So $10 \times 0.5 = 5$ workers are needed, and 62% are busy. That is comfortable.

Now the evidence: worker pods restart with exit code 137 (out of memory). One phone photo with 108 megapixels needs, as 32-bit floats with three channels,

$$
108 \times 10^6 \times 3 \times 4 \text{ B} \approx 1.3 \text{ GB}
$$

which is more than the worker has. Only 1 image in 200 is so large. Can so few cause this?

**Analysis.** Count the **worker time** for each image, not the images. A crash costs 40 seconds until the pod is ready again, and the queue retries each message 5 times:

```python
arrive, workers, normal, share = 10, 8, 0.5, 0.005
bad = 5 * 40                                          # five tries, 40 s each

average = (1 - share) * normal + share * bad
print(f"worker time per image: {average:.2f} s instead of {normal} s")
print(f"workers needed: {arrive * average:.1f}, available: {workers}")

done = workers / average                              # images finished per second
print(f"finished: {done:.1f}/s, so the queue grows by {arrive - done:.1f}/s")
print(f"waiting time reaches 5 minutes after {300 * done / (arrive - done) / 60:.0f} minutes")
print(f"share of worker time spent on the bad 0.5%: {share * bad / average:.0%}")
```

```text title="Output"
worker time per image: 1.50 s instead of 0.5 s
workers needed: 15.0, available: 8
finished: 5.3/s, so the queue grows by 4.7/s
waiting time reaches 5 minutes after 6 minutes
share of worker time spent on the bad 0.5%: 67%
```

Half a per cent of the images uses **two thirds** of all worker time. It explains each observation: the queue grows, the processors are idle (pods are restarting) and the number of uploads is normal.

Doubling the workers to 16 would just be enough today, at twice the price, and it would break again when the share rises from 0.5% to 0.6%.

**Decision.**

1. **Now:** at most 2 tries for a job that kills its worker, then the dead-letter queue. This alone lowers the need from about 15 to 9 workers.
2. **Today:** read the dimensions from the file's header, *before* the job is created. Reject more than 50 megapixels with a clear message, or make the image smaller in a separate step with enough memory. The model uses only 224 × 224 pixels anyway.
3. **This week:** alerts on the **age of the oldest message** and on restarts. Both would have reported the fault within minutes.
4. **In the process:** the app team changed an input of another system. A contract test with a maximum image ([Chapter 18](../part-3/18-testing.md)) would have found it on Monday.

**Look at how many chapters it took:** memory per number (6, 9), exit codes (21, 22), retries (11), utilisation (3, 25), validation (36), tests (18), and the discipline to calculate before buying (4). No single specialist sees the entire picture alone.

**Where the model breaks.** It uses averages. In reality a crash also kills the good images in the same batch, so the loss is greater. Kubernetes waits longer and longer between restarts, up to five minutes, which makes it worse again. The calculation gives a lower bound. That is enough to choose the right repair.

## Pitfalls

- **Optimising your own layer** while the fault is in the next one.
- **Adding machines before you know the cause.**
- **Unlimited retries.** One bad message can occupy an entire system.
- **Changes at the edge without telling those behind it.**

## Interview questions

??? question "Explain what happens when a user uploads an image for a prediction."

    Give the 30-second version first (upload, job, queue, worker, result), then offer to go deeper into any step.

??? question "Why is the job written together with an outbox event?"

    Otherwise the process could stop between saving the job and sending the message. The job would then never run, or an event would exist without a job.

??? question "The queue delivers a message twice. What happens?"

    The worker checks the status and updates with a condition, so the second delivery changes nothing.

??? question "Predictions have become slow. Where do you start?"

    With what changed and with the age of the queue. Then compare needed and available worker time, look for restarts, and follow one slow request through its trace.

??? question "How can 0.5% of the inputs overload a system?"

    If each costs hundreds of times more than a normal one. Load is the number of items *times* the cost of each.

!!! abstract "On the job"

    Engineers who move confidently between layers, or who know which specialist to ask which question, are those on whom teams rely.
