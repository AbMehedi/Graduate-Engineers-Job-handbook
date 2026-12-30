"""Draw every chart in the handbook as a theme-aware SVG.

    python tools/figures.py

Data is computed here, never typed in by hand. Each SVG carries light and dark
colours and follows the page theme. Needs only NumPy.
"""
import math
import sys
from html import escape
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "docs" / "assets" / "figures"

STYLE = """
svg{color-scheme:light dark}
.bg{fill:#fff}.t{fill:#191919}.m{fill:#666}.g{stroke:#e7e7e7}.ax{stroke:#c2c2c2}
.ref{stroke:#666;stroke-width:1.5;stroke-dasharray:6 4;fill:none}
.s1{stroke:#257de0}.s2{stroke:#f47230}.s3{stroke:#00b894}.s0{stroke:#c2c2c2}
.f1{fill:#257de0}.f2{fill:#f47230}.f3{fill:#00b894}.f0{fill:#e7e7e7}.f9{fill:#b4b4b4}
.ring{stroke:#fff;stroke-width:2}.card{fill:#fff;stroke:#c2c2c2}
@media (prefers-color-scheme:dark){
.bg{fill:#191919}.t{fill:#efefef}.m{fill:#9c9c9c}.g{stroke:#303030}.ax{stroke:#474747}
.ref{stroke:#9c9c9c}
.s1{stroke:#338ced}.s2{stroke:#e76624}.s3{stroke:#00a888}.s0{stroke:#474747}
.f1{fill:#338ced}.f2{fill:#e76624}.f3{fill:#00a888}.f0{fill:#383838}.f9{fill:#5c5c5c}
.ring{stroke:#191919}.card{fill:#191919;stroke:#474747}}
text{font:13px system-ui,-apple-system,"Segoe UI",sans-serif}
.b{font-weight:600}.sm{font-size:12px}.mono{font-family:ui-monospace,Menlo,Consolas,monospace}
.l{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
"""


class Svg:
    def __init__(self, w, h, title):
        self.w, self.h, self.title, self.el, self.n = w, h, title, [], 0

    def add(self, s):
        self.el.append(s)

    def text(self, x, y, s, cls="m", anchor="start"):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, cls="g", extra=""):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}" {extra}/>')

    def path(self, pts, cls, close=False, extra=""):
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if close else "")
        self.add(f'<path d="{d}" class="{cls}" {extra}/>')

    def dot(self, x, y, cls, r=5):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="{cls} ring"/>')

    def rect(self, x, y, w, h, cls, rx=0, extra=""):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" class="{cls}" {extra}/>')

    def arrow(self, x1, y1, x2, y2, cls="1"):
        """Line with a filled head; cls is the series number."""
        a = math.atan2(y2 - y1, x2 - x1)
        bx, by = x2 - 9 * math.cos(a), y2 - 9 * math.sin(a)
        self.line(x1, y1, bx, by, f"l s{cls}")
        p = [(x2, y2)] + [(x2 - 11 * math.cos(a + k), y2 - 11 * math.sin(a + k)) for k in (0.42, -0.42)]
        self.path(p, "f9" if cls == "0" else f"f{cls}", close=True)

    def legend(self, x, y, items):
        for cls, label in items:
            if cls.startswith("f"):                      # a filled mark, not a line
                self.rect(x + 4, y - 10, 12, 12, cls, 3)
            else:
                self.line(x, y - 4, x + 18, y - 4, f"l s{cls}")
            self.text(x + 25, y, label)
            x += 25 + 7.2 * len(label) + 20

    def save(self, name):
        body = "\n".join(self.el)
        (OUT / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img"><title>{escape(self.title)}</title>'
            f'<style>{STYLE}</style><rect width="100%" height="100%" class="bg"/>\n{body}\n</svg>\n',
            encoding="utf-8")


class Plot(Svg):
    """One pair of axes inside an SVG."""

    def __init__(self, title, xlim, ylim, xticks, yticks, xlabel, ylabel, xlog=False, ylog=False,
                 w=720, h=360, left=64, right=24, top=52, bottom=52):
        super().__init__(w, h, title)
        self.xlim, self.ylim, self.xlog, self.ylog = xlim, ylim, xlog, ylog
        self.x0, self.x1, self.y0, self.y1 = left, w - right, h - bottom, top
        for v, lab in yticks:
            self.line(self.x0, self.Y(v), self.x1, self.Y(v), "g")
            self.text(self.x0 - 8, self.Y(v) + 4, lab, "m sm", "end")
        for v, lab in xticks:
            self.text(self.X(v), self.y0 + 20, lab, "m sm", "middle")
        self.line(self.x0, self.y0, self.x1, self.y0, "ax")
        self.text((self.x0 + self.x1) / 2, h - 10, xlabel, "m", "middle")
        self.text(8, 20, ylabel, "m")

    @staticmethod
    def _s(v, lim, log):
        a, b = lim
        return (math.log10(v / a) / math.log10(b / a)) if log else (v - a) / (b - a)

    def X(self, v):
        return self.x0 + (self.x1 - self.x0) * self._s(v, self.xlim, self.xlog)

    def Y(self, v):
        return self.y0 - (self.y0 - self.y1) * self._s(v, self.ylim, self.ylog)

    def curve(self, xs, ys, cls):
        self.path([(self.X(a), self.Y(b)) for a, b in zip(xs, ys)], f"l s{cls}")

    def vref(self, v, label, y, anchor="start"):
        self.line(self.X(v), self.y0, self.X(v), y - 4, "ref")
        self.text(self.X(v) + (6 if anchor == "start" else -6), y + 6, label, "t sm", anchor)


# ---------------------------------------------------------------- Chapter 1
def ch01_transforms():
    s = Svg(720, 252, "What three matrices do to the same shape")
    shape = np.array([(0, 0), (1, 0), (1, .4), (.4, .4), (.4, 1), (0, 1)]).T
    panels = [("Original", "I = [1 0; 0 1]", np.eye(2)),
              ("Rotate 90°", "R = [0 −1; 1 0]", np.array([[0, -1], [1, 0]])),
              ("Stretch x by 2", "S = [2 0; 0 1]", np.array([[2, 0], [0, 1]]))]
    for k, (name, mat, M) in enumerate(panels):
        ox, oy, u = 120 + 235 * k, 178, 52
        P = lambda v: (ox + u * v[0], oy - u * v[1])
        for i in range(-1, 3):
            s.line(ox + u * i, oy + 26, ox + u * i, oy - u * 2, "g")
        for i in range(0, 3):
            s.line(ox - u * 1.5, oy - u * i, ox + u * 2, oy - u * i, "ax" if i == 0 else "g")
        s.line(ox, oy + 26, ox, oy - u * 2, "ax")
        s.path([P(c) for c in (M @ shape).T], "f1", True, 'opacity=".18"')
        s.arrow(*P((0, 0)), *P(M @ [1, 0]), "1")
        s.arrow(*P((0, 0)), *P(M @ [0, 1]), "2")
        s.text(ox + 13, 28, name, "t b", "middle")
        s.text(ox + 13, 48, mat, "m sm mono", "middle")
    s.legend(226, 238, [("1", "image of (1, 0)"), ("2", "image of (0, 1)")])
    s.save("ch01-transforms")


