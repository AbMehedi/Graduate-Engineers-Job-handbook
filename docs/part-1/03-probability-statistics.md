---
description: Bayes' theorem, latency percentiles, A/B testing and the traps that produce false conclusions, all worked with numbers.
---

# 3. Probability and Statistics

Probability is how engineers reason when they are not certain. If you remember one result, make it the base-rate effect: a 99% accurate detector for a rare event is usually wrong when it fires.
{ .lead }

Core for **ML / AI** and **research** engineers
{ .meta }

## 3.1 The rules

$$
\begin{aligned}
\text{Range} \quad & 0 \le P(A) \le 1 \\[6pt]
\text{Either} \quad & P(A \cup B) = P(A) + P(B) - P(A \cap B) \\[6pt]
\text{Conditional} \quad & P(A \mid B) = \frac{P(A \cap B)}{P(B)}, \quad P(B) > 0 \\[6pt]
\text{Both} \quad & P(A \cap B) = P(A \mid B)\,P(B) \\[6pt]
\text{Both, if independent} \quad & P(A \cap B) = P(A)\,P(B)
\end{aligned}
$$

**Independence is an assumption, not a default.** Disks in one rack, servers in one availability zone and logins from one botnet fail or act together.

!!! example "Worked example: two replicas that share a rack"

    Each replica is unavailable 1% of the time. What is the chance both are down?

    **If failures are independent:** $0.01 \times 0.01 = 0.0001$, or 0.01%.

    **If they share a rack that is itself down 0.1% of the time**, that outage is part of each replica's 1%. Let $p$ be the rate at which a replica fails on its own:

    $$
    0.99 = (1 - 0.001)(1 - p) \;\Longrightarrow\; p \approx 0.00901
    $$

    $$
    P(\text{both down}) = \underbrace{0.001}_{\text{rack}} + \underbrace{0.999 \times 0.00901^2}_{\text{both on their own}} \approx 0.00108
    $$

    That is about **11 times worse** than the independent estimate, and nearly all of it comes from the shared cause.

## 3.2 Bayes' theorem

$$
P(A \mid B) = \frac{P(B \mid A)\,P(A)}{P(B)}
\qquad
P(B) = P(B \mid A)P(A) + P(B \mid \lnot A)P(\lnot A)
$$

Read it as **posterior = likelihood × prior ÷ evidence**. You start with a belief, see evidence and update.

!!! example "Worked example: an alert fires. Is it a real attack?"

    An intrusion detector flags 99% of real attacks (**sensitivity**) and clears 99% of normal sessions (**specificity**). One session in 1,000 is an attack.

    **By counting.** Picture 100,000 sessions:

    ```mermaid
    flowchart TD
        A["100,000 sessions"] --> B["100 attacks"]
        A --> C["99,900 normal"]
        B --> D["99 flagged<br/>true positives"]
        B --> E["1 missed<br/>false negative"]
        C --> F["999 flagged<br/>false positives"]
        C --> G["98,901 cleared<br/>true negatives"]
    ```

    There are $99 + 999 = 1{,}098$ alerts, of which 99 are real: $99 / 1{,}098 \approx 9\%$.

    **By formula.** The same answer:

    $$
    P(\text{attack} \mid \text{alert})
    = \frac{0.99 \times 0.001}{0.99 \times 0.001 + 0.01 \times 0.999}
    = \frac{0.00099}{0.01098} \approx 0.090
    $$

    About ten out of every eleven alerts are false alarms.

<figure markdown="span">
![Posterior probability against base rate. At a 0.1 percent base rate it is 9 percent with 99 percent specificity and 50 percent with 99.9 percent specificity](../assets/figures/ch03-posterior.svg)
<figcaption>Sensitivity is 99% on both curves. For rare events, improving specificity helps most.</figcaption>
</figure>

```python
def posterior(prior, sensitivity=0.99, specificity=0.99):
    true_alerts = sensitivity * prior
    false_alerts = (1 - specificity) * (1 - prior)
    return true_alerts / (true_alerts + false_alerts)

for prior in (0.001, 0.01, 0.1):
    print(f"base rate {prior:5.1%}: P(attack | alert) = {posterior(prior):.1%}")

second = posterior(posterior(0.001))
print(f"after two independent alerts: {second:.1%}")
```

```text title="Output"
base rate  0.1%: P(attack | alert) = 9.0%
base rate  1.0%: P(attack | alert) = 50.0%
base rate 10.0%: P(attack | alert) = 91.7%
after two independent alerts: 90.7%
```

The last line shows why correlating signals works. A second, independent alert raises 9% to about 91%, because the first posterior becomes the new prior.

