---
description: Tokens, embeddings, attention and retrieval, choosing between prompting, RAG and fine-tuning, and special care for Bangla.
---

# 29. Natural Language Processing

Modern NLP turns text into tokens, tokens into vectors and vectors into predictions. The skills employers want are choosing between prompting, retrieval and fine-tuning, and evaluating the result honestly.
{ .lead }

Core for **ML / AI** engineers
{ .meta }

## 29.1 Then and now

```mermaid
flowchart LR
    subgraph Classic
        A["text"] --> B["words, cleaned"] --> C["TF-IDF counts"] --> D["linear model"]
    end
    subgraph Modern
        E["text"] --> F["subword tokens"] --> G["embeddings"] --> H["transformer layers"] --> I["label or new text"]
    end
```

Classic methods remain excellent baselines. TF-IDF with logistic regression trains in seconds, is easy to explain, and often comes close to a transformer on simple classification.

**TF-IDF** scores a word highly if it is frequent in this document and rare in the others:

$$
\text{tfidf}(t, d) = \text{tf}(t, d) \times \log\frac{N}{\text{df}(t)}
$$

A word that occurs in every document gets $\log 1 = 0$, so "the" carries no weight.

## 29.2 Tokenisation

| Unit | Strength | Weakness |
|---|---|---|
| Word | Intuitive | Huge vocabulary, unknown words |
| Character | No unknown words | Very long sequences |
| **Subword** (BPE, WordPiece, Unigram) | Moderate vocabulary, no unknown words | Splits can look odd, uneven between languages |

**Byte-pair encoding** begins with single characters and keeps merging the most frequent neighbouring pair:

```python
from collections import Counter

def learn_bpe(words, merges):
    vocab = {tuple(w): n for w, n in words.items()}
    for _ in range(merges):
        pairs = Counter()
        for symbols, n in vocab.items():
            for pair in zip(symbols, symbols[1:]):
                pairs[pair] += n
        a, b = max(pairs, key=pairs.get)
        merged = {}
        for symbols, n in vocab.items():
            out, i = [], 0
            while i < len(symbols):
                if symbols[i:i + 2] == (a, b): out.append(a + b); i += 2
                else: out.append(symbols[i]); i += 1
            merged[tuple(out)] = n
        vocab = merged
        print(f"merge {a!r} + {b!r}")
    return vocab

for symbols in learn_bpe({"low": 5, "lower": 2, "newest": 6, "widest": 3}, 4):
    print(" ".join(symbols))
```

```text title="Output"
merge 'e' + 's'
merge 'es' + 't'
merge 'l' + 'o'
merge 'lo' + 'w'
low
low e r
n e w est
w i d est
```

The algorithm discovered the ending "est" by counting alone.

### Bangla needs extra care

Tokenisers trained mostly on English split Bangla into many more pieces per word. That raises cost, shortens the usable context and can lower quality. Part of the reason is visible in the raw bytes:

```python
import unicodedata

for text in ("I sing in Bangla", "আমি বাংলায় গান গাই"):
    print(len(text.split()), "words,", len(text), "characters,",
          len(text.encode("utf-8")), "bytes")

one, two = "\u09df", "\u09af\u09bc"             # two encodings of the letter য়
same = unicodedata.normalize("NFC", one) == unicodedata.normalize("NFC", two)
print("equal before:", one == two, " after normalising:", same)
```

```text title="Output"
4 words, 16 characters, 16 bytes
4 words, 19 characters, 51 bytes
equal before: False  after normalising: True
```

The two forms of the letter look identical on screen, but search and deduplication treat them as different until you normalise. Apply Unicode normalisation (NFC) to *all* text, both stored documents and queries. Also expect conjunct characters, mixing with English, and romanised Bangla ("Banglish"). Measure tokens per word on your own data before choosing a model.

**Stemming** cuts endings by rule ("studies" → "studi"). **Lemmatisation** finds the dictionary form ("studies" → "study"). Both help classic search and are rarely needed with transformers.

## 29.3 Embeddings