def ch01_cosine():
    s = Svg(720, 184, "Cosine similarity at three angles")
    for k, deg in enumerate((30, 90, 150)):
        ox, oy, r = 120 + 240 * k, 110, 92
        t = math.radians(deg)
        s.arrow(ox, oy, ox + r, oy, "1")
        s.arrow(ox, oy, ox + r * math.cos(t), oy - r * math.sin(t), "2")
        arc = [(ox + 26 * math.cos(a), oy - 26 * math.sin(a)) for a in np.linspace(0, t, 30)]
        s.path(arc, "l s0")
        s.text(ox + 34 * math.cos(t / 2), oy - 34 * math.sin(t / 2) + 2, f"{deg}°", "m sm")
        c = round(math.cos(t), 2) + 0.0
        s.text(ox, 144, f"cos θ = {c:.2f}".replace("-", "−"), "t b", "middle")
        s.text(ox, 164, ["mostly the same direction", "unrelated (orthogonal)", "mostly opposite"][k], "m sm", "middle")
    s.save("ch01-cosine")


def line_data():
    rng = np.random.default_rng(42)
    x = rng.uniform(0, 10, 200)
    return x, 3.0 * x + 7.0 + rng.normal(0, 1.5, 200)


def ch01_learning_rate():
    x, y = line_data()

    def losses(lr, steps):
        w = b = 0.0
        out = []
        for _ in range(steps + 1):
            e = w * x + b - y
            out.append(np.mean(e ** 2))
            w, b = w - lr * 2 * np.mean(e * x), b - lr * 2 * np.mean(e)
        return np.array(out)
    p = Plot("Loss per step for three learning rates", (0, 40), (1, 1e6),
             [(i, str(i)) for i in range(0, 41, 10)],
             [(1, "1"), (100, "100"), (1e4, "10K"), (1e6, "1M")],
             "Gradient-descent step", "Mean squared error (log scale)", ylog=True)
    for lr, cls in ((.001, "3"), (.01, "1"), (.05, "2")):
        L = losses(lr, 40)
        keep = np.arange(len(L))[L <= 1e6]
        xs, ys = list(keep), list(L[keep])
        if len(keep) < len(L):  # clip the diverging line exactly at the top edge
            i = keep[-1]
            f = (6 - math.log10(L[i])) / (math.log10(L[i + 1]) - math.log10(L[i]))
            xs.append(i + f); ys.append(1e6)
        p.curve(xs, ys, cls)
    p.legend(p.x0, 42, [("3", "η = 0.001 crawls"), ("1", "η = 0.01 converges"), ("2", "η = 0.05 diverges")])
    p.save("ch01-learning-rate")


def ch01_pca():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(500, 2)) @ np.array([[2, 1], [0, .8]])
    X = X - X.mean(axis=0)
    vals, vecs = np.linalg.eigh(X.T @ X / (len(X) - 1))
    s = Svg(720, 380, "Principal components of a correlated cloud of points")
    ox, oy, u = 360, 178, 46
    s.line(40, oy, 680, oy, "ax"); s.line(ox, 14, ox, 336, "ax")
    for a, b in X[:260]:
        if abs(a) < 6.8 and abs(b) < 3.4:
            s.add(f'<circle cx="{ox + u * a:.1f}" cy="{oy - u * b:.1f}" r="3" class="f9"/>')
    share = vals / vals.sum()
    for i, cls in ((1, "1"), (0, "2")):
        v = vecs[:, i] * np.sign(vecs[1, i]) * 2 * math.sqrt(vals[i])
        s.arrow(ox, oy, ox + u * v[0], oy - u * v[1], cls)
    s.legend(150, 366, [("1", f"PC1: {share[1]:.1%} of the variance"), ("2", f"PC2: {share[0]:.1%}")])
    s.save("ch01-pca")


# ---------------------------------------------------------------- Chapter 2
def ch02_birthday():
    ks = range(1, 71)
    ps = [1 - math.prod((365 - i) / 365 for i in range(k)) for k in ks]
    p = Plot("Chance that two people in a group share a birthday", (0, 70), (0, 1),
             [(i, str(i)) for i in range(0, 71, 10)], [(v / 4, f"{25 * v}%") for v in range(5)],
             "People in the group", "Chance of at least one shared birthday", top=40)
    p.curve(ks, ps, "1")
    for k in (23, 50):
        p.dot(p.X(k), p.Y(ps[k - 1]), "f1")
        p.text(p.X(k) + 12, p.Y(ps[k - 1]) + 18, f"{k} people: {ps[k - 1]:.1%}", "t b")
    p.save("ch02-birthday")


# ---------------------------------------------------------------- Chapter 3
def ch03_posterior():
    prev = np.logspace(-4, 0, 200)
    post = lambda q, spec: .99 * q / (.99 * q + (1 - spec) * (1 - q))
    p = Plot("How far to trust an alert at different base rates", (1e-4, 1), (0, 1),
             [(1e-4, "0.01%"), (1e-3, "0.1%"), (1e-2, "1%"), (.1, "10%"), (1, "100%")],
             [(v / 4, f"{25 * v}%") for v in range(5)],
             "Share of sessions that are attacks (log scale)", "P(attack | alert)", xlog=True, right=34)
    p.curve(prev, post(prev, .99), "1")
    p.curve(prev, post(prev, .999), "2")
    for spec, cls, dx, anc in ((.99, "f1", 12, "start"), (.999, "f2", -12, "end")):
        v = post(1e-3, spec)
        p.dot(p.X(1e-3), p.Y(v), cls)
        p.text(p.X(1e-3) + dx, p.Y(v) + (16 if dx > 0 else -4), f"{v:.0%}", "t b", anc)
    p.legend(p.x0, 42, [("1", "99% specificity"), ("2", "99.9% specificity")])
    p.save("ch03-posterior")


