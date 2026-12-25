"""The figures of the page of FunctionalDiagrams:  python3 make_figures.py
The diagrams are computed by data/diagrams.wl, data/channels.wl and data/kernels.wl, and written as TikZ in the files .json of the same names; here they are set side by side, in one ink.
The numbers of the maps are in data/plasmon.json, written by data/plasmon.wl, and in data/phonons.json and data/pairing.json, written by data/kernels.wl, as in the complete inputs of the page. data/conserving.json has those of the guide "From diagrams to numbers" of FunctionalDiagrams, computed by its code for more values
of U; its figure goes in the repository of that package, a folder next to that of this one."""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from typeset import drawing, picture  # noqa: E402

SUMS = {name: terms for file in ("diagrams", "channels", "kernels") for name, terms in json.loads((HERE / "data" / (file + ".json")).read_text(encoding="utf-8")).items()}
preamble = lambda gap=0.95: (                                                                            # `gap`: the space between two diagrams, in em
            r"\usepackage{array}\newcommand{\diagramgap}{\hskip " + str(gap) + r"em\relax}"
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


def rows(name, lines, width, after="", more=False, gap=0.95):
    """One row for each quantity: its symbol, and its sum of diagrams in a column `width` centimetres wide, followed by dots if there is more. A row can also be LaTeX between dollars."""
    dots = r"\diagramgap $+\;\cdots$" if more else ""
    row = lambda symbol, what: r"$%s=$ & %s" % (symbol, what if isinstance(what, str) else sum_of(what) + dots + r"\rule[-17pt]{0pt}{17pt}")          # the strut and the space after the row keep the next one away from the last line, however deep its diagrams are
    drawing(name, r"\small\begin{tabular}{@{}r@{\hskip 5pt}P{%scm}@{}}" % width + r"\\\noalign{\vskip 8pt}".join(row(*line) for line in lines) + r"\end{tabular}" + after,
            HERE / "figures", preamble=preamble(gap))


rows("functional", [(r"\Phi^{(3)}", ["phi3"]), (r"\Sigma^{(3)}", ["sigma3"]), (r"\Gamma^{0\,(3)}", ["gamma3"])], 14.8, gap=0.6)
rows("functional_narrow", [(r"\Phi^{(3)}", ["phi3"]), (r"\Sigma^{(3)}", ["sigma3"]), (r"\Gamma^{0\,(3)}", ["gamma3"])], 7.0, gap=0.5)          # for a phone
rows("screened", [(r"\Phi[G,W]", ["phiGW1", "phiGW2", "phiGW3"]), (r"\Sigma", ["sigmaGW1", "sigmaGW2", "sigmaGW3"]), ("P", ["pGW1", "pGW2", "pGW3"])], 10.5)
rows("screened_narrow", [(r"\Phi", ["phiGW1", "phiGW2", "phiGW3"]), (r"\Sigma", ["sigmaGW1", "sigmaGW2", "sigmaGW3"]), ("P", ["pGW1", "pGW2", "pGW3"])], 7.0, gap=0.5)
rows("bethe_salpeter", [(r"\Sigma", ["sigmaBSE"]), (r"\Gamma^0", ["kernelBSE"]), (r"\Gamma^0", r"$\displaystyle V-W-G\,\frac{\delta W}{\delta G}$")], 8.6)
rows("spin_channels", [(r"\Gamma_{\rm d}", ["density1", "density2"]), (r"\Gamma_{\rm m}", ["magnetic1", "magnetic2"]),
                       (r"\Gamma_{\rm m}(Q,i\Omega)", r"$\displaystyle -U+U^2\sum_p\frac{1-n_p-n_{Q-p}}{\xi_p+\xi_{Q-p}-i\Omega}$")], 6.6)
rows("channels", [(r"R_{\rm ph}", ["ph"]), (r"R_{\overline{\rm ph}}", ["phbar"]), (r"R_{\rm pp}", ["pp"]), (r"\Gamma_{\rm irr}", ["irreducible"]), (r"\Gamma_{\rm irr}^{(4)}", ["fourth"])], 7.6)
rows("disorder", [(r"\Gamma_{\rm D}", ["diffuson2", "diffuson3"]), (r"\Gamma_{\rm C}", ["cooperon2", "cooperon3"])], 8.2, more=True)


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
            + r"\node[above] at (%s,%s) {$\displaystyle P=2\sum_{\mathbf p}\frac{n_{\mathbf p}-n_{\mathbf p+\mathbf q}}{i\nu+\xi_{\mathbf p}-\xi_{\mathbf p+\mathbf q}}\qquad\quad -\,{\rm Im}\,\frac1{\varepsilon},\quad \varepsilon=1-v_q\,P$};"
            % (wide / 2, high + 0.12) + r"\end{tikzpicture}", HERE / "figures", graphics=HERE / "data")