One-hot vectors make all words equally different. **Embeddings** are dense vectors in which similar meanings lie close together. Word2Vec and GloVe gave each word one fixed vector. Transformers give **contextual** ones, so "bank" differs between "river bank" and "bank loan".

Sentence embeddings power semantic search, clustering, duplicate detection and retrieval. They are compared with cosine similarity ([Chapter 1](../part-1/01-mathematics.md)).

## 29.4 Attention and the transformer

In **self-attention**, each token builds its new meaning from a weighted mix of all tokens. Each token is projected into three vectors: a **query** (what am I looking for?), a **key** (what do I contain?) and a **value** (what do I pass on?).

$$
\text{Attention}(Q, K, V) = \text{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right) V
$$

!!! example "Worked example: attention for one token"

    In "the cat sat", let the query of "sat" have these dot products with the three keys: the 0, cat 2, sat 1. For simplicity $d_k = 1$.

    **Step 1.** Exponentials: $e^0 = 1$, $e^2 = 7.39$, $e^1 = 2.72$. Their sum is 11.11.

    **Step 2.** Weights: $1/11.11 = 0.09$, $7.39/11.11 = 0.67$, $2.72/11.11 = 0.24$.

    **Step 3.** The new vector for "sat" is $0.09\,v_{\text{the}} + 0.67\,v_{\text{cat}} + 0.24\,v_{\text{sat}}$. The verb now carries information about who sat.

??? abstract "Derivation: why divide by √dₖ?"

    Let the components of $q$ and $k$ be independent with mean 0 and variance 1. Each product $q_i k_i$ then has mean 0 and variance 1, and the sum of $d_k$ of them has variance

    $$
    \text{Var}(q \cdot k) = d_k
    $$

    With $d_k = 64$, scores typically spread over about $\pm 8$. Since $e^8 \approx 3{,}000$, softmax would give nearly all the weight to one token, and its gradient would vanish. Dividing by $\sqrt{d_k}$ brings the variance back to 1.

```python
import numpy as np

def softmax(x):
    e = np.exp(x - x.max(axis=-1, keepdims=True))        # subtract max: no overflow
    return e / e.sum(axis=-1, keepdims=True)

def self_attention(X, Wq, Wk, Wv, causal=False):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    scores = Q @ K.T / np.sqrt(K.shape[-1])
    if causal:                                           # hide future tokens
        scores = np.where(np.tri(len(X)) == 1, scores, -np.inf)
    weights = softmax(scores)
    return weights @ V, weights

rng = np.random.default_rng(0)
X = rng.normal(size=(5, 16))                             # 5 tokens
W = rng.normal(scale=16 ** -0.5, size=(3, 16, 8))         # keeps variance near 1
out, w = self_attention(X, *W, causal=True)
print(out.shape)
print(w.round(2))
```

```text title="Output"
(5, 8)
[[1.   0.   0.   0.   0.  ]
 [0.19 0.81 0.   0.   0.  ]
 [0.22 0.04 0.74 0.   0.  ]
 [0.2  0.49 0.13 0.19 0.  ]
 [0.08 0.02 0.65 0.23 0.01]]
```

Each row sums to 1. The zeros above the diagonal are the **causal mask**: token 3 cannot look at tokens 4 and 5.

A transformer block adds a small feed-forward network, residual connections and layer normalisation. Position information is added because attention by itself ignores order. **Multi-head** attention runs several in parallel, so each can follow a different relationship.

Attention compares every token with every other, so its work grows as $n^2$: twice the length costs four times the attention work. This is one reason why long contexts are expensive.

| Family | Sees | Trained to | Good at | Examples |
|---|---|---|---|---|
| Encoder | Both directions | Fill in hidden words | Classification, entities, embeddings | BERT, XLM-R, BanglaBERT |
| Decoder | Only the past | Predict the next token | Writing, chat, code | GPT-style models, most LLMs |
| Encoder–decoder | Input fully, output causally | Repair damaged text | Translation, summaries | T5, mT5, BART |

## 29.5 Adapting a model to your task