def ch03_latency():
    x = np.random.default_rng(1).lognormal(3.5, .6, 100_000)
    h, e = np.histogram(x, bins=np.arange(0, 161, 4))
    share = h / len(x)
    p = Plot("Simulated request latency", (0, 160), (0, .12), [(i, str(i)) for i in range(0, 161, 40)],
             [(0, "0"), (.03, "3%"), (.06, "6%"), (.09, "9%"), (.12, "12%")],
             "Latency (ms), simulated log-normal", "Share of requests per 4 ms bin", top=64)
    for v, a in zip(share, e):
        x0, x1, y = p.X(a) + 1, p.X(a + 4) - 1, p.Y(v)
        p.rect(x0, y, x1 - x0, p.y0 - y, "f1", 1.5)
    p50, p95, p99 = np.percentile(x, [50, 95, 99])
    p.vref(p50, f"p50 {p50:.0f} ms", 40, "end")
    p.vref(x.mean(), f"mean {x.mean():.0f} ms", 40)
    p.vref(p95, f"p95 {p95:.0f} ms", 40)
    p.vref(p99, f"p99 {p99:.0f} ms", 40)
    p.save("ch03-latency")


def ch03_clt():
    p = Plot("Distribution of the mean of n exponential values", (0, 3), (0, 2.5),
             [(i / 2, f"{i / 2:g}") for i in range(7)], [(i / 2, f"{i / 2:g}") for i in range(6)],
             "Sample mean (true mean = 1)", "Probability density")
    xs = np.linspace(.001, 3, 400)
    for n, cls in ((1, "3"), (5, "2"), (30, "1")):  # exact: the mean is Gamma(n, 1/n)
        p.curve(xs, np.exp(n * math.log(n) + (n - 1) * np.log(xs) - n * xs - math.lgamma(n)), cls)
    p.legend(p.x0, 42, [("3", "n = 1"), ("2", "n = 5"), ("1", "n = 30")])
    p.save("ch03-clt")


def ch03_queue():
    p = Plot("Average response time against utilisation", (0, 1), (0, 250),
             [(i / 5, f"{20 * i}%") for i in range(6)], [(i, str(i)) for i in range(0, 251, 50)],
             "Utilisation", "Average response time (ms), 10 ms of work per request", top=40)
    r = np.linspace(0, .96, 300)
    p.curve(r, 10 / (1 - r), "1")
    for q in (.5, .8, .9, .95):
        v = 10 / (1 - q)
        p.dot(p.X(q), p.Y(v), "f1")
        p.text(p.X(q) - 12, p.Y(v) - 6, f"{q:.0%}: {v:.0f} ms", "t b", "end")
    p.save("ch03-queue")


def ch03_ztest():
    z = 2.5478
    f = lambda t: math.exp(-t * t / 2) / math.sqrt(2 * math.pi)
    p = Plot("The p-value as a tail area", (-4, 4), (0, .42), [(i, str(i).replace("-", "−")) for i in range(-4, 5)],
             [(0, "0"), (.1, "0.1"), (.2, "0.2"), (.3, "0.3"), (.4, "0.4")],
             "z if there were no real difference (H₀)", "Probability density", h=320, top=36)
    xs = np.linspace(-4, 4, 201)
    p.curve(xs, [f(t) for t in xs], "1")
    for a, b in ((-4, -z), (z, 4)):
        t = np.linspace(a, b, 40)
        p.path([(p.X(a), p.Y(0))] + [(p.X(i), p.Y(f(i))) for i in t] + [(p.X(b), p.Y(0))], "f2", True)
    p.vref(z, "observed z = 2.55", 120)
    p.text(p.X(z) + 6, 146, "both tails = 0.0108", "m sm")
    p.save("ch03-ztest")


def ch03_peeking():
    r = np.random.default_rng(0)
    n = 30
    Z = np.cumsum(r.normal(size=(200_000, n)), axis=1) / np.sqrt(np.arange(1, n + 1))
    rate = np.logical_or.accumulate(np.abs(Z) > 1.96, axis=1).mean(axis=0)
    p = Plot("False-positive rate when you stop at the first p < 0.05", (1, n), (0, .3),
             [(i, str(i)) for i in (1, 5, 10, 15, 20, 25, 30)],
             [(0, "0"), (.1, "10%"), (.2, "20%"), (.3, "30%")],
             "Number of equally spaced looks at the data", "Chance of a false “win” (simulated, no real effect)",
             top=40, right=60)
    p.line(p.x0, p.Y(.05), p.x1, p.Y(.05), "ref")
    p.text(p.x1, p.Y(.05) + 18, "the 5% you think you have", "m sm", "end")
    p.curve(range(1, n + 1), rate, "1")
    p.dot(p.X(n), p.Y(rate[-1]), "f1")
    p.text(p.X(n) + 10, p.Y(rate[-1]) + 5, f"{rate[-1]:.0%}", "t b")
    p.save("ch03-peeking")


# ---------------------------------------------------------------- Chapter 4
def ch04_growth():
    n = np.logspace(0.31, 6, 200)
    p = Plot("Operations needed as input grows", (2, 1e6), (1, 1e12),
             [(10, "10"), (100, "100"), (1000, "1,000"), (1e4, "10,000"), (1e5, "100,000"), (1e6, "1,000,000")],
             [(1, "1"), (1e3, "1K"), (1e6, "1M"), (1e9, "1B"), (1e12, "1T")],
             "Input size n (log scale)", "Operations (log scale)", xlog=True, ylog=True, h=400, right=96, top=40)
    for f, cls, lab, dy in ((lambda t: t * t, "1", "n²", 4), (lambda t: t * np.log2(t), "1", "n log n", -2),
                            (lambda t: t, "1", "n", 12), (np.log2, "1", "log n", 4)):
        y = f(n)
        k = y >= 1
        p.curve(n[k], y[k], cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + dy, lab, "t b")
    m = np.linspace(2, math.log2(1e12), 60)
    p.curve(m, 2 ** m, "2")
    p.text(p.X(m[-1]) + 10, p.y1 + 14, "2ⁿ passes a trillion at n = 40", "t b")
    p.line(p.x0, p.Y(1e8), p.x1, p.Y(1e8), "ref")
    p.text(p.X(45), p.Y(1e8) - 8, "about 1 second of work: 10⁸", "m sm")
    p.save("ch04-growth")


