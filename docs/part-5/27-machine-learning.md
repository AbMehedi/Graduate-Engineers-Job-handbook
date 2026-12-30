---
description: Generalisation, bias and variance, metrics, leakage and thresholds, with a fraud model tuned for money instead of accuracy.
---

# 27. Machine Learning Theory

Machine learning fits a function to data so that it works on data it has never seen. Nearly every failure in industry is a failure to generalise: overfitting, leakage, changed data or the wrong metric.
{ .lead }

Core for **ML / AI** and **data** engineers
{ .meta }

## 27.1 The learning setup

$$
\hat f = \arg\min_{f \in \mathcal F}\; \underbrace{\frac1n \sum_{i=1}^{n} L\bigl(f(x_i), y_i\bigr)}_{\text{fit the data}} + \underbrace{\lambda\,\Omega(f)}_{\text{stay simple}}
$$

Choose a family of models $\mathcal F$, a loss $L$ that measures error and a penalty $\Omega$ for complexity. Training minimises error on the data you have. What you *care* about is error on future data.

| Term | Meaning |
|---|---|
| Feature $x$, target $y$ | What goes in, what you predict |
| Parameters | Learned from data |
| Hyperparameters | Chosen before training: learning rate, tree depth, $\lambda$ |
| Training set | Fits the parameters |
| Validation set | Chooses hyperparameters |
| Test set | Gives the final estimate. Use it **once** |

## 27.2 Kinds of learning

| Kind | Data | Examples |
|---|---|---|
| Supervised | Pairs $(x, y)$ | Spam detection, price prediction |
| Unsupervised | Only $x$ | Customer segments, anomalies, PCA |
| Self-supervised | Labels made from the data itself | Next-token prediction in LLMs |
| Semi-supervised | A few labels, much unlabelled data | Pseudo-labelling |
| Reinforcement | Rewards from interaction | Games, robotics, RLHF |

## 27.3 The core algorithms

| Algorithm | Idea | Strengths | Watch out for |
|---|---|---|---|
| Linear regression | Weighted sum, squared error | Fast, readable | Curves, outliers |
| Logistic regression | Weighted sum → probability | Strong baseline | Needs features for interactions |
| k-nearest neighbours | Vote of the closest points | No training | Slow, needs scaling, fails in high dimensions |
| Decision tree | Nested yes/no questions | Readable | Overfits alone |
| Random forest | Average of many varied trees | Good without tuning | Large models |
| Gradient boosting | Each tree fixes the errors so far | **Usually best on tables** | Too many rounds overfit |
| SVM | Widest margin between classes | Good on medium data | Slow on large data |
| Naive Bayes | Bayes' rule, features assumed independent | Very fast text baseline | The assumption is rarely true |
| k-means | Assign to nearest centre, move centres | Simple clusters | You choose $k$. Expects round clusters |
| Neural network | Layers of non-linear functions | Images, text, audio | Needs data and compute |

For business tables, start with logistic regression and gradient boosting. For images, text and audio, start from a pretrained network.

??? abstract "Where does logistic regression's loss come from?"

    The model says $P(y=1 \mid x) = p$. The probability of the label actually seen is $p^y (1-p)^{1-y}$, which is $p$ if $y = 1$ and $1-p$ if $y = 0$. Take the logarithm and change the sign to get something to minimise:

    $$
    L = -\bigl[\,y \log p + (1 - y)\log(1 - p)\,\bigr]
    $$

    So **cross-entropy is maximum likelihood**. A confident wrong answer is punished hard: $p = 0.01$ when $y = 1$ costs 4.6, while $p = 0.5$ costs 0.69.

## 27.4 Bias and variance

For squared error, the expected error at a point splits into three parts:

$$
\mathbb E\bigl[(y - \hat f(x))^2\bigr] = \underbrace{\text{Bias}^2}_{\text{wrong on average}} + \underbrace{\text{Variance}}_{\text{changes with the sample}} + \underbrace{\sigma^2}_{\text{noise}}
$$

