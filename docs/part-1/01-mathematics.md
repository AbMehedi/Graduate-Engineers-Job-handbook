---
description: Vectors, matrices, eigenvectors, derivatives and gradient descent, each derived by hand and then checked in code.
---

# 1. Mathematics for Computer Science

Linear algebra describes data and the transformations applied to it. Calculus describes how an output responds to a change in its input. Together they explain most of what happens inside a machine learning model.
{ .lead }

Core for **ML / AI** and **research** engineers
{ .meta }

A trained model is a function $f$ that maps an input to an output:

$$
y = f(x)
$$

The input $x$ might be an email, $f$ a spam classifier and $y$ the label "spam". Knowing the structure of $f$ lets you reason about whether it is correct, how fast it runs and where it breaks.

## 1.1 Vectors and similarity

A **vector** is an ordered list of numbers. An image, a user profile and a word embedding are all vectors once they are stored as numbers.

The **dot product** multiplies matching entries and adds the results. The **norm** is the length of a vector.

$$
\mathbf a \cdot \mathbf b = \sum_{i=1}^{n} a_i b_i
\qquad
\lVert \mathbf a \rVert = \sqrt{\mathbf a \cdot \mathbf a}
$$

The dot product grows with both alignment and length. Dividing by the lengths leaves alignment alone, which is **cosine similarity**:

$$
\cos\theta = \frac{\mathbf a \cdot \mathbf b}{\lVert \mathbf a \rVert\,\lVert \mathbf b \rVert}
\qquad -1 \le \cos\theta \le 1
$$

<figure markdown="span">
![Three pairs of vectors at 30, 90 and 150 degrees, with cosines 0.87, 0 and minus 0.87](../assets/figures/ch01-cosine.svg)
<figcaption>Cosine similarity depends on the angle between two vectors, not on their lengths.</figcaption>
</figure>

!!! example "Worked example: is “king” closer to “queen” or to “apple”?"

    Take three toy embeddings:
    $\mathbf k = (0.9, 0.8, 0.1)$, $\mathbf q = (0.85, 0.82, 0.9)$, $\mathbf a = (0.1, 0.05, 0.2)$.

    **Step 1. Dot products**

    $$
    \begin{aligned}
    \mathbf k \cdot \mathbf q &= 0.9(0.85) + 0.8(0.82) + 0.1(0.9) = 0.765 + 0.656 + 0.090 = 1.511 \\
    \mathbf k \cdot \mathbf a &= 0.9(0.1) + 0.8(0.05) + 0.1(0.2) = 0.090 + 0.040 + 0.020 = 0.150
    \end{aligned}
    $$

    **Step 2. Norms**

    $$
    \begin{aligned}
    \lVert \mathbf k \rVert &= \sqrt{0.81 + 0.64 + 0.01} = \sqrt{1.46} \approx 1.2083 \\
    \lVert \mathbf q \rVert &= \sqrt{0.7225 + 0.6724 + 0.81} = \sqrt{2.2049} \approx 1.4849 \\
    \lVert \mathbf a \rVert &= \sqrt{0.01 + 0.0025 + 0.04} = \sqrt{0.0525} \approx 0.2291
    \end{aligned}
    $$

    **Step 3. Divide**

    $$
    \cos(\mathbf k, \mathbf q) = \frac{1.511}{1.2083 \times 1.4849} \approx 0.842
    \qquad
    \cos(\mathbf k, \mathbf a) = \frac{0.150}{1.2083 \times 0.2291} \approx 0.542
    $$

    "King" is closer to "queen".

```python
import numpy as np

def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

king  = np.array([0.90, 0.80, 0.10])
queen = np.array([0.85, 0.82, 0.90])
apple = np.array([0.10, 0.05, 0.20])

print(f"king-queen {cosine(king, queen):.3f}")
print(f"king-apple {cosine(king, apple):.3f}")
```

```text title="Output"
king-queen 0.842
king-apple 0.542
```