def ch04_append():
    cap, copied, tot = 0, 0, []
    for i in range(1, 129):  # textbook doubling array
        cost = 1
        if i - 1 == cap:
            cost += cap
            cap = max(1, cap * 2)
        copied += cost
        tot.append(cost)
    p = Plot("Cost of each append in a doubling array", (0, 130), (0, 80),
             [(i, str(i)) for i in range(0, 129, 16)], [(i, str(i)) for i in range(0, 81, 20)],
             "Append number", "Element writes for this append", h=320, top=40)
    for i, c in enumerate(tot, 1):
        x = p.X(i)
        p.rect(x - 1.7, p.Y(c), 3.4, p.y0 - p.Y(c), "f1", 1)
    avg = copied / 128
    p.line(p.x0, p.Y(avg), p.x1, p.Y(avg), "ref")
    p.text(p.X(70), p.Y(avg) - 9, f"average over 128 appends: {avg:.2f}", "t sm")
    p.text(p.X(65) + 8, p.Y(65) + 6, "append 65 copies 64 items, then writes 1", "t b")
    p.save("ch04-append")


# ---------------------------------------------------------------- Chapter 5
def ch05_hash():
    s = Svg(720, 262, "A hash table with separate chaining")
    x0, w = 48, 78
    chains = {2: ["bob"], 4: ["carol"], 7: ["alice", "dave"]}
    s.text(x0, 26, "hash(“alice”) = 9817263", "t mono"); s.text(x0 + 210, 26, "→   9817263 mod 8 = 7", "t mono")
    s.text(x0 + 410, 26, "→   bucket 7", "t mono")
    for i in range(8):
        x = x0 + i * w
        s.text(x + w / 2, 62, str(i), "m sm", "middle")
        s.rect(x + 1, 70, w - 2, 34, "card", 4)
        if i not in chains:
            s.text(x + w / 2, 92, "empty", "m sm", "middle")
            continue
        s.dot(x + w / 2, 87, "f1")
        y = 104
        for name in chains[i]:
            s.arrow(x + w / 2, y - (13 if y == 104 else 0), x + w / 2, y + 26, "0")
            s.rect(x + 7, y + 26, w - 14, 30, "card", 15)
            s.text(x + w / 2, y + 46, name, "t sm", "middle")
            y += 56
    s.text(x0, 244, "4 items ÷ 8 buckets = load factor 0.5. “alice” and “dave” collide and share a chain.", "m")
    s.save("ch05-hash")


def ch05_bfs():
    from collections import deque
    grid = ["..#.", "#...", "...#", ".#.."]
    R, C = 4, 4
    dist, q = {(0, 0): 0}, deque([(0, 0)])
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = (r + dr, c + dc)
            if 0 <= m[0] < R and 0 <= m[1] < C and grid[m[0]][m[1]] == "." and m not in dist:
                dist[m] = dist[(r, c)] + 1
                q.append(m)
    path, cur = {(3, 3)}, (3, 3)
    while cur != (0, 0):
        cur = next(m for m in dist if abs(m[0] - cur[0]) + abs(m[1] - cur[1]) == 1 and dist[m] == dist[cur] - 1)
        path.add(cur)
    s = Svg(720, 262, "Breadth-first search distances on a grid")
    u, x0, y0 = 56, 110, 18
    for r in range(R):
        for c in range(C):
            x, y = x0 + c * u, y0 + r * u
            if grid[r][c] == "#":
                s.rect(x + 1, y + 1, u - 2, u - 2, "f0", 4)
                s.text(x + u / 2, y + u / 2 + 4, "wall", "m sm", "middle")
            else:
                s.rect(x + 1, y + 1, u - 2, u - 2, "card", 4)
                if (r, c) in path:
                    s.rect(x + 1, y + 1, u - 2, u - 2, "f1", 4, 'opacity=".22"')
                s.text(x + u / 2, y + u / 2 + 5, str(dist.get((r, c), "")), "t b", "middle")
    tx = 390
    for i, (t, cls) in enumerate([("Each number is the step at which", "t"), ("BFS first reaches that cell.", "t"),
                                  ("", "m"), ("The search spreads in rings: every", "m"),
                                  ("distance-3 cell before any distance-4.", "m"), ("", "m"),
                                  ("First arrival is therefore the shortest", "m"),
                                  (f"route. Here the exit costs {dist[(3, 3)]} steps.", "m")]):
        s.text(tx, 52 + 22 * i, t, cls)
    s.save("ch05-bfs")


def ch05_window():
    s = Svg(720, 214, "A burst across a fixed-window boundary")
    X = lambda t: 40 + t * 640 / 120
    for a, name in ((0, "clock window 1: 100 allowed"), (60, "clock window 2: 100 allowed")):
        s.rect(X(a) + 1, 40, X(60) - X(0) - 2, 84, "f0", 4, 'opacity=".5"')
        s.text((X(a) + X(a + 60)) / 2, 30, name, "m", "middle")
    for t, side in ((59, -1), (60, 1)):
        s.rect(X(t) + (0 if side < 0 else 3), 56, 4, 68, "f2", 2)
        s.text(X(t) + 10 * side + (0 if side < 0 else 2), 76, f"100 requests at {t} s", "t b", "end" if side < 0 else "start")
    s.line(X(0), 124, X(120), 124, "ax")
    for t in range(0, 121, 20):
        s.text(X(t), 142, f"{t} s", "m sm", "middle")
    s.line(X(20), 164, X(80), 164, "l s1")
    for t in (20, 80):
        s.line(X(t), 158, X(t), 170, "l s1")
    s.text(X(50), 192, "one 60-second span, 200 requests", "t b", "middle")
    s.save("ch05-window")


# ---------------------------------------------------------------- Part II
def ch06_latency():
    rows = [("L1 cache", 1), ("L2 cache", 4), ("L3 cache", 15), ("Main memory", 100), ("SSD random read", 5e4),
            ("Data centre round trip", 5e5), ("Disk seek", 8e6)]
    p = Plot("Approximate access times", (.5, 1e8), (0, 7), [], [], "Time per access (log scale)", "",
             xlog=True, h=330, left=170, top=16, right=30)
    for e, lab in ((0, "1 ns"), (1, "10 ns"), (2, "100 ns"), (3, "1 µs"), (4, "10 µs"), (5, "100 µs"), (6, "1 ms"), (7, "10 ms"), (8, "100 ms")):
        p.line(p.X(10 ** e), p.y1, p.X(10 ** e), p.y0, "g")
        p.text(p.X(10 ** e), p.y0 + 20, lab, "m sm", "middle")
    for i, (name, ns) in enumerate(rows):
        y = p.Y(6.5 - i)
        p.rect(p.x0, y - 9, p.X(ns) - p.x0, 18, "f1", 3)
        p.text(p.x0 - 10, y + 4, name, "t", "end")
        v = f"{ns:g} ns" if ns < 1e3 else f"{ns / 1e3:g} µs" if ns < 1e6 else f"{ns / 1e6:g} ms"
        p.text(p.X(ns) + 8, y + 4, v, "t b")
    p.save("ch06-latency")


