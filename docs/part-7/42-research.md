---
description: From topic to question, literature, validity, reproducibility and papers, with a study planned before any data is collected.
---

# 42. Research Methodology

Research is a systematic search for knowledge that others can verify. A project becomes a contribution through a precise question, a fair comparison and results that someone else can reproduce.
{ .lead }

Core for **research** and **ML** roles and graduate-school applicants
{ .meta }

## 42.1 The cycle

<figure markdown="span">
![The research cycle: problem, literature, gap, question and hypothesis, method, experiments, analysis, limits, publish, and again from the start](../assets/figures/ch42-cycle.svg)
<figcaption>Each published answer raises the next question.</figcaption>
</figure>

## 42.2 From topic to question

| Stage | Example |
|---|---|
| Topic | Harmful content in Bangla social media |
| Problem | Text classifiers miss harm that lies in the *combination* of picture and caption |
| Gap | Few labelled multimodal Bangla datasets. It is unclear whether fusion helps |
| **Question** | Does cross-modal attention improve macro-F1 over text-only and late fusion for harmful Bangla memes? |
| **Hypothesis** | It improves by at least 3 points over the best single-modality model, mostly where the text alone is harmless |

A good question is **specific** (task, data, metric), **answerable** with your means, **new**, and **important** to somebody. A good hypothesis can turn out to be *false*. "Our method works well" cannot.

## 42.3 Reading the literature

1. Start with 2–3 recent surveys and highly cited papers (Google Scholar, Semantic Scholar, ACL Anthology, arXiv).
2. Follow references **backwards** and citations **forwards**.
3. Keep a table from the first day. It becomes your related-work section and shows the gap:

    | Paper | Data | Method | Result | Limits | Use for me |
    |---|---|---|---|---|---|
    | Author (year) | 30,000 posts | BanglaBERT | F1 | Text only, one source | Strong baseline |

4. Use a reference manager such as Zotero at once.
5. Read in passes: title, abstract, figures, conclusion. Read the method only if the paper still matters.

A gap is **shown** by the table, not claimed. "To our knowledge, no work compares …" is only as strong as the search behind it.

## 42.4 Key concepts

| Concept | The question it answers |
|---|---|
| **Internal validity** | Did *your* change cause the effect, or something else? |
| **External validity** | Does it hold for other data, languages, situations? |
| **Construct validity** | Does the metric measure what you claim to measure? |
| Baseline | Better than what? ([Chapter 32](../part-5/32-experimental-design.md)) |
| Ablation | Which part does the work? |
| Significance and effect size | Is it real? Is it large enough to matter? |
| **Reproducible** | Same code and data give the same result |
| **Replicable** | Another team with new data reaches the same conclusion |

!!! example "Three validity problems in one study"

    *A model detects harmful memes with F1 = 0.90.*

    - **Internal:** harmful memes came from one site, with a watermark. The model learned the watermark.
    - **External:** all data is from 2024. Symbols and slang change quickly.
    - **Construct:** labels say "offensive to the annotators", three students of the same age. Is that "harm"?

## 42.5 Reproducibility is an engineering task

Every number must be traceable to its data, code, configuration, dependencies, seeds and evaluation.

```text
research-project/
├── README.md            how to rebuild each table and figure
├── requirements.lock    exact versions
├── data/                raw (read-only) and processed, tracked with DVC or hashes
├── configs/exp_042.yaml every setting of a run
├── src/                 tested code
├── scripts/train.py     takes a configuration file
├── results/exp_042/     metrics, predictions, logs, commit
└── notebooks/           for exploring only
```

```python
import hashlib, json, platform, subprocess, sys

def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()
    except FileNotFoundError:
        return ""

def run_record(config: dict, data: bytes, metrics: dict) -> dict:
    return {"commit": git("rev-parse", "HEAD") or "none",
            "uncommitted_changes": bool(git("status", "--porcelain")),
            "data_sha256": hashlib.sha256(data).hexdigest()[:12],
            "python": platform.python_version(),
            "config": config, "metrics": metrics}

record = run_record({"lr": 3e-4, "seed": 42}, b"id,label\n1,0\n", {"macro_f1": 0.741})
print(json.dumps({k: record[k] for k in ("data_sha256", "config", "metrics")}, indent=1))
```