!!! tip "Practical shortcut"

    If every vector is normalised to length 1 when it is stored, cosine similarity is just the dot product. Vector databases use this to make search cheaper.

## 1.2 Matrices as transformations

A **matrix** is a grid of numbers that turns one vector into another. Each output entry is the dot product of one row with the input:

$$
\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}
\begin{bmatrix} 5 \\ 6 \end{bmatrix}
=
\begin{bmatrix} 1(5) + 2(6) \\ 3(5) + 4(6) \end{bmatrix}
=
\begin{bmatrix} 17 \\ 39 \end{bmatrix}
$$

A quicker way to read a matrix is by its **columns**. The first column is where $(1, 0)$ lands and the second is where $(0, 1)$ lands. Those two facts fix where everything else goes.

<figure markdown="span">
![An L-shape in its original position, rotated 90 degrees, and stretched to twice its width](../assets/figures/ch01-transforms.svg)
<figcaption>Read the columns of each matrix, then find the two arrows. They match.</figcaption>
</figure>

**Shapes must chain.** An $(m \times n)$ matrix times an $(n \times p)$ matrix gives $(m \times p)$. The inner sizes have to agree.

A dense neural network layer is one matrix multiply, one shift and one non-linearity:

$$
\underbrace{\mathbf h}_{128 \times 1}
= \operatorname{ReLU}\bigl(
\underbrace{W}_{128 \times 784}\;
\underbrace{\mathbf x}_{784 \times 1}
+ \underbrace{\mathbf b}_{128 \times 1}\bigr)
$$

That layer has $128 \times 784 + 128 = 100{,}480$ parameters.

| Concept | Plain meaning | Where you meet it at work |
|---|---|---|
| Dot product | Alignment, scaled by both lengths | Similarity search, attention scores |
| Norm | Length of a vector | Regularisation, normalising embeddings |
| Linear independence | No vector is a combination of the others | Redundant features, multicollinearity |
| Basis and dimension | Smallest set of directions that spans a space | Embedding size, number of PCA components |
| Matrix multiply | Apply one transformation after another | Every neural network layer |
| Eigenvectors | Directions a matrix scales but does not turn | PCA, PageRank, stability analysis |
| Singular value decomposition (SVD) | Rotate, scale, rotate | Compression, recommenders |
| Low-rank factorisation | A large matrix as a product of two thin ones | LoRA fine-tuning |

### Running a matrix backwards: rank and least squares

Often you know the output $\mathbf y$ and want the input. Solving $A\mathbf x = \mathbf y$ has three possible outcomes, and the **rank** of $A$ (its number of independent columns) helps decide which one you get:

| Situation | Solutions | What it looks like in practice |
|---|---|---|
| Square, full rank | Exactly one | Every input can be recovered |
| Dependent columns | None or infinitely many | Two features carry the same information, so their weights are not unique |
| More rows than columns | Usually none | Real data: many noisy measurements, few parameters |

The third case is the normal one in engineering. No exact answer exists, so look for the closest one. The combinations of the columns of $A$ form a flat surface, and the nearest point to $\mathbf y$ on it is directly below $\mathbf y$. The leftover error is therefore **perpendicular to every column**:

$$
A^\top(\mathbf y - A\mathbf x) = 0
\;\Longrightarrow\;
A^\top A\,\mathbf x = A^\top \mathbf y
$$

These are the **normal equations**. They give the least-squares fit without any iteration.

!!! example "Worked example: fit a line to three points"

    Fit $y = wx + b$ to $(1, 2), (2, 3), (3, 5)$. No line passes through all three.

    $$
    A = \begin{bmatrix} 1 & 1 \\ 2 & 1 \\ 3 & 1 \end{bmatrix}
    \qquad
    A^\top A = \begin{bmatrix} 14 & 6 \\ 6 & 3 \end{bmatrix}
    \qquad
    A^\top \mathbf y = \begin{bmatrix} 23 \\ 10 \end{bmatrix}
    $$

    From the second row, $b = (10 - 6w)/3$. Substitute into the first: $14w + 2(10 - 6w) = 23$, so $w = \tfrac32$ and $b = \tfrac13$.

    **Check.** The errors are $\tfrac16, -\tfrac13, \tfrac16$. Against the first column: $1(\tfrac16) - 2(\tfrac13) + 3(\tfrac16) = 0$. Against the second: $\tfrac16 - \tfrac13 + \tfrac16 = 0$. Both are perpendicular, so this is the best line.

