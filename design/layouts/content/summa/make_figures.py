"""The figures of the page of Summa:  python3 make_figures.py
The networks and the trees are those that EinsumDiagram and EinsumTree draw, set in the typeface of the page; the numbers of the mixture and of the
Ising model are computed by data/mixture_ising.wl."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from typeset import drawing, picture  # noqa: E402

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

# ---------- the two orders of a product of three matrices, as EinsumTree draws them: under each contraction its multiplications ----------
def tree(x, first, at, inside, outside, cost, total, colour):
    """Leaves X, Y, Z; the contraction made first, above `at`; the last one below. `inside` go into the first contraction, `outside` waits.
    A box has the indices of what comes out, the one that is summed and the number of multiplications, as in EinsumTree."""
    leaves = "".join(r"\node[circle, draw=ink, line width=0.8pt, minimum size=0.82cm, inner sep=0pt] (%s) at (%s,0) {\large$%s$};" % (l, 1.45 * k, l) for k, l in enumerate("XYZ"))
    box = r"\node[draw=dim, line width=0.6pt, minimum width=1.75cm, minimum height=0.95cm, align=center, inner sep=2pt] (%s) at (%s,%s) {$%s$\\[-1pt]{\small$%s$}};"
    first, last = [r"%s\;{\small(\Sigma_%s)}" % step for step in first]
    lines = "".join(r"\draw[dim] (%s) -- (first);" % l for l in inside) + r"\draw[dim] (first) -- (last);\draw[dim] (%s) -- (last);" % outside
    return (r"\begin{scope}[xshift=%scm]" % x + leaves + box % ("first", at, -1.55, first, cost) + box % ("last", 1.45, -3.1, last, cost) + lines
            + r"\node[%s] at (1.45,-4.15) {\large$%s$};\end{scope}" % (colour, total))
picture("order", r"\begin{tikzpicture}" + tree(0, [("ik", "j"), ("il", "k")], 0.725, "XY", "Z", r"4\times10^7", r"8\times10^7", "dim") + tree(5.1, [("jl", "k"), ("il", "j")], 2.175, "YZ", "X", r"2\times10^5", r"4\times10^5", "hot")
        + r"\node at (4,-4.85) {multiplications, for $2000\times10$, $10\times2000$, $2000\times10$};\end{tikzpicture}", FIGURES)

# ---------- the matrices of "Index notation": as many squares as entries ----------
def grid(name, rows, columns, colour, side=26):
    squares = "".join('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (c * side, r * side, side - 4, side - 4, colour) for r in range(rows) for c in range(columns))
    (FIGURES / (name + ".svg")).write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 %d %d">%s</svg>' % (6 * side + 4, 6 * side + 4, squares), encoding="utf-8")
grid("grid_ij", 3, 5, "#8E2B2F")
grid("grid_jk", 5, 4, "#E8743B")
grid("grid_ik", 3, 4, "#1F6F8B")


# ---------- a Gaussian mixture: the points in the colours of the components to which they belong, and the ellipses of the three covariances ----------
def mixture():
    data = json.loads((HERE / "data" / "mixture.json").read_text())
    x, r = np.array(data["x"]), np.array(data["r"])
    colours = {"light": np.array([(192, 57, 43), (31, 111, 139), (201, 122, 20)]), "dark": np.array([(255, 133, 115), (110, 190, 220), (255, 196, 107)])}
    left, bottom, right, top = -3.6, -2.7, 5.8, 5.2
    unit, dots = 0.86, 260                                         # centimetres for a unit of the data; pixels for a unit
    for tone, base in colours.items():
        image = Image.new("RGBA", (int((right - left) * dots), int((top - bottom) * dots)), (255, 255, 255, 0))
        pen = ImageDraw.Draw(image)
        for (a, b), weight in zip(x, r):
            c, d, s = (a - left) * dots, (top - b) * dots, 7
            pen.ellipse((c - s, d - s, c + s, d + s), fill=tuple(int(v) for v in weight @ base) + (190,))
        image.resize((image.width // 2, image.height // 2), Image.LANCZOS).save(HERE / "data" / ("mixture_%s.png" % tone), optimize=True)
    ellipses = ""
    for (a, b), s in zip(data["mean"], np.array(data["covariance"])):
        values, vectors = np.linalg.eigh(s)
        turn = np.degrees(np.arctan2(vectors[1, 1], vectors[0, 1]))
        ellipses += r"\draw[ink, line width=1.1pt, rotate around={%.2f:(%.3f,%.3f)}] (%.3f,%.3f) ellipse (%.3f and %.3f);" % (
            turn, a * unit, b * unit, a * unit, b * unit, 2 * unit * values[1] ** 0.5, 2 * unit * values[0] ** 0.5)
    picture("mixture", lambda tone: r"\begin{tikzpicture}\node[anchor=south west, inner sep=0pt] at (%.3f,%.3f) {\includegraphics[width=%.3fcm]{mixture_%s.png}};" % (
        left * unit, bottom * unit, (right - left) * unit, tone) + ellipses + r"\end{tikzpicture}", FIGURES, graphics=HERE / "data")


# ---------- the specific heat of the Ising model on tori, from 3 x 3 to 6 x 6 spins ----------
def ising():
    data = json.loads((HERE / "data" / "ising.json").read_text())
    wide, high, first, last, top = 9.0, 5.6, 1.25, 5.0, 1.2
    x, y = (lambda v: wide * (v - first) / (last - first)), (lambda c: high * (c + 0.05) / (top + 0.05))
    curves = "".join(r"\draw[hot!%d!paper, line width=1.2pt] %s;" % (share, " -- ".join("(%.3f,%.3f)" % (x(a), y(c)) for a, c in data[size] if first <= a <= last))
                     for size, share in (("3", 40), ("4", 60), ("5", 80), ("6", 100)))
    ticks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%d$};" % (x(v), x(v), v) for v in (2, 3, 4, 5))
    ticks += "".join(r"\draw[dim] (0,%.3f) -- +(-0.1,0); \node[left] at (-0.12,%.3f) {$%d$};" % (y(v), y(v), v) for v in (0, 1))
    critical = 2 / np.log(1 + 2 ** 0.5)
    picture("ising", r"\begin{tikzpicture}[line width=0.5pt]" + r"\draw[dim, dashed] (%.3f,0) -- (%.3f,%s);" % (x(critical), x(critical), high) + curves
            + r"\draw[dim] (0,0) rectangle (%s,%s);" % (wide, high) + ticks + r"\node[right] at (%.3f,%.3f) {$T_{\rm c}$};" % (x(critical), high - 0.35)
            + r"\node[right, hot] at (%.3f,%.3f) {\small $6\times6$}; \node[hot!40!paper] at (%.3f,%.3f) {\small $3\times3$};" % (x(2.5), y(1.09), x(2.5), y(0.52))
            + r"\node at (%s,-0.85) {$T/J$}; \node[rotate=90] at (-0.75,%s) {$C/N$};\end{tikzpicture}" % (wide / 2, high / 2), FIGURES)


# ---------- the Yang-Baxter equation: a line moved across the crossing of two others ----------
def yang_baxter():
    side = lambda x: (r"\begin{tikzpicture}[line width=0.7pt, baseline=0.82cm]\draw (0,0) -- (3,1.8); \draw (0,1.8) -- (3,0); \draw (%s,-0.35) -- (%s,2.15);" % (x, x)
                      + "".join(r"\fill (%.2f,%.2f) circle (0.055);" % c for c in ((1.5, 0.9), (x, 0.6 * x), (x, 1.8 - 0.6 * x)))
                      + r"\node[left, inner sep=2pt] at (0,0) {\small 1}; \node[left, inner sep=2pt] at (0,1.8) {\small 2}; \node[below, inner sep=3pt] at (%s,-0.35) {\small 3};\end{tikzpicture}" % x)
    drawing("yang_baxter", side(0.75) + r"\quad$=$\quad " + side(2.25), FIGURES)


mixture()
ising()
yang_baxter()
