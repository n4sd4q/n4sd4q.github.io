"""The formulas of the documentation pages, set by LaTeX in the letters of the text and drawn in SVG.

    formulas = Formulas(file)                the formulas set in an earlier run are read from a file
    formulas.add(latex, "line")              what stands for a formula while a page is written: "line" in a line of text, "display" by itself,
                                             "diagram" a term of a sum of Feynman diagrams, in a line but at its full size
    formulas.fill(page)                      the page with the drawings in their places, after the letters that they use
    formulas.save()                          keeps the formulas of the pages written now, and forgets the others

A page draws every letter once, and its formulas refer to it: with the letters inside each formula a page would be five times as large.
The formulas have the colour of the text, and in a line they stand on its baseline."""
import hashlib
import html
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from typeset import PREAMBLE, one_ink, short, short_path

# what the formulas may use besides amsmath: \lt and \gt are the names of < and > in MathJax, on GitHub; the others are in the output of the packages
MACROS = (r"\usepackage{slashed}\def\lt{<}\def\gt{>}\providecommand{\phbar}{\overline{\mathrm{ph}}}\providecommand{\ph}{\mathrm{ph}}\providecommand{\pp}{\mathrm{pp}}")
EM = {"line": 0.1, "display": 0.108, "diagram": 0.098}      # em for a point: 10 points of LaTeX are the letters of the text, a displayed formula is a little larger
COLUMN = 365                                                 # points: the width of the column of the text (docs.css), where a displayed formula begins a new line
# the widest of the lines of a formula that was broken: a line that TeX could not break is longer than the column, and must not be cut
WIDEST = r"""\newdimen\widest\newdimen\pagewide
\def\measure{\setbox1=\lastbox\ifvoid1\else\setbox2=\hbox{\unhcopy1}\ifdim\wd2>\widest\global\widest=\wd2\fi\unskip\unpenalty\measure\fi}
\def\broken#1{\hsize=\column\raggedright\noindent\hangindent=1.5em\lineskip=6pt\lineskiplimit=6pt #1\par}
"""
LETTER = re.compile(r'<g id="(glyph-\d+-\d+)">\s*(?:<path d="([^"]*)"/>)?\s*</g>\s*')


