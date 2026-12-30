---
description: SLOs and error budgets, observability, alerting and scaling, and why an overloaded service may never recover by itself.
---

# 25. Monitoring, Reliability and Scalability

Reliability is a feature you design, measure and budget for. Define what "working" means for users, set a target, spend the remaining error budget on change, and instrument the system so that you can explain any failure.
{ .lead }

Core for **DevOps / SRE**, important for **backend** engineers
{ .meta }

## 25.1 Vocabulary

| Term | Meaning |
|---|---|
| Availability | Share of time, or of requests, for which the service works |
| Fault tolerance | Continuing to work when a component fails |
| Redundancy | Spare components, so that no single failure is fatal |
| MTBF, MTTR | Mean time between failures, mean time to recovery |
| RPO | How much **data** you may lose in a disaster, measured in time |
| RTO | How long you may be **down** in a disaster |
| Observability | Being able to explain the system's inner state from its outputs |

Availability follows from two numbers:

$$
A = \frac{\text{MTBF}}{\text{MTBF} + \text{MTTR}}
$$

A service that fails every 30 days and takes 1 hour to restore has $720/721 = 99.86\%$. Recovering in 5 minutes gives 99.99%. **Halving recovery time is worth as much as halving the number of failures**, and is usually easier.

## 25.2 SLIs, SLOs and error budgets

- **SLI**, the indicator: a measurement. "Share of checkout requests that succeed within 400 ms."
- **SLO**, the objective: an internal target. "99.9% over 30 days."
- **SLA**, the agreement: a contract with penalties, set looser than the SLO.
- **Error budget**: $100\% - \text{SLO}$. The amount of failure you have agreed to accept.

| Target | Downtime per 30 days | Per year |
|---|:-:|:-:|
| 99% | 7.2 hours | 3.65 days |
| 99.9% | 43.2 minutes | 8.76 hours |
| 99.95% | 21.6 minutes | 4.38 hours |
| 99.99% | 4.3 minutes | 52.6 minutes |
| 99.999% | 26 seconds | 5.3 minutes |

A budget settles the argument between speed and safety. While budget remains, ship features. When it is spent, work on reliability. A target of 100% would forbid every change, and users could not notice it, because their own connections fail more often than that.

!!! example "Worked example: spending a budget"

    An API serves 10 million requests in 30 days with an SLO of 99.9%. The budget is $10^7 \times 0.001 = 10{,}000$ failed requests.

    A bad deployment fails 20% of requests for 15 minutes. Traffic averages $10^7 / 43{,}200 \approx 231$ requests per minute:

    $$
    231 \times 15 \times 0.20 \approx 694 \text{ failures} \approx 7\% \text{ of the budget}
    $$

    The team can afford about 14 such incidents a month. That sounds like a lot, which may mean the SLO is too loose for a checkout.

