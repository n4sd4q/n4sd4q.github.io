"""Formulas and pictures for the pages, set by LaTeX in the letters of the text (TeX Gyre Pagella) and turned into SVG.

    formula(r"C_{ik}=\\sum_jA_{ij}\\,B_{jk}", folder)     a formula in one ink: on a page it takes the colour of the text around it
    picture("network", tikz, folder)                    a TikZ picture, set twice: folder/dark/network.svg and folder/light/network.svg

Inside a picture the colours have names that change with the ground: ink (lines and letters), paper (the ground), dim (secondary lines),
hot and pink (what has to stand out), and seven colours for the indices of a network, ixa ... ixi. Everything else is ordinary TikZ.
A formula can use the commands that a package defines in macros.tex, beside its content: a cluster, a Feynman diagram inside a line.
Needs pdflatex and pdftocairo."""
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

PREAMBLE = r"""\documentclass[border=3pt]{standalone}
\usepackage[T1]{fontenc}\usepackage[sc]{mathpazo}\usepackage[scale=0.86]{sourcecodepro}
\usepackage{amsmath,amssymb,bm,graphicx,tikz,xcolor}\usetikzlibrary{decorations.pathmorphing, arrows.meta}
\newcommand{\spin}[2]{\mathbf S_{#1}\!\cdot\mathbf S_{#2}}
"""

# the same names, two sets of values: bright colours on a dark page, deep ones on a white page
COLOURS = {
    "dark": dict(ink="F2EDED", paper="010101", dim="8D8484", hot="FFB066", pink="FF9ED2",
                 ixa="FF9385", ixb="CFA6EA", ixc="92D497", ixd="B3C1C9", ixi="FFC46B", ixs="F0B765", ixt="74D2C4", ixv="F590B8", ixw="86BDF2"),
    "light": dict(ink="1C1C1E", paper="FFFFFF", dim="716A6A", hot="C2560C", pink="A3219A",
                  ixa="C0392B", ixb="7B3FA0", ixc="2E7D32", ixd="455A64", ixi="B26A00", ixs="A35A00", ixt="00796B", ixv="AD1457", ixw="1F6FB2"),
}


def svg_from_latex(body, preamble="", graphics=None, runs=1):
    """The SVG text of a piece of LaTeX. `graphics` is the folder where the pictures that it includes are; a second run is for what LaTeX finds in the first."""
    with tempfile.TemporaryDirectory() as work:
        paths = r"\graphicspath{{%s/}}" % graphics if graphics else ""
        Path(work, "x.tex").write_text(PREAMBLE + preamble + paths + "\\begin{document}" + body + "\\end{document}\n", encoding="utf-8")
        for _ in range(runs):
            run = subprocess.run(["pdflatex", "-interaction=nonstopmode", "x.tex"], cwd=work, capture_output=True, text=True, errors="replace")
        errors = re.findall(r"^! .*", run.stdout, re.M)
        if errors:
            raise SystemExit("typeset.py: %s\nin: %s" % (errors[0], body[:200]))
        subprocess.run(["pdftocairo", "-svg", "-noshrink", "-nocenter", "x.pdf", "x.svg"], cwd=work, check=True)       # without them it moves the ink
        text = Path(work, "x.svg").read_text(encoding="utf-8")
    text = text[text.index("<svg"):].strip()
    text = re.sub(r'(<svg[^>]*?) width="[^"]*" height="[^"]*"', r"\1", text, count=1)          # the page decides the size
    return text.replace("<image ", '<image style="image-rendering:pixelated" ')                # a map shows its cells


def own_names(svg, prefix):
    """The names inside an SVG (its letters are symbols that are used again) must not meet those of another one on the same page."""
    return re.sub(r'(\bid="|href="#|url\(#)', lambda m: m.group(1) + prefix + "-", svg)


def one_ink(svg):
    """Black becomes the colour of the text around the picture."""
    return re.sub(r'"rgb\(0%, 0%, 0%\)"', '"currentColor"', svg)


def short(number):
    text = ("%.2f" % float(number)).rstrip("0").rstrip(".")
    return "0" if text in ("0", "-0") else re.sub(r"^(-?)0\.", r"\1.", text)


def short_path(d):
    """The same outline in fewer characters: two decimals, a hundredth of a point, and no space where a letter or a sign separates two numbers."""
    out = ""
    for token in d.split():
        if not token.isalpha():
            token = short(token)
            if out and out[-1].isdigit() and token[0] != "-":
                out += " "
        out += token
    return out


def lighter(svg):
    """The same drawing in a third of the characters: coordinates to a hundredth of a point, and without what SVG does by itself. A drawing that enlarges its parts stays as it is."""
    scales = [abs(float(x)) for m in re.findall(r'transform="(?:matrix|scale)\(([^)]*)\)"', svg) for x in m.replace(",", " ").split()[:4]]
    if max(scales, default=1) > 1.001:
        return svg
    svg = re.sub(r' d="([^"]*)"', lambda m: ' d="%s"' % short_path(re.sub(r"Z M [-\d.]+ [-\d.]+\s*$", "Z", m.group(1))), svg)
    return re.sub(r' (?:fill-opacity="1"|stroke-opacity="1"|stroke-linecap="butt"|stroke-linejoin="miter"|fill-rule="nonzero")', "", svg)


def macros(latex, folder):
    """The commands of the package, macros.tex beside its content, when a formula uses one of them."""
    path = Path(folder).parent / "macros.tex"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    return text if any(command in latex for command in re.findall(r"\\newcommand\{(\\\w+)\}", text)) else ""


def formula(latex, folder):
    """The file of a formula, typeset only the first time; its name depends on the LaTeX, so that a change makes a new file."""
    own = macros(latex, folder)
    name = "f" + hashlib.sha1((latex + own).encode()).hexdigest()[:9]
    path = Path(folder, "formulas", name + ".svg")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(own_names(one_ink(svg_from_latex(r"$\displaystyle " + latex + "$", own)), name), encoding="utf-8")
    return path


def picture(name, tikz, folder, graphics=None, preamble=""):
    """A picture for the dark pages and one for the light ones. `tikz` is a text, or a function that gives the text for "dark" and for "light"."""
    for tone, colours in COLOURS.items():
        names = "".join(r"\definecolor{%s}{HTML}{%s}" % c for c in colours.items())
        svg = svg_from_latex(r"\color{ink}" + (tikz(tone) if callable(tikz) else tikz), preamble + names, graphics)
        path = Path(folder, tone, name + ".svg")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(own_names(svg, name), encoding="utf-8")


def drawing(name, latex, folder, preamble=""):
    """A drawing in one ink, for instance Feynman diagrams: a single file for every page."""
    path = Path(folder, name + ".svg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(own_names(one_ink(svg_from_latex(latex, preamble)), name), encoding="utf-8")