def ch06_amdahl():
    p = Plot("Amdahl's law", (1, 64), (0, 40), [(i, str(i)) for i in (1, 8, 16, 24, 32, 40, 48, 56, 64)],
             [(i, str(i)) for i in range(0, 41, 10)], "Cores", "Speedup", right=120, top=40)
    n = np.linspace(1, 64, 200)
    for f, cls in ((.99, "3"), (.9, "1"), (.5, "2")):
        y = 1 / (1 - f + f / n)
        p.curve(n, y, cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + 4, f"{f:.0%} parallel", "t b")
    p.save("ch06-amdahl")


def ch07_schedule():
    s = Svg(720, 190, "First come first served compared with shortest job first")
    X = lambda t: 70 + t * 20.5
    for y, name, order in ((30, "FCFS", (("P1", 24), ("P2", 3), ("P3", 3))), (92, "SJF", (("P2", 3), ("P3", 3), ("P1", 24)))):
        s.text(58, y + 24, name, "t b", "end")
        t = 0
        for job, n in order:
            s.rect(X(t) + 1, y, n * 20.5 - 2, 36, "f1" if job == "P1" else "f2", 4)
            s.add(f'<text x="{X(t + n / 2):.1f}" y="{y + 23}" text-anchor="middle" class="b" style="fill:#fff">{job}</text>')
            t += n
    s.line(X(0), 138, X(30), 138, "ax")
    for t in range(0, 31, 3):
        s.text(X(t), 156, str(t), "m sm", "middle")
    s.text(X(15), 180, "Time units", "m", "middle")
    s.save("ch07-schedule")


# ---------------------------------------------------------------- Part III
def ch13_explosion():
    p = Plot("Subclasses compared with composed parts", (.5, 5.5), (0, 250), [(i, str(i)) for i in range(1, 6)],
             [(i, str(i)) for i in (0, 50, 100, 150, 200, 250)], "Independent dimensions, three options each", "Classes to write", h=320, top=40)
    for d in range(1, 6):
        for k, (v, cls) in enumerate(((3 ** d, "f2"), (3 * d, "f1"))):
            x = p.X(d) + (-34 if k == 0 else 2)
            p.rect(x, p.Y(v), 32, p.y0 - p.Y(v), cls, 3)
            p.text(x + 16, p.Y(v) - 6, str(v), "t sm", "middle")
    p.legend(p.x0 + 130, 24, [("f2", "Inheritance"), ("f1", "Composition")])
    p.save("ch13-explosion")


def ch17_pagination():
    p = Plot("Rows read by a full export", (0, 1), (0, 5), [(i / 5, "0" if i == 0 else f"{i * 200}k" if i < 5 else "1M") for i in range(6)],
             [(i, f"{i}bn" if i else "0") for i in range(6)], "Orders to export", "Rows read", right=90)
    n = np.linspace(0, 1, 100)
    p.curve(n, 5 * n ** 2, "2")
    p.curve(n, n * 0 + .001, "1")
    p.text(p.x1 + 8, p.Y(5) + 4, "Offset", "t b")
    p.text(p.x1 + 8, p.Y(0) + 0, "Keyset", "t b")
    p.save("ch17-pagination")


def ch18_flaky():
    p = Plot("Chance of a green build", (0, 2000), (0, 1), [(i, f"{i:,}") for i in range(0, 2001, 400)],
             [(i / 4, f"{i * 25}%") for i in range(5)], "Number of tests", "Chance that all pass", right=110)
    n = np.linspace(0, 2000, 300)
    for f, cls, lab in ((1e-4, "3", "1 in 10,000"), (1e-3, "1", "1 in 1,000"), (1e-2, "2", "1 in 100")):
        y = (1 - f) ** n
        p.curve(n, y, cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + (0 if f > 5e-3 else 4), lab, "t b")
    p.dot(p.X(1000), p.Y(.999 ** 1000), "f1")
    p.text(p.X(1000) + 10, p.Y(.999 ** 1000) - 8, "1,000 tests: 37%", "t")
    p.save("ch18-flaky")


# ---------------------------------------------------------------- Part IV
def ch22_requests():
    s = Svg(720, 190, "CPU reserved and used on one node")
    X = lambda c: 130 + c * 137
    for y, name, n, req in ((36, "4 pods × 1 CPU", 4, 1), (92, "13 pods × 0.3 CPU", 13, .3)):
        s.text(118, y + 24, name.split(" × ")[0], "t b", "end")
        s.text(118, y + 40, "× " + name.split(" × ")[1], "m sm", "end")
        for i in range(n):
            s.rect(X(i * req) + 1, y, req * 137 - 2, 40, "f0", 3)
            s.rect(X(i * req) + 1, y, .12 * 137 - 2, 40, "f1", 3)
    s.line(X(0), 146, X(4), 146, "ax")
    for c in range(5):
        s.text(X(c), 164, f"{c}", "m sm", "middle")
    s.text(X(2), 184, "CPUs on one node", "m", "middle")
    s.legend(X(0), 18, [("f1", "Average use"), ("f0", "Reserved but idle")])
    s.save("ch22-requests")


def ch24_canary():
    from scipy.stats import poisson
    p = Plot("Chance of catching a bad release", (0, 60), (0, 1), [(i, str(i)) for i in range(0, 61, 10)],
             [(i / 4, f"{i * 25}%") for i in range(5)], "Canary duration in minutes, at 1 request per second", "Chance of catching it", right=110)
    m = np.linspace(.5, 60, 400)
    for bad, cls, lab in ((.01, "1", "1% errors"), (.003, "2", "0.3% errors")):
        y = []
        for t in m:
            n, k = t * 60, 1
            while poisson.sf(k - 1, .001 * n) > .01:
                k += 1
            y.append(poisson.sf(k - 1, bad * n))
        p.curve(m, np.array(y), cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + 4, lab, "t b")
    p.save("ch24-canary")