In code, use `np.linalg.lstsq` instead of forming $A^\top A$ yourself. Forming it squares the condition number, which can lose half of your significant digits when features are nearly dependent.

## 1.3 Eigenvectors and PCA

An **eigenvector** of a square matrix $A$ is a non-zero vector whose direction $A$ leaves alone (or exactly reverses). The **eigenvalue** $\lambda$ is the scale factor:

$$
A\mathbf v = \lambda \mathbf v
$$

**Principal component analysis (PCA)** finds the directions in which data varies most. Those directions are eigenvectors of the covariance matrix.

??? abstract "Derivation: why the best direction is an eigenvector"

    Let $C$ be the covariance matrix of centred data and $\mathbf w$ a unit vector. The variance of the data projected onto $\mathbf w$ is $\mathbf w^\top C \mathbf w$. Maximise it subject to $\mathbf w^\top \mathbf w = 1$ with a Lagrange multiplier:

    $$
    \mathcal L(\mathbf w, \lambda) = \mathbf w^\top C \mathbf w - \lambda(\mathbf w^\top \mathbf w - 1)
    $$

    Set the gradient to zero, using the fact that $C$ is symmetric:

    $$
    \nabla_{\mathbf w}\mathcal L = 2C\mathbf w - 2\lambda \mathbf w = 0
    \;\Longrightarrow\;
    C\mathbf w = \lambda \mathbf w
    $$

    So $\mathbf w$ is an eigenvector. The variance it captures is $\mathbf w^\top C \mathbf w = \lambda\,\mathbf w^\top\mathbf w = \lambda$. The largest eigenvalue therefore gives the best direction.

!!! example "Worked example: PCA on a 2 × 2 covariance matrix"

    $$
    C = \begin{bmatrix} 2 & 1 \\ 1 & 2 \end{bmatrix}
    $$

    **Step 1. Eigenvalues** come from $\det(C - \lambda I) = 0$:

    $$
    (2-\lambda)^2 - 1 = 0
    \;\Longrightarrow\; 2 - \lambda = \pm 1
    \;\Longrightarrow\; \lambda_1 = 3,\quad \lambda_2 = 1
    $$

    **Step 2. First eigenvector.** Solve $(C - 3I)\mathbf v = 0$:

    $$
    \begin{bmatrix} -1 & 1 \\ 1 & -1 \end{bmatrix}
    \begin{bmatrix} v_1 \\ v_2 \end{bmatrix} = 0
    \;\Longrightarrow\; v_1 = v_2
    \;\Longrightarrow\; \mathbf v_1 = \tfrac{1}{\sqrt 2}(1, 1)
    $$

    **Step 3. Variance explained.** The total variance is $3 + 1 = 4$, which equals the trace of $C$. The first component explains $3/4 = 75\%$.

    Both features rise together, so the main direction is the diagonal.

```python
rng = np.random.default_rng(0)
mix = np.array([[2.0, 1.0], [0.0, 0.8]])      # makes the features correlated
X = rng.normal(size=(500, 2)) @ mix

Xc = X - X.mean(axis=0)              # 1. centre
cov = Xc.T @ Xc / (len(Xc) - 1)      # 2. covariance matrix
vals, vecs = np.linalg.eigh(cov)     # 3. eigenvalues, in ascending order
order = vals.argsort()[::-1]         #    so reverse them
explained = vals[order] / vals.sum()
Z = Xc @ vecs[:, order[:1]]          # 4. project onto the top component

print("variance explained:", explained.round(3))
print("shape before and after:", X.shape, Z.shape)
```

