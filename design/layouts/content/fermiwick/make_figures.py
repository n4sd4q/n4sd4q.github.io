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


# ---------- the energy of the Hubbard dimer against U/t: mean field, projection, strong coupling, exact ----------
def dimer():
    data = json.loads((DATA / "dimer.json").read_text())
    u = np.array(data["u"])
    wide, high, low, top = 9.4, 5.8, -2.1, 0.3                     # centimetres; the range of the energies
    x, y = (lambda v: wide * v / 12), (lambda e: high * (e - low) / (top - low))
    line = lambda name, start: " -- ".join("(%.3f,%.3f)" % (x(v), y(e)) for v, e in zip(u, data[name]) if v >= start and low <= e <= top)
    ticks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%d$};" % (x(v), x(v), v) for v in range(0, 13, 4))
    ticks += "".join(r"\draw[dim] (0,%.3f) -- +(-0.1,0); \node[left] at (-0.12,%.3f) {$%d$};" % (y(e), y(e), e) for e in (-2, -1, 0))
    name = lambda v, e, angle, colour, words: r"\node[%s, rotate=%d] at (%.3f,%.3f) {\small %s};" % (colour, angle, x(v), y(e), words)
    picture("dimer", r"\begin{tikzpicture}[line width=0.9pt]\draw[dim, line width=0.5pt] (0,0) rectangle (%s,%s);" % (wide, high) + ticks
            + r"\draw[ixb] %s; \draw[ixt] %s; \draw[hot] %s; \draw[ink, line width=1.5pt] %s;" % (line("hartree-fock", 0), line("gutzwiller", 0), line("strong coupling", 3.3), line("exact", 0))
            + name(1.42, -0.86, 58, "ixb", "Hartree--Fock") + name(9.6, 0.12, 0, "ixt", "Gutzwiller") + name(5.35, -0.52, 13, "hot", "strong coupling") + name(7.0, -0.70, 9, "ink", "exact")
            + r"\node at (%s,-0.85) {$U/t$}; \node[rotate=90] at (-0.98,%s) {$E/t$};\end{tikzpicture}" % (wide / 2, high / 2), FIGURES)


# ---------- the energies of a superconducting wire against the magnetic field: the mode of zero energy in the colour of what matters
def wire():
    levels = np.array(json.loads((DATA / "wire.json").read_text()))
    wide, high, last, top = 9.4, 5.4, 1.2, 0.72
    x, y = (lambda b: wide * b / last), (lambda e: high * (e + 0.03) / (top + 0.03))
    curve = lambda column: " -- ".join("(%.3f,%.3f)" % (x(0.02 * k), y(e)) for k, e in enumerate(levels[:, column]) if e <= top)
    ticks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%s$};" % (x(v), x(v), s) for v, s in ((0, "0"), (0.5, "0.5"), (1, "1")))
    ticks += "".join(r"\draw[dim] (0,%.3f) -- +(-0.1,0); \node[left] at (-0.12,%.3f) {$%s$};" % (y(v), y(v), s) for v, s in ((0, "0"), (0.3, "0.3"), (0.6, "0.6")))
    picture("wire", r"\begin{tikzpicture}[line width=0.8pt]" + r"\draw[dim, dashed, line width=0.5pt] (%.3f,0) -- (%.3f,%s);" % (x(0.5), x(0.5), high)
            + "".join(r"\draw[ink!55!paper] %s;" % curve(k) for k in range(1, levels.shape[1])) + r"\draw[hot, line width=1.5pt] %s;" % curve(0)
            + r"\draw[dim, line width=0.5pt] (0,0) rectangle (%s,%s);" % (wide, high) + ticks + r"\node[right] at (%.3f,%.3f) {$B^2=\mu^2+\Delta^2$};" % (x(0.51), high - 0.35)
            + r"\node[hot] at (%.3f,%.3f) {\small Majorana modes};" % (x(0.87), y(0.07)) + r"\node at (%s,-0.85) {$B/t$}; \node[rotate=90] at (-1.1,%s) {$E/t$};\end{tikzpicture}" % (wide / 2, high / 2), FIGURES)


bands("bands", "bands.json", 9)
dimer()
wire()