```text title="Output"
{
 "data_sha256": "029d219a9e88",
 "config": {
  "lr": 0.0003,
  "seed": 42
 },
 "metrics": {
  "macro_f1": 0.741
 }
}
```

The field `uncommitted_changes` is the one that saves you. A commit hash is worthless if the code that ran was different.

Some GPU operations give slightly different results each time, even with fixed seeds. Report the spread over several seeds instead of chasing identical digits.

**Tools:** Git for code, DVC or hashes for data, MLflow or Weights & Biases for experiments, Docker or lock files for the environment, Make or Snakemake for the steps.

## 42.6 Data and annotation

- Record where data comes from, when, under which licence and with whose consent. Respect platform rules and obtain ethical approval where required.
- Write guidelines with examples *and difficult cases*. Test them on 100 items, discuss, improve, then begin.
- Measure agreement with a kappa statistic, not in per cent ([Chapter 29](../part-5/29-nlp.md)).
- Publish a **datasheet** for the data and a **model card** for the model.

```python
from sklearn.metrics import cohen_kappa_score

first  = [1, 0, 1, 1, 0, 1, 0, 0, 1, 1]
second = [1, 0, 1, 0, 0, 1, 0, 1, 1, 1]
same = sum(a == b for a, b in zip(first, second)) / len(first)
print(f"agreement {same:.0%}, kappa {cohen_kappa_score(first, second):.2f}")
```

```text title="Output"
agreement 80%, kappa 0.58
```

!!! example "Worked example: where does this kappa come from?"

    Both annotators chose "1" six times out of ten. By chance they would agree on

    $$
    p_e = 0.6 \times 0.6 + 0.4 \times 0.4 = 0.52
    $$

    They really agreed on 8 of 10, so

    $$
    \kappa = \frac{0.8 - 0.52}{1 - 0.52} \approx 0.58
    $$

    They achieved 58% of the agreement that was possible beyond chance.

## 42.7 Writing the paper

| Section | Purpose | Advice |
|---|---|---|
| Abstract | Problem, method, main result with a number | Write it last, about 200 words |
| Introduction | Why, what is missing, what you contribute | Contributions as claims that can be checked |
| Related work | Your place among others | Group by idea. Say how you differ |
| Method | Enough to rebuild it | Diagram, equations, settings in an appendix |
| Experiments | Data, baselines, metrics | The same tuning effort for everyone |
| Results | Mean ± deviation, tests, ablations | Each paragraph begins with its finding |
| Limits, ethics | What could be wrong or misused | Reviewers trust papers that name weaknesses |
| Conclusion | What we now know | Nothing new here |

Common reasons for rejection: weak baselines, no ablation, unclear novelty, one seed, tuning on the test set, and claims larger than the evidence.

## 42.8 Research and engineering

| | Engineering | Research |
|---|---|---|
| Goal | A system that works | New knowledge that can be checked |
| Success | Requirements met | Question answered, *also with "no"* |
| Compared with | Requirements | The best existing work |
| Result | Product | Paper, data, code |

## 42.9 Real problem: how many memes must we label?

**Situation.** You plan the study of section 42.2. The hypothesis predicts an improvement of 3 points. Your supervisor suggests 2,000 memes, because "similar papers use that". Three students can annotate for one month. Is 2,000 enough?

**Model.** Both models are tested on the same items, so only items on which they **disagree** carry information (McNemar, [Chapter 32](../part-5/32-experimental-design.md)). Let the models disagree on a share $\psi$ of the items, and let $d$ be the difference in accuracy. For 80% power at the 5% level, the required number of test items is approximately

$$
n = \frac{\left(1.96\sqrt{\psi} + 0.84\sqrt{\psi - d^2}\right)^2}{d^2}
$$

