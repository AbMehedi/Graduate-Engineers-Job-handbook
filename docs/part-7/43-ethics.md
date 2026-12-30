---
description: Professional duties, fairness measured and proved, privacy by design, and a loan model that looks fair until you count.
---

# 43. Engineering Ethics

Software now influences who gets a loan, a job, medical care and news. Engineers share responsibility for who is helped, harmed or left out. Ethics is part of engineering quality, not a separate subject.
{ .lead }

Core for **every engineer**
{ .meta }

## 43.1 Foundations

The [ACM](https://www.acm.org/code-of-ethics) and [IEEE](https://www.ieee.org/about/corporate/governance/p7-8.html) codes of ethics agree on a few duties:

1. **The public good comes first.** Consider everyone affected, not only the customer.
2. **Honesty** about abilities, limits, risks and your own competence.
3. **Privacy.** Use data only as people would reasonably expect.
4. **Fairness.** Do not build systems that discriminate.
5. **Competence.** Do work you are qualified for, and test it properly.
6. **Accountability.** Own your decisions and your mistakes.

## 43.2 Ethics in everyday work

| Area | Risk | Practice that helps |
|---|---|---|
| Collecting data | More than needed, unclear consent | Collect little, state the purpose, delete on time |
| Security | Shortcuts expose users | Treat a security bug as harm to users |
| ML decisions | Worse for some groups, no explanation | Results by group, model cards, human review |
| Recommendations | Attention at the cost of wellbeing | Balanced goals, control for users |
| Generative AI | Invented facts, deepfakes, copyright | Sources, labels, usage rules, testing for misuse |
| Dark patterns | People are tricked into paying | Honest design, cancelling as easy as subscribing |
| Accessibility | People are excluded | WCAG, keyboard use, slow networks, cheap phones |
| Local context | Names and scripts that "do not fit" | Full Bangla Unicode, real local test data |
| Environment | Wasted energy | Smaller models, fewer idle machines |

Many ethical problems look like ordinary technical decisions. A form that demands a "first name" and a "last name" fails for millions of people whose names do not work that way.

## 43.3 Fairness, measured

A model can be good on average and bad for one group. Report every metric per group:

```python
truth = {"A": [1, 1, 0, 0, 1, 0], "B": [1, 1, 0, 0, 1, 0]}
guess = {"A": [1, 1, 0, 0, 1, 0], "B": [0, 1, 0, 1, 0, 0]}

for group in truth:
    pairs = list(zip(truth[group], guess[group]))
    tpr = sum(g for t, g in pairs if t == 1) / sum(t == 1 for t, _ in pairs)
    fpr = sum(g for t, g in pairs if t == 0) / sum(t == 0 for t, _ in pairs)
    chosen = sum(guess[group]) / len(pairs)
    print(f"group {group}: finds {tpr:.0%} of positives, "
          f"{fpr:.0%} false alarms, selects {chosen:.0%}")
```

```text title="Output"
group A: finds 100% of positives, 0% false alarms, selects 50%
group B: finds 33% of positives, 33% false alarms, selects 33%
```

| Definition | It demands that |
|---|---|
| Demographic parity | Groups are selected at similar rates |
| Equal opportunity | People who qualify are found at similar rates |
| Equalised odds | Both true and false positive rates are similar |
| Calibration, predictive parity | A positive result means the same in each group |

### Why you cannot have them all

These definitions sound compatible. They are not.

??? abstract "Proof: predictive parity and equal error rates conflict"

    Let $p$ be the share of truly positive people in a group, TPR and FPR the usual rates, and PPV the share of positive predictions that are right. Among $N$ people there are $p N \cdot \text{TPR}$ true positives and $(1-p) N \cdot \text{FPR}$ false positives. Therefore

    $$
    \text{PPV} = \frac{p\,\text{TPR}}{p\,\text{TPR} + (1-p)\,\text{FPR}}
    $$

    Solve for FPR:

    $$
    \text{FPR} = \frac{p}{1-p} \cdot \frac{1 - \text{PPV}}{\text{PPV}} \cdot \text{TPR}
    $$

    Suppose two groups have the same PPV and the same TPR. Then the factor $p/(1-p)$ alone decides the FPR. If the base rates $p$ differ, the false positive rates **must** differ, unless the model is perfect. $\blacksquare$

!!! example "Worked example: the conflict in numbers"

    PPV is 80% and TPR is 60% in both groups. In group A, 50% are positive, in group B 20%.

    $$
    \text{FPR}_A = \frac{0.5}{0.5} \cdot \frac{0.2}{0.8} \cdot 0.6 = 15\%
    \qquad
    \text{FPR}_B = \frac{0.2}{0.8} \cdot \frac{0.2}{0.8} \cdot 0.6 = 3.75\%
    $$

    If "positive" means "high risk", an innocent person in group A is wrongly accused **four times** as often, although the score "means the same" for both.

Which definition matters is therefore a **value judgement**. It belongs to the people affected and to those responsible, not hidden in a loss function. Write it down with the reasons.

## 43.4 Privacy by design

- **Collect less.** Data you do not have cannot leak.
- **State the purpose** and do not use data for another one.
- **Limit time.** Set a deletion date, and check that deletion happens, including in backups.
- **Restrict and log access.** Encrypt in transit and at rest.
- **Respect rights:** to see, correct and delete one's own data.

!!! warning "Removing names is not anonymisation"

    A date of birth, a gender and a small area identify many people. Suppose an area of 25,000 people, with birth dates spread over 80 years. There are $80 \times 365 \times 2 = 58{,}400$ combinations of date and gender for 25,000 people, so the average is 0.43 people per combination, and about 65% of the people are **alone** in theirs ($e^{-0.43}$).

**Laws.** Find out which apply where your *users* live. In Bangladesh, parliament passed a Personal Data Protection Act in April 2026, which replaced the ordinance of 2025 ([DataGuidance](https://www.dataguidance.com/jurisdictions/bangladesh)). Some duties may begin later than others, so check the current official text before you rely on a detail. The GDPR covers people in the EU even if your company is elsewhere.

## 43.5 Deciding in hard cases

1. **Who is affected?** Users, others, people who never agreed.
2. **What could go wrong,** including deliberate misuse?
3. **Is it legal?** And would you be comfortable to see it on a front page?
4. **What else is possible?** A slightly different design often removes most of the harm.
5. **Say it.** Write down the concern, the evidence and an alternative, and take it to your lead. Many problems are solved because someone asked a clear question early.

If nothing happens and people are at serious risk, use the next level: another manager, the legal or ethics office, then the channels that law provides. Keep a factual record.

## 43.6 Real problem: a loan model that is "fair because it does not know"

**Situation.** A lender trains a model on past loans. The team removed gender from the data and says: "The model cannot discriminate, it never sees gender." A colleague is not convinced.

**Model.** Removing a column does not remove the *information*. If other columns are related to it, the model can use them as a **proxy**. Here, many women work part of the year without formal employment, so "years of formal employment" is lower at the same ability to repay.

**Analysis.** In this artificial data, men and women repay **equally well**. Only the employment record differs:

```python
import numpy as np
from sklearn.linear_model import LogisticRegression

rng = np.random.default_rng(1)
n = 40_000
woman = rng.random(n) < 0.5
ability = rng.normal(0, 1, n)                                  # same for both groups
repaid = ability + rng.normal(0, 0.7, n) > -0.5
formal_years = 5 + 2 * ability - 2.5 * woman + rng.normal(0, 1, n)   # biased measure
savings_habit = ability + rng.normal(0, 1, n)                        # fair measure

def report(X, name):
    half = n // 2
    score = LogisticRegression().fit(X[:half], repaid[:half]).predict_proba(X[half:])[:, 1]
    w, good = woman[half:], repaid[half:]
    yes = score > 0.7
    print(f"{name:22s} approved: men {yes[~w].mean():.0%}, women {yes[w].mean():.0%}   "
          f"good payers refused: men {1 - yes[~w & good].mean():.0%}, "
          f"women {1 - yes[w & good].mean():.0%}")

print(f"really repaid: men {repaid[~woman].mean():.0%}, women {repaid[woman].mean():.0%}")
report(np.c_[formal_years, savings_habit], "without gender")
relative = formal_years - np.where(woman, formal_years[woman].mean(),
                                   formal_years[~woman].mean())
report(np.c_[relative, savings_habit], "corrected measure")
```

```text title="Output"
really repaid: men 66%, women 66%
without gender         approved: men 66%, women 40%   good payers refused: men 16%, women 44%
corrected measure      approved: men 54%, women 55%   good payers refused: men 27%, women 26%
```

The model never saw gender and still refuses far more women who would have repaid. It is not malicious. It learned that few formal years mean higher risk, which is true *on average* and wrong for women, for whom the same number means something else.

This harms the lender as well: it loses good customers. And it feeds itself. Refused applicants never appear in the next training set as people who repaid.

**Decision.**

1. **Keep gender for testing**, separately and protected, although it must not decide. Without it you cannot see the problem at all. ("Fairness through unawareness" is mostly unawareness.)
2. Repair the **measure**, not only the model. Ask for income in all its forms: savings groups, mobile payments, repaid small loans.
3. Agree on a definition with the business, lawyers and people concerned. For loans, equal opportunity is a sensible start: people who would repay should have the same chance.
4. Give a reason for each refusal and a way to appeal to a human.
5. Publish results by group every month, with an alert if the gap grows.

Adjusting a measure by group, as in the last line, uses gender in the decision. In some countries that is forbidden, even to correct an injustice. The fix is technically simple and legally delicate, so ask first.

**Where the model breaks.** We built the data ourselves, so we *know* that both groups repay equally. In reality you see repayment only for approved loans, and the refused ones stay unknown. Two groups are also too simple. A model can treat women fairly and people from villages fairly, and still fail women from villages. Check combinations, and mind how small they become.

## Pitfalls

- **"I only build what I am told."** Professional codes do not accept that.
- **Fairness as one number at the end.** It begins with the question and the data.
- **Consent by default,** or hidden on page 14.
- **Silence.** Raising a concern early is much cheaper than after release.

## Interview questions

??? question "You are asked to log users' exact location 'in case it is useful later'. What do you do?"

    Ask for the purpose. Suggest a smaller solution: city level, only with consent, deleted after 30 days. Explain the legal and security risk, and raise it further if necessary.

??? question "How would you check a model for bias?"

    Metrics per group and for combinations of groups, a fairness definition agreed with those responsible, a look for proxies, error analysis, and a written record.

??? question "You discover a flaw that exposed user data last month. What is the right response?"

    Report it internally at once, follow the incident process, save evidence, and support honest notification of the people affected and the authorities.

??? question "Is a model fair if it does not use gender?"

    Not necessarily. Other features can stand in for it. You need the attribute, protected, in order to test.

??? question "Why can a model not satisfy all fairness definitions?"

    If base rates differ, equal precision and equal true positive rates force different false positive rates. You must choose which matters most in the case at hand.

!!! abstract "On the job"

    Interviews increasingly include such scenarios. A calm answer with a question, a concrete alternative and a next step shows maturity.