```text title="Output"
variance explained: [0.915 0.085]
shape before and after: (500, 2) (500, 1)
```

<figure markdown="span">
![A tilted cloud of points with a long arrow along its length and a short arrow across it](../assets/figures/ch01-pca.svg)
<figcaption>The same 500 points (260 drawn). Each arrow is two standard deviations long.</figcaption>
</figure>

### SVD and low-rank approximation

Eigenvectors need a square matrix. The **singular value decomposition** works for any matrix and splits it into a rotation, a scaling and another rotation:

$$
A = U \Sigma V^\top = \sum_i \sigma_i\, \mathbf u_i \mathbf v_i^\top
\qquad \sigma_1 \ge \sigma_2 \ge \dots \ge 0
$$

Each term is a simple rank-1 layer, and the singular value $\sigma_i$ says how much it matters. Keeping the first $r$ layers gives the best possible rank-$r$ approximation in the least-squares sense (the Eckart–Young theorem). PCA is the SVD of centred data, with $\lambda_i = \sigma_i^2/(n-1)$.

**Why it matters: LoRA.** Fine-tuning a $4096 \times 4096$ weight matrix directly means training 16,777,216 numbers. LoRA assumes the *change* has low rank and learns it as a product of a $4096 \times 8$ and an $8 \times 4096$ matrix. That is 65,536 numbers, or **0.39%** of the original.

## 1.4 Derivatives and the chain rule

The **derivative** is the rate at which an output changes as its input changes. The **gradient** collects the partial derivatives into a vector that points in the direction of steepest increase.

$$
f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}
\qquad
\nabla L(\theta) = \left[\frac{\partial L}{\partial \theta_1}, \dots, \frac{\partial L}{\partial \theta_n}\right]
$$

The **chain rule** handles functions inside functions by multiplying local derivatives. Backpropagation is the chain rule applied layer by layer, starting from the loss and reusing the results already computed.

$$
\frac{dL}{dx} = \frac{dL}{dy} \cdot \frac{dy}{dx}
$$

!!! example "Worked example: backpropagation through one neuron"

    One sigmoid neuron with squared loss. Inputs: $x = 2$, $w = 0.5$, $b = 0$, target $y = 1$.

    ```mermaid
    flowchart LR
        w["w = 0.5"] --> z["z = wx + b = 1"]
        z --> s["ŷ = σ(z) = 0.7311"]
        s --> L["L = (ŷ − y)² = 0.0723"]
    ```

    **Forward pass** gives the values in the diagram. **Backward pass** needs one local derivative per arrow:

    $$
    \begin{aligned}
    \frac{\partial L}{\partial \hat y} &= 2(\hat y - y) = 2(0.7311 - 1) = -0.5379 \\[6pt]
    \frac{\partial \hat y}{\partial z} &= \hat y(1 - \hat y) = 0.7311 \times 0.2689 = 0.1966 \\[6pt]
    \frac{\partial z}{\partial w} &= x = 2
    \end{aligned}
    $$

    Multiply them:

    $$
    \frac{\partial L}{\partial w} = (-0.5379)(0.1966)(2) \approx -0.2115
    $$

    The gradient is negative, so increasing $w$ lowers the loss. That makes sense: the prediction is too low.

You can check any derivative numerically. The central difference has error of order $h^2$, compared with order $h$ for the one-sided version.

```python
def numerical_grad(f, x, h=1e-5):
    return (f(x + h) - f(x - h)) / (2 * h)

def neuron_loss(w, x=2.0, b=0.0, y=1.0):
    y_hat = 1 / (1 + np.exp(-(w * x + b)))
    return (y_hat - y) ** 2

cubic = lambda x: x**3 + 2*x             # derivative: 3x² + 2
print(f"neuron: {numerical_grad(neuron_loss, 0.5):.4f}  by hand: -0.2115")
print(f"cubic:  {numerical_grad(cubic, 2.0):.4f}  by hand: {3 * 2**2 + 2}")
```