<figure markdown="span">
![Error against polynomial degree from 0 to 12. Training error keeps falling. Test error is lowest at degree 3, then rises steeply](../assets/figures/ch27-bias-variance.svg)
<figcaption>Polynomials fitted to 25 noisy points from a sine curve, averaged over 300 samples. Training error always improves. Test error does not.</figcaption>
</figure>

| Symptom | Diagnosis | What to try |
|---|---|---|
| High training error, similar validation error | Underfitting (bias) | Better features, stronger model, less regularisation |
| Low training error, much higher validation error | Overfitting (variance) | More data, regularisation, simpler model, early stopping |
| Both low, but poor in production | Leakage or changed data | Audit the split and the features |

**Regularisation** adds the penalty $\lambda\Omega$. L2 (ridge) shrinks all weights. L1 (lasso) sets some to exactly zero and so selects features. The reason is the slope: near zero, the L2 penalty $w^2$ has almost no slope, while $|w|$ still pushes with constant force.

## 27.5 Metrics

| | Predicted positive | Predicted negative |
|---|:-:|:-:|
| **Actually positive** | TP | FN (missed) |
| **Actually negative** | FP (false alarm) | TN |

$$
\text{Precision} = \frac{TP}{TP + FP}
\qquad
\text{Recall} = \frac{TP}{TP + FN}
\qquad
F_1 = \frac{2PR}{P + R}
$$

!!! example "Worked example: 97% accuracy and useless"

    Of 10,000 payments, 300 are fraud. A model that always says "fine" is **97% accurate** and catches nothing.

    A real model flags 400 payments and 240 of them are fraud:

    $$
    P = \frac{240}{400} = 60\%
    \qquad
    R = \frac{240}{300} = 80\%
    \qquad
    F_1 = \frac{2 \times 0.6 \times 0.8}{1.4} \approx 0.69
    $$

    Its accuracy is $(240 + 9{,}540)/10{,}000 = 97.8\%$. That is only 0.8 points better than doing nothing, so accuracy hides the whole difference.

| Metric | Question | Use when |
|---|---|---|
| Accuracy | What share is right? | Balanced classes, equal costs |
| Precision | When I flag, am I right? | False alarms are expensive |
| Recall | How many did I find? | Misses are expensive |
| ROC-AUC | How well are cases ranked? | Classes fairly balanced |
| PR-AUC | Precision across all recalls | Rare positives |
| Log loss, Brier score | Are the probabilities right? | Scores feed into decisions |
| MAE, RMSE | How far off, on average? | Regression. RMSE punishes large errors more |

## 27.6 A correct workflow

```python
import numpy as np
from sklearn.datasets import make_classification
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = make_classification(n_samples=20_000, n_features=20, n_informative=8,
                           weights=[0.97], random_state=42)

# 1. Set the test data aside first, with the same class ratio
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42)
print(f"always 'no': accuracy {1 - y_test.mean():.3f}, PR-AUC {y_test.mean():.3f}")

# 2. Compare models by cross-validation. Preprocessing sits INSIDE the pipeline
models = {"logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
          "boosting": HistGradientBoostingClassifier(random_state=42)}
folds = StratifiedKFold(5, shuffle=True, random_state=42)
for name, m in models.items():
    s = cross_val_score(m, X_train, y_train, cv=folds, scoring="average_precision")
    print(f"{name}: PR-AUC {s.mean():.2f} ± {s.std():.2f}")

# 3. Fit the winner and touch the test set once
best = models["boosting"].fit(X_train, y_train)
p_test = best.predict_proba(X_test)[:, 1]
print(f"test PR-AUC {average_precision_score(y_test, p_test):.2f}")
```

```text title="Example output"
always 'no': accuracy 0.966, PR-AUC 0.035
logistic: PR-AUC 0.49 ± 0.04
boosting: PR-AUC 0.72 ± 0.05
test PR-AUC 0.73
```

