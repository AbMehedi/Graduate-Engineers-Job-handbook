---
description: Pipelines, deployment strategies, zero-downtime migrations and Terraform, with the statistics of a canary release.
---

# 24. CI/CD and Infrastructure as Code

CI/CD turns "it works on my machine" into an automatic, repeatable path from commit to production. Infrastructure as code does the same for servers and networks.
{ .lead }

Core for **DevOps / SRE**, important for **backend** engineers
{ .meta }

## 24.1 Definitions

| Term | Meaning |
|---|---|
| Continuous integration | Everyone merges to the main branch often, and each change is built and tested automatically |
| Continuous delivery | Every passing build *could* go to production. A person decides |
| Continuous deployment | Every passing build *does* go to production |
| Artifact | The fixed result of a build, such as a container image |

## 24.2 A pipeline

```mermaid
flowchart TD
    A["Push or pull request"] --> B["Lint and types"] --> C["Unit tests"] --> D["Build one image"]
    D --> E["Integration tests"] --> F["Security scan"] --> G["Deploy to staging"]
    G --> H["Smoke tests"] --> I{"Approval?"} --> J["Canary: 5% of traffic"]
    J -->|metrics good| K["100%"]
    J -->|metrics bad| L["Roll back"]
```

**Build once and promote the same artifact.** If you rebuild for production, you ship something you never tested.

**Order steps by cost.** Suppose linting takes 1 minute and end-to-end tests 20, and 30% of pushes fail linting. Running lint first saves $0.3 \times 20 = 6$ minutes per push on average.

## 24.3 A GitHub Actions workflow

```yaml title=".github/workflows/ci.yml"
name: ci
on:
  pull_request:
  push: {branches: [main]}
permissions: {contents: read}          # least privilege for every job
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:17
        env: {POSTGRES_PASSWORD: test}
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready --health-interval 5s --health-retries 10
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v6
        with: {python-version: "3.13", cache: pip}
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: ruff check . && ruff format --check .
      - run: mypy src
      - run: pytest --cov=src --cov-fail-under=80
        env: {DATABASE_URL: "postgresql://postgres:test@localhost:5432/postgres"}

  image:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions: {contents: read, packages: write}
    steps:
      - uses: actions/checkout@v7
      - run: echo "$TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
        env: {TOKEN: "${{ secrets.GITHUB_TOKEN }}"}
      - run: |
          image="ghcr.io/${GITHUB_REPOSITORY,,}:$GITHUB_SHA"
          docker build -t "$image" .
          docker push "$image"
```