```text title="Output"
neuron: -0.2115  by hand: -0.2115
cubic:  14.0000  by hand: 14
```

## 1.5 Gradient descent

The gradient points uphill, so step the other way. The **learning rate** $\eta$ sets the step size.

$$
\theta_{t+1} = \theta_t - \eta\,\nabla L(\theta_t)
$$

**Task:** fit a line $\hat y = wx + b$ by minimising the mean squared error. With $e_i = \hat y_i - y_i$:

$$
L = \frac1n \sum_{i=1}^n e_i^2
\qquad
\frac{\partial L}{\partial w} = \frac2n \sum_{i=1}^n e_i x_i
\qquad
\frac{\partial L}{\partial b} = \frac2n \sum_{i=1}^n e_i
$$

The factor $x_i$ in the first gradient comes from the chain rule, because $\partial \hat y_i / \partial w = x_i$.

!!! example "Worked example: one step by hand"

    Data: $(1, 5), (2, 7), (3, 9)$, which lies exactly on $y = 2x + 3$. Start at $w = b = 0$ with $\eta = 0.1$.

    | $x$ | $y$ | $\hat y$ | $e = \hat y - y$ | $e \cdot x$ |
    |:-:|:-:|:-:|:-:|:-:|
    | 1 | 5 | 0 | −5 | −5 |
    | 2 | 7 | 0 | −7 | −14 |
    | 3 | 9 | 0 | −9 | −27 |
    | | | **Sum** | **−21** | **−46** |

    $$
    \begin{aligned}
    L &= \tfrac13(25 + 49 + 81) \approx 51.67 \\[6pt]
    \tfrac{\partial L}{\partial w} &= \tfrac23(-46) \approx -30.67
    &\Rightarrow\; w &= 0 - 0.1(-30.67) = 3.067 \\[6pt]
    \tfrac{\partial L}{\partial b} &= \tfrac23(-21) = -14
    &\Rightarrow\; b &= 0 - 0.1(-14) = 1.4
    \end{aligned}
    $$

    The new errors are $-0.533,\ 0.533,\ 1.6$, so the loss drops from 51.67 to 1.04 in one step.

```python
rng = np.random.default_rng(42)
x = rng.uniform(0, 10, 200)
y = 3.0 * x + 7.0 + rng.normal(0, 1.5, 200)   # true w = 3, b = 7, plus noise

w, b, lr = 0.0, 0.0, 0.01
for step in range(2001):
    err = w * x + b - y
    if step % 500 == 0:
        print(f"step {step:4d}  loss={np.mean(err**2):7.3f}  w={w:.3f} b={b:.3f}")
    w -= lr * 2 * np.mean(err * x)
    b -= lr * 2 * np.mean(err)

A = np.column_stack([x, np.ones_like(x)])
w_ls, b_ls = np.linalg.lstsq(A, y, rcond=None)[0]
print(f"exact least squares:     w={w_ls:.3f} b={b_ls:.3f}")
```

```text title="Output"
step    0  loss=555.410  w=0.000 b=0.000
step  500  loss=  2.311  w=3.181 b=6.001
step 1000  loss=  2.241  w=3.106 b=6.488
step 1500  loss=  2.241  w=3.100 b=6.532
step 2000  loss=  2.241  w=3.099 b=6.536
exact least squares:     w=3.099 b=6.536
```

The result is not 3 and 7. Gradient descent has converged to the **least-squares line for this noisy sample**, which matches the exact solution on the last line. The gap to the true values is sampling noise. More steps will not close it, but more data will.

### Why stepping downhill works

A first-order Taylor expansion predicts the loss after a small step $-\eta\nabla L$:

$$
L(\theta - \eta\nabla L) \approx L(\theta) - \eta\,\lVert \nabla L(\theta) \rVert^2
$$

The second term is never positive, so a small enough step always reduces the loss unless the gradient is zero. Two limits follow:

- **The approximation is only local.** If $\eta$ is large, the curvature it ignores takes over. The next section calculates where that happens.
- **A zero gradient is not always a minimum.** It can be a saddle point. If the loss is **convex** (bowl-shaped, like mean squared error for a line), every point with zero gradient is a global minimum. Neural network losses are not convex.

**Stochastic gradient descent** uses a random mini-batch instead of all the data. The batch gradient equals the full gradient on average, so steps are noisy but point the right way, and each one costs far less.

### Choosing the learning rate

<figure markdown="span">
![Loss over 40 steps. A rate of 0.001 falls slowly, 0.01 falls quickly, 0.05 shoots past one million within five steps](../assets/figures/ch01-learning-rate.svg)
<figcaption>Same data, three learning rates. The loss axis is logarithmic.</figcaption>
</figure>

For a quadratic loss the safe range can be calculated. Let $H$ be the matrix of second derivatives (the Hessian). Each step multiplies the error along an eigenvector of $H$ by $(1 - \eta\lambda)$. The error shrinks only if that factor is between −1 and 1:

$$
\lvert 1 - \eta\lambda \rvert < 1 \ \text{ for every } \lambda
\;\Longrightarrow\;
0 < \eta < \frac{2}{\lambda_{\max}}
$$

```python
def step_limit(x):
    H = 2 * np.array([[np.mean(x * x), np.mean(x)], [np.mean(x), 1.0]])
    small, large = np.linalg.eigvalsh(H)
    return 2 / large, large / small

scaled = (x - x.mean()) / x.std()
for name, feature in [("raw x", x), ("standardised x", scaled)]:
    limit, ratio = step_limit(feature)
    print(f"{name:15s} largest lr={limit:.4f}  curvature ratio={ratio:.0f}")
```

```text title="Output"
raw x           largest lr=0.0302  curvature ratio=138
standardised x  largest lr=1.0000  curvature ratio=1
```

This explains the chart: 0.05 is above the limit of 0.0302, so it diverges. It also shows why **feature scaling** matters. The ratio of 138 describes a long narrow valley in which gradient descent zig-zags. Standardising turns it into a round bowl.

## 1.6 Real problem: search 10 million documents on one server

**Situation.** Your team wants semantic search over 10 million documents. Each is embedded as 768 32-bit floats. You have one server with 32 GB of RAM, and a query must finish in 200 ms. A colleague says you need a cluster. Is that true?

**Model.** Exact search compares the query with every document. For normalised vectors that is one matrix-vector product, $\mathbf s = D\mathbf q$, with $D$ of shape $10^7 \times 768$.

**Analysis.**

$$
\text{memory} = 10^7 \times 768 \times 4 \text{ bytes} = 30.7 \text{ GB}
$$

That leaves almost nothing for the operating system. Speed is a problem too. The arithmetic is simple, so the limit is how fast the processor can read the vectors. Assuming 20 GB/s of memory bandwidth:

$$
\text{time} \approx \frac{30.7 \text{ GB}}{20 \text{ GB/s}} \approx 1.5 \text{ s}
$$

Both problems have the same cause, too many bytes, so shrink the vectors:

| Option | Bytes per vector | Memory | Scan time |
|---|:-:|:-:|:-:|
| 768 floats | 3,072 | 30.7 GB | 1.5 s |
| 768 values rounded to 8-bit integers | 768 | 7.7 GB | 0.38 s |
| PCA to 256 dimensions, then 8-bit | 256 | 2.6 GB | **0.13 s** |

Only the last option meets the target. What does it cost in quality? Measure **recall@10**, the share of the true top 10 that is still found. Then try a cheap repair: use the small vectors to pick 100 candidates and re-rank those with the full vectors.

