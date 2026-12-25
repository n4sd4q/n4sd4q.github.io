"""The figures of the page of Summa:  python3 make_figures.py
The networks and the trees are those that EinsumDiagram and EinsumTree draw, set in the typeface of the page; the numbers of the
plots are computed by data/examples.wl, with the complete inputs of the page."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from typeset import picture  # noqa: E402

FIGURES = HERE / "figures"

# ---------- the network of the opening: a circle for each tensor, a line for each index, in a colour of its own ----------
picture("network", r"""\begin{tikzpicture}
\begin{scope}[line width=2pt]
\draw[ixa] (0,0) -- (2.6,1.9); \draw[ixw] (0,0) -- (2.6,0); \draw[ixs] (2.6,0) -- (2.6,1.9); \draw[ixb] (2.6,1.9) -- (5.2,0); \draw[ixv] (2.6,0) -- (5.2,0);
\draw[ixc] (0,0) -- (-1.05,-0.8); \draw[ixt] (2.6,0) -- (2.6,-1.15); \draw[ixd] (5.2,0) -- (6.25,-0.8);
\end{scope}
\foreach \p/\l in {{0,0}/L, {2.6,1.9}/A, {2.6,0}/W, {5.2,0}/R} {\filldraw[fill=paper, draw=ink, line width=1pt] (\p) circle (0.42); \node at (\p) {\large$\l$};}
\node[above left, ixa] at (1.25,0.95) {$a$}; \node[above, ixw] at (1.3,0) {$w$}; \node[right, ixs] at (2.6,0.95) {$s$}; \node[above right, ixb] at (3.95,0.95) {$b$};
\node[above, ixv] at (3.9,0) {$v$}; \node[left, ixc] at (-1.05,-0.85) {$c$}; \node[right, ixt] at (2.6,-1.05) {$t$}; \node[right, ixd] at (6.25,-0.85) {$d$};
\end{tikzpicture}""", FIGURES)

# ---------- a product for every value of b: three sheets for each stack ----------
WINE = r"\definecolor{wine}{HTML}{D2424B}"
def stack(x, name):
    sheets = "".join(r"\filldraw[fill=wine!%d!black, draw=ink, line width=0.6pt] (%.2f,%.2f) rectangle +(1.7,1.7);" % (90 - 25 * k, x + 0.28 * k, 0.28 * k) for k in (2, 1, 0))
    return sheets + r"\node[white] at (%.2f,0.85) {\large$%s$};\draw[dim, ->, line width=0.6pt] (%.2f,0.02) -- +(0.5,0.5);\node[dim] at (%.2f,0.1) {$b$};" % (x + 0.85, name, x + 1.86, x + 2.3)
picture("batch", r"\begin{tikzpicture}" + stack(0, "A_{bij}") + r"\node at (2.75,1.1) {\Large$\cdot$};" + stack(3.1, "B_{bjk}")
        + r"\node at (5.95,1.1) {\Large$=$};" + stack(6.4, "C_{bik}") + r"\end{tikzpicture}", FIGURES, preamble=WINE)

# ---------- an index in three tensors: one point where three lines meet ----------
picture("three", r"""\begin{tikzpicture}[line width=2pt]
\foreach \a/\c in {90/ixa, 210/ixb, 330/ixc} {\draw[ixi] (0,0) -- (\a:1.7); \draw[\c] (\a:1.7) -- (\a:2.9);} \fill[ixi] (0,0) circle (0.13);
\foreach \a/\l in {90/u, 210/v, 330/w} {\filldraw[fill=paper, draw=ink, line width=1pt] (\a:1.7) circle (0.42); \node at (\a:1.7) {\large$\l$};}
\node[ixa] at (90:3.15) {$a$}; \node[ixb] at (210:3.15) {$b$}; \node[ixc] at (330:3.15) {$c$}; \node[right, ixi] at (0.1,0.22) {$i$};
\end{tikzpicture}""", FIGURES)

# ---------- the four-index transformation: the four matrices of the orbitals, one after the other ----------
def integrals():
    leaf = lambda x, y, name: r"\draw (%.2f,%.2f) circle (0.36); \node at (%.2f,%.2f) {$%s$};" % (x, y, x, y, name)
    out = leaf(0, 0, "g") + r"\node[dim, below] at (0,-0.4) {\small $\mu\nu\rho\sigma$};"
    x, y, left = 0.0, 0.0, "(0.2,0.3)"
    for name, result in ((r"\mu p", r"p\nu\rho\sigma"), (r"\nu q", r"pq\rho\sigma"), (r"\rho r", r"pqr\sigma"), (r"\sigma s", "pqrs")):
        x, y = x + 0.95, y + 1.05
        out += r"\draw %s -- (%.2f,%.2f) -- (%.2f,%.2f);" % (left, x, y, x + 0.75, y - 0.72) + leaf(x + 0.95, y - 1.02, "C") + r"\node[dim, right] at (%.2f,%.2f) {\small $%s$};" % (x + 1.33, y - 1.02, name)
        out += r"\fill[hot] (%.2f,%.2f) circle (0.1); \node[left] at (%.2f,%.2f) {$%s$}; \node[hot, right] at (%.2f,%.2f) {\small $N^5$};" % (x, y, x - 0.16, y + 0.12, result, x + 0.18, y + 0.16)
        left = "(%.2f,%.2f)" % (x, y)
    picture("integrals", r"\begin{tikzpicture}[line width=0.8pt]" + out + r"\end{tikzpicture}", FIGURES)


# ---------- the matrices of "Index notation": as many squares as entries ----------
def grid(name, rows, columns, colour, side=26):
    squares = "".join('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (c * side, r * side, side - 4, side - 4, colour) for r in range(rows) for c in range(columns))
    (FIGURES / (name + ".svg")).write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 %d %d">%s</svg>' % (6 * side + 4, 6 * side + 4, squares), encoding="utf-8")
grid("grid_ij", 3, 5, "#8E2B2F")
grid("grid_jk", 5, 4, "#E8743B")
grid("grid_ik", 3, 4, "#1F6F8B")


def axes(wide, high, xs, ys, x, y, across, up, far=-1.0):
    """The frame of a plot, its ticks and the names of its two quantities."""
    ticks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%g$};" % (x(v), x(v), v) for v in xs)
    ticks += "".join(r"\draw[dim] (0,%.3f) -- +(-0.1,0); \node[left] at (-0.12,%.3f) {$%g$};" % (y(v), y(v), v) for v in ys)
    return r"\draw[dim, line width=0.5pt] (0,0) rectangle (%s,%s);" % (wide, high) + ticks + r"\node at (%s,-0.88) {%s}; \node[rotate=90] at (%s,%s) {%s};" % (wide / 2, across, far, high / 2, up)


# ---------- the optical conductivity of graphene ----------
def conductivity():
    data = json.loads((HERE / "data" / "conductivity.json").read_text())
    wide, high = 9.0, 5.4
    x, y = (lambda v: wide * v / 6.6), (lambda c: high * (c + 0.08) / 3.08)
    points = ["(%.3f,%.3f)" % (x(a), y(c)) for a, c in data]
    picture("conductivity", r"\begin{tikzpicture}[line width=0.9pt]\draw[dim, line width=0.5pt] (0,%.3f) -- (%s,%.3f);" % (y(1), wide, y(1)) + r"\draw[hot] %s;" % " -- ".join(points)
            + "".join(r"\fill[hot] %s circle (0.045);" % q for q in points) + r"\node[above, dim] at (%.3f,%.3f) {\small $\pi e^2/2h$};" % (x(5.75), y(1))
            + axes(wide, high, range(0, 7, 2), range(4), x, y, r"$\hbar\omega/t$", r"$\sigma/\sigma_0$", -0.75) + r"\end{tikzpicture}", FIGURES)


# ---------- the eruptions of the geyser: the points in the colours of the group to which they belong, and the ellipses of the two covariances ----------
def mixture():
    data = json.loads((HERE / "data" / "mixture.json").read_text())
    wide, high, left, right, low, top = 8.6, 5.8, 1.4, 5.4, 38, 100
    x, y = (lambda v: wide * (v - left) / (right - left)), (lambda v: high * (v - low) / (top - low))
    groups = "".join(r"\fill[%s, fill opacity=0.8] (%.3f,%.3f) circle (0.055);" % ("ixb" if r[0] > 0.5 else "hot", x(a), y(b)) for (a, b), r in zip(data["x"], data["r"]))
    ellipses = ""
    for (a, b), c in zip(data["mean"], np.array(data["covariance"])):
        values, vectors = np.linalg.eigh(c); turn = np.linspace(0, 2 * np.pi, 90)
        ring = 2 * (np.cos(turn)[:, None] * vectors[:, 0] * values[0] ** 0.5 + np.sin(turn)[:, None] * vectors[:, 1] * values[1] ** 0.5) + (a, b)
        ellipses += r"\draw[ink, line width=1.1pt] %s -- cycle;" % " -- ".join("(%.3f,%.3f)" % (x(u), y(v)) for u, v in ring[:-1])
    picture("mixture", r"\begin{tikzpicture}" + groups + ellipses + axes(wide, high, (2, 3, 4, 5), (40, 60, 80, 100), x, y, "duration (min)", "time to the next one (min)", -1.05) + r"\end{tikzpicture}", FIGURES)


# ---------- the specific heat of the Ising model: the tensor renormalisation and Onsager's solution ----------
def ising():
    data = json.loads((HERE / "data" / "ising.json").read_text())
    wide, high, first, last, top = 9.0, 5.6, 1.7, 3.3, 3.1
    x, y = (lambda v: wide * (v - first) / (last - first)), (lambda c: high * (c + 0.08) / (top + 0.08))
    exact = [q for q in data["exact"] if q[1] <= top]
    below, above = ([q for q in exact if (q[0] < 2.26919) == side] for side in (True, False))
    curve = "".join(r"\draw[ink, line width=0.9pt] %s;" % " -- ".join("(%.3f,%.3f)" % (x(a), y(c)) for a, c in part) for part in (below, above))
    points = "".join(r"\fill[hot] (%.3f,%.3f) circle (0.075);" % (x(a), y(c)) for a, c in data["points"] if first < a < last)
    picture("ising", r"\begin{tikzpicture}" + curve + points + r"\node[right] at (%.3f,%.3f) {\small Onsager}; \node[hot, left] at (%.3f,%.3f) {\small renormalisation};" % (x(2.33), y(2.35), x(2.19), y(1.95))
            + axes(wide, high, (2, 2.5, 3), range(4), x, y, "$T/J$", "$C/N$", -0.75) + r"\end{tikzpicture}", FIGURES)


# ---------- the entanglement entropy of the critical Ising chain: the points of the DMRG, and the law of a critical chain with c = 1/2 ----------
def entropy():
    data = json.loads((HERE / "data" / "entropy.json").read_text())
    n, wide, high, top = len(data) + 1, 9.0, 5.4, 0.6
    x, y = (lambda l: wide * l / n), (lambda s: high * s / top)
    middle = dict((int(l), s) for l, s in data)[n // 2]
    law = " -- ".join("(%.3f,%.3f)" % (x(l), y(middle + np.log(np.sin(np.pi * l / n)) / 12)) for l in np.linspace(0.6, n - 0.6, 240))
    points = "".join(r"\fill[hot] (%.3f,%.3f) circle (0.06);" % (x(l), y(s)) for l, s in data)
    picture("entropy", r"\begin{tikzpicture}" + r"\draw[ink, line width=0.8pt] %s;" % law + points
            + r"\node at (%.3f,%.3f) {$\displaystyle \frac c6\,\log\sin\frac{\pi l}{N}+\mathrm{const},\quad c=\tfrac12$}; \node[hot] at (%.3f,%.3f) {\small DMRG};" % (x(n / 2), y(0.36), x(n / 2), y(0.2))
            + axes(wide, high, (0, 16, 32, 48, 64), (0, 0.2, 0.4, 0.6), x, y, "$l$", "$S(l)$", -0.95) + r"\end{tikzpicture}", FIGURES)


# ---------- C60 in the plane: the atoms by their distance from the axis through a pentagon; the bonds between two hexagons are thick ----------
def kekule():
    gold = (1 + 5 ** 0.5) / 2
    corners = np.array([v for a in (-1, 1) for b in (-gold, gold) for v in ((0, a, b), (a, b, 0), (b, 0, a))], float)          # the icosahedron: cutting its corners gives the molecule
    near = lambda p, q, d: abs(np.linalg.norm(p - q) - d) < 1e-6
    atoms = [(i, j, (2 * p + q) / 3) for i, p in enumerate(corners) for j, q in enumerate(corners) if near(p, q, 2)]
    axis = corners[0] / np.linalg.norm(corners[0]); e1 = np.cross(axis, (1, 0, 0)); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1)
    flat = []
    for _, _, r in atoms:
        r = r / np.linalg.norm(r); radius = np.tan(np.arccos(np.clip(r @ axis, -1, 1)) / 2) ** 0.5; angle = np.arctan2(r @ e2, r @ e1) + np.pi / 2; flat.append((radius * np.cos(angle), radius * np.sin(angle)))
    size = 3.3 / max(np.hypot(*q) for q in flat); out = ""
    for m, (i, j, p) in enumerate(atoms):
        for n in range(m):
            k, l, q = atoms[n]
            if near(p, q, 2 / 3):          # neighbours: around the same corner a side of a pentagon, along the same edge a bond between two hexagons
                double = (i, j) == (l, k); (a, b), (c, d) = flat[m], flat[n]
                out += r"\draw[%s] (%.3f,%.3f) -- (%.3f,%.3f);" % ("hot, line width=2.4pt" if double else "ink, line width=0.8pt", a * size, b * size, c * size, d * size)
    out += "".join(r"\fill[ink] (%.3f,%.3f) circle (0.06);" % (a * size, b * size) for a, b in flat)
    picture("kekule", r"\begin{tikzpicture}[line cap=round]" + out + r"\end{tikzpicture}", FIGURES)


integrals()
conductivity()
mixture()
ising()
entropy()
kekule()
