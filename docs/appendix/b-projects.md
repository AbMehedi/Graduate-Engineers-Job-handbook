---
description: Six portfolio projects that lead to interviews, with what each must include.
---

# B. Portfolio Projects that Get Interviews

Two or three complete projects, deployed, tested and documented, are worth more than ten unfinished ones. Each of these is a part of the system in [Chapter 45](../part-8/45-connections.md).
{ .lead }

| Project | Shows | Must include |
|---|---|---|
| **Order or booking API** that never oversells | Backend, databases, transactions | FastAPI, PostgreSQL, idempotency keys, cursor pagination, a test with 100 simultaneous buyers, Docker, CI |
| **Asynchronous image or document service** | Backend, ML, infrastructure | Upload, queue, worker, results, a dashboard, a load test with numbers |
| **Bangla text or meme classifier** | ML research | Data card, splits by source, baselines, 5 seeds, ablations, error analysis, model card |
| **Assistant over documents (RAG)** | LLM applications | Hybrid search, sources, 100 test questions, recall and faithfulness measured separately |
| **Platform as code** | DevOps, cloud | Terraform, Kubernetes or ECS, GitHub Actions with OIDC, alerts, a runbook, a cost estimate |
| **Security lab** | Security | A vulnerable branch, a repaired branch, tests that prove each repair, a STRIDE model, detection rules |

## Choosing

```mermaid
flowchart TD
    A{"Which role?"} -->|Backend| B["Order API"]
    A -->|ML, research| C["Classifier"]
    A -->|AI applications| D["RAG assistant"]
    A -->|DevOps, SRE| E["Platform as code"]
    A -->|Security| F["Security lab"]
    B --> G["then: image service"]
    C --> G
    D --> G
    E --> H["then: deploy someone's API with it"]
    F --> I["then: review your own API"]
```

The second project should **connect** to the first. "I built an API, then its platform, then attacked it" is a story. Three unrelated projects are a list.

## When is it finished?

- [ ] One command starts it on a new computer
- [ ] The README shows the problem, a diagram and a result **with a number**
- [ ] CI runs the tests on each push
- [ ] It has been used by someone other than you
- [ ] You wrote down one decision you would make differently today
- [ ] There are no secrets in the history

## What makes one stand out

| Ordinary | Memorable |
|---|---|
| "Handles concurrency" | 100 simultaneous requests for 10 seats: exactly 10 sold. Here is the test |
| "High accuracy" | 0.74 macro-F1 ± 0.01 over 5 seeds, against 0.69 for the best baseline |
| "Scalable" | 850 requests per second at p95 = 90 ms on one small server. The bottleneck is the connection pool |
| "Secure" | Six attacks as tests: fail before the repair, pass after |

The numbers here are examples of *form*. Yours must come from your own measurements, however modest. An honest 40 requests per second with an explanation impresses more than a claimed 10,000.