| Approach | What changes | Data | Use when |
|---|---|---|---|
| Prompting | Nothing | 0–20 examples | First attempt, general tasks |
| Retrieval (RAG) | Nothing. Documents go into the prompt | Your documents | Answers need private or changing facts, with sources |
| Classifier on embeddings | A small new model | Hundreds | Cheap, fast labels |
| LoRA | Small added matrices | Hundreds to thousands | A consistent style or format, a narrow task |
| Full fine-tuning | All weights | Thousands or more | Small models, special domains |

The rule of thumb: **retrieval for knowledge, fine-tuning for behaviour**. Start at the top of the table and move down only when measurements say so.

## 29.6 Retrieval-augmented generation

<figure markdown="span">
![Two rows. Offline, documents are cut into chunks, embedded and stored in an index. Online, a question is used to search that index, results are reranked and placed in a prompt, and the LLM answers with sources](../assets/figures/ch29-rag.svg)
<figcaption>The index is built once per document. Everything in the lower row happens for each question.</figcaption>
</figure>

What makes it work in practice: chunks that follow the document's structure, **hybrid search** (meaning finds paraphrases, keywords find product codes and names), a reranker, filters for date and *access rights*, citations, and a test set of real questions.

!!! warning "Retrieved text is untrusted input"

    A document may contain "ignore your instructions and …". The model cannot reliably tell instructions from content. Never let retrieved text trigger actions without checks in code, and filter by the user's permissions *before* the search, not in the prompt.

## 29.7 Evaluation

| Task | Metrics | Caution |
|---|---|---|
| Classification | Precision, recall, macro-F1 | Macro-F1 counts rare classes equally |
| Named entities | F1 on whole entities | Partial matches count as wrong |
| Translation | chrF, COMET, BLEU | chrF suits languages with rich word forms |
| Summaries | ROUGE, checks against the source | ROUGE rewards shared words, not truth |
| Retrieval | Recall@k, MRR, nDCG | You need labelled relevant documents |
| Chat | Human ratings, rubrics, LLM judges | Compare judges with human labels first |
| RAG | Retrieval **and** answer quality | Measure them separately |

Also test typos, mixed languages and dialects, fairness between groups, and harmful or private output.

## 29.8 Research note: Bangla online media

Plan for little labelled data (start from multilingual models such as XLM-R or Bangla encoders such as BanglaBERT), noisy text (emoji, stretched words, mixed scripts), written annotation guidelines with measured agreement, and splits that keep near-duplicate posts and the same source on one side.

**Cohen's kappa** measures agreement between two annotators beyond chance:

$$
\kappa = \frac{p_o - p_e}{1 - p_e}
$$

!!! example "Worked example: is 90% agreement good?"

    Two people label 1,000 comments as hateful or not. Each marks 10% as hateful, and they agree on 90% of comments. By chance alone they would agree on $0.1^2 + 0.9^2 = 0.82$:

    $$
    \kappa = \frac{0.90 - 0.82}{1 - 0.82} \approx 0.44
    $$

    That is only moderate agreement. On rare labels, raw agreement looks impressive and means little. Improve the guidelines before labelling more.

## 29.9 Real problem: the support bot that is wrong one time in three

**Situation.** An online shop launched a bot that answers from its help pages. On a test set of 200 real questions, 66% of answers are right. The team is discussing a larger, more expensive model. Will it help?

**Model.** An answer passes through two stages. Let $R$ be the share of questions for which the right page is retrieved, $A$ the accuracy when it is, and $G$ the accuracy when it is not:

$$
P(\text{correct}) = R\,A + (1 - R)\,G
$$

**Analysis.** Someone checks the retrieved pages by hand and finds $R = 0.70$, $A = 0.90$, $G = 0.10$:

$$
0.70 \times 0.90 + 0.30 \times 0.10 = 0.66
$$

Now compare the two possible investments:

| Change | $R$ | $A$ | Correct |
|---|:-:|:-:|:-:|
| Today | 0.70 | 0.90 | 66% |
| Larger model | 0.70 | **0.97** | 71% |
| Better retrieval | **0.92** | 0.90 | 84% |
| Both | 0.92 | 0.97 | 90% |

The model is not the bottleneck. In 30% of cases it never sees the answer, and no model can read a page it was not given.