!!! warning "Accuracy hides this"

    A model that always answers "normal" is 99.9% accurate here and catches no attacks. For rare events, use precision, recall, the precision-recall curve and the cost of each error type.

## 3.3 Distributions to recognise

| Distribution | Models | Mean | Variance | Engineering example |
|---|---|:-:|:-:|---|
| Bernoulli($p$) | One yes/no trial | $p$ | $p(1-p)$ | Did this user convert? |
| Binomial($n, p$) | Successes in $n$ trials | $np$ | $np(1-p)$ | Conversions in an A/B test |
| Poisson($\lambda$) | Events in a fixed interval | $\lambda$ | $\lambda$ | Requests per second |
| Exponential($\lambda$) | Wait between Poisson events | $1/\lambda$ | $1/\lambda^2$ | Time to the next request |
| Normal($\mu, \sigma^2$) | Sums of many small effects | $\mu$ | $\sigma^2$ | Measurement noise, sample means |
| Uniform($a, b$) | All values equally likely | $\frac{a+b}{2}$ | $\frac{(b-a)^2}{12}$ | Random jitter in retries |
| Log-normal, Pareto | Rare, very large values | varies | can be infinite (Pareto) | Latency, file sizes |

!!! example "Worked example: capacity planning with a Poisson model"

    A service receives 3 requests per second on average and can handle 5. How often is it overloaded?

    $$
    P(X = k) = \frac{\lambda^k e^{-\lambda}}{k!}
    \qquad
    P(X > 5) = 1 - e^{-3}\sum_{k=0}^{5}\frac{3^k}{k!}
    $$

    The terms for $k = 0, \dots, 5$ are $1 + 3 + 4.5 + 4.5 + 3.375 + 2.025 = 18.4$, and $e^{-3} \approx 0.0498$, so

    $$
    P(X > 5) \approx 1 - 0.0498 \times 18.4 \approx 0.084
    $$

    Average load is only 60% of capacity, yet about one second in twelve is overloaded.

### Expected value, variance and decisions

The **expected value** is the long-run average, and the **variance** measures spread around it:

$$
\mathbb E[X] = \sum_x x\,P(X = x)
\qquad
\operatorname{Var}(X) = \mathbb E\bigl[(X - \mathbb E[X])^2\bigr]
$$

Expected values always add: $\mathbb E[X + Y] = \mathbb E[X] + \mathbb E[Y]$, even for dependent variables. Variances add only when the variables are uncorrelated. Expected value is what turns a probability into a decision.

!!! example "Worked example: at what fraud probability should a payment be blocked?"

    A model outputs $p$, the probability that a payment is fraud. Letting fraud through costs \$200. Blocking a genuine customer costs about \$10 in support and lost goodwill.

    $$
    \text{expected cost of allowing} = 200p
    \qquad
    \text{expected cost of blocking} = 10(1 - p)
    $$

    Block when allowing costs more:

    $$
    200p > 10(1 - p) \;\Longrightarrow\; p > \frac{10}{210} \approx 4.8\%
    $$

    The right threshold is about 5%, not the default 50%. It comes from the costs, not from the model. This works only if the model is **calibrated**, meaning that of the payments it scores at 5%, about 5% really are fraud.

### Latency is not normal

Real latency is skewed to the right with a long tail. The mean hides the users who wait longest, so production systems report percentiles such as p50, p95 and p99.

<figure markdown="span">
![Histogram of simulated latency with markers at p50 33 ms, mean 40 ms, p95 89 ms and p99 133 ms](../assets/figures/ch03-latency.svg)
<figcaption>The p99 is four times the median, and the mean describes neither. Values above 160 ms are not drawn.</figcaption>
</figure>

```python
import numpy as np

rng = np.random.default_rng(1)
latency_ms = rng.lognormal(mean=3.5, sigma=0.6, size=100_000)
p50, p95, p99 = np.percentile(latency_ms, [50, 95, 99])
print(f"mean={latency_ms.mean():.0f}  p50={p50:.0f}  p95={p95:.0f}  p99={p99:.0f}")
print(f"100 calls: {1 - 0.99**100:.0%} chance that at least one exceeds the p99")
```

```text title="Output"
mean=40  p50=33  p95=89  p99=133
100 calls: 63% chance that at least one exceeds the p99
```

The second line explains why tail latency gets so much attention. When one page fans out to many services, the rare slow call becomes the common case.

## 3.4 Descriptive statistics