**Cross-validation** trains $k$ times, each time leaving out a different part for checking. You use all the training data for both purposes and see how much the score varies.

## 27.7 Leakage: how experiments lie

**Leakage** is information in training that will not exist at prediction time. It gives excellent results in the notebook and poor ones in production.

| Leak | Example | Fix |
|---|---|---|
| Preprocessing before the split | Scaling or selecting features on all data | Put it in a pipeline |
| Target leakage | `account_closed_reason` when predicting churn | Ask: is this known at prediction time? |
| Time leakage | Random split of time-ordered data | Split by date |
| Group leakage | The same patient in training and test | Split by patient |
| Duplicates | Reposted images or texts in both sets | Remove duplicates first |
| Reusing the test set | Tuning against it | Tune on validation data |

How bad can it be? Here the data is **pure noise**, so no model can beat 50%:

```python
from sklearn.feature_selection import SelectKBest, f_classif

rng = np.random.default_rng(0)
noise, coin = rng.normal(size=(100, 5000)), rng.integers(0, 2, 100)

picked = SelectKBest(f_classif, k=20).fit_transform(noise, coin)    # sees every label
wrong = cross_val_score(LogisticRegression(), picked, coin, cv=5).mean()

honest = make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression())
right = cross_val_score(honest, noise, coin, cv=5).mean()
print(f"select, then cross-validate: {wrong:.0%}")
print(f"select inside each fold:     {right:.0%}")
```

```text title="Output"
select, then cross-validate: 85%
select inside each fold:     48%
```

Among 5,000 random columns, some match the labels by chance. Choosing them with all the labels visible carries the answers into every fold.

## 27.8 Rare classes

In order of preference: choose a suitable metric, move the threshold, use class weights, resample inside the training folds only, and collect more positive examples. Resampling and class weights distort the predicted probabilities, so recalibrate if you use them as probabilities.

## 27.9 Features and data quality

On tables, good features beat clever algorithms. Useful ones come from knowing the business: ratios, time since the last event, counts over the past hour. Scale features for models based on distances or gradients. Trees do not need it. Handle missing values deliberately, because "missing" can itself be a signal.

## 27.10 Reinforcement learning

An agent in state $s$ takes action $a$, receives reward $r$ and reaches $s'$. **Q-learning** moves its estimate of an action's value towards what it just observed:

