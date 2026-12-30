---
description: Neurons, backpropagation by hand, training that works, and calculating whether a model fits on your GPU.
---

# 28. Neural Networks and Deep Learning

A neural network is a stack of simple differentiable functions trained by gradient descent. Once you have written the forward and backward passes for a tiny one, every framework becomes a convenience and not a mystery.
{ .lead }

Core for **ML / AI** engineers
{ .meta }

## 28.1 The neuron

A neuron computes a weighted sum, adds a bias and applies a non-linear function:

$$
z = w^\top x + b, \qquad a = f(z)
$$

**Why the non-linearity?** Without it, layers collapse into one:

$$
W_2(W_1 x) = (W_2 W_1)\,x
$$

A hundred linear layers are still one linear layer. The function $f$ is what makes depth useful.

| Activation | Formula | Notes |
|---|---|---|
| Sigmoid | $1/(1 + e^{-z})$ | Output for a yes/no probability. Flat at both ends |
| Tanh | $(e^z - e^{-z})/(e^z + e^{-z})$ | Centred at zero. Also flattens |
| ReLU | $\max(0, z)$ | Default for many networks. Units can "die" at zero |
| GELU, SiLU | Smooth versions of ReLU | Common in transformers |
| Softmax | $e^{z_i} / \sum_j e^{z_j}$ | Output for one of several classes. Sums to 1 |

## 28.2 Forward and backward

A network with one hidden layer and a yes/no output:

$$
h = \tanh(W_1 x + b_1), \qquad p = \sigma(W_2 h + b_2), \qquad
L = -\bigl[y \log p + (1-y)\log(1-p)\bigr]
$$

**Backpropagation** applies the chain rule from the loss backwards and reuses values from the forward pass. The first step is unusually neat.

??? abstract "Derivation: why the output gradient is just p − y"

    By the chain rule, $\dfrac{\partial L}{\partial z} = \dfrac{\partial L}{\partial p}\cdot\dfrac{\partial p}{\partial z}$. The two parts are

    $$
    \frac{\partial L}{\partial p} = -\frac yp + \frac{1-y}{1-p} = \frac{p - y}{p(1-p)}
    \qquad
    \frac{\partial p}{\partial z} = p(1-p)
    $$

    The factor $p(1-p)$ cancels and leaves

    $$
    \frac{\partial L}{\partial z} = p - y
    $$

    *Prediction minus truth.* This is why cross-entropy is paired with sigmoid and softmax. With squared error the factor $p(1-p)$ would remain. It is almost zero when the network is confidently wrong, exactly when it most needs to learn.

The rest follows layer by layer:

$$
\begin{aligned}
\frac{\partial L}{\partial W_2} &= (p - y)\, h^\top
&\qquad
\frac{\partial L}{\partial h} &= W_2^\top (p - y) \\[6pt]
\frac{\partial L}{\partial z_1} &= \frac{\partial L}{\partial h} \odot (1 - h^2)
&\qquad
\frac{\partial L}{\partial W_1} &= \frac{\partial L}{\partial z_1}\, x^\top
\end{aligned}
$$

### XOR from scratch

XOR cannot be separated by one straight line, so a single neuron fails. One hidden layer is enough. In code each *row* is an example, so the transposes move accordingly:

```python
import numpy as np

rng = np.random.default_rng(0)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
y = np.array([[0], [1], [1], [0]], dtype=float)
W1, b1 = rng.normal(size=(2, 8)), np.zeros((1, 8))
W2, b2 = rng.normal(size=(8, 1)), np.zeros((1, 1))

def forward():
    h = np.tanh(X @ W1 + b1)
    p = 1 / (1 + np.exp(-(h @ W2 + b2)))
    return h, p, -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))

def backward(h, p):
    dz2 = (p - y) / len(X)
    dz1 = (dz2 @ W2.T) * (1 - h ** 2)
    return X.T @ dz1, dz1.sum(0, keepdims=True), h.T @ dz2, dz2.sum(0, keepdims=True)

# Check one gradient against a finite difference before trusting it
h, p, _ = forward()
analytic, eps = backward(h, p)[0][1, 3], 1e-6
W1[1, 3] += eps; up = forward()[2]
W1[1, 3] -= 2 * eps; down = forward()[2]
W1[1, 3] += eps
print("gradient check:", np.isclose(analytic, (up - down) / (2 * eps)))

for step in range(5001):
    h, p, loss = forward()
    if step % 1000 == 0:
        print(f"step {step:4d}  loss {loss:.4f}")
    for w, g in zip((W1, b1, W2, b2), backward(h, p)):
        w -= 0.5 * g
print("predictions:", p.ravel().round(2))
```

```text title="Output"
gradient check: True
step    0  loss 0.7414
step 1000  loss 0.0029
step 2000  loss 0.0013
step 3000  loss 0.0008
step 4000  loss 0.0006
step 5000  loss 0.0005
predictions: [0. 1. 1. 0.]
```