plasmon()


# ---------- the spectral function of electrons coupled to a phonon: the kink ----------
def phonons():
    data = json.loads((HERE / "data" / "phonons.json").read_text())
    values, (low, high), (left, right) = np.array(data["map"]), data["energy"], data["xi"]
    for tone, scale in SCALE.items():
        Image.fromarray(coloured(values, 3, scale)[::-1]).save(HERE / "data" / ("phonons_%s.png" % tone), optimize=True)
    wide, tall = 6.6, 6.0                                          # centimetres: the same scale on the two axes
    x, y = (lambda e: wide * (e - left) / (right - left)), (lambda w: tall * (w - low) / (high - low))
    faint = {"dark": "white, opacity=0.4", "light": "black, opacity=0.4"}
    ticks = "".join(r"\draw[dim] (0,%.3f) -- (-0.1,%.3f); \node[left] at (-0.12,%.3f) {$%d$};" % (y(k), y(k), y(k), k) for k in range(-4, 2))
    ticks += "".join(r"\draw[dim] (%.3f,0) -- (%.3f,-0.1); \node[below] at (%.3f,-0.12) {$%d$};" % (x(k), x(k), x(k), k) for k in range(-4, 2))
    picture("phonons", lambda tone: r"\begin{tikzpicture}[line width=0.5pt]"
            + r"\node[anchor=south west, inner sep=0pt] at (0,0) {\includegraphics[width=%scm, height=%scm]{phonons_%s.png}};" % (wide, tall, tone)
            + r"\draw[%s, line width=0.5pt, dash pattern=on 3pt off 2.4pt] (0,0) -- (%.3f,%.3f); \draw[%s, line width=0.5pt] (0,%.3f) -- (%s,%.3f);" % (faint[tone], x(1), y(1), faint[tone], y(-1), wide, y(-1))
            + ticks + r"\draw[dim] (0,0) rectangle (%s,%s);" % (wide, tall)
            + r"\node[rotate=90] at (-0.8,%s) {$\omega/\Omega$}; \node at (%s,-0.85) {$\xi/\Omega$};" % (tall / 2, wide / 2)
            + r"\node[anchor=east] at (%.3f,%.3f) {\small kink}; \node[rotate=%.1f, anchor=south] at (%.3f,%.3f) {\small bare band};"
            % (x(-1.75), y(-0.72), np.degrees(np.arctan2(y(1) - y(0), x(1) - x(0))), x(-3.05), y(-2.92))
            + r"\node[above] at (%s,%s) {%s};" % (wide / 2, tall + 0.15, r"$\Sigma=$\,%s\quad$\displaystyle =g^2\sum_p\biggl[\frac{1+n_{\rm B}-n_{\rm F}}{i\omega-\Omega-\xi_p}+\frac{n_{\rm B}+n_{\rm F}}{i\omega+\Omega-\xi_p}\biggr]$" % sum_of(["migdal"]))
            + r"\end{tikzpicture}", HERE / "figures", graphics=HERE / "data")