def ch25_recovery():
    from collections import deque
    def sim(drop, capacity=1000, load=800, retry=.5, timeout=10):
        q, good, gave = deque(), [], deque([0] * timeout)
        for t in range(1500):
            a = load + int(retry * gave.popleft()); q.append([t, a])
            room, useful = 0 if 60 <= t < 360 else capacity, 0
            while room and q:
                born, n = q[0]; alive = t - born < timeout
                if not alive and drop:
                    q.popleft(); continue
                d = min(n, room); room -= d; useful += d if alive else 0; q[0][1] -= d
                if q[0][1] == 0: q.popleft()
            good.append(useful); gave.append(max(0, a - useful))
        return np.array(good, float)
    p = Plot("Useful answers per second after an outage", (0, 25), (0, 1000), [(i, str(i)) for i in range(0, 26, 5)],
             [(i, f"{i:,}") for i in range(0, 1001, 250)], "Minutes", "Useful answers per second", right=110)
    p.rect(p.X(1), p.y1, p.X(6) - p.X(1), p.y0 - p.y1, "f0")
    p.text(p.X(3.5), p.y1 + 18, "Database down", "m", "middle")
    t = np.arange(1500) / 60
    for drop, cls, lab in ((True, "1", "Skip expired"), (False, "2", "Plain queue")):
        y = sim(drop)
        p.curve(t, y, cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + 4, lab, "t b")
    p.save("ch25-recovery")


# ---------------------------------------------------------------- Part V
def ch26_agent():
    p = Plot("Task success against number of steps", (1, 20), (0, 1), [(i, str(i)) for i in (1, 5, 10, 15, 20)],
             [(i / 4, f"{i * 25}%") for i in range(5)], "Steps in the task", "Chance of finishing correctly", right=110)
    n = np.linspace(1, 20, 100)
    for q, cls in ((.99, "3"), (.95, "1"), (.9, "2")):
        p.curve(n, q ** n, cls)
        p.text(p.x1 + 8, p.Y(q ** 20) + 4, f"{q:.0%} per step", "t b")
    p.dot(p.X(10), p.Y(.95 ** 10), "f1")
    p.text(p.X(10) + 10, p.Y(.95 ** 10) - 8, "10 steps: 60%", "t")
    p.save("ch26-agent")


def ch27_bias_variance():
    rng, f = np.random.default_rng(1), lambda x: np.sin(2 * np.pi * x)
    grid, deg = np.linspace(.02, .98, 60), range(0, 13)
    tr, te = np.zeros(13), np.zeros(13)
    for _ in range(300):
        x = np.sort(rng.random(25)); y = f(x) + rng.normal(0, .3, 25)
        for d in deg:
            c = np.polynomial.Polynomial.fit(x, y, d, domain=[0, 1])
            tr[d] += np.mean((c(x) - y) ** 2) / 300
            te[d] += min(5, np.mean((c(grid) - f(grid)) ** 2) + .09) / 300
    print("  test error:", te.round(2))
    p = Plot("Training and test error", (0, 12), (0, .7), [(i, str(i)) for i in range(0, 13, 2)],
             [(i / 10, f"{i / 10:.1f}") for i in range(0, 8)], "Polynomial degree (complexity)", "Mean squared error", right=110)
    k = np.arange(13)
    p.curve(k, tr, "1"); p.text(p.x1 + 8, p.Y(tr[-1]) + 4, "Training", "t b")
    m = te <= .7
    p.curve(k[m], te[m], "2")
    j = k[m][-1]
    p.text(p.X(j) + 8, p.Y(te[j]) + 4, "Test", "t b")
    b = int(te.argmin()); p.dot(p.X(b), p.Y(te[b]), "f2")
    p.text(p.X(b) + 6, p.Y(.02), f"lowest test error: degree {b}", "t")
    p.save("ch27-bias-variance")


def ch27_threshold():
    from sklearn.datasets import make_classification
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import train_test_split
    X, y = make_classification(n_samples=20_000, n_features=20, n_informative=8, weights=[.97], random_state=42)
    a, b, ya, yb = train_test_split(X, y, test_size=.2, stratify=y, random_state=42)
    q = HistGradientBoostingClassifier(random_state=42).fit(a, ya).predict_proba(b)[:, 1]
    t = np.linspace(.002, 1, 400)
    c = np.array([((yb == 1) & (q < i)).sum() * 100 + ((yb == 0) & (q >= i)).sum() * 5 for i in t]) / 1000
    print("  best threshold", t[c.argmin()].round(3), c.min())
    p = Plot("Cost at each threshold", (0, 1), (0, 14), [(i / 5, f"{i / 5:.1f}") for i in range(6)],
             [(i, f"${i}k" if i else "0") for i in range(0, 15, 2)], "Block when the score is above", "Total cost on the test set")
    p.curve(t, np.minimum(c, 14), "1")
    for v, lab, dy in ((.048, "calculated: 0.048", 24), (.5, "default: 0.5", 24)):
        cv = np.interp(v, t, c)
        p.dot(p.X(v), p.Y(cv), "f2"); p.text(p.X(v) + 8, p.Y(cv) + dy, lab, "t b")
    p.save("ch27-threshold")


def ch31_ode():
    def run(rk, n):
        y, h = 1.0, 1 / n
        for _ in range(n):
            k1 = -y
            if rk:
                k2 = -(y + h * k1 / 2); k3 = -(y + h * k2 / 2); k4 = -(y + h * k3)
                y += h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
            else:
                y += h * k1
        return max(abs(y - math.exp(-1)), 1e-17)
    p = Plot("Error of Euler and RK4", (1, 1e4), (1e-17, 1), [(10 ** i, f"{10 ** i:,}") for i in range(5)],
             [(10.0 ** -i, f"1e-{i}" if i else "1") for i in (0, 4, 8, 12, 16)], "Number of steps", "Error", xlog=True, ylog=True, right=90)
    n = np.unique(np.logspace(0, 4, 17).astype(int))
    for rk, cls, lab in ((False, "2", "Euler"), (True, "1", "RK4")):
        y = np.array([run(rk, int(i)) for i in n])
        p.curve(n, y, cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + 4, lab, "t b")
    p.save("ch31-ode")


def ch32_winner():
    from scipy.stats import norm
    z = np.linspace(-8, 8, 20001)
    best = lambda k: np.trapezoid(z * k * norm.pdf(z) * norm.cdf(z) ** (k - 1), z)
    p = Plot("Expected best validation score", (1, 100), (.79, .85), [(i, str(i)) for i in (1, 20, 40, 60, 80, 100)],
             [(i / 100, f"{i}%") for i in range(79, 86)], "Configurations tried", "Score of the best one", right=120)
    k = np.arange(1, 101)
    for n, cls in ((500, "2"), (5000, "1")):
        y = np.array([.8 + best(i) * math.sqrt(.16 / n) for i in k])
        p.curve(k, y, cls)
        p.text(p.x1 + 8, p.Y(y[-1]) + 4, f"{n:,} items", "t b")
        print("  ", n, y[19].round(4), y[-1].round(4))
    p.line(p.x0, p.Y(.8), p.x1, p.Y(.8), "ref")
    p.text(p.x1 + 8, p.Y(.8) + 4, "true score", "m")
    p.save("ch32-winner")


