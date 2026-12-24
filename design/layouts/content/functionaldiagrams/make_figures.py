"""The figures of the page of FunctionalDiagrams:  python3 make_figures.py
The diagrams are computed by data/diagrams.wl and data/channels.wl, and written as TikZ in data/diagrams.json and data/channels.json; here they are set side by side, in one ink.
The numbers of the loss function are in data/plasmon.json, written by data/plasmon.wl: the complete input of the page."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from typeset import drawing, picture  # noqa: E402

SUMS = {**json.loads((HERE / "data" / "diagrams.json").read_text(encoding="utf-8")), **json.loads((HERE / "data" / "channels.json").read_text(encoding="utf-8"))}
PREAMBLE = (r"\usepackage{array}\newcommand{\diagramgap}{\hskip 0.95em\relax}"                      # the space between two diagrams
            r"\newcolumntype{P}[1]{>{\raggedright\arraybackslash\lineskip=7pt\lineskiplimit=7pt}p{#1}}")


def sum_of(names):
    """A sum of diagrams, one after the other as in a formula; LaTeX breaks it into lines. The first term has no plus sign."""
    out = []
    for weight, picture in (term for name in names for term in SUMS[name]):
        minus = weight.startswith("-")
        size = weight.lstrip("-")
        sign = "-" if minus else "+" if out else ""
        out.append(r"\mbox{$\displaystyle %s%s$\,%s}" % (sign + r"\," if sign else "", "" if size == "1" else size, picture))
    return (r"\diagramgap" + "\n").join(out)


def rows(name, lines, width, after=""):
    """One row for each quantity: its symbol, and its sum of diagrams in a column `width` centimetres wide. A row can also be LaTeX between dollars."""
    row = lambda symbol, what: r"$%s=$ & %s" % (symbol, what if isinstance(what, str) else sum_of(what) + r"\rule[-17pt]{0pt}{17pt}")          # the strut keeps the next row away from the last line
    drawing(name, r"\small\begin{tabular}{@{}r@{\hskip 5pt}P{%scm}@{}}" % width + r"\\[15pt] ".join(row(*line) for line in lines) + r"\end{tabular}" + after,
            HERE / "figures", preamble=PREAMBLE)


rows("functional", [(r"\Phi", ["phi1", "phi2"]), (r"\Sigma", ["sigma1", "sigma2"]), (r"\Gamma^0", ["gamma1", "gamma2"])], 7.45)
rows("green_function", [("G", ["green1", "green2", "green3"])], 10.6)
rows("bethe_salpeter", [(r"F-\Gamma^0-\Gamma^0L_0F", "$0$"), (r"F-\Gamma^0+\Gamma^0L_0F", ["wrong"])], 7.2)
rows("channels", [(r"\Gamma_{\rm irr}", ["irreducible"]), (r"R_{\rm ph}", ["ph"]), (r"R_{\overline{\rm ph}}", ["phbar"]), (r"R_{\rm pp}", ["pp"])], 7.6)
rows("screened", [(r"\Phi[G,W]", ["phiGW1", "phiGW2"]), (r"\Sigma", ["sigmaGW1", "sigmaGW2"]), ("P", ["pGW1", "pGW2"])], 4.6)
rows("phonons", [(r"\Phi[G,D]", ["phiGD1", "phiGD2"]), (r"\Sigma", ["sigmaGD1", "sigmaGD2"]),
                 (r"\Sigma^{(1)}", r"$\displaystyle g^2\sum_p\biggl[\frac{1+n_{\rm B}(\Omega_{k-p})-n_{\rm F}(\xi_p)}{i\omega-\Omega_{k-p}-\xi_p}+\frac{n_{\rm B}(\Omega_{k-p})+n_{\rm F}(\xi_p)}{i\omega+\Omega_{k-p}-\xi_p}\biggr]$")], 9.2)
rows("spin_channels", [(r"\Gamma_{\rm d}", ["density1", "density2"]), (r"\Gamma_{\rm m}", ["magnetic1", "magnetic2"])], 6.6)
rows("fluctuations", [(r"\chi_{\rm density}", ["densityResponse"]), (r"\chi_{\rm spin}", ["spinResponse"])], 8.4)
rows("pairing", [(r"\Phi", ["phiN1", "phiN2"]), (r"\Delta", ["gap1", "gap2"]), (r"\Gamma_{\rm pp}", ["pairing1", "pairing2"])], 10.4)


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