$$
\bar x = \frac1n\sum_{i=1}^n x_i
\qquad
s^2 = \frac{1}{n-1}\sum_{i=1}^n (x_i - \bar x)^2
\qquad
r_{xy} = \frac{\sum_i (x_i - \bar x)(y_i - \bar y)}{\sqrt{\sum_i (x_i - \bar x)^2}\,\sqrt{\sum_i (y_i - \bar y)^2}}
$$

Use $n$ when you have the whole population and $n - 1$ when you have a sample. In NumPy, `np.var(x)` divides by $n$ and `np.var(x, ddof=1)` divides by $n - 1$. In pandas, `.var()` divides by $n - 1$ by default.

??? abstract "Derivation: why n − 1?"

    The sample mean $\bar x$ sits closer to the sample than the true mean $\mu$ does, so squared distances from it come out too small. Expanding around $\mu$ shows by how much:

    $$
    \sum_i (x_i - \bar x)^2 = \sum_i (x_i - \mu)^2 - n(\bar x - \mu)^2
    $$

    Take expectations, using $\mathbb E[(x_i - \mu)^2] = \sigma^2$ and $\mathbb E[(\bar x - \mu)^2] = \sigma^2/n$:

    $$
    \mathbb E\Bigl[\sum_i (x_i - \bar x)^2\Bigr] = n\sigma^2 - n\cdot\frac{\sigma^2}{n} = (n-1)\sigma^2
    $$

    Dividing by $n - 1$ therefore gives an unbiased estimate of $\sigma^2$.

The median and percentiles resist outliers. The mean and variance do not. Correlation measures **linear** association only: for $y = x^2$ with $x$ symmetric around zero, $r = 0$ even though $y$ is fully determined by $x$.

### Why averages can be trusted: two limit theorems

Take $n$ independent measurements with mean $\mu$ and finite variance $\sigma^2$.

- **Law of large numbers.** The sample mean $\bar x$ approaches $\mu$ as $n$ grows.
- **Central limit theorem.** The distribution of $\bar x$ approaches a normal curve, whatever the shape of the original data:

$$
\bar x \;\approx\; \mathcal N\!\left(\mu,\ \frac{\sigma^2}{n}\right)
\qquad
SE = \frac{\sigma}{\sqrt n}
$$

<figure markdown="span">
![Density of the mean of 1, 5 and 30 exponential values. One value gives a decaying curve, 5 give a skewed hump, 30 give a narrow bell around 1](../assets/figures/ch03-clt.svg)
<figcaption>Averages of a very skewed distribution (exponential, mean 1). By n = 30 the mean is nearly normal.</figcaption>
</figure>

The $\sqrt n$ has a price: **halving the error takes four times the data.** The theorem is also the reason a test on conversion rates can use a normal curve, even though each visitor is only a yes or a no.

It describes the **mean**, not the data. Averaging a million latencies does not make latency normal, and it says nothing about the p99.

## 3.5 From sample to claim

A hypothesis test asks how surprising the data would be if nothing had changed.

1. State $H_0$ (no difference) and $H_1$ (there is a difference).
2. Choose the significance level $\alpha$, the power and the sample size **before** collecting data.
3. Compute the test statistic and its p-value.
4. If $p < \alpha$, reject $H_0$. Report the effect size and a confidence interval, not only "significant".

!!! example "Worked example: did the new checkout help?"

    The old page converted 480 of 10,000 visitors and the new page 560 of 10,000.

    **Step 1. Observed difference:** $0.056 - 0.048 = 0.008$, or 0.8 percentage points.

    **Step 2. Pooled rate under $H_0$:** $\hat p = \dfrac{480 + 560}{20{,}000} = 0.052$

    **Step 3. Standard error:**

    $$
    SE = \sqrt{\hat p(1 - \hat p)\left(\tfrac1{n_1} + \tfrac1{n_2}\right)}
    = \sqrt{0.052 \times 0.948 \times 0.0002} \approx 0.00314
    $$

    **Step 4. Test statistic:** $z = 0.008 / 0.00314 \approx 2.55$, which gives a two-sided $p \approx 0.011$.

    **Step 5. 95% confidence interval**, using the unpooled standard error of 0.00314:

    $$
    0.008 \pm 1.96 \times 0.00314 \approx [0.18\%,\ 1.42\%]
    $$

    There is evidence of an improvement, but its size is uncertain. It could be barely worth shipping or a very large win.

<figure markdown="span">
![A bell curve centred on zero with the areas beyond plus and minus 2.55 shaded](../assets/figures/ch03-ztest.svg)
<figcaption>The p-value is the shaded area: how often chance alone would produce a z at least this far from zero.</figcaption>
</figure>