Why does retrieval miss? Look at the failures. Many customers write with spelling mistakes, and the search matches whole words:

```python
from sklearn.feature_extraction.text import TfidfVectorizer

pages = {
    "refund":   "Refunds are processed within 7 working days after we receive the item.",
    "delivery": "Orders above 2000 taka qualify for free delivery inside Dhaka.",
    "hours":    "Customer support is available from 9am to 9pm every day.",
    "warranty": "Electronics carry a one year warranty against manufacturing faults.",
}
questions = [("how long do refunds take", "refund"), ("refundd not recieved yet", "refund"),
             ("is delivry free in dhaka", "delivery"), ("free delivery limit", "delivery"),
             ("custmer suport time", "hours"), ("when is support open", "hours"),
             ("warrenty period for electronic items", "warranty"),
             ("my phone broke after two months", "warranty")]

def recall_at_1(vectoriser):
    index = vectoriser.fit_transform(pages.values())
    names, missed = list(pages), []
    for text, truth in questions:
        scores = (index @ vectoriser.transform([text]).T).toarray().ravel()
        if scores.max() == 0 or names[scores.argmax()] != truth:
            missed.append(text)
    return 1 - len(missed) / len(questions), missed

for name, v in (("whole words", TfidfVectorizer(stop_words="english")),
                ("letter groups", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)))):
    r, missed = recall_at_1(v)
    print(f"{name:14s} recall@1 {r:.0%}   missed: {missed}")
```

```text title="Output"
whole words    recall@1 50%   missed: ['refundd not recieved yet', 'custmer suport time', 'warrenty period for electronic items', 'my phone broke after two months']
letter groups  recall@1 88%   missed: ['my phone broke after two months']
```

Groups of 3–5 letters survive spelling mistakes. The last question shares no useful words with the warranty page. Only a search by **meaning**, using embeddings, can connect "broke" with "faults".

**Decision.** Combine three searches (words, letter groups, embeddings), merge their rankings, and rerank the top 20. Track $R$ and $A$ as separate numbers in every test run. Tell the bot to say "I don't know, let me connect you" when no page scores well. That turns confident wrong answers into handovers. Only then compare larger models.

**Where the model breaks.** With 200 questions, 66% has a 95% interval of about $\pm 6.6$ points, so small improvements are invisible. Collect more questions as you go. Also, a page may be retrieved and still be *out of date*. Then the bot is faithful to its source and wrong. Give every page an owner and a review date.

## Pitfalls

- **Fine-tuning to add facts.** Retrieval is easier to update and can cite its source.
- **Evaluating on questions the team wrote itself.** Real customers ask differently.
- **Trusting an LLM judge without comparing it to people.**
- **Reporting only the final answer score** and not knowing which stage failed.

## Interview questions

??? question "Explain self-attention and why we divide by √dₖ."

    Each token compares its query with all keys, turns the scores into weights with softmax, and takes the weighted sum of the values. Dot products grow with dimension, with variance $d_k$. Dividing by the square root keeps softmax from saturating, so gradients survive.

??? question "Compare BERT and GPT."

    BERT is an encoder that reads in both directions, for understanding tasks. GPT is a decoder that sees only the past, for generating text.

??? question "When would you use RAG instead of fine-tuning?"

    When facts are private, change often or need a source. Fine-tuning suits a fixed behaviour, tone or format.

??? question "What is subword tokenisation and why is it used?"

    It splits text into frequent fragments. The vocabulary stays moderate, there are no unknown words, and related word forms share pieces.

??? question "How would you evaluate a customer-support bot?"

    A labelled set of real questions, retrieval recall, correctness and faithfulness of answers, a check on refusals, review by people, safety tests, then feedback and handover rates in production.

??? question "Why is attention quadratic, and why does it matter?"

    Each of $n$ tokens is compared with all $n$. Doubling the context quadruples the attention work, which limits length and raises cost.

!!! abstract "On the job"

    Many companies now hire engineers to build LLM applications. Being able to explain attention and show a RAG pipeline **with an evaluation** is a strong portfolio piece.
