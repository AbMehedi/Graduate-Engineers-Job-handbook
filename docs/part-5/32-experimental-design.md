---
description: Baselines, splits, seeds, significance and ablations, and why the best of twenty models is usually not as good as it looks.
---

# 32. Experimental Design and Model Evaluation

A model result is a claim, and an experiment is the evidence. Good evaluation needs fair baselines, splits without leaks, several runs, a test of the difference, and ablations that show *why* something works.
{ .lead }

Core for **ML / AI** and **research** roles
{ .meta }

## 32.1 The checklist

1. **Question.** What exactly are you testing? "Do image features improve hate-speech F1 on Bangla posts?"
2. **Hypothesis.** A prediction that could turn out false.
3. **Data and splits.** Fixed, versioned, free of leaks, similar to real use.
4. **Baselines.** Trivial, simple and strong.
5. **Metric.** Chosen *before* running, matched to the real cost of errors.
6. **Protocol.** The same tuning effort for every method, several seeds.
7. **Analysis.** Intervals, a significance test, error analysis, ablations.
8. **Report.** Everything needed to repeat it, including failures.

## 32.2 Baselines

| Baseline | Example | What it shows |
|---|---|---|
| Trivial | Most common class, "tomorrow equals today" | Whether the metric is misleading |
| Simple | TF-IDF with logistic regression | Whether complexity earns its cost |
| Strong | Best published or current production model | The real bar to beat |
| Your model without the new part | An ablation | What the new part contributes |

Beating a weak or untuned baseline proves nothing. Give each method the same number of tuning attempts.

## 32.3 Splitting the data

| Situation | Split |
|---|---|
| Plenty of independent samples | Stratified training, validation and test sets |
| Little data | Stratified $k$-fold cross-validation, nested if you also tune |
| Time series | By date: train on the past, test on the future |
| Several samples per user or patient | By group |
| Near-duplicates | Cluster them, keep each cluster on one side |
| Use in a new domain | Hold out a whole domain |

**Nested cross-validation** separates choosing from judging. An inner loop picks the settings. An outer loop, which the inner one never sees, measures the result.

## 32.4 One run is an anecdote

Results change with the random seed, the order of the data and the initial weights. Run at least 3–5 seeds and report the mean and standard deviation. If the gap between two methods is smaller than the spread between seeds, you have not shown an improvement.

The **test set** adds uncertainty of its own. For accuracy $p$ on $n$ items, the 95% interval is about

$$
p \pm 1.96\sqrt{\frac{p(1-p)}{n}}
$$

| Test items | 100 | 500 | 1,000 | 10,000 |
|---|:-:|:-:|:-:|:-:|
| Margin at 80% accuracy | ±7.8 | ±3.5 | ±2.5 | ±0.8 points |

## 32.5 Is the improvement real?

Compare the two models **on the same items**. Most items are easy or hard for both, and pairing removes that shared variation.

```python
import numpy as np
from scipy.stats import binomtest

rng = np.random.default_rng(0)
n = 1000
a = rng.random(n) < 0.80                             # was model A right?
b = np.where(rng.random(n) < 0.9, a, rng.random(n) < 0.95)    # B, mostly the same

items = rng.integers(0, n, (10_000, n))              # resample items, keep pairs
paired = b[items].mean(1) - a[items].mean(1)
unpaired = b[items].mean(1) - a[rng.integers(0, n, (10_000, n))].mean(1)
print(f"B - A = {b.mean() - a.mean():+.3f}")
for name, d in (("paired", paired), ("unpaired", unpaired)):
    print(f"{name:9s} 95% interval [{np.percentile(d, 2.5):+.3f}, {np.percentile(d, 97.5):+.3f}]")
```

```text title="Output"
B - A = +0.013
paired    95% interval [+0.004, +0.022]
unpaired  95% interval [-0.022, +0.048]
```

The same data gives a clear answer when paired and no answer when not.

**McNemar's test** looks only at items where the models disagree. If they were equally good, each would win half of them:

```python
only_a, only_b = int((a & ~b).sum()), int((~a & b).sum())
p = binomtest(only_b, only_a + only_b, 0.5).pvalue
print(f"only A right: {only_a}, only B right: {only_b}, p = {p:.4f}")
```

```text title="Output"
only A right: 4, only B right: 17, p = 0.0072
```

| Situation | Test |
|---|---|
| Two classifiers, one test set | McNemar, paired bootstrap |
| Scores over seeds | Paired t-test, Wilcoxon |
| Many models on many datasets | Friedman, then a post-hoc test |
| A/B test in production | Two-proportion z-test, sequential methods |
| Many comparisons | Bonferroni, Benjamini–Hochberg |

Scores from cross-validation folds are not independent, because the training sets overlap. An ordinary t-test on them is overconfident.

**Significant is not the same as important.** With a million test items, a gain of 0.1 points can be significant and still not be worth the extra latency.

## 32.6 Ablations

Remove or replace **one** part at a time:

| Configuration | Macro-F1 (mean ± sd, 5 seeds) |
|---|---|
| Full: text, image, cross-attention | |
| Late fusion instead of cross-attention | |
| Text only | |
| Image only | |
| Without augmentation | |

Draw this table *before* running anything. The empty cells are your plan.

## 32.7 Error analysis

An average hides where a model fails. Read 50–100 errors and sort them: wrong labels, real ambiguity, a dialect, OCR failure, very short texts. Then compute the metric for each **slice**: source, length, language mix, user group. Better data for one weak slice often helps more than a new architecture.

Averages can even point the wrong way. This is **Simpson's paradox**:

| | Short texts | Long texts | All |
|---|:-:|:-:|:-:|
| Model A | 90% (90 of 100) | **50%** (450 of 900) | 54% |
| Model B | **93%** (837 of 900) | **55%** (55 of 100) | **89%** |
| Model A, same mix as B | 90% | 50% | 86% |

Here B is better in both slices, but its overall lead of 35 points comes mostly from being tested on easier texts. On the same mix the lead is about 3 points. Always compare on the same data.

## 32.8 Calibration

A model is **calibrated** if, of all predictions made with 70% confidence, about 70% are right. It matters whenever a score feeds a decision, as in [section 27.12](27-machine-learning.md#2712-real-problem-a-fraud-model-that-saves-money). Check with a reliability plot: group predictions by confidence and compare each group with its actual accuracy. Fix with temperature scaling or isotonic regression, fitted on validation data.

## 32.9 Offline and online

Offline metrics are a stand-in for what you really want. Run the new model in shadow mode, then A/B test it on the business metric with **guardrails** such as latency, cost and complaints. Fix the sample size and the decision rule before you start. Checking daily and stopping at the first significant result produces false winners far more often than 5% of the time.

## 32.10 Reporting template

```markdown
## Setup
Data: name, version, size, label distribution. Splits: method, sizes, grouping
Models and baselines, tuning budget for each. Training details, hardware, seeds

## Results
Mean ± sd over seeds, 95% intervals, test against the strongest baseline

## Ablations and error analysis
Table, slices, five typical failures

## Limitations
Coverage of the data, subjectivity of labels, compute limits, threats to validity
```

## 32.11 Real problem: the winner that lost in production

**Situation.** A team tries 20 configurations on a validation set of 500 items. The best scores 83.4%, clearly above the current model's 80%. They ship it. In production it performs just like the old one. No bug is found.

**Model.** Suppose all 20 configurations are really equally good, at 80%. Each measured score is the true value plus noise:

$$
\text{sd} = \sqrt{\frac{0.8 \times 0.2}{500}} \approx 1.8 \text{ points}
$$

The team did not report *a* score. It reported the **maximum of 20**.

**Analysis.** The largest of 20 draws from a normal distribution lies on average 1.87 standard deviations above the mean:

$$
80 + 1.87 \times 1.8 \approx 83.3\%
$$

This is what the team saw. An "improvement" of 3.4 points is what **pure luck** produces. It is called the **winner's curse**: choosing the best score also chooses the luckiest noise.

<figure markdown="span">
![Expected best validation score against number of configurations tried, when all are truly at 80 percent. On 500 items it reaches 83.3 percent after 20 tries and 84.5 after 100. On 5,000 items it stays near 81 to 81.5](../assets/figures/ch32-winner.svg)
<figcaption>Every configuration here is truly at 80%. The more you try, and the smaller the validation set, the better the "winner" looks.</figcaption>
</figure>

```python
rng = np.random.default_rng(0)

def pick_winner(k, n_val, true=0.80, trials=20_000):
    val = rng.binomial(n_val, true, (trials, k)) / n_val      # k equal models
    return val.max(axis=1).mean()                             # score of the "best"

for k, n_val in ((1, 500), (20, 500), (100, 500), (20, 5000)):
    print(f"{k:3d} tries, {n_val:5,} items: best looks like {pick_winner(k, n_val):.1%}")
```

```text title="Output"
  1 tries,   500 items: best looks like 80.0%
 20 tries,   500 items: best looks like 83.3%
100 tries,   500 items: best looks like 84.4%
 20 tries, 5,000 items: best looks like 81.1%
```

**Decision.**

1. **Judge the winner on data that did not choose it.** A test set used once would have shown about 80%, and the release would have been cancelled.
2. **Report how many configurations you tried.** "Best of 20" and "one attempt" are different claims.
3. **Enlarge the validation set.** Ten times the data cuts the noise by $\sqrt{10} \approx 3.2$, so the lucky gain falls to about 1 point.
4. Prefer the simplest configuration **within one standard error** of the best.

The same thing happens on public leaderboards, in benchmark tables and when a researcher tries many random seeds and reports the best one.

**Where the model breaks.** In reality some configurations *are* better, so the winner is usually a mixture of skill and luck. The errors of similar models are also correlated, which makes the effect smaller than for 20 independent tries. The formula gives the size of the danger, not an exact correction. A fresh test set gives the honest number.

## Pitfalls

- **Changing the metric after seeing the results.**
- **Tuning your method for a week and the baseline for an hour.**
- **Reporting the best seed.**
- **Reusing the test set until it says what you want.**

## Interview questions

??? question "How would you show that a new model is really better?"

    Same splits, tuned baselines, several seeds, a paired test or bootstrap interval, an effect large enough to matter, slices, and then an online test.

??? question "What is an ablation study?"

    Removing one component at a time to measure what each contributes.

??? question "Why is nested cross-validation needed when tuning?"

    Choosing settings on the same folds you report makes the score too optimistic. The outer loop measures on data that took no part in the choice.

??? question "How should you split time-series data?"

    By time. Train on the past and test on the future, ideally with several moving cut-off dates. Shuffling leaks the future.

??? question "What is calibration, and when does it matter?"

    Predicted probabilities match real frequencies. It matters whenever scores feed into decisions, thresholds or costs.

??? question "You tried 50 models and the best beats the baseline by 2 points. Are you convinced?"

    Not yet. The maximum of many noisy scores is biased upwards. Check the size of the validation set and evaluate the winner once on untouched data.

!!! abstract "On the job"

    Research engineers and data scientists are hired for their judgement about evidence. This chapter is the difference between "I trained a model" and "I can show that it works".
