"""The figures of the page of FunctionalDiagrams:  python3 make_figures.py
The diagrams are those that the package exports as TikZ (data/, copied from the showcase); here they are set side by side, in one ink.
The numbers of the loss function are in data/plasmon.json, written by data/plasmon.wl: the complete input of the page."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from typeset import drawing, picture  # noqa: E402

GAP = r"\usepackage{varwidth}\newcommand{\diagramgap}{\hskip 0.9em\relax}"          # the space between two diagrams, which the exported files leave open


def diagrams(name, files, width, between=" "):
    """Some rows of diagrams, in a box at most `width` centimetres wide."""
    rows = between.join((HERE / "data" / (f + ".tex")).read_text(encoding="utf-8") for f in files)
    drawing(name, r"\begin{varwidth}{%scm}\centering\lineskip=11pt\lineskiplimit=11pt\small %s\end{varwidth}" % (width, rows), HERE / "figures", preamble=GAP)


def functional_and_derivatives():
    """The functional, its derivative and the derivative of that, one under the other: what the three lines of the opening draw."""
    read = lambda name: (HERE / "data" / (name + ".tex")).read_text(encoding="utf-8")
    row = lambda symbol, name: r"$%s=$ & %s\diagramgap %s" % (symbol, read(name + "_1"), read(name + "_2"))
    drawing("functional", r"\small\begin{tabular}{@{}r@{\hskip 5pt}P{%scm}@{}}" % 7.45 + r"\\[9pt] ".join(
        [row(r"\Phi", "luttinger_ward"), row(r"\Sigma", "self_energy"), row(r"\Gamma^0", "irreducible_vertex")]) + r"\end{tabular}", HERE / "figures",
        preamble=GAP + r"\usepackage{array}\newcolumntype{P}[1]{>{\raggedright\arraybackslash\lineskip=7pt\lineskiplimit=7pt}p{#1}}")


functional_and_derivatives()
diagrams("green_function", ["green_function_0", "green_function_1"], 7.2, between=r"\par ")


# ---------- the loss function of the electron gas, with the Lindhard function from which it is computed ----------
SCALE = {"dark": ["010101", "0B3148", "18587E", "3F9DC4", "98D8E4", "FFFFFF"], "light": ["FFFFFF", "CFEAF0", "98D8E4", "3F9DC4", "18587E", "06202F"]}


def coloured(values, top, scale):
    """The colours of an array of positive values, from the first of the scale (nothing) to the last (`top`); the power lifts the faint parts."""
    steps = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in scale], float)
    x = np.clip(values / top, 0, 1) ** 0.45 * (len(steps) - 1)
    k = np.minimum(x.astype(int), len(steps) - 2)
    share = (x - k)[..., None]
    return (steps[k] * (1 - share) + steps[k + 1] * share).round().astype(np.uint8)


def plasmon():
    data = json.loads((HERE / "data" / "plasmon.json").read_text())
    loss, last = np.array(data["loss"]), data["q"][-1]
    for tone, scale in SCALE.items():
        Image.fromarray(coloured(loss, 12, scale)[::-1]).save(HERE / "data" / ("plasmon_%s.png" % tone), optimize=True)
    wide, high = 8.6, 5.6                                          # centimetres
    x, y = (lambda q: wide * q / last), (lambda w: high * w / last)
    line = lambda f, a, b: " -- ".join("(%.3f,%.3f)" % (x(q), y(f(q))) for q in np.linspace(a, b, 40))
    ticks = "".join(r"\draw[dim] (0,%.3f) -- (-0.1,%.3f); \node[left] at (-0.12,%.3f) {$%d$}; \draw[dim] (%.3f,0) -- (%.3f,-0.1); \node[below] at (%.3f,-0.12) {$%d$};"
                    % (y(k), y(k), y(k), k, x(k), x(k), x(k), k) for k in range(4))
    edge = {"dark": "white, opacity=0.35", "light": "black, opacity=0.35"}
    picture("plasmon", lambda tone: r"\begin{tikzpicture}[line width=0.5pt]"
            + r"\node[anchor=south west, inner sep=0pt] at (0,0) {\includegraphics[width=%scm, height=%scm]{plasmon_%s.png}};" % (wide, high, tone)
            + r"\draw[%s, line width=0.4pt] %s; \draw[%s, line width=0.4pt] %s;" % (edge[tone], line(lambda q: q * q + 2 * q, 0, 1), edge[tone], line(lambda q: q * q - 2 * q, 2, 3))
            + ticks + r"\draw[dim] (0,0) rectangle (%s,%s);" % (wide, high)
            + r"\node[rotate=90] at (-0.75,%s) {$\omega/\varepsilon_{\rm F}$}; \node at (%s,-0.85) {$q/k_{\rm F}$};" % (high / 2, wide / 2)
            + r"\node[rotate=8] at (%.3f,%.3f) {\small plasmon};" % (x(0.30), y(1.98))
            + r"\node at (%.3f,%.3f) {\small particle--hole continuum};" % (x(1.72), y(1.45))
            + r"\node[above] at (%s,%s) {$\displaystyle\chi_0=2\sum_{\mathbf p}\frac{n_{\mathbf p}-n_{\mathbf p+\mathbf q}}{\xi_{\mathbf p+\mathbf q}-\xi_{\mathbf p}-i\nu}\qquad\quad -\,{\rm Im}\,\frac1{\varepsilon},\quad \varepsilon=1+v_q\,\chi_0$};"
            % (wide / 2, high + 0.12) + r"\end{tikzpicture}", HERE / "figures", graphics=HERE / "data")


plasmon()