That is the whole idea of deep learning. Frameworks derive the backward pass automatically and run it on GPUs.

## 28.3 The same in PyTorch

```py
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset, random_split

torch.manual_seed(0)
device = "cuda" if torch.cuda.is_available() else "cpu"

X = torch.randn(5000, 20)
y = (X[:, :3].sum(dim=1) > 0).long()               # only 3 features matter
train, val = random_split(TensorDataset(X, y), [4000, 1000])

model = nn.Sequential(
    nn.Linear(20, 64), nn.ReLU(), nn.Dropout(0.2),
    nn.Linear(64, 2),                              # raw scores, no softmax
).to(device)
optimiser = torch.optim.AdamW(model.parameters(), lr=1e-3)
loss_fn = nn.CrossEntropyLoss()                    # applies softmax itself

for epoch in range(5):
    model.train()
    for xb, yb in DataLoader(train, batch_size=64, shuffle=True):
        optimiser.zero_grad()                      # 1. clear old gradients
        loss = loss_fn(model(xb.to(device)), yb.to(device))    # 2. forward
        loss.backward()                            # 3. backward
        optimiser.step()                           # 4. update

    model.eval()                                   # switches dropout off
    with torch.no_grad():
        right = sum((model(xb.to(device)).argmax(1).cpu() == yb).sum().item()
                    for xb, yb in DataLoader(val, batch_size=256))
    print(f"epoch {epoch}: validation accuracy {right / len(val):.3f}")
```

```text title="Example output"
epoch 0: validation accuracy 0.893
epoch 1: validation accuracy 0.949
epoch 2: validation accuracy 0.960
epoch 3: validation accuracy 0.971
epoch 4: validation accuracy 0.978
```

Learn the four-line inner loop by heart. The classic bugs are forgetting `zero_grad()` (gradients add up), forgetting `model.eval()` (dropout stays on), and applying softmax before `CrossEntropyLoss`.

## 28.4 Optimisers

| Optimiser | Idea | Notes |
|---|---|---|
| SGD | $\theta \leftarrow \theta - \eta \nabla L$ on a small batch | Simple, needs tuning |
| Momentum | Keep a running direction | Moves faster along narrow valleys |
| RMSProp | Divide by the recent size of the gradient | A step size for each parameter |
| AdamW | Momentum, RMSProp and separate weight decay | Default for transformers |

A learning-rate **schedule** (rise during warm-up, then fall) often matters as much as the optimiser. If the loss explodes or becomes NaN, lower the learning rate first.

## 28.5 Making deep networks train

!!! example "Worked example: vanishing gradients"

    The slope of a sigmoid is at most 0.25. A gradient passing back through 20 sigmoid layers is multiplied by up to 20 such factors:

    $$
    0.25^{20} \approx 10^{-12}
    $$

    The first layers receive almost no signal. With ReLU, the slope is exactly 1 for active units. A **residual connection** $y = x + F(x)$ has slope $1 + F'(x)$, so the signal always has a direct path, whatever $F$ does.

| Problem | Cause | Remedies |
|---|---|---|
| Vanishing gradients | Many small factors | ReLU family, residual connections, normalisation |
| Exploding gradients | Many large factors | Gradient clipping, lower learning rate |
| Overfitting | Too much capacity for the data | More data, augmentation, dropout, weight decay, early stopping |
| Unstable training | Activation scales drift | BatchNorm (CNNs), LayerNorm (transformers) |
| Bad start | Activations fade or explode | He initialisation for ReLU, Xavier for tanh |

## 28.6 Architectures

Each architecture builds in an assumption about the data:

| Architecture | Assumption | Data |
|---|---|---|
| Fully connected (MLP) | None | Small or tabular inputs |
| Convolutional (CNN) | Nearby pixels belong together, and a pattern can appear anywhere | Images, spectrograms |
| Recurrent (LSTM, GRU) | Read in order, with a memory | Streams, older sequence models |
| Transformer | Any part may relate to any other | Text, code, images, audio |
| Graph network | Neighbours exchange messages | Molecules, roads, social graphs |
| Diffusion | Learn to remove noise step by step | Generating images, audio, video |

A strong assumption helps with little data. With a lot of data, a weaker one such as the transformer's can learn more.

## 28.7 A debugging checklist

1. **Overfit one small batch.** If the model cannot reach almost zero loss on 32 examples, there is a bug.
2. **Check the first loss.** With $k$ balanced classes and an untrained network it should be about $\ln k$: 2.30 for 10 classes.
3. Check shapes, types and that labels still match inputs after shuffling.
4. **Look at the inputs** exactly as the network receives them.
5. Plot training and validation loss for every run, and log the settings.
6. Start from a known working model, and change one thing at a time.

## 28.8 Compute and memory

Training needs memory for four things: weights, gradients, optimiser state (AdamW stores two extra numbers per weight) and activations.

$$
\text{memory without activations} \approx N \times (4 + 4 + 8) = 16N \text{ bytes, in 32-bit}
$$