$$
Q(s,a) \leftarrow Q(s,a) + \alpha\,\Bigl[\underbrace{r + \gamma \max_{a'} Q(s', a')}_{\text{new evidence}} - \underbrace{Q(s,a)}_{\text{old estimate}}\Bigr]
$$

The central problem is **exploration or exploitation**: try something new, or use what works? RLHF applies these ideas to LLMs with a reward model trained on human preferences.

## 27.11 Models in production

- Version the data, code, model and configuration together.
- Watch for **training–serving skew**: a feature computed one way offline and another way online.
- Monitor **data drift** (inputs change) and **concept drift** (the relationship changes).
- Always have a fallback, such as rules or the previous model. Release through a shadow or canary stage.

## 27.12 Real problem: a fraud model that saves money

**Situation.** Your fraud model scores each payment. It blocks everything above 0.5, "because that is the default". The finance team says that fraud losses barely changed, and support complains about blocked customers. What should the threshold be?

**Model.** Put a price on each mistake. A missed fraud costs \$100 on average. A wrongly blocked customer costs \$5 in support and lost sales. If a payment is fraud with probability $p$:

$$
\text{expected cost of blocking} = (1 - p) \times 5
\qquad
\text{expected cost of allowing} = p \times 100
$$

Block when blocking is cheaper:

$$
(1 - p)\,5 < 100\,p
\quad\Longrightarrow\quad
p > \frac{5}{5 + 100} \approx 0.048
$$

In general the best threshold is $\dfrac{C_{FP}}{C_{FP} + C_{FN}}$. The value 0.5 is right only when both mistakes cost the same.

**Analysis.** Test it on the held-out payments from section 27.6:

```python
C_FN, C_FP = 100, 5

def cost(threshold):
    block = p_test >= threshold
    missed = int(((y_test == 1) & ~block).sum())
    annoyed = int(((y_test == 0) & block).sum())
    return missed * C_FN + annoyed * C_FP, missed, annoyed

print(f"no model     ${int(y_test.sum()) * C_FN:,}")
for t in (0.5, C_FP / (C_FP + C_FN)):
    total, missed, annoyed = cost(t)
    print(f"block > {t:.3f} ${total:,}  missed fraud {missed}, blocked customers {annoyed}")
```

```text title="Example output"
no model     $13,800
block > 0.500 $6,130  missed fraud 61, blocked customers 6
block > 0.048 $4,445  missed fraud 38, blocked customers 129
```

<figure markdown="span">
![Cost against threshold for the test set. Cost is lowest at thresholds of a few percent, rises steeply below that, and climbs steadily up to 0.5 and beyond](../assets/figures/ch27-threshold.svg)
<figcaption>Total cost on the test set at each threshold. The calculated 0.048 comes within 5% of the lowest possible cost. The default of 0.5 costs 44% more than the minimum.</figcaption>
</figure>

**Decision.** Set the threshold from the costs, and agree those costs with finance in writing. Then add a middle zone: ask for a one-time code instead of blocking. That costs perhaps \$0.50 per honest customer, so it pays off at much lower probabilities. Three actions (allow, verify, block) beat two.

**Where the model breaks.** The formula needs **calibrated** probabilities: of payments scored 0.05, about 5% must be fraud. Check this with a reliability plot ([Chapter 32](32-experimental-design.md)). Fraud amounts also vary, so use the payment's own value in place of \$100: a \$2,000 payment deserves more caution than a \$2 one. And fraudsters adapt, so yesterday's scores lose their meaning. Finally, blocked payments never reveal whether they really were fraud. Let a small random share through, so that you can keep measuring.

## Pitfalls

- **Reporting accuracy on rare events.**
- **Splitting randomly** when data has time, users or duplicates.
- **Tuning on the test set.**
- **Skipping the simple baseline.** Without it you cannot tell whether complexity earns its cost.

## Interview questions

??? question "Explain the bias–variance trade-off."

    Bias is error from a model too simple for the pattern. Variance is error from fitting the accidents of one sample. More complexity lowers the first and raises the second. Total error is lowest in between.

??? question "Precision or recall for cancer screening? For a spam filter?"

    Recall for screening, because a miss can be fatal and a follow-up test can remove false alarms. Precision for spam, because losing a real email is worse than seeing some spam.

??? question "Give three ways data leakage can invalidate an experiment."

    Preprocessing on all data before splitting, features that contain the future or the answer, and the same user or image in both training and test sets.

??? question "Why use cross-validation?"

    It gives a more stable estimate from limited data and shows the variation between folds. Keep a separate test set for the final number.

??? question "What is the difference between L1 and L2 regularisation?"

    L1 can set weights to exactly zero and so selects features. L2 shrinks all weights smoothly and handles correlated features better.

??? question "Your model scores 95% offline but does badly in production. What do you check?"

    Leakage, features computed differently online, drift, label quality, and whether the metric and threshold match the real costs.

??? question "Random forest or gradient boosting?"

    A forest averages independent trees, which reduces variance and needs little tuning. Boosting adds trees one after another to reduce bias. It is often more accurate and easier to overfit.

??? question "How do you choose a classification threshold?"

    From the costs. With calibrated probabilities, act when $p > C_{FP}/(C_{FP} + C_{FN})$. Otherwise, choose the threshold with the lowest cost on validation data.

!!! abstract "On the job"

    ML interviews test this chapter more than any network architecture. Expect a question about leakage and another about choosing a metric.
