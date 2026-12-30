---
description: Floating point, error, stable algorithms, integration and simulation, with the Patriot missile clock error worked through.
---

# 31. Scientific Computing and Numerical Methods

Computers store real numbers in a fixed number of bits, so almost every numerical result carries some error. Scientific computing is the art of choosing algorithms whose errors stay small, predictable and understood.
{ .lead }

Useful for **ML / AI** engineers, core for **simulation**, **quant** and **research** roles
{ .meta }

## 31.1 Floating point

A 64-bit float stores a number in scientific notation, base 2:

$$
\text{value} = (-1)^{\text{sign}} \times 1.\text{fraction} \times 2^{\text{exponent} - 1023}
$$

| Format | Sign, exponent, fraction bits | Decimal digits | Largest value |
|---|:-:|:-:|:-:|
| float64 | 1, 11, 52 | 15–17 | $10^{308}$ |
| float32 | 1, 8, 23 | about 7 | $10^{38}$ |
| bfloat16 | 1, 8, 7 | 2–3 | $10^{38}$ |
| float16 | 1, 5, 10 | about 3 | 65,504 |

Most decimal fractions have no exact binary form, just as 1/3 has no exact decimal form.

```python
import math, sys

print(0.1 + 0.2, 0.1 + 0.2 == 0.3, math.isclose(0.1 + 0.2, 0.3))
print("gap after 1.0:", sys.float_info.epsilon)
print("1e16 + 1 - 1e16 =", 1e16 + 1 - 1e16)
print("nan == nan:", float("nan") == float("nan"))
```

```text title="Output"
0.30000000000000004 False True
gap after 1.0: 2.220446049250313e-16
1e16 + 1 - 1e16 = 0.0
nan == nan: False
```

**Machine epsilon** $\varepsilon \approx 2.2 \times 10^{-16}$ is the gap between 1 and the next float. The *relative* error of a single operation is at most $\varepsilon/2$. The absolute gap grows with the number: near $10^{16}$, neighbouring floats are 2 apart, so adding 1 does nothing.

!!! warning "Money"

    Never use floats for money. Use whole minor units (poisha, cents) or `decimal.Decimal`.

`math.isclose(a, 0)` is always false for a nonzero `a`, because its default tolerance is only relative. When comparing with zero, pass `abs_tol`.

## 31.2 Measuring error

$$
\text{absolute} = |\hat x - x|
\qquad
\text{relative} = \frac{|\hat x - x|}{|x|}
$$

One metre is an excellent error for the distance to the Moon and a hopeless one for a microchip. Relative error is usually what matters.

| Idea | Question it answers | Property of |
|---|---|---|
| Rounding error | What do finite bits cost? | The number format |
| Truncation error | What does replacing a smooth process by steps cost? | The method |
| **Condition number** | How much do input errors grow? | The **problem** |
| **Stability** | Does the method add errors of its own? | The **algorithm** |
| Order of convergence | How fast does the error shrink? | The method |

A problem with condition number $10^{10}$ loses about 10 digits with *any* algorithm. An unstable algorithm can ruin even an easy problem.

## 31.3 Classic traps

**Catastrophic cancellation.** Subtracting nearly equal numbers removes the digits they share and leaves the rounding errors:

```python
import numpy as np

x = np.array([1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16])
print("E[x²] - E[x]²:", np.mean(x ** 2) - np.mean(x) ** 2)

def welford(stream):                     # stable, one pass, works on live data
    n = mean = m2 = 0
    for v in stream:
        n += 1
        d = v - mean
        mean += d / n
        m2 += d * (v - mean)
    return m2 / n

print("Welford:      ", welford(x))
```

```text title="Output"
E[x²] - E[x]²: -128.0
Welford:       22.5
```

The textbook formula gives a **negative variance**. Both terms are about $10^{18}$, where neighbouring floats are 128 apart, and the true answer is 22.5.

**Adding many numbers.** Each addition rounds, and errors build up:

```python
total = 0.0
for _ in range(1_000_000):
    total += 0.1
print(total, math.fsum([0.1] * 1_000_000))
```

```text title="Output"
100000.00000133288 100000.0
```

`math.fsum` rounds only once, at the end. NumPy adds in pairs, which keeps the error small. Python's own `sum` compensates for floats since version 3.12.

**Overflow in softmax.** $e^{1000}$ is infinite in float64. Subtract the largest value first, which changes nothing mathematically:

$$
\frac{e^{z_i}}{\sum_j e^{z_j}} = \frac{e^{z_i - m}}{\sum_j e^{z_j - m}}
\qquad m = \max_j z_j
$$

```python
z = np.array([1000.0, 1001.0, 1002.0])
e = np.exp(z - z.max())
print((e / e.sum()).round(4))
```

```text title="Output"
[0.09   0.2447 0.6652]
```

Every deep-learning library does this inside its cross-entropy loss.

## 31.4 Linear algebra

- **Do not invert a matrix to solve $Ax = b$.** Use `np.linalg.solve`, which is faster and more accurate.
- For least squares use `np.linalg.lstsq`. The normal equations $(A^\top A)^{-1}A^\top b$ **square** the condition number, so you lose twice as many digits.
- If a result looks odd, check `np.linalg.cond(A)`.