!!! warning "Third-party actions run with your secrets"

    A tag such as `@v1` can be moved to different code at any time. In March 2026, attackers took over the popular `aquasecurity/trivy-action`, a security scanner, and [pointed almost all of its version tags at malicious code](https://www.aquasec.com/blog/trivy-supply-chain-attack-what-you-need-to-know/) that stole secrets from CI jobs. **Pin third-party actions to a full commit SHA**, let a bot propose updates, and give each job the fewest permissions it needs.

**Secrets in CI.** Keep them in the CI secret store and scope them to an environment. Better still, use OpenID Connect: the job proves its identity to the cloud and receives a credential that expires within the hour, so there is no long-lived key to steal.

## 24.4 Deployment strategies

| Strategy | How | Rollback | Risk | Cost |
|---|---|---|---|---|
| Recreate | Stop the old, start the new | Redeploy | Downtime | Lowest |
| Rolling | Replace a few instances at a time | Gradual | Old and new run together | Low |
| Blue-green | Start a full second environment, then switch | Instant | Low | Double capacity for a while |
| Canary | Send a small share of traffic to the new version | Fast | Few users affected | Needs good metrics |
| Feature flag | Ship the code switched off | Flip the switch | Low | Old flags must be removed |
| Shadow | Copy traffic, discard the answers | Not needed | None for users | Double compute. Beware of side effects |

**Deploying** means putting code in production. **Releasing** means showing it to users. Feature flags separate the two, so a deployment can be routine.

### Changing a database without downtime

During a rolling deployment, old and new code run at the same time, so the schema must suit both. Use **expand and contract**. To rename `name` to `full_name`:

| Step | Change | Old code works? | New code works? |
|:-:|---|:-:|:-:|
| 1 | Add `full_name`, allowing `NULL` | Yes | |
| 2 | Deploy code that writes **both**, reads `name` | Yes | Yes |
| 3 | Copy old rows in small batches | Yes | Yes |
| 4 | Deploy code that reads `full_name` | Yes | Yes |
| 5 | Deploy code that no longer writes `name` | | Yes |
| 6 | Drop `name` in a later release | | Yes |

Each step can be undone on its own. A single `RENAME COLUMN` would break every old instance the moment it ran.

## 24.5 Infrastructure as code

| Tool | Style | Notes |
|---|---|---|
| Terraform, OpenTofu | Declarative HCL | Many providers. A state file records what exists |
| Pulumi, AWS CDK | Python, TypeScript and others | Real languages, similar model |
| CloudFormation, Bicep | The provider's own | Closely tied to one cloud |
| Ansible | Task lists over SSH | Good for configuring existing servers |
| Helm, Kustomize | Kubernetes manifests | Templates and overlays |

**Declarative** tools compare what you describe with what exists, then apply the difference. Running them twice changes nothing the second time.

```hcl title="main.tf"
terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
  }
  backend "s3" {                      # shared state, never in Git
    bucket       = "acme-tf-state"
    key          = "orders/prod.tfstate"
    region       = "ap-southeast-1"
    encrypt      = true
    use_lockfile = true               # stops two people applying at once
  }
}

variable "env" { type = string }

resource "aws_s3_bucket" "uploads" {
  bucket = "acme-orders-uploads-${var.env}"
  tags   = { owner = "orders-team", env = var.env }
}

resource "aws_s3_bucket_versioning" "uploads" {
  bucket = aws_s3_bucket.uploads.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_public_access_block" "uploads" {
  bucket                  = aws_s3_bucket.uploads.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
```

```bash
terraform init
terraform fmt -check && terraform validate
terraform plan -var env=staging -out plan.bin     # read this in the pull request
terraform apply plan.bin                          # applies exactly that plan
```

In a plan, look first for **`must be replaced`** and **`destroy`**. Renaming a resource in code looks harmless, but Terraform reads it as "delete the old one, create a new one". For a database, that means losing the data. Use a `moved` block for renames and `prevent_destroy` on anything that holds data.

The state file can contain passwords in plain text, so encrypt it and restrict who can read it. Use separate state per environment, make every change through code, and run a scheduled plan to detect **drift**, the changes someone made by hand.

## 24.6 GitOps

Git holds the desired state of the cluster. A controller such as Argo CD or Flux watches the repository and makes the cluster match. Deploying is merging a pull request that changes an image tag. Rolling back is reverting it. The Git history is the audit log.

## 24.7 Measuring delivery

[DORA](https://dora.dev/guides/dora-metrics/) currently uses five metrics:

| Metric | Question |
|---|---|
| Change lead time | How long from commit to production? |
| Deployment frequency | How often do we deploy? |
| Failed deployment recovery time | How quickly do we recover from a bad deployment? |
| Change fail rate | What share of deployments need immediate repair? |
| Deployment rework rate | What share of deployments are unplanned fixes? |

Its research keeps finding that **speed and stability go together**. The best teams do well on all of them.

!!! example "Worked example: why small releases are safer"

    Suppose each change has a 2% chance of causing a failure.

    - One release with 50 changes fails with probability $1 - 0.98^{50} \approx 64\%$, and there are 50 suspects.
    - One release with a single change fails with probability 2%, and there is one suspect.

    The expected number of faults is the same, one per 50 changes. What shrinks is the size of each incident and the time needed to find the cause.

## 24.8 Real problem: how long should the canary run?

**Situation.** A team sends 5% of traffic to each new version for two minutes, sees no alarm, and promotes it to everyone. Last week a release with a tenfold error rate passed this check. Was the canary unlucky, or could it never have worked?

**Model.** The number of errors in a short window follows a Poisson distribution ([Chapter 3](../part-1/03-probability-statistics.md)). Traffic is 20 requests per second. The normal error rate is 0.1%, and the bad version's is 1%. Let $n$ be the number of requests the canary receives:

$$
\text{errors, good} \sim \text{Poisson}(0.001\,n)
\qquad
\text{errors, bad} \sim \text{Poisson}(0.01\,n)
$$

**Analysis.** In two minutes, 5% of traffic is $20 \times 0.05 \times 120 = 120$ requests. The bad version produces 1.2 errors on average, and

$$
P(\text{no errors at all}) = e^{-1.2} \approx 30\%
$$

A release that is ten times worse has a 30% chance of looking **perfect**. And if one error does appear, nobody can say whether it is noise.

So choose a rule and work out how much traffic it needs. *Roll back when errors reach $k$*, where $k$ is picked so that a good version is rejected at most 1% of the time:

```python
from scipy.stats import poisson

def canary(n, good=0.001, bad=0.01, false_alarm=0.01):
    k = 1
    while poisson.sf(k - 1, good * n) > false_alarm:   # P(good version >= k errors)
        k += 1
    return k, poisson.sf(k - 1, bad * n)               # P(bad version is caught)

for minutes in (2, 10, 15, 20, 30):
    n = 20 * 0.05 * 60 * minutes
    k, caught = canary(n)
    print(f"{minutes:3d} min {n:6.0f} requests: roll back at {k} errors, "
          f"catches {caught:4.0%}")
```

```text title="Output"
  2 min    120 requests: roll back at 2 errors, catches  34%
 10 min    600 requests: roll back at 4 errors, catches  85%
 15 min    900 requests: roll back at 5 errors, catches  95%
 20 min   1200 requests: roll back at 5 errors, catches  99%
 30 min   1800 requests: roll back at 7 errors, catches 100%
```

<figure markdown="span">
![Chance of catching a bad release against canary duration, for error rates of 1 percent and 0.3 percent. The 1 percent curve passes 95 percent in about 15 minutes. The 0.3 percent curve is only near 64 percent after an hour](../assets/figures/ch24-canary.svg)
<figcaption>Large regressions show up in minutes, small ones do not. The steps appear because the rollback threshold must be a whole number of errors.</figcaption>
</figure>

**Decision.** Run the canary for **20 minutes** and roll back automatically at 5 errors. Waiting time is not the only setting. Going from 5% to 20% of traffic gives the same evidence in 5 minutes, but four times as many users meet the bug. A good compromise is to go in steps: 5% for 20 minutes, then 25%, then everyone.

Compare the canary with a **fresh group of old instances running at the same time**, not with yesterday's average. Otherwise a problem at a payment provider will look like a bad release.

**Where the model breaks.** Errors come in clusters, so real false alarms are more frequent than Poisson predicts. A canary also cannot see slow problems such as memory leaks, or features used by few customers. A rise from 0.1% to 0.3% needs more than two hours at this traffic, so rely on fast rollback *after* full release for those.

## Pitfalls

- **A pipeline so slow that people avoid it.** Aim for under 10 minutes before merge.
- **Migrations that break the version still running.**
- **Printing secrets in CI logs.**
- **Having no tested way back.** Practise the rollback before you need it.

## Interview questions

??? question "What is the difference between continuous delivery and continuous deployment?"

    In delivery, each passing build is ready and a person approves the release. In deployment, it goes to production automatically.

??? question "Compare blue-green and canary deployments."

    Blue-green switches all traffic between two full environments, with instant rollback and double capacity. Canary moves traffic gradually and relies on metrics to limit the number of users affected.

??? question "How do you change a schema without downtime?"

    Expand and contract: add the new structure, write to both, copy old data, switch reads, stop writing the old one, then remove it. Every step must work with the version before it.

??? question "What is Terraform state and why keep it remote?"

    It maps your code to real resources. Remote state is shared, locked against simultaneous changes and backed up. It stays out of Git because it may contain secrets.

??? question "What belongs in a CI pipeline for a Python service?"

    Lint, type check, unit tests, build one image, integration tests, scan, push, deploy to staging, smoke test, then a gradual production rollout with automatic rollback.

??? question "Your canary saw no errors. Is the release safe?"

    Only if it received enough traffic. With $n$ requests and no errors, you can be 95% confident only that the error rate is below about $3/n$ (the rule of three). For 120 requests, that is 2.5%.

!!! abstract "On the job"

    DevOps interviews nearly always include "walk me through a pipeline you built". Build one for a portfolio project and be ready to defend each stage.