# ---------------------------------------------------------------- Part VI
def ch33_clicks():
    p = Plot("Chance that at least one employee clicks", (0, 200), (0, 1), [(i, str(i)) for i in range(0, 201, 50)],
             [(i / 4, f"{i * 25}%") for i in range(5)], "Employees who receive the email", "Chance of at least one click", right=100)
    n = np.linspace(0, 200, 200)
    for q, cls, dy in ((.1, "2", -4), (.03, "1", 12), (.01, "3", 4)):
        p.curve(n, 1 - (1 - q) ** n, cls)
        p.text(p.x1 + 8, p.Y(1 - (1 - q) ** 200) + dy, f"{q:.0%} click", "t b")
    p.save("ch33-clicks")


def ch34_ecb():
    art = ["................", "......####......", ".....######.....", ".....##..##.....", "....##....##....",
           "....##....##....", "...##########...", "...##########...", "..##........##..", "..##........##..", "................"]
    rng = np.random.default_rng(5)
    s = Svg(720, 230, "The same picture unencrypted, in ECB mode and in GCM mode")
    for k, name in enumerate(("Original", "ECB", "GCM")):
        x0 = 20 + k * 240
        s.text(x0, 20, name, "t b")
        for r, row in enumerate(art):
            for c, ch in enumerate(row):
                cls = {0: "f1" if ch == "#" else "f0", 1: "f3" if ch == "#" else "f2",
                       2: ("f0", "f1", "f2", "f3")[rng.integers(4)]}[k]
                s.rect(x0 + c * 12.5, 34 + r * 16, 11.5, 15, cls, 1)
    s.save("ch34-ecb")


def ch35_beacon():
    rng = np.random.default_rng(4)
    s = Svg(720, 210, "Connection times in one hour for three destinations")
    X = lambda m: 170 + m * 8.8
    person = np.concatenate([b + rng.exponential(.25, 9).cumsum() for b in (4, 17, 21, 44)])
    rows = (("Browsing", "irregular bursts", person, "s1"),
            ("Time server", "regular, 300 machines", np.arange(3, 60, 17.07), "s1"),
            ("Malware", "regular, 1 machine", np.cumsum(5 * rng.uniform(.8, 1.2, 11)), "s2"))
    for i, (a, b, t, cls) in enumerate(rows):
        y = 40 + i * 50
        s.text(155, y - 1, a, "t b", "end"); s.text(155, y + 13, b, "m", "end")
        s.line(X(0), y + 14, X(60), y + 14, "g")
        for v in t:
            s.line(X(v), y - 12, X(v), y + 12, f"l {cls}")
    for m in range(0, 61, 15):
        s.text(X(m), 190, f"{m} min", "m", "middle")
    s.save("ch35-beacon")


def ch38_otp():
    p = Plot("Chance of breaking into one account", (0, 365), (0, .25), [(i, str(i)) for i in (0, 90, 180, 270, 365)],
             [(i / 20, f"{i * 5}%") for i in range(6)], "Days", "Chance of success", right=130)
    d = np.linspace(0, 365, 100)
    for k, cls, lab in ((720, "2", "720 guesses a day"), (10, "1", "10 guesses a day")):
        y = 1 - (1 - 1e-6) ** (k * d)
        p.curve(d, y, cls); p.text(p.x1 + 8, p.Y(y[-1]) + 4, lab, "t b")
    p.save("ch38-otp")


def ch40_cache():
    n = 10_000_000
    p = Plot("Cache hit rate against cache size", (1, 1e7), (0, 1), [(10.0 ** i, l) for i, l in ((0, "1"), (2, "100"), (4, "10,000"), (6, "1 million"))],
             [(i / 4, f"{i * 25}%") for i in range(5)], "Links kept in the cache", "Requests answered by the cache", xlog=True, right=100)
    k = np.unique(np.logspace(0, 7, 80).astype(int))
    for a, cls, lab in ((1.0, "1", "popularity 1/rank"), ):
        c = np.cumsum(1 / np.arange(1, n + 1) ** a); h = c / c[-1]
        p.curve(k, h[k - 1], cls)
        for v, l, dx, dy in ((10_000, "0.1% of links: 59%", 10, 18), (1_000_000, "10% of links: 86%", 10, 18)):
            p.dot(p.X(v), p.Y(h[v - 1]), "f1"); p.text(p.X(v) + dx, p.Y(h[v - 1]) + dy, l, "t b")
            print("  ", v, h[v - 1].round(3))
    p.save("ch40-cache")


# ---------------------------------------------------------------- Part VIII
def chain(name, title, rows, loop=False, link=None):
    """Boxes joined by arrows. A row starting with a string gets a heading and is a chain of its own;
    otherwise the row continues the one above."""
    n = max(len(r) - isinstance(r[0], str) for r in rows)
    w = (720 - 4 - 22 * (n - 1)) / n
    X = lambda i: 2 + i * (w + 22)
    y, last = 2, None
    s = Svg(720, 10, title)
    tops = []
    for r in rows:
        head = isinstance(r[0], str)
        if head:
            s.text(2, y + 14, r[0], "t b"); y += 24; r = r[1:]
        for i, (a, b) in enumerate(r):
            s.rect(X(i), y, w, 50, "card", 6)
            s.text(X(i) + w / 2, y + (21 if b else 30), a, "t b", "middle")
            if b:
                s.text(X(i) + w / 2, y + 38, b, "m sm", "middle")
            if i:
                s.arrow(X(i) - 21, y + 25, X(i) - 2, y + 25, "1")
        if last and not head:
            i, ly = last
            s.path([(X(i) + w / 2, ly + 50), (X(i) + w / 2, ly + 66), (X(0) + w / 2, ly + 66), (X(0) + w / 2, y - 12)], "l s1")
            s.arrow(X(0) + w / 2, y - 14, X(0) + w / 2, y - 2, "1")
        last = (len(r) - 1, y); tops.append(y); y += 86
    if link:                                             # from box i in row 0 to box j in row 1
        i, j = link
        m = tops[0] + 64
        s.path([(X(i) + w / 2, tops[0] + 50), (X(i) + w / 2, m), (X(j) + w / 2, m), (X(j) + w / 2, tops[1] - 12)], "l s2")
        s.arrow(X(j) + w / 2, tops[1] - 14, X(j) + w / 2, tops[1] - 2, "2")
    if loop:                                             # back to the start, around the right-hand side
        i, ly = last
        s.text(X(i) + w + 12, ly + 21, "and again", "t"); s.text(X(i) + w + 12, ly + 38, "from the start", "m sm")
    s.h = y - 34
    s.save(name)