```python
A = np.array([[1, 1], [1, 1.0001]])
print("condition number:", f"{np.linalg.cond(A):,.0f}")
print("b = (2, 2.0001): x =", np.linalg.solve(A, [2, 2.0001]).round(3))
print("b = (2, 2.0002): x =", np.linalg.solve(A, [2, 2.0002]).round(3))
```

```text title="Output"
condition number: 40,002
b = (2, 2.0001): x = [1. 1.]
b = (2, 2.0002): x = [0. 2.]
```

A change in the fifth digit of $b$ turned $(1, 1)$ into $(0, 2)$. The two lines are almost parallel, so their crossing point moves a long way. Correlated features do the same to regression coefficients.

## 31.5 Roots, integrals and differential equations

**Newton's method** follows the tangent down to zero:

$$
x_{n+1} = x_n - \frac{f(x_n)}{f'(x_n)}
$$

```python
x = 1.0
for i in range(5):
    x -= (x * x - 2) / (2 * x)
    print(f"step {i + 1}: {x:.15f}  error {abs(x - 2 ** 0.5):.0e}")
```

```text title="Output"
step 1: 1.500000000000000  error 9e-02
step 2: 1.416666666666667  error 2e-03
step 3: 1.414215686274510  error 2e-06
step 4: 1.414213562374690  error 2e-12
step 5: 1.414213562373095  error 0e+00
```

The number of correct digits roughly **doubles** each step. Newton can fail with a poor starting point. **Bisection** gains only one bit per step but cannot fail if the function changes sign. `scipy.optimize.brentq` combines the two ideas.

**Integration.** With step $h$, the trapezoid rule has error proportional to $h^2$ and Simpson's rule $h^4$:

```python
from scipy import integrate

t = np.linspace(0, np.pi, 11)                  # 10 intervals, exact answer 2
print("trapezoid:", round(np.trapezoid(np.sin(t), t), 6))
print("Simpson:  ", round(integrate.simpson(np.sin(t), x=t), 6))
```

```text title="Output"
trapezoid: 1.983524
Simpson:   2.00011
```

**Differential equations.** To simulate $y' = f(t, y)$, Euler's method takes small straight steps. Runge–Kutta 4 samples the slope four times per step:

<figure markdown="span">
![Log-log chart of error against number of steps for y prime equals minus y. Euler falls with slope minus 1, reaching about 0.0002 at 1,000 steps. RK4 falls with slope minus 4 and reaches the rounding limit near 10 to the minus 15](../assets/figures/ch31-ode.svg)
<figcaption>Ten times more steps makes Euler 10 times better and RK4 10,000 times better, until rounding error sets the floor.</figcaption>
</figure>

```python
def euler(f, y, t1, n):
    h = t1 / n
    for i in range(n):
        y += h * f(i * h, y)
    return y

def rk4(f, y, t1, n):
    h = t1 / n
    for i in range(n):
        t = i * h
        k1 = f(t, y);                  k2 = f(t + h/2, y + h*k1/2)
        k3 = f(t + h/2, y + h*k2/2);   k4 = f(t + h, y + h*k3)
        y += h * (k1 + 2*k2 + 2*k3 + k4) / 6
    return y

decay = lambda t, y: -y                        # exact answer: e^-1
for n in (10, 100):
    print(n, *(f"{m.__name__} error {abs(m(decay, 1.0, 1, n) - math.exp(-1)):.0e}"
               for m in (euler, rk4)))
```

```text title="Output"
10 euler error 2e-02 rk4 error 3e-07
100 euler error 2e-03 rk4 error 3e-11
```

In practice, use `scipy.integrate.solve_ivp`, which chooses the step size itself. For **stiff** systems, where fast and slow processes mix, choose an implicit method such as `method="BDF"`.

## 31.6 Optimisation

| Situation | Method |
|---|---|
| Smooth, many variables | L-BFGS |
| Huge and noisy, such as neural networks | SGD, Adam |
| Linear goal and limits | Linear or integer programming (OR-Tools, PuLP) |
| Smooth with constraints | `scipy.optimize.minimize` with bounds and constraints |
| Expensive black box | Bayesian optimisation |

## 31.7 Monte Carlo

Estimate a quantity by random sampling. The error shrinks as $1/\sqrt N$ **whatever the number of dimensions**. Grids cannot do that: 10 points per axis in 20 dimensions need $10^{20}$ points.

```python
rng = np.random.default_rng(42)
for n in (10_000, 1_000_000):
    inside = (rng.random((n, 2)) ** 2).sum(axis=1) <= 1
    p = inside.mean()
    print(f"n = {n:>9,}: pi ≈ {4 * p:.4f} ± {1.96 * 4 * math.sqrt(p * (1 - p) / n):.4f}")
```

```text title="Output"
n =    10,000: pi ≈ 3.1600 ± 0.0319
n = 1,000,000: pi ≈ 3.1430 ± 0.0032
```

100 times more samples give one more digit. Report the interval as well as the estimate, and record the seed.

## 31.8 Speed

| Level | Tool | When |
|---|---|---|
| Vectorise | NumPy | First |
| Compile | Numba, Cython | Loops you cannot vectorise |
| Several cores | `multiprocessing`, joblib, Dask | Independent runs |
| GPU | PyTorch, JAX, CuPy | Large dense arrays |
| Cluster | MPI, Slurm, Ray | More than one machine can hold |

**Scientific machine learning** combines these fields: fast models trained to imitate slow simulations, networks that respect physical laws, and learned forces between atoms. Stability and convergence decide whether to trust the results.

## 31.9 Real problem: a third of a second

**Situation.** On 25 February 1991, a Patriot missile battery in Dhahran, Saudi Arabia, failed to intercept an incoming Scud missile, which killed 28 American soldiers. The [official investigation](https://www.gao.gov/products/imtec-92-26) found a software problem in how the system calculated time. The battery had been running for more than 100 hours.

**Model.** The clock counted tenths of a second as a whole number, which is exact. To get seconds, the software multiplied by 0.1, stored in a 24-bit register. In binary, 0.1 never ends:

$$
0.1 = 0.000110011001100110011001100\ldots_2
$$

Everything beyond the register was cut off. Each tick therefore carries the same tiny error, always in the same direction, and the errors add up:

$$
\Delta t = (\text{number of ticks}) \times (0.1 - \text{stored value})
$$

**Analysis.**

```python
stored = math.floor(0.1 * 2 ** 23) / 2 ** 23   # 0.1 cut off after 23 binary places
per_tick = 0.1 - stored
print(f"error per tick: {per_tick:.2e} s")

SCUD = 1_700                                   # metres per second, approximate
for hours in (8, 20, 100):
    drift = hours * 3600 * 10 * per_tick
    print(f"after {hours:3d} h: clock off by {drift:.3f} s, target moves {drift * SCUD:3.0f} m")
```

```text title="Output"
error per tick: 9.54e-08 s
after   8 h: clock off by 0.027 s, target moves  47 m
after  20 h: clock off by 0.069 s, target moves 117 m
after 100 h: clock off by 0.343 s, target moves 584 m
```

An error of less than a ten-millionth of a second became a third of a second after 100 hours. In that time the target travels over half a kilometre, so the radar looked in the wrong place.

The constant offset alone would have mattered less, because tracking uses the *difference* between two times and equal errors cancel. But part of the software had been updated with a more accurate conversion and part had not. The two errors no longer matched. **Two inaccurate values that agree can be safer than one accurate and one inaccurate.**

**Decision.** What should an engineer do with a clock?

1. **Keep time as whole ticks.** Convert only at the end, for display. This is why Unix time and databases store whole units.
2. If you must convert, multiply once with enough precision. Never add 0.1 repeatedly.
3. **Test for the real running time.** Nobody expected 100 hours without a restart. Users had already reported a loss of accuracy after 8 hours, and corrected software reached the site one day after the attack.
4. When you fix a conversion, find **every** place that uses it.

You can meet the same bug today. A video game that stores elapsed time in float32 has only about 8 ms of resolution after 24 hours, and its animation begins to stutter. (Between 65,536 and 131,072 seconds, neighbouring float32 values are 1/128 s apart.)

**Where the model breaks.** The calculation shows the size of the error, not every detail of the tracking software. The official report also describes organisational causes: how the system was used, how the warning was communicated and how the update was delivered. Technical errors seldom cause an accident on their own.

## Pitfalls

- **Comparing floats with `==`.**
- **Reporting 15 digits** when the inputs were measured to 3.
- **Using random numbers without recording the seed.**
- **Trusting a simulation without halving the step size** to see whether the answer changes.

## Interview questions

??? question "Why is 0.1 + 0.2 not equal to 0.3, and how should you compare floats?"

    None of the three has an exact binary form, and the rounding errors differ. Compare with a tolerance, such as `math.isclose`, and add `abs_tol` near zero.

??? question "What is the difference between absolute and relative error?"

    The size of the error itself, and its size compared with the true value.

??? question "What is catastrophic cancellation? Give an example and a fix."

    Subtracting nearly equal numbers leaves mostly rounding error. $E[x^2] - E[x]^2$ can become negative for large $x$. Use Welford's algorithm or subtract the mean first.

??? question "What is the difference between conditioning and stability?"

    Conditioning is how sensitive the problem is to its input. Stability is whether the algorithm adds much error of its own.

??? question "Why not invert a matrix to solve a linear system?"

    It takes more work and is less accurate than a solver based on factorisation. You rarely need the inverse itself.

??? question "Why does softmax subtract the maximum?"

    To avoid overflow. Numerator and denominator are scaled by the same factor, so the result does not change.

??? question "How do you check that a simulation has converged?"

    Halve the step size and compare. The change should shrink at the rate the method promises: 2 times for Euler, 16 times for RK4.

!!! abstract "On the job"

    Quant, simulation and research-engineering interviews ask about this directly. For ML engineers, it explains NaN losses and mixed-precision bugs.