[Section 11.1](../part-2/11-distributed-systems.md#111-why-distribute-at-all) covers how availability multiplies across dependencies.

## 25.3 Metrics, logs and traces

| Signal | What it is | Best for | Tools |
|---|---|---|---|
| Metrics | Numbers over time, cheap to keep | **Detecting** a problem, trends | Prometheus, CloudWatch |
| Traces | One request's path with timings | **Locating** the slow part | OpenTelemetry, Jaeger, Tempo |
| Logs | Detailed records of events | **Explaining** what happened | Loki, OpenSearch |

| Method | Watch | For |
|---|---|---|
| Golden signals | Latency, traffic, errors, saturation | Any service with users |
| RED | Rate, errors, duration | Request-driven services |
| USE | Utilisation, saturation, errors | Resources: CPU, disk, connection pools |

!!! warning "Never average percentiles"

    The mean of two servers' p99 values is not the p99 of both together. Prometheus histograms avoid this. Each server counts requests per latency *bucket*, counts can be added, and the percentile is computed at the end. An average latency also hides pain: 99 requests at 50 ms and one at 5 s average 100 ms, which describes nobody's experience.

## 25.4 Instrumenting a service

```py title="metrics.py"
import random, time
from prometheus_client import Counter, Histogram, start_http_server

REQUESTS = Counter("http_requests_total", "Requests", ["route", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Latency", ["route"],
                    buckets=[0.05, 0.1, 0.25, 0.5, 1, 2.5])

def handle_checkout():
    with LATENCY.labels(route="/checkout").time():
        time.sleep(random.lognormvariate(-2.5, 0.6))        # simulated work
        status = "500" if random.random() < 0.01 else "200"
    REQUESTS.labels(route="/checkout", status=status).inc()

if __name__ == "__main__":
    start_http_server(9100)                 # Prometheus reads :9100/metrics
    while True:
        handle_checkout()
```

```promql
# share of requests that failed, over 5 minutes
sum(rate(http_requests_total{status=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))

# 95th percentile latency
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))
```

Keep labels to values with few possibilities. Using a user ID as a label creates one time series *per user* and can bring the monitoring system down.

**Structured logs** are JSON with consistent fields, so you can filter and count them:

```python
import json, logging, sys

class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"level": record.levelname, "msg": record.getMessage(),
                           **getattr(record, "ctx", {})})

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("orders")
log.addHandler(handler); log.setLevel(logging.INFO)

log.info("order created", extra={"ctx": {"request_id": "4bf92f", "order_id": 501,
                                         "duration_ms": 87}})
```

```text title="Output"
{"level": "INFO", "msg": "order created", "request_id": "4bf92f", "order_id": 501, "duration_ms": 87}
```

The request ID links a log line to its trace and to the logs of other services. Never log passwords, tokens or card numbers, and mask personal data.

A **trace** shows where the time went. Each step is a *span*:

| Span | Duration | Note |
|---|---:|---|
| gateway | 820 ms | whole request |
| ↳ orders service | 780 ms | |
| ↳ ↳ database query | 35 ms | |
| ↳ ↳ payment service | 690 ms | **look here** |

## 25.5 Alerts that people trust

- Alert on **symptoms** users feel, such as errors and latency, not on every possible cause. CPU at 80% may be perfectly healthy.
- Each page must be urgent, actionable and real. Everything else is a ticket.
- Link every alert to a **runbook**: what it means, how to check, how to limit the damage.
- Review noisy alerts every week. Tired people miss the real one.

**Burn-rate alerts** connect alerts to the budget. A burn rate of 1 uses the budget in exactly 30 days. The share used in a time window is

$$
\text{budget used} = \text{burn rate} \times \frac{\text{window}}{30 \text{ days}}
$$

| Burn rate | Window | Budget used | Action |
|:-:|:-:|:-:|---|
| 14.4 | 1 hour | 2% | Wake someone up |
| 6 | 6 hours | 5% | Wake someone up |
| 1 | 3 days | 10% | Open a ticket |

With a 99.9% SLO, a burn rate of 14.4 means 1.44% of requests are failing.

## 25.6 Scaling

**Little's law** holds for any stable system, whatever its distribution:

$$
L = \lambda W
$$

$L$ is the average number of requests in progress, $\lambda$ the arrival rate and $W$ the average time each one spends in the system.

!!! example "Worked example: sizing a connection pool"

    2,000 requests per second, each holding a database connection for 15 ms:

    $$
    L = 2000 \times 0.015 = 30 \text{ connections in use on average}
    $$

    Allow for bursts and use about 50 in total, divided among all servers. If the database slows and each query takes 150 ms, the same traffic needs **300** connections. That is how one slow dependency uses up every pool.

Waiting time rises sharply as utilisation nears 100%, as the queueing example in [section 3.7](../part-1/03-probability-statistics.md) showed. Plan for 60–70% at peak.

| Technique | What it scales |
|---|---|
| Stateless application behind a load balancer | Request throughput |
| Caching (CDN, Redis, in process) | Reads, latency |
| Read replicas | Database reads |
| Sharding | Database writes and size |
| Queues and workers | Bursty or slow work |
| Rate limits, load shedding | Survival under overload |
| Graceful degradation | Core features while extras are off |

## 25.7 Incidents

During an incident: declare it, name one person to coordinate, and **reduce the damage first** (roll back, switch over, turn a feature off). Send updates at fixed times. Look for the root cause once users are safe.

Afterwards, write a **blameless postmortem**: timeline, impact, contributing causes, what went well, and actions with owners and dates. If the conclusion is "someone made a mistake", ask why the system let one mistake cause an outage. More in [Chapter 39](../part-6/39-threat-modelling.md).

## 25.8 Real problem: the service that would not recover

**Situation.** An order service can handle 1,000 requests per second and normally receives 800. Its database fails for 5 minutes and comes back. All health checks are green, the CPUs are at 100%, and yet users still see errors an hour later. Restarting everything fixes it. Why did it not recover by itself?

**Model.** Requests that arrived during the outage are waiting in a queue. After the repair, spare capacity must work through them:

$$
\text{backlog} = 800 \times 300 = 240{,}000
\qquad
\text{time to clear} = \frac{240{,}000}{1000 - 800} = 1{,}200 \text{ s} = 20 \text{ min}
$$

At normal load the service has only 20% to spare, so a 5-minute outage needs 20 minutes of recovery. That is bad, but it still ends. Something else makes it worse.

**Analysis.** Users wait 10 seconds and then give up. With 240,000 requests ahead in a first-come, first-served queue, a new request waits

$$
\frac{240{,}000}{1000} = 240 \text{ s} \gg 10 \text{ s}
$$

By the time the server reaches a request, its user has gone. **All of the server's work is wasted.** Throughput looks perfect at 1,000 per second, while **goodput**, the answers someone still wants, is zero. And users who gave up press "retry", which adds load. If retries raise arrivals from 800 to 1,000 or more, the backlog never shrinks at all.

This is a **metastable failure**: the trigger has gone, but the overload keeps itself alive.

```python
from collections import deque

def simulate(capacity=1000, load=800, retry=0.5, timeout=10, drop_expired=False):
    """One step per second. Returns useful answers per second over time."""
    queue, good, gave_up = deque(), [], deque([0] * timeout)
    for t in range(1500):
        arrivals = load + int(retry * gave_up.popleft())
        queue.append([t, arrivals])
        room = 0 if 60 <= t < 360 else capacity       # database down for 5 min
        useful = 0
        while room and queue:
            born, n = queue[0]
            alive = t - born < timeout
            if not alive and drop_expired:
                queue.popleft(); continue             # nobody is waiting: skip it
            done = min(n, room)
            room -= done
            useful += done if alive else 0
            queue[0][1] -= done
            if queue[0][1] == 0: queue.popleft()
        good.append(useful)
        gave_up.append(max(0, arrivals - useful))     # rough count of unhappy users
    return good

plain, shed = simulate(), simulate(drop_expired=True)
for minute in (0, 5, 7, 15, 24):
    s = minute * 60 + 30
    print(f"minute {minute:2d}: plain queue {plain[s]:4d}/s   skip expired {shed[s]:4d}/s")
```

```text title="Output"
minute  0: plain queue  800/s   skip expired  800/s
minute  5: plain queue    0/s   skip expired    0/s
minute  7: plain queue    0/s   skip expired  800/s
minute 15: plain queue    0/s   skip expired  800/s
minute 24: plain queue    0/s   skip expired  800/s
```

<figure markdown="span">
![Useful answers per second over 25 minutes. Both fall to zero during the outage from minute 1 to 6. The version that skips expired requests returns at once, and the plain queue stays at zero](../assets/figures/ch25-recovery.svg)
<figcaption>The same outage and the same hardware. The only difference is whether the server works on requests nobody is waiting for.</figcaption>
</figure>

**Decision.**

1. **Bound the queue.** Hold no more work than can be finished before the timeout: $1000 \times 10 = 10{,}000$ requests. Beyond that, answer `503` at once.
2. **Skip expired work.** Pass a deadline with each request and check it before starting.
3. **Limit retries** at the client with backoff, jitter and a budget, for example at most 10% extra traffic.
4. **Write it in the runbook**: "If CPU is high and errors continue after the cause is fixed, reduce traffic or clear the queue." That is why the restart worked. It emptied the queue.

**Where the model breaks.** The simulation is deliberately simple: one queue, a fixed service time and a rough model of retries. Real systems have queues in many places, including load balancers, thread pools and connection pools, and each needs a limit. Test it properly by overloading a staging system and watching whether it recovers.

## Pitfalls

- **Alerting on causes**, so that people learn to ignore the pager.
- **Dashboards that show averages only.**
- **Unbounded queues and unlimited retries.**
- **Never testing failover or restoring a backup.** An untested backup is a hope, not a plan.

## Interview questions

??? question "What is the difference between an SLI, an SLO and an SLA?"

    The SLI is the measurement, the SLO your internal target for it, and the SLA a contract with consequences.

??? question "How much downtime does 99.9% allow per month?"

    About 43 minutes in 30 days.

??? question "When do you use metrics, logs and traces?"

    Metrics to detect a problem, traces to locate it, logs to explain it.

??? question "p99 latency doubled after a release, but p50 did not change. What do you check?"

    Something that affects few requests: a slow dependency on one path, lock contention, garbage collection, cache misses, one bad host, or one large customer. Break p99 down by host, route and customer.

??? question "What makes a good alert?"

    It reflects something users feel, needs action now, links to a runbook and is rarely false.

??? question "Use Little's law to size a worker pool."

    Workers busy = arrival rate × time per job. At 50 jobs per second and 0.4 s each, 20 workers are busy on average. Provide about 30 to keep utilisation near 67%.

??? question "A service stays down after the original fault is repaired. What could be happening?"

    Overload that sustains itself: a backlog of expired requests, retry storms or empty caches. Shed load or drain the queue, then add limits and deadlines.

!!! abstract "On the job"

    SRE and platform interviews centre on this chapter. In a backend role, adding metrics and runbooks is one of the fastest ways to earn trust.
