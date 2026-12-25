"""The figures of the page of FermiWick:  python3 make_figures.py
The numbers of the opening are in data/bands.json, written by the programs of data/bands: the levels that an added or a removed electron reaches, with their weights,
for 69 momenta."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from typeset import picture  # noqa: E402

FIGURES, DATA = HERE / "figures", HERE / "data"

# a sequential scale, from black (nothing) to light yellow
SCALE = np.array([(0, 0, 0), (75, 29, 143), (181, 47, 143), (240, 85, 106), (255, 162, 87), (255, 233, 168)], float)


def coloured(values, top):
    """The colours of an array of positive values; `top` is the value that gets the lightest colour. The square root lifts the faint features."""
    x = np.clip(values / top, 0, 1) ** 0.55 * (len(SCALE) - 1)
    step = np.minimum(x.astype(int), len(SCALE) - 2)
    share = (x - step)[..., None]
    return (SCALE[step] * (1 - share) + SCALE[step + 1] * share).round().astype(np.uint8)


# ---------- A(k, w) on the path Gamma - X - M - Gamma, and the density of states on the same axis of the energies ----------
def images(k):
    """How many momenta of a mesh are equivalent to k by the symmetries of the square; k in units of pi/16."""
    x, y = k
    return len({(a % 32, b % 32) for s in (1, -1) for t in (1, -1) for a, b in ((s * x, t * y), (t * y, s * x))})


def bands(name, source, top, broadening=0.15):
    levels = {tuple(m["k"]): (np.array(m["poles"]), np.array(m["weights"])) for m in json.loads((DATA / source).read_text())}
    energy = np.linspace(-top, top, 361)

    def spectrum(k):                                                    # every level a Lorentzian
        poles, weights = levels[k]
        return (weights * broadening / np.pi / ((energy[:, None] - poles) ** 2 + broadening ** 2)).sum(1)

    along = [(n, 0) for n in range(17)] + [(16, n) for n in range(1, 17)] + [(n, n) for n in range(15, -1, -1)]
    path = np.array([spectrum(k) for k in along])
    # the density of states: 16 x 16 momenta, 45 up to the symmetries of the square
    wedge = [(n, m) for n in range(0, 17, 2) for m in range(0, n + 1, 2)]
    dos = sum(images(k) * spectrum(k) for k in wedge) / sum(map(images, wedge))
    # where the computed momenta are, in units of pi along the path; each one colours the columns that are nearest to it
    at = np.concatenate([np.arange(17) / 16, 1 + np.arange(1, 17) / 16, 2 + np.sqrt(2) * np.arange(1, 17) / 16])
    length, columns = at[-1], 1400
    nearest = np.abs(np.linspace(0, at[-1], columns)[:, None] - at[None]).argmin(1)
    image = coloured(path, np.percentile(path, 99.7))[nearest].transpose(1, 0, 2)[::-1]
    Image.fromarray(image).resize((columns, 3 * len(energy)), Image.NEAREST).save(DATA / (name + ".png"), optimize=True)

    height, wide, gap, narrow = 6.4, 8.2, 0.35, 2.3                    # centimetres: the map, the space, the density of states
    y = lambda w: height * (w + top) / (2 * top)
    x0 = wide + gap + 0.12
    curve = " -- ".join("(%.3f,%.3f)" % (x0 + (narrow - 0.25) * r / dos.max(), y(w)) for r, w in zip(dos, energy))
    ticks = "".join(r"\draw[dim] (0,%.3f) -- (-0.1,%.3f); \node[left] at (-0.12,%.3f) {$%d$};" % (y(w), y(w), y(w), w) for w in (-5, 0, 5))
    marks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%s$};" % (wide * p / length, wide * p / length, l)
                    for p, l in ((0, r"\Gamma"), (1, "X"), (2, "M"), (length, r"\Gamma")))
    marks += "".join(r"\draw[white, opacity=0.45, line width=0.4pt] (%.3f,0) -- +(0,%s);" % (wide * p / length, height) for p in (1, 2))
    picture(name, r"\begin{tikzpicture}[line width=0.5pt]"
            + r"\node[anchor=south west, inner sep=0pt] at (0,0) {\includegraphics[width=%scm, height=%scm]{%s.png}};" % (wide, height, name) + ticks + marks
            + r"\draw[dim] (0,0) rectangle (%s,%s); \draw[dim] (%s,0) rectangle (%s,%s);" % (wide, height, wide + gap, wide + gap + narrow, height)
            + r"\fill[pink, fill opacity=0.35] (%s,0) -- %s -- (%s,%s) -- cycle; \draw[pink, line width=0.9pt] %s;" % (x0, curve, x0, height, curve)
            + r"\node[rotate=90] at (-0.95,%s) {$\omega/t$}; \node[above] at (%s,%s) {$A(\mathbf k,\omega)$}; \node[above] at (%s,%s) {$\rho(\omega)$};"
            % (height / 2, wide / 2, height, wide + gap + narrow / 2, height) + r"\end{tikzpicture}", FIGURES, graphics=DATA)
    print("%s: the density of states integrates to %.3f, below zero to %.3f" % (name, np.trapezoid(dos, energy), np.trapezoid(dos[energy <= 0], energy[energy <= 0])))


# ---------- the holes and the staggered magnetisation across the stripes: sixteen sites, the points joined by lines ----------
def stripes():
    data = json.loads((DATA / "stripes.json").read_text())
    wide, high, low, top = 9.4, 5.2, -0.36, 0.42                   # centimetres; the range of the two quantities
    x, y = (lambda i: wide * (i - 0.5) / 16), (lambda v: high * (v - low) / (top - low))
    def curve(values, colour):
        points = ["(%.3f,%.3f)" % (x(i), y(v)) for i, v in enumerate(values, 1)]
        return r"\draw[%s] %s;" % (colour, " -- ".join(points)) + "".join(r"\fill[%s] %s circle (0.07);" % (colour, q) for q in points)
    ticks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%d$};" % (x(i), x(i), i) for i in (1, 4, 8, 12, 16))
    ticks += "".join(r"\draw[dim] (0,%.3f) -- +(-0.1,0); \node[left] at (-0.12,%.3f) {$%s$};" % (y(v), y(v), v) for v in ("-0.2", "0", "0.2", "0.4") for v in (float(v),)).replace("$0.0$", "$0$")
    picture("stripes", r"\begin{tikzpicture}[line width=0.9pt]\draw[dim, line width=0.4pt] (0,%.3f) -- (%s,%.3f);" % (y(0), wide, y(0)) + curve(data["magnetisation"], "ink") + curve(data["holes"], "hot")
            + r"\node[hot] at (%.3f,%.3f) {\small holes}; \node at (%.3f,%.3f) {\small staggered magnetisation};" % (x(4.6), y(max(data["holes"]) + 0.06), x(8.5), y(-0.31))
            + r"\draw[dim, line width=0.5pt] (0,0) rectangle (%s,%s);" % (wide, high) + ticks + r"\node at (%s,-0.85) {site $x$};\end{tikzpicture}" % (wide / 2), FIGURES)


bands("bands", "bands.json", 9)
stripes()
