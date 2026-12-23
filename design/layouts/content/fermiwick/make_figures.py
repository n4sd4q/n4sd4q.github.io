"""The figures of the page of FermiWick:  python3 make_figures.py
The numbers of the opening are in data/bands.json, written by data/bands.wl: the complete input of the page, in parts."""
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
def bands(name, source, top):
    data = json.loads((DATA / source).read_text())
    path, dos, energy = (np.array(data[key]) for key in ("path", "dos", "energy"))
    # where the computed momenta are, in units of pi along the path; each one colours the columns that are nearest to it
    at = np.concatenate([np.arange(17) / 16, 1 + np.arange(1, 17) / 16, 2 + np.sqrt(2) * np.arange(1, 25) / 24])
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


# ---------- the levels of two electrons in three orbitals: a square for each state ----------
def multiplets():
    level = lambda states, y, name, colour: r"\node[left] at (0,%s) {$%s$};" % (y, name) + "".join(
        r"\fill[%s] (%.2f,%.2f) rectangle +(0.52,0.52);" % (colour, 0.2 + 0.68 * k, y - 0.26) for k in range(states))
    picture("multiplets", r"\begin{tikzpicture}" + level(9, 0, "U-3J", "first") + level(5, 1.7, "U-J", "second") + level(1, 4.1, "U+2J", "third") + r"\end{tikzpicture}",
            FIGURES, preamble=r"\definecolor{first}{HTML}{E9A93C}\definecolor{second}{HTML}{E4585F}\definecolor{third}{HTML}{A14FD0}")


bands("bands", "bands.json", 9)
multiplets()
