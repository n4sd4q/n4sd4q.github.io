"""The figures of the page of FermiWick:  python3 make_figures.py
The numbers of the opening are in data/bands.json, written by the programs of data/bands: the levels that an added or a removed electron reaches, with their weights,
for 69 momenta. Those of the specific heat and of the conductivity are the numbers that the showcase of the package computes with the same inputs, in the repository of FermiWick, a folder next to
that of this one."""
import ast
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


# ---------- curves from the numbers of the showcase ----------
SHOWCASE = HERE.parents[4] / "FermiWick/Showcase/examples"


def frame(corner, size, x, y, xticks, yticks, xlabel, ylabel):
    """A frame with its ticks, given as (value, label), and the function that brings a point into it."""
    (a, b), (w, h) = corner, size
    at = lambda u, v: (a + w * (u - x[0]) / (x[1] - x[0]), b + h * (v - y[0]) / (y[1] - y[0]))
    code = r"\draw[dim, line width=0.5pt] (%.3f,%.3f) rectangle +(%s,%s);" % (a, b, w, h)
    code += "".join(r"\draw[dim, line width=0.5pt] (%.3f,%.3f) -- +(0,-0.1); \node[below] at (%.3f,%.3f) {%s};" % (at(v, y[0])[0], b, at(v, y[0])[0], b - 0.12, s) for v, s in xticks)
    code += "".join(r"\draw[dim, line width=0.5pt] (%.3f,%.3f) -- +(-0.1,0); \node[left] at (%.3f,%.3f) {%s};" % (a, at(x[0], v)[1], a - 0.12, at(x[0], v)[1], s) for v, s in yticks)
    return code + r"\node at (%.3f,%.3f) {%s}; \node[rotate=90] at (%.3f,%.3f) {%s};" % (a + w / 2, b - 0.9, xlabel, a - 1.1, b + h / 2, ylabel), at


def path(at, x, y, style):
    return r"\draw[%s] %s;" % (style, " -- ".join("(%.3f,%.3f)" % at(*p) for p in zip(x, y)))


def heat(name, stacked=False):
    """The specific heat and the entropy of the ring for three values of U, side by side or, for a phone, one above the other."""
    values = ast.literal_eval((SHOWCASE / "heat.dat").read_text()); x = np.arange(51) * 0.05 - 1.5; styles = ("pink, opacity=0.5", "pink", "ink")
    ticks = [(np.log10(v), "$%s$" % v) for v in (0.1, 1, 10)]
    one, a = frame((0, 0), (5.6, 4.4), (-1.5, 1), (-0.012, 0.72), ticks, [(v, "$%s$" % v) for v in (0, 0.2, 0.4, 0.6)], "$T/t$", "$C/L$")
    two, b = frame((0, -6.4) if stacked else (7.6, 0), (5.6, 4.4), (-1.5, 1), (-0.03, 1.55), ticks, [(v, "$%s$" % v) for v in (0, 0.5, 1)], "$T/t$", "$S/L$")
    curves = "".join(path(a, x, v[0], s) + path(b, x, v[1], s) for v, s in zip(values, styles))
    levels = "".join(r"\draw[dim, line width=0.5pt, dash pattern=on 2pt off 2pt] (%.3f,%.3f) -- (%.3f,%.3f); \node[anchor=south west, inner sep=2pt] at (%.3f,%.3f) {%s};" % (*b(-1.5, v), *b(1, v), *b(-1.47, v), s)
                     for v, s in ((np.log(2), r"$\log2$"), (np.log(4), r"$\log4$")))
    left = 0.1 if stacked else 3.9
    key = "".join(r"\draw[%s] (%.2f,4.85) -- +(0.5,0); \node[anchor=west, inner sep=2pt] at (%.2f,4.85) {$U=%dt$};" % (s, left + 1.95 * i, left + 1.95 * i + 0.52, u) for i, (s, u) in enumerate(zip(styles, (4, 8, 12))))
    picture(name, r"\begin{tikzpicture}[line width=0.9pt, line join=round]" + levels + curves + one + two + key + r"\end{tikzpicture}", FIGURES)


def light(name, wide):
    """The conductivity of the ring of ten sites, half filled and with two holes."""
    half, doped = ast.literal_eval((SHOWCASE / "light.dat").read_text()); w = np.arange(241) * 0.05
    code, at = frame((0, 0), (wide, 5), (0, 12), (-0.08, 4.7), [(v, "$%d$" % v) for v in (0, 4, 8, 12)], [(v, "$%d$" % v) for v in (0, 2, 4)], r"$\omega/t$", r"$\mathrm{Re}\,\sigma(\omega)\ [e^2a/\hbar]$")
    words = r"\node[pink, anchor=west] at (%.3f,%.3f) {two holes}; \node at (%.3f,%.3f) {half filled};" % (*at(0.45, 4.1), *at(5.95, 1.32))
    picture(name, r"\begin{tikzpicture}[line width=0.9pt, line join=round]" + path(at, w, doped, "pink") + path(at, w, half, "ink") + code + words + r"\end{tikzpicture}", FIGURES)


bands("bands", "bands.json", 9)
stripes()
heat("heat"); heat("heat_narrow", stacked=True)
light("light", 9.4)