```python
from math import ceil, sqrt
from scipy.stats import norm

def ab_test(x1, n1, x2, n2, alpha=0.05):
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    z = (p2 - p1) / sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    half = norm.ppf(1 - alpha / 2) * sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return z, 2 * norm.sf(abs(z)), (p2 - p1 - half, p2 - p1 + half)

def sample_size(p1, p2, alpha=0.05, power=0.8):
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return ceil(z**2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)

z, p, (low, high) = ab_test(480, 10_000, 560, 10_000)
print(f"z={z:.2f}  p={p:.4f}  95% CI=[{low:.2%}, {high:.2%}]")
print("visitors needed per arm:", sample_size(0.048, 0.056))
```

```text title="Output"
z=2.55  p=0.0108  95% CI=[0.18%, 1.42%]
visitors needed per arm: 12088
```

The last line is a warning. To detect a lift of this size with 80% power, the test needed about 12,100 visitors per arm, not 10,000. It reached significance, but a repeat could easily miss.

| Term | What it means | Common misreading |
|---|---|---|
| p-value | Probability of data at least this extreme if $H_0$ is true | "The probability that $H_0$ is true" |
| 95% confidence interval | The method captures the true value in 95% of repeated samples | "95% chance the value is in this interval" |
| Type I error ($\alpha$) | False positive: claiming an effect that is not there | |
| Type II error ($\beta$) | False negative: missing a real effect | "No significant result means no effect" |
| Power ($1 - \beta$) | Chance of detecting a real effect of a given size | |

## 3.6 Reasoning traps

**Correlation is not causation.** Ice-cream sales and drownings both rise in summer because heat drives both. Randomised experiments, or careful causal methods, are needed to establish a cause.

**Simpson's paradox.** A pattern in every subgroup can reverse in the total. A 1986 study of kidney stone treatments is the classic real case:

| | Treatment A | Treatment B | Better |
|---|:-:|:-:|:-:|
| Small stones | 81 / 87 = **93%** | 234 / 270 = 87% | A |
| Large stones | 192 / 263 = **73%** | 55 / 80 = 69% | A |
| All patients | 273 / 350 = 78% | 289 / 350 = **83%** | B |

A is better in both groups but looks worse overall, because doctors gave A mostly to the harder, large-stone cases.

**Peeking.** Checking a test repeatedly and stopping at the first $p < 0.05$ inflates false positives.

<figure markdown="span">
![False-positive rate rising from 5 percent with one look to 28 percent with 30 looks](../assets/figures/ch03-peeking.svg)
<figcaption>Simulation of 200,000 tests with no real effect. Looking 30 times turns a 5% error rate into 28%.</figcaption>
</figure>

**Multiple comparisons.** Test 20 independent metrics at $\alpha = 0.05$ when nothing has changed, and the chance of at least one false "win" is $1 - 0.95^{20} \approx 64\%$. Bonferroni correction tests each one at $\alpha / 20 = 0.0025$. Controlling the false discovery rate is less strict.

**Survivorship bias.** Studying only the servers that are still running hides the ones that failed.

## 3.7 Real problem: why did the service slow down with 10% of its capacity spare?

**Situation.** An API server can process 100 requests per second, so each takes 10 ms on average. After a marketing campaign, traffic rises from 50 to 90 requests per second. Average response time jumps from 20 ms to 100 ms and users complain. The dashboard shows 90% utilisation, and the team argues that there is still 10% spare. What is going on?

**Model.** Requests arrive at random at rate $\lambda$ and are served one at a time at rate $\mu$. If arrivals are Poisson and service times are exponential, this is the **M/M/1 queue**. Utilisation is $\rho = \lambda / \mu$.

**Analysis.** For $\rho < 1$ the average time in the system, waiting plus service, is

$$
W = \frac{1}{\mu - \lambda}
$$

??? abstract "Derivation of the response time"

    Let $p_n$ be the long-run probability of having $n$ requests in the system. In a steady state, moves from $n$ to $n+1$ must balance moves back:

    $$
    \lambda p_n = \mu p_{n+1} \;\Longrightarrow\; p_n = \rho^n p_0 = (1 - \rho)\rho^n
    $$

    The average number in the system is

    $$
    L = \sum_{n=0}^{\infty} n(1-\rho)\rho^n = \frac{\rho}{1 - \rho}
    $$

    **Little's law**, $L = \lambda W$, links the number in the system to the time spent there and holds for almost any stable system. Therefore

    $$
    W = \frac L\lambda = \frac{1}{\lambda}\cdot\frac{\lambda/\mu}{1 - \lambda/\mu} = \frac{1}{\mu - \lambda}
    $$

What matters is the **gap** between capacity and load. Going from 50 to 90 requests per second shrinks the gap from 50 to 10, so the response time grows five times:

$$
W_{50} = \frac{1}{100 - 50} = 20 \text{ ms}
\qquad
W_{90} = \frac{1}{100 - 90} = 100 \text{ ms}
$$

<figure markdown="span">
![Response time against utilisation. It is 20 ms at 50 percent, 50 ms at 80 percent, 100 ms at 90 percent and 200 ms at 95 percent](../assets/figures/ch03-queue.svg)
<figcaption>Random arrivals bunch together. Near full load there is no spare time to clear the backlog.</figcaption>
</figure>

In this model response time is exponentially distributed, so $\text{p99} = W \ln 100 \approx 4.6\,W$. At 90 requests per second that is about 460 ms. A simulation agrees:

```python
def simulate(arrival_rate, service_rate=100, n=2_000_000, seed=0):
    rng = np.random.default_rng(seed)
    gaps = rng.exponential(1 / arrival_rate, n)
    service = rng.exponential(1 / service_rate, n)
    # Each wait is the previous wait + its service - the gap, never below zero
    walk = np.concatenate([[0], np.cumsum(service[:-1] - gaps[1:])])
    wait = walk - np.minimum.accumulate(walk)
    ms = (wait + service) * 1000
    return ms.mean(), np.percentile(ms, 99)

for rate in (50, 77, 90):
    mean, p99 = simulate(rate)
    theory = 1000 / (100 - rate)
    print(f"{rate}/s: mean {mean:4.0f} ms (theory {theory:4.0f}), "
          f"p99 {p99:4.0f} ms (theory {theory * np.log(100):4.0f})")
```

```text title="Output"
50/s: mean   20 ms (theory   20), p99   92 ms (theory   92)
77/s: mean   43 ms (theory   43), p99  200 ms (theory  200)
90/s: mean  101 ms (theory  100), p99  455 ms (theory  461)
```

**Options at 90 requests per second:**

| Change | Average response |
|---|:-:|
| Do nothing | 100 ms |
| Second server, each with its **own** queue (45/s each) | 18 ms |
| Second server, **shared** queue | 12.5 ms |
| One server that is twice as fast | 9 ms |

A shared queue beats separate queues because no server sits idle while a request waits elsewhere.

**Decision.** Add a second server behind a shared queue, or a load balancer that picks the least busy server. Then set the scaling rule from the latency target instead of a guess. For a p99 under 200 ms on one server, $4.6 / (\mu - \lambda) \le 0.2$ gives $\lambda \le 77$. Scale out before about **75% utilisation**, not at 95%.

**Where the model breaks.** Real traffic is often burstier than Poisson, which makes queues longer. Real service times may vary less than exponential ones, which makes them shorter. Client retries add load exactly when the system is slow. Use the formula to see the shape of the curve, then load-test to find your own numbers.

## Pitfalls

- **Multiplying probabilities of events that share a cause.** The result can be wrong by an order of magnitude.
- **Averaging percentiles.** The mean of ten servers' p99 values is not the p99 of all requests. Merge histograms instead.
- **Stopping a test as soon as it looks good.** Fix the sample size in advance or use a sequential method built for peeking.
- **Reading "not significant" as "no effect".** The test may have been too small.

## Interview questions

??? question "A condition affects 1% of people. A test is 95% accurate for both groups. You test positive. What is the chance you have it?"

    About 16%:

    $$
    \frac{0.95 \times 0.01}{0.95 \times 0.01 + 0.05 \times 0.99} = \frac{0.0095}{0.0590} \approx 0.161
    $$

??? question "Why report p99 latency instead of the mean?"

    Latency has a long tail, so the mean hides the worst experiences. At scale 1% of requests is many users, and pages that make many calls hit the tail often.

??? question "What is a p-value?"

    The probability of seeing data at least as extreme as what was observed, assuming the null hypothesis is true.

??? question "Why can a 99% accurate model be useless for fraud detection?"

    Fraud is rare. If fewer than 1% of cases are fraud, always predicting "not fraud" beats 99% accuracy with zero recall.

??? question "How do you choose the sample size for an A/B test?"

    From the baseline rate, the smallest effect worth detecting, $\alpha$ and the desired power, before the test starts. Halving the detectable effect needs roughly four times the sample.

??? question "Why keep servers at 60–70% utilisation instead of 95%?"

    Waiting time grows like $1/(1 - \rho)$. Going from 70% to 95% makes responses about six times slower on average, and small traffic spikes push the system into overload. The spare capacity also covers the loss of a server.

!!! abstract "On the job"

    These ideas are used for tuning alerts (SRE and security), running A/B tests (product engineering), evaluating models (ML) and planning capacity (backend).