| Technique | What it saves |
|---|---|
| Mixed precision (bf16) | About half of the activation memory, and it runs faster |
| Gradient accumulation | Simulates a large batch with several small ones |
| Gradient checkpointing | Recomputes activations: less memory, about a third more time |
| LoRA | Trains small added matrices instead of all weights |
| Quantisation | Stores frozen weights in 8 or 4 bits |

## 28.9 Real problem: will it fit on our GPU?

**Situation.** Your company wants to fine-tune a 7-billion-parameter language model on its own support tickets. You have one 24 GB GPU. Someone asks for a budget to rent eight large GPUs. Do you need them?

**Model.** Add up memory for each option **before** renting or downloading anything. For $N$ parameters:

$$
\text{memory} = \underbrace{N \times b_w}_{\text{weights}} + \underbrace{N_{\text{train}} \times b_t}_{\text{gradients, optimiser}} + \text{activations}
$$

**Analysis.** *Full fine-tuning in 32-bit* needs $16 \times 7 \times 10^9 = 112$ GB before any activations. Impossible here.

*LoRA* freezes each large matrix $W$ and learns a small correction $BA$. For a $4096 \times 4096$ matrix and rank $r = 16$:

$$
\underbrace{4096^2}_{16.8 \text{ million}} \;\rightarrow\; \underbrace{2 \times 4096 \times 16}_{131 \text{ thousand}} \quad (0.8\%)
$$

Applied to two matrices in each of 32 layers, that is 8.4 million trainable numbers in total.

```python
def gb(n_bytes): return n_bytes / 1e9

N = 7e9
lora = 32 * 2 * (2 * 4096 * 16)                 # layers x matrices x (A and B)
options = {
    "full, 32-bit":             N * 16,
    "full, 16-bit weights":     N * (2 + 2 + 8),
    "LoRA, 16-bit base":        N * 2 + lora * 16,
    "LoRA, 4-bit base (QLoRA)": N * 0.5 + lora * 16,
}
print(f"trainable with LoRA: {lora / 1e6:.1f}M, {lora / N:.2%} of the model")
for name, size in options.items():
    room = 24 - gb(size)
    print(f"{name:25s} {gb(size):6.1f} GB  "
          + (f"leaves {room:.0f} GB for activations" if room > 0 else "does not fit"))
```

```text title="Output"
trainable with LoRA: 8.4M, 0.12% of the model
full, 32-bit               112.0 GB  does not fit
full, 16-bit weights        84.0 GB  does not fit
LoRA, 16-bit base           14.1 GB  leaves 10 GB for activations
LoRA, 4-bit base (QLoRA)     3.6 GB  leaves 20 GB for activations
```

*Activations* grow with batch size and sequence length. Measure them: run one step with the longest input and read the peak memory. If it does not fit, use a batch of 1 with gradient accumulation over 16 steps, plus checkpointing.

**Decision.** Use LoRA with a 4-bit or 16-bit base on the GPU you have. No rental is needed for a first version. And before training at all, test whether good prompting or retrieval already solves the problem ([Chapter 29](29-nlp.md)). It often does, and then there is no model to maintain.

**Where the model breaks.** Frameworks keep extra buffers, and memory gets fragmented, so expect to use 10–20% more than the sum. LoRA can fall short when the task differs strongly from what the base model knows. Quantising the base costs a little quality. Measure all of this on your own evaluation set, not by the training loss.

## Pitfalls

- **Training from scratch** when a pretrained model exists.
- **Tuning the architecture before looking at the data.**
- **Comparing two models from one random seed each** ([Chapter 32](32-experimental-design.md)).
- **Evaluating with dropout still on.**

## Interview questions

??? question "How does gradient descent train a neural network?"

    Compute the loss on a small batch, find its gradient for each weight with the chain rule, move each weight a little against its gradient, and repeat.

??? question "Why do we need non-linear activations?"

    Without them, any number of layers equals one linear layer.

??? question "What problem do residual connections solve?"

    They give the gradient a direct path through the network, so very deep networks can train. They also make it easy for a layer to do nothing if it is not needed.

??? question "What does dropout do, and why is it off at inference?"

    It switches off random units in training, so the network cannot depend on any single one. At inference you want the full network and repeatable answers.

??? question "Your training loss becomes NaN. What do you try?"

    Lower the learning rate, clip gradients, look for NaN in the inputs, log(0) and division by zero, and check the loss scaling in mixed precision.

??? question "What is the difference between batch norm and layer norm?"

    Batch norm normalises each feature over the batch and behaves differently in training and inference. Layer norm normalises each example over its own features, so it works with any batch size and with sequences of varying length.

??? question "How much memory does training a model with one billion parameters need?"

    In 32-bit with AdamW, about 16 GB for weights, gradients and optimiser state, plus activations.

!!! abstract "On the job"

    Interviews often ask you to write a training loop or derive a gradient. Being able to do the NumPy version on a whiteboard is a strong signal.