# ---------- the pairing vertex, and the gap on the Fermi surface of the square lattice ----------
def pairing(name="pairing", formulas=r"anchor=north west, inner sep=0pt] at (-8.5,4.4)"):
    """The diagrams of the kernel and the gap on the Fermi surface: side by side, or the diagrams above for a phone."""
    data = json.loads((HERE / "data" / "pairing.json").read_text())
    side = 4.3                                                     # centimetres: the Brillouin zone, from -pi to pi
    at = lambda k: side * (k + 1) / 2
    def shade(tone, g):
        """Two colours for the two signs, the ground of the page at zero."""
        ground = np.array((255, 255, 255) if tone == "light" else (6, 22, 31), float); full = np.array(((24, 88, 126), (196, 92, 40)) if tone == "light" else ((143, 220, 240), (255, 168, 112)), float)[int(g < 0)]
        return "%d,%d,%d" % tuple((ground + (full - ground) * min(1, abs(g)) ** 0.8).round())
    dots = lambda tone: "".join(r"\definecolor{g%d}{RGB}{%s}\fill[g%d] (%.3f,%.3f) circle (0.085);" % (k, shade(tone, g), k, at(x), at(y)) for k, ((x, y), g) in enumerate(zip(data["surface"], data["gap"])))
    ticks = "".join(r"\node[below] at (%.3f,-0.05) {\small $%s$}; \node[left] at (-0.02,%.3f) {\small $%s$};" % (at(k), l, at(k), l) for k, l in ((-1, r"-\pi"), (0, "0"), (1, r"\pi")))
    picture(name, lambda tone: r"\begin{tikzpicture}[line width=0.5pt]"
            + r"\node[%s {\begin{tabular}{@{}r@{\hskip 5pt}P{6.2cm}@{}} $\Gamma_{\rm pp}=$ & %s\\\noalign{\vskip 16pt} $\Gamma_{\rm pp}=$ & $U+U^2\,\chi_0(k+k^{\prime})$ \end{tabular}};" % (formulas, sum_of(["opposite"]))
            + r"\draw[dim, line width=0.3pt] (0,0) -- (%s,%s) (0,%s) -- (%s,0);" % (side, side, side, side) + dots(tone) + r"\draw[dim] (0,0) rectangle (%s,%s);" % (side, side) + ticks
            + r"\node at (%s,-0.75) {$k_x$}; \node at (-0.72,%s) {$k_y$}; \node[above] at (%s,%s) {$\Delta(\mathbf k)$};" % (side * 0.75, side * 0.75, side / 2, side)
            + "".join(r"\node at (%.3f,%.3f) {$%s$};" % (at(x), at(y), s) for x, y, s in ((0.72, 0.0, "+"), (-0.72, 0.0, "+"), (0.0, 0.72, "-"), (0.0, -0.72, "-")))
            + r"\end{tikzpicture}", HERE / "figures", graphics=HERE / "data", preamble=preamble())


# ---------- the double occupancy of the Hubbard ring in two conserving approximations, and exact: the figure of a guide, on a white card ----------
def conserving():
    data = json.loads((HERE / "data" / "conserving.json").read_text()); wide, high, top = 9.6, 5.6, 0.27
    at = lambda u, d: (wide * u / 8, high * d / top)
    curve = lambda key, style, mark: r"\draw[%s, line width=0.9pt] %s;" % (style, " -- ".join("(%.3f,%.3f)" % at(*q) for q in zip(data["U"], data[key]))) + "".join(
        r"\fill[%s] (%.3f,%.3f) circle (0.06);" % (mark, *at(*q)) for q in zip(data["U"], data[key]))
    ticks = "".join(r"\draw[dim] (%.3f,0) -- +(0,-0.1); \node[below] at (%.3f,-0.12) {$%d$};" % (at(u, 0)[0], at(u, 0)[0], u) for u in (0, 2, 4, 6, 8))
    ticks += "".join(r"\draw[dim] (0,%.3f) -- +(-0.1,0); \node[left] at (-0.12,%.3f) {$%s$};" % (at(0, d)[1], at(0, d)[1], d) for d in (0, 0.1, 0.2))
    names = "".join(r"\node[%s, anchor=%s] at (%.3f,%.3f) {%s};" % (colour, anchor, *at(u, d), words) for colour, anchor, u, d, words in (
        ("pink", "south west", 4.6, 0.148, r"$\Phi$ to order $U^2$"), ("hot", "north west", 4.9, 0.098, r"$\Phi$ to order $U^4$"), ("ink", "north east", 4.1, 0.082, "exact")))
    picture("conserving", r"\begin{tikzpicture}[line join=round]" + curve("second", "pink", "pink") + curve("fourth", "hot", "hot") + curve("exact", "ink", "ink")
            + r"\draw[dim, line width=0.5pt] (0,0) rectangle (%s,%s);" % (wide, high) + ticks + names
            + r"\node at (%s,-0.95) {$U/t$}; \node[rotate=90] at (-1.2,%s) {$\langle n_\uparrow n_\downarrow\rangle$};\end{tikzpicture}" % (wide / 2, high / 2), HERE / "figures")
    guide = HERE.parents[4] / "FunctionalDiagrams/Documentation/guides/images"
    svg = (HERE / "figures/light/conserving.svg").read_text(encoding="utf-8")
    x, y, w, h = (float(v) for v in re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg).groups()); m = 6
    card = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="%.3f %.3f %.3f %.3f"><rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" fill="#ffffff"/>' % (
        round(1.9 * (w + 2 * m)), round(1.9 * (h + 2 * m)), x - m, y - m, w + 2 * m, h + 2 * m, x - m, y - m, w + 2 * m, h + 2 * m)
    if guide.is_dir():
        (guide / "conserving.svg").write_text(card + svg[svg.index(">", svg.index("<svg")) + 1:], encoding="utf-8")


phonons()
pairing()
conserving()
pairing("pairing_narrow", r"anchor=south west, inner sep=0pt] at (-1.7,5.3)")