class Formulas:
    def __init__(self, file):
        self.file = Path(file)
        kept = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else {}
        self.letters, self.drawn = kept.get("letters", {}), kept.get("drawn", {})       # {name: outline}, {name of a formula: its SVG}
        self.wanted, self.used = {}, set()

    def add(self, latex, kind):
        key = "m" + hashlib.sha1((kind + latex).encode()).hexdigest()[:9]
        self.used.add(key)
        if key not in self.drawn:
            self.wanted[key] = (latex, kind)
        return "\0%s\0" % key

    def fill(self, page):
        if self.wanted:
            self.typeset()
        shown = {}

        def put(m):
            """A drawing with names inside (a clip) that comes back in the same page has other names there."""
            key, svg = m.group(1), self.drawn[m.group(1)]
            shown[key] = shown.get(key, 0) + 1
            return svg.replace(key + "-", "%s-%d-" % (key, shown[key])) if shown[key] > 1 else svg
        page = re.sub("\0(m[0-9a-f]{9})\0", put, page)
        names = dict.fromkeys(re.findall(r'<use href="#(g-[0-9a-f]+)"', page))
        letters = "".join('<path id="%s" d="%s"/>' % (name, self.letters[name]) for name in names)
        return ('<svg class="letters" aria-hidden="true"><defs>%s</defs></svg>\n' % letters if letters else "") + page

    def typeset(self):
        """One run of LaTeX, with a page of the right size for each formula; its height and depth are written in the log."""
        keys, boxes = list(self.wanted), []
        for k, key in enumerate(keys):
            latex, kind = self.wanted[key]
            formula = "$%s %s$" % (r"\textstyle" if kind == "line" else r"\displaystyle", latex)
            box = r"\setbox0=\hbox{%s}\pagewide=\wd0" % formula
            if kind == "display":                                       # longer than the column: broken where TeX breaks a formula in a paragraph
                box += (r"\ifdim\wd0>\column\widest=0pt\setbox4=\vbox{\broken{%s}\measure}\setbox0=\hbox{\vtop{\broken{%s}}}\pagewide=\column"
                        r"\advance\widest by 1.5em\ifdim\widest>\pagewide\pagewide=\widest\fi\fi") % (formula, formula)
            boxes.append(box + r"\pdfpagewidth=\dimexpr\pagewide+2pt\relax\pdfpageheight=\dimexpr\ht0+\dp0+2pt\relax\immediate\write16{DIM %d \the\pagewide x\the\ht0 x\the\dp0}"
                         r"\shipout\vbox{\kern1pt\hbox{\kern1pt\box0\kern1pt}\kern1pt}" % k)
        with tempfile.TemporaryDirectory() as work:
            preamble = PREAMBLE.replace(r"\documentclass[border=3pt]{standalone}", r"\documentclass{article}")
            Path(work, "f.tex").write_text(preamble + MACROS + WIDEST + r"\newdimen\column\column=%dpt\hoffset=-1in\voffset=-1in\topskip=0pt\begin{document}" % COLUMN
                                           + "\n".join(boxes) + "\n\\end{document}\n", encoding="utf-8")
            run = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "f.tex"], cwd=work, capture_output=True, text=True, errors="replace")
            if run.returncode:
                raise SystemExit("formulas.py: LaTeX stopped on a formula:\n" + run.stdout[-900:])
            sizes = {int(m.group(1)): [float(x) for x in m.groups()[1:]] for m in re.finditer(r"DIM (\d+) ([\d.]+)ptx([\d.]+)ptx([\d.]+)pt", run.stdout)}

            def drawing(k):
                name = "%d.svg" % k
                subprocess.run(["pdftocairo", "-svg", "-noshrink", "-nocenter", "-f", str(k + 1), "-l", str(k + 1), "f.pdf", name], cwd=work, check=True)
                return Path(work, name).read_text(encoding="utf-8")
            with ThreadPoolExecutor(4) as pool:
                for k, svg in enumerate(pool.map(drawing, range(len(keys)))):
                    self.drawn[keys[k]] = self.compact(svg, keys[k], *self.wanted[keys[k]], *sizes[k])
        self.wanted = {}

    def compact(self, svg, key, latex, kind, width, height, depth):
        """The drawing of a formula, its letters taken out and kept once for all."""
        names = {}
        for name, outline in LETTER.findall(svg):
            outline = short_path(outline)
            names[name] = "g-" + hashlib.sha1(outline.encode()).hexdigest()[:8]
            self.letters[names[name]] = outline
        body = LETTER.sub("", one_ink(re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)))
        body = re.sub(r'<use xlink:href="#(glyph-\d+-\d+)" x="([^"]*)" y="([^"]*)"/>', lambda m: '<use href="#%s" x="%s" y="%s"/>' % (names[m.group(1)], short(m.group(2)), short(m.group(3))), body)
        body = re.sub(r"<defs>\s*(<g>\s*</g>\s*)*</defs>", "", body)
        body = re.sub(r'<g fill="currentColor" fill-opacity="1">\s*((?:<use [^>]*/>\s*)*)</g>', r"\1", body)          # the ink is that of the whole drawing (.f in docs.css)
        body = re.sub(r' (?:fill-opacity="1"|stroke-opacity="1"|stroke-linecap="butt"|stroke-linejoin="miter"|fill-rule="nonzero"|fill="currentColor")', "", body)
        body = re.sub(r' d="([^"]*)"', lambda m: ' d="%s"' % short_path(m.group(1)), body)
        body = re.sub(r'(\bid="|href="#|url\(#)(?!g-)', lambda m: m.group(1) + key + "-", body)                       # a clip, a shading: not the same in two drawings
        em = EM[kind]
        if kind == "display":                                           # a formula a little wider than its place becomes smaller (.wide in docs.css), a much wider one scrolls
            style = "--width:%.3fem" % ((width + 2) * em)
        else:
            style = "width:%.3fem;height:%.3fem;vertical-align:%.3fem;margin:0 %.2fem" % ((width + 2) * em, (height + depth + 2) * em, -(depth + 1) * em, -em)
        says = "Feynman diagram" if kind == "diagram" else latex if len(latex) < 400 else "formula"
        box = " ".join(short(x) for x in re.search(r'viewBox="([^"]*)"', svg).group(1).split())
        return '<svg class="%s" role="img" aria-label="%s" style="%s" viewBox="%s">%s</svg>' % ("f wide" if kind == "display" else "f", html.escape(says, quote=True), style, box, re.sub(r">\s+<", "><", body).strip())

    def save(self):
        drawn = {key: self.drawn[key] for key in sorted(self.used)}
        letters = sorted(set(re.findall(r'"#(g-[0-9a-f]+)"', "".join(drawn.values()))))
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps({"letters": {name: self.letters[name] for name in letters}, "drawn": drawn}, indent=0), encoding="utf-8")