```python
rng = np.random.default_rng(0)
unit = lambda m: m / np.linalg.norm(m, axis=1, keepdims=True)

# Synthetic embeddings: 300 underlying factors of decreasing strength, plus noise
factors = rng.normal(size=(300, 768)) / np.sqrt(np.arange(1, 301))[:, None]
docs = rng.normal(size=(20_000, 300)) @ factors
docs = docs + 0.3 * rng.normal(size=docs.shape)
queries = unit(docs[:200] + 0.8 * rng.normal(size=(200, 768)))
docs = unit(docs)

_, axes = np.linalg.eigh(docs.T @ docs)
P = axes[:, ::-1][:, :256]                       # top 256 directions

def int8_scores(q, d):
    scale = 127 / np.abs(d).max()
    return np.round(q * scale) @ np.round(d * scale).T

def top(scores, k):
    return np.argsort(-scores, axis=1)[:, :k]

truth = top(queries @ docs.T, 10)

def recall(scores, k):
    return np.mean([np.isin(t, c).mean() for t, c in zip(truth, top(scores, k))])

for name, s in [("768 dims, int8", int8_scores(queries, docs)),
                ("256 dims, int8", int8_scores(queries @ P, docs @ P))]:
    print(f"{name}: recall@10 = {recall(s, 10):.3f}, "
          f"after re-ranking 100 = {recall(s, 100):.3f}")
```

```text title="Output"
768 dims, int8: recall@10 = 0.985, after re-ranking 100 = 1.000
256 dims, int8: recall@10 = 0.944, after re-ranking 100 = 1.000
```

**Decision.** One server is enough. Keep the 256-dimension 8-bit vectors in memory, fetch 100 candidates, then read those 100 full vectors from SSD and re-rank. That read is $100 \times 3$ KB, about 0.3 MB.

**Where the model breaks.** The test data is synthetic, so repeat the measurement on your own embeddings before deciding. The estimate also covers one query at a time. Twenty simultaneous queries share the same memory bandwidth. At that point an approximate index such as HNSW, which visits only a small fraction of the vectors, is the next step.

## Pitfalls

- **Mixing up `*` and `@` in NumPy.** `*` is element-wise and `@` is matrix multiplication. Broadcasting can hide the mistake, so no error appears.
- **Ignoring shapes.** Write the shape of each tensor in a comment until it becomes a habit.
- **Expecting a global minimum.** On a non-convex loss, gradient descent finds a region that is good enough, not a guaranteed best.
- **Skipping feature scaling.** One feature with a large range forces a tiny learning rate on all the others.
- **Forgetting to centre data before PCA.** The first component then tends to point at the mean instead of along the variation.

## Interview questions

??? question "What does the dot product of two unit vectors tell you?"

    The cosine of the angle between them: 1 for the same direction, 0 for orthogonal, −1 for opposite.

??? question "Why does backpropagation need the chain rule?"

    The loss is a composition of layer functions. The chain rule multiplies the local derivatives to give the gradient for each parameter. Working backwards from the single loss value lets every layer reuse what the later layers already computed.

??? question "What happens if the learning rate is too high?"

    Updates overshoot the minimum, so the loss oscillates or grows until it overflows to `inf` or `NaN`. For a quadratic loss the threshold is $2/\lambda_{\max}$ of the Hessian.

??? question "Explain PCA in one minute."

    Centre the data, compute the covariance matrix and take its eigenvectors with the largest eigenvalues. Projecting onto them keeps as much variance as possible in fewer dimensions. Each eigenvalue is the variance along its component. In practice libraries use the SVD of the centred data, which is numerically more stable.

??? question "W is 64 × 128 and x is 128 × 1. What is the shape of Wx?"

    64 × 1. The inner sizes (128) match and cancel, leaving the outer sizes.

??? question "Why might linear regression give unstable weights when two features are almost identical?"

    The columns are nearly dependent, so many combinations of the two weights give almost the same predictions. A little noise then moves the weights a lot. Drop one feature, combine them, or add L2 regularisation, which picks the smallest weights among the near-ties.

!!! abstract "On the job"

    Cosine similarity ranks results in vector search and RAG systems. Gradient descent is the idea behind `optimizer.step()`. PCA and SVD appear in feature engineering and model compression.