def ch12_stages():
    chain("ch12-stages", "The stages of a compiler", [
        [("source text", "what you wrote"), ("tokens", "made by the lexer"), ("syntax tree", "made by the parser")],
        [("intermediate code", "names, types checked"), ("better code", "made by the optimiser"), ("machine code", "or bytecode")]])


def ch29_rag():
    chain("ch29-rag", "Retrieval-augmented generation", [
        ["Offline, once per document", ("documents", ""), ("chunks", ""), ("embed", ""), ("index", "and metadata")],
        ["Online, for each question", ("question", ""), ("search", "meaning, words"), ("rerank", ""), ("prompt", "with sources"), ("LLM", ""), ("answer", "cites sources")]], link=(3, 1))


def ch30_cnn():
    chain("ch30-cnn", "What each stage of a CNN sees", [
        [("224×224×3", "pixels"), ("112×112×64", "edges, colours"), ("56×56×128", "textures"), ("28×28×256", "parts")],
        [("7×7×512", "objects"), ("average", "one number per map"), ("linear layer", "a score per class"), ("class", "")]])


def ch33_layers():
    chain("ch33-layers", "The layers one web request passes", [
        [("CDN, WAF", "filter floods"), ("TLS", "encrypt"), ("login", "with MFA"), ("access check", "for each object")],
        [("validation", "of the input"), ("parameters", "in every SQL query"), ("limited user", "in the database"), ("logs, alerts", "and backups")]])


def ch42_cycle():
    chain("ch42-cycle", "The research cycle", [
        [("Problem", ""), ("Literature", ""), ("Gap", ""), ("Question", "and hypothesis"), ("Method", "")],
        [("Experiments", ""), ("Analysis", ""), ("Limits", ""), ("Publish", "")]], loop=True)


def ch21_pipe():
    chain("ch21-pipe", "A shell pipeline", [[("app.log", "file"), ("grep", "picks lines"), ("sort", "groups equal ones"),
                                             ("uniq -c", "counts them"), ("counts.txt", "file")]])


def ch39_response():
    chain("ch39-response", "The phases of incident response", [[("Prepare", ""), ("Detect", "and analyse"), ("Contain", ""),
          ("Remove", ""), ("Recover", ""), ("Review", "then prepare")]])


def ch45_system():
    s = Svg(720, 344, "The AI image service: the request path on top, the worker path below")
    def box(x, y, a, b, cls="card"):
        s.rect(x, y, 150, 50, cls, 6)
        s.text(x + 75, y + 21, a, "t b", "middle"); s.text(x + 75, y + 38, b, "m sm", "middle")
    s.text(12, 20, "Answers in milliseconds", "t b"); s.text(12, 180, "Works in seconds", "t b")
    X = (12, 194, 376, 558)
    for x, a, b in zip(X, ("Browser", "CDN and WAF", "Load balancer", "Images API"),
                       ("DNS, TCP, TLS", "cache, filter", "a healthy copy", "login, checks, 202")):
        box(x, 32, a, b)
    for x, a, b in zip(X, ("GPU worker", "Queue", "PostgreSQL", "Object storage"),
                       ("runs the model", "at least once", "jobs and outbox", "private images")):
        box(x, 192, a, b)
    for i in range(3):
        s.arrow(X[i] + 152, 57, X[i + 1] - 2, 57, "1")
    s.path([(590, 82), (590, 132), (451, 132), (451, 180)], "l s1"); s.arrow(451, 170, 451, 190, "1")
    s.text(520, 124, "job and event", "m sm", "middle"); s.text(520, 148, "in one transaction", "m sm", "middle")
    s.arrow(660, 82, 660, 190, "1"); s.text(668, 140, "image", "m sm")
    s.arrow(374, 217, 346, 217, "2"); s.arrow(192, 217, 164, 217, "2")
    s.path([(110, 242), (110, 274), (451, 274), (451, 254)], "l s2"); s.arrow(451, 264, 451, 244, "2")
    s.text(280, 268, "result", "m sm", "middle")
    s.path([(633, 242), (633, 304), (60, 304), (60, 254)], "l s2"); s.arrow(60, 264, 60, 244, "2")
    s.text(346, 298, "fetches the image", "m sm", "middle")
    s.legend(12, 334, [("1", "While the user waits"), ("2", "Afterwards")])
    s.save("ch45-system")


def ch46_duration():
    rows = (("Cloudflare", 27, "27 min"), ("Knight Capital", 45, "45 min"), ("CrowdStrike", 78, "78 min"),
            ("Amazon S3", 257, "4 h 17 min"), ("GitLab", 1080, "18 hours"), ("Equifax", 76 * 1440, "76 days"))
    s = Svg(720, 270, "How long the fault was active")
    X = lambda m: 130 + math.log10(m / 10) / 4.1 * 500
    for m, l in ((10, "10 min"), (60, "1 hour"), (1440, "1 day"), (10080, "1 week"), (43200, "1 month")):
        s.line(X(m), 14, X(m), 226, "g"); s.text(X(m), 246, l, "m", "middle")
    for i, (n, m, l) in enumerate(rows):
        y = 22 + i * 34
        s.text(118, y + 15, n, "t b", "end")
        s.rect(130, y, X(m) - 130, 20, "f2" if n == "Equifax" else "f1", 3)
        s.text(X(m) + 8, y + 15, l, "t")
    s.save("ch46-duration")


def ch46_regex():
    p = Plot("Steps to match against text length", (1, 40), (1, 1e12), [(i, str(i)) for i in (1, 10, 20, 30, 40)],
             [(10.0 ** i, l) for i, l in ((0, "1"), (3, "1,000"), (6, "1 million"), (9, "1 billion"), (12, "1 trillion"))],
             "Characters", "Steps", ylog=True, right=130)
    n = np.arange(1, 41)
    for y, cls, lab in ((2.0 ** (n - 1), "2", "Exponential"), (n ** 2 + 7.0 * n + 15, "1", "Cloudflare, n²"), (n * 1.0, "3", "Linear")):
        p.curve(n, y, cls); p.text(p.x1 + 8, p.Y(y[-1]) + 4, lab, "t b")
    print("  ", 2.0 ** 39, 1600 + 280 + 15)
    p.save("ch46-regex")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    want = sys.argv[1:]
    for name, fn in list(globals().items()):
        if name.startswith("ch") and callable(fn) and (not want or name in want):
            fn()
            print("drew", name)