**Analysis.** From a pilot we expect $\psi = 0.12$. With $d = 0.03$:

$$
n = \frac{(1.96 \times 0.346 + 0.84 \times 0.345)^2}{0.0009} = \frac{0.968^2}{0.0009} \approx 1{,}040
$$

Do not trust a formula you have not tested. Simulate the *whole study* a few thousand times and count how often it finds the effect that is truly there:

```python
import numpy as np
from scipy.stats import binom

rng = np.random.default_rng(0)

def power(n, d=0.03, psi=0.12, studies=20_000):
    better, worse = (psi + d) / 2, (psi - d) / 2      # only new right, only old right
    counts = rng.multinomial(n, [better, worse, 1 - psi], studies)
    wins, total = counts[:, 0], counts[:, :2].sum(axis=1)
    k = np.maximum(wins, total - wins)
    p = np.minimum(1, 2 * binom.sf(k - 1, total, 0.5))         # exact McNemar test
    return ((p < 0.05) & (wins > total / 2)).mean()

for n in (300, 600, 1050, 1500):
    print(f"{n:5,} test items: effect found in {power(n):.0%} of studies")
```

```text title="Output"
  300 test items: effect found in 26% of studies
  600 test items: effect found in 53% of studies
1,050 test items: effect found in 78% of studies
1,500 test items: effect found in 91% of studies
```

With 2,000 memes and the usual 15% for testing, the test set has only **300 items**. The study would fail about 3 times in 4 *even if the hypothesis is true*. Months of work would end in "no significant difference", which says nothing.

**Decision.** Plan backwards from the answer you need:

| Step | Calculation | Result |
|---|---|--:|
| Test items for about 80% power | simulation | about 1,100 |
| Total, if 20% is for testing | 1,100 / 0.20 | 5,500 |
| Judgements, three per item | 5,500 × 3 | 16,500 |
| Time at 25 seconds each | 16,500 × 25 / 3,600 | 115 hours |
| Per student | 115 / 3 | 38 hours |

This is possible in a month. If it were not, there are honest ways out: a larger test share with cross-validation, looking only for a larger effect, or a different question. The dishonest way is to collect 2,000 anyway and hope.

Write the plan down *before* collecting data: question, main metric, test, number of items. That is **preregistration**, and it protects you from yourself.

**Where the model breaks.** The formula concerns accuracy. Macro-F1 depends on the rare class, so 1,100 items with 10% harmful memes contain only 110 positive examples, and the uncertainty is larger. Collect more harmful examples deliberately and say so, or simulate F1 directly. The assumed $\psi$ comes from a pilot and is itself uncertain. The simulation is easily repeated with $\psi = 0.2$, which then requires clearly more items.

## Pitfalls

- **Beginning with a method and looking for a problem.**
- **Saving the baseline for the last week.** Run it first. It checks your entire pipeline.
- **Final numbers from a notebook** whose cells ran in an unknown order.
- **Hiding results that do not fit.** They are often the most interesting part.

## Interview questions

??? question "What makes an experiment reproducible?"

    Versioned data, code, settings and environment, recorded seeds, a documented evaluation, and results produced by a script.

??? question "What is the difference between internal and external validity?"

    Internal: the effect was really caused by your change. External: it also holds elsewhere.

??? question "How do you identify a research gap?"

    With a structured review. The table shows what was never tested, where results contradict each other, or which settings are missing.

??? question "Tell me about your thesis."

    Prepare two minutes: question, why it matters, baseline, main result with a number, greatest weakness, what you would do next.

??? question "A reviewer says your baseline is weak. What do you do?"

    Add a strong one with the same tuning effort, and report the result honestly, even if the gap becomes smaller.

??? question "How do you choose the size of a test set?"

    From the smallest effect that matters and the desired power, by formula or simulation, before collecting data.

!!! abstract "On the job"

    Research-engineer roles and graduate schools assess this directly. In industry, it is the basis of every A/B test and model evaluation.
