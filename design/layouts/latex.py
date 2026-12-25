"""A manual written in LaTeX, turned into the pages of a site: the same source gives the PDF and the pages.

    document = Document(file, formulas, whole=False, leave=[titles of sections], functions=names)
    for page in document.pages: page.number, page.title, page.file, page.html, page.headings, page.entries, page.texts

It reads the part of LaTeX that the manuals of the packages use, no more: a command that it does not know stops the program, so that a page never shows half of
one. The commands of the manuals themselves are

    \\fnentry{Name, Name}{text}, \\fncont{text}      the entry of a function, and the rest of its text after an example
    \\begin{function}{Name} \\syntax{...} ...         the same with the ways to call it; its text follows
    \\example{x}                                     examples/x.wl, code, with what it gave: x.tex a formula, x.txt a text, x.pdf a picture
    \\excode{x}, \\exformula{x}, \\extext{x}, \\expictures{x}, \\exboth{x}, \\extypeset{x}      the code, or one of its outputs; x_pictures.tex are diagrams in TikZ
    \\fn, \\pkg, \\opt, \\fnref                         code in a line

With `whole` the manual is one page, otherwise each section has its own. The numbers of the sections are those of the PDF."""
import hashlib
import html
import re
import subprocess
import unicodedata
from pathlib import Path
from types import SimpleNamespace

from markdown import Page, anchor
from typeset import one_ink, own_names, svg_from_latex

# ---------- the characters ----------
# commands that are a character: in the text and in code; a few are nothing at all on a page
CHARACTERS = {"dots": "…", "textperiodcentered": "·", "textbackslash": "\\", "textasciigrave": "`", "{": "{", "}": "}", "$": "$", "_": "_", "&": "&", "#": "#", "%": "%",
              "^": "^", " ": " ", "\n": " ", ",": "\u202f", "LaTeX": "LaTeX", "textcopyright": "©", "enspace": " ", "quad": " ", "o": "ø", "l": "ł"}
SILENT = {"small", "footnotesize", "scriptsize", "noindent", "centering", "raggedright", "nobreak", "par", "smallskip", "medskip", "clearpage", "begingroup", "endgroup", "appendix"}
ACCENTS = {"'": "\u0301", '"': "\u0308", "`": "\u0300", "^": "\u0302", "~": "\u0303"}
CODE = {"texttt", "pkg", "fn", "fnref"}
COMMAND = re.compile(r"\\([a-zA-Z]+)[ \t\n]*|\\(.)", re.S)

# what begins a block, that is ends the paragraph before it; a formula in the line is passed over whole
FORMULA = r"(?<!\\)\$(?:[^$\\]|\\.)+\$"
BLOCK = re.compile(FORMULA + r"|\\begin\{(\w+)\*?\}|\\(subsection|paragraph|example|excode|exformula|exboth|expictures|extext|extypeset|fnentry|fncont|keepfor|keeplines|needspace|vspace|label)"
                   r"(?![a-zA-Z])|(\\\[)|" "\2" r"(\d+)" "\2" r"|(\n[ \t]*\n)")


def argument(text, k):
    """The argument that begins at text[k], perhaps after some space: (what is between the braces, where it ends)."""
    while text[k].isspace():
        k += 1
    if text[k] != "{":
        return text[k], k + 1
    depth = 0
    for m in re.compile(r"\\.|[{}]", re.S).finditer(text, k):
        depth += {"{": 1, "}": -1}.get(m.group(0), 0)
        if depth == 0:
            return text[k + 1:m.start()], m.end()
    raise SystemExit("latex.py: a brace is not closed: " + text[k:k + 80])


def arguments(text, k, n):
    out = []
    for _ in range(n):
        one, k = argument(text, k)
        out.append(one)
    return out, k


def option(text, k):
    """What is between the square brackets at text[k], if there are any, and where they end."""
    m = re.compile(r"\[([^\]]*)\]").match(text, k)
    return (m.group(1), m.end()) if m else (None, k)


def environment(text, name, k):
    """The body of the environment that has just begun, ended by its own \\end: (body, where it ends)."""
    depth = 1
    for m in re.compile(r"\\(begin|end)\{%s\*?\}" % name).finditer(text, k):
        depth += 1 if m.group(1) == "begin" else -1
        if depth == 0:
            return text[k:m.start()], m.end()
    raise SystemExit("latex.py: %s is not closed: %s" % (name, text[k:k + 80]))


def pieces(text, separator):
    """The text cut at a separator, but not inside braces or environments."""
    out, depth, begin = [], 0, 0
    for m in re.compile(r"\\begin\{\w+\*?\}|\\end\{\w+\*?\}|%s|\\.|[{}]" % separator, re.S).finditer(text):
        found = m.group(0)
        if depth == 0 and re.fullmatch(separator, found):
            out.append(text[begin:m.start()])
            begin = m.end()
        elif found.startswith("\\begin") or found == "{":
            depth += 1
        elif found.startswith("\\end") or found == "}":
            depth -= 1
    return out + [text[begin:]]


class Document:
    def __init__(self, file, formulas, whole=False, leave=(), functions=(), kept=None):
        """`functions`: the names of the functions of the package; `kept`: a folder where the pictures that take long to make are kept."""
        self.folder, self.formulas, self.functions, self.kept = Path(file).parent, formulas, set(functions), kept
        self.raw, self.pictures = [], {}                              # code, set aside while the text is read; {name: the file of a picture}
        text = self.source(Path(file)).split(r"\begin{document}", 1)[1].split(r"\end{document}")[0]
        self.whole, self.unknown = whole, set()
        self.cited = [key for key in re.findall(r"\\bibitem\{(\w+)\}", text)]
        self.references = dict(zip(self.cited, (" ".join(t.split()) for t in re.split(r"\\bibitem\{\w+\}", text.split(r"\end{thebibliography}")[0])[1:])))
        self.pages, self.labels, self.address = [], {}, {}            # {label: (address, number, title)}, {function: address}
        self.divide(text, leave)
        for page in self.pages:
            self.write(page)
        self.find_the_rest()
        if self.unknown:
            raise SystemExit("latex.py: %s: commands that it does not know: %s" % (file, ", ".join(sorted(self.unknown))))

    def source(self, file):
        """The text of a file: its code set aside, its comments removed, the files that it includes in their places."""
        def aside(kind, body):
            self.raw.append((kind, body))
            return "\2%d\2" % (len(self.raw) - 1) if kind != "verb" else "\3%d\3" % (len(self.raw) - 1)
        text = file.read_text(encoding="utf-8")
        text = re.sub(r"\\begin\{code\}\n?(.*?)\\end\{code\}", lambda m: aside("code", m.group(1)), text, flags=re.S)
        text = re.sub(r"\\begin\{tcblisting\}(\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})\n?(.*?)\\end\{tcblisting\}", lambda m: aside("shell" if "plainoutput" in m.group(1) else "code", m.group(2)), text, flags=re.S)
        text = re.sub(r"\\verb\|([^|]*)\|", lambda m: aside("verb", m.group(1)), text)
        text = re.sub(r"(?<!\\)%[^\n]*\n[ \t]*", "", text).replace(r"\renewcommand{\section}[2]{}", "")       # (the bibliography without its own title)
        body = text.find(r"\begin{document}") + 1
        return text[:body] + re.sub(r"\\input\{([^}]*)\}|\\input\s+(\S+)", lambda m: self.source(self.folder / (m.group(1) if m.group(1).endswith(".tex") else m.group(1) + ".tex")), text[body:])

    # ---------- the pages ----------
    def divide(self, text, leave):
        """The sections as pages, and where every label and every entry of a function is, before the text is read: a page may refer to a later one."""
        found = list(re.finditer(r"\\(section|appendix)(?![a-zA-Z])(\*?)", text))
        number, letters, sections = 0, False, []
        for m, following in zip(found, found[1:] + [None]):
            if m.group(1) == "appendix":
                number, letters = 0, True
                continue
            title, k = argument(text, m.end())
            body = text[k:following.start() if following else len(text)]
            if not m.group(2):
                number += 1
            if title not in leave:
                sections.append(SimpleNamespace(number="" if m.group(2) else chr(64 + number) if letters else str(number), title=title, body=body, headings=[], entries=[], texts=[]))
        for s in sections:
            label = re.match(r"\s*\\label\{(?:\w+:)?([^}]*)\}", s.body)
            s.plain = self.words(s.title)
            s.anchor = s.plain if s.plain in self.functions else anchor(s.plain)
            s.file = "index.html" if self.whole else (label.group(1) if label else s.anchor) + ".html"
            here = s.file + ("#" + s.anchor if self.whole else "")
            if s.plain in self.functions:
                self.address[s.plain] = here
            place, count = (here, s.number, s.title), 0
            for m in re.finditer(r"\\(subsection|label|begin\{function\}|fnentry)(?![a-zA-Z])", s.body):
                what, _ = argument(s.body, m.end())
                if m.group(1) == "subsection":
                    count += 1
                    place = (s.file + "#" + anchor(self.words(what)), "%s.%d" % (s.number, count), what)
                elif m.group(1) == "label":
                    self.labels[what] = place
                else:
                    for name in self.names(what):
                        self.address.setdefault(name, s.file + "#" + name if name != s.plain else here)
        if self.whole:
            page = SimpleNamespace(number="", title="", plain="", file="index.html", sections=sections, headings=[], entries=[], texts=[])
            self.pages = [page]
        else:
            for s in sections:
                s.sections = [s]
            self.pages = sections

    def write(self, page):
        """The text of a page as HTML, with its headings [(level, words, anchor)], the entries of its functions and the words of each part, for the search."""
        self.page, self.level, out = page, 2 if self.whole else 1, []
        page.under, page.texts = [], [["", ""]]                       # under: [(section, [the functions in it])], for the index on the side
        for s in page.sections:
            self.number, self.count, self.section = s.number, 0, s
            if self.whole:
                out.append(self.heading(2, s.title, s.number, s.anchor))
            out.append(self.blocks(s.body))
        page.html = "\n".join(filter(None, out))

    def heading(self, level, title, number, name):
        self.page.headings.append((level, self.words(title), name))
        self.page.under.append(((number, self.words(title), name), []))
        self.page.texts.append([name, self.words(title)])
        return '<h%d id="%s"><a href="#%s">%s%s</a></h%d>' % (level, name, name, '<span class="number">%s</span>' % number if number else "", self.inline(title), level)

    @staticmethod
    def names(text):
        return [n.strip().replace(r"\$", "$") for n in text.split(",") if re.fullmatch(r"\$?[A-Za-z]\w*", n.strip().replace(r"\$", "$"))]

    def find_the_rest(self):
        """A function without an entry of its own is where the text first shows how to call it, and a variable where it is first named."""
        for name in sorted(self.functions - set(self.address)):
            for page in self.pages:
                m = re.search(r"<code>(?=%s%s)" % (re.escape(name), r"\b" if name[0] == "$" else r"\["), page.html)
                if m:
                    page.html = page.html[:m.start()] + '<code id="%s">' % name + page.html[m.end():]
                    self.address[name] = page.file + "#" + name
                    break

    # ---------- blocks ----------
    def blocks(self, text):
        out, k, begin = [], 0, 0

        def paragraph(end):
            said = self.inline(re.sub(r"\{\\(?:small|footnotesize|scriptsize)\s*$", "", text[begin:end].lstrip("}\n ")).strip()) if end > begin else ""
            if said.strip():
                out.append("<p>%s</p>" % said.strip())
                self.say(said)
        while True:
            m = BLOCK.search(text, k)
            if m and m.group(0)[0] == "$":
                k = m.end()
                continue
            if not m:
                paragraph(len(text))
                return "\n".join(out)
            paragraph(m.start())
            env, command, display, raw, empty = m.groups()
            k = m.end()
            if env:
                body, k = environment(text, env, k)
                out.append(self.environment(env, body))
            elif display:
                end = text.index(r"\]", k)
                out.append('<div class="math">%s</div>' % self.formulas.add(" ".join(text[k:end].split()), "display"))
                k = end + 2
            elif raw:
                kind, body = self.raw[int(raw)]
                out.append(self.code_block(body) if kind == "code" else '<pre class="shell"><code>%s</code></pre>' % html.escape(body.strip("\n"), quote=False))
            elif command:
                _, k = option(text, k)
                values, k = arguments(text, k, 2 if command == "fnentry" else 1)
                out.append(self.command(command, *values))
            begin = k

    def say(self, page):
        """The words of a piece of the page, for the search."""
        self.page.texts[-1][1] += " " + html.unescape(re.sub(r"<[^>]*>", "", re.sub("\0\\w+\0", " ", page)))

    def command(self, name, value, more=None):
        if name == "subsection":
            self.count += 1
            return self.heading(self.level + 1, value, "%s.%d" % (self.number, self.count), anchor(self.words(value)))
        if name == "paragraph":
            self.page.texts.append([anchor(self.words(value)), self.words(value)])
            return '<h3 id="%s"><a href="#%s">%s</a></h3>' % (anchor(self.words(value)), anchor(self.words(value)), self.inline(value))
        if name == "fnentry":
            return "\n".join(filter(None, [self.entry(self.names(value), [self.code(value)]), self.blocks(more)]))
        if name == "fncont":
            return self.blocks(value)
        if name in ("keepfor", "keeplines", "needspace", "vspace", "label"):
            return ""
        parts = [self.code_block(self.example(value, ".wl"))] if name in ("example", "excode") else []
        if name == "example":
            parts += [self.output(value, kind) for kind in ("formula", "text", "picture") if self.file(value, kind).exists()][:1]
        elif name != "excode":
            parts += [self.output(value, kind) for kind in {"exformula": ["formula"], "extext": ["text"], "expictures": ["diagrams"], "exboth": ["formula", "diagrams"], "extypeset": ["typeset"]}[name]]
        return "\n".join(parts)

    def entry(self, names, calls):
        """The head of the entry of a function: its name, or the ways to call it, the name in the ink of the text and the rest lighter."""
        if [self.section.plain] == names:                             # a section about one function: its title is enough
            return ""
        self.page.entries += names
        self.page.texts.append([names[0], ", ".join(names)])
        if not self.page.under:
            self.page.under.append((None, []))
        self.page.under[-1][1].extend(names)

        def line(said):
            for name in names:
                said = re.sub(r"(?<![\w$])%s(?!\w)" % re.escape(name), "<b>%s</b>" % name, said, count=1)
            return '<a href="#%s">%s</a>' % (names[0], said)
        return '<h3 class="call" id="%s">%s%s</h3>' % (names[0], "".join('<span id="%s"></span>' % n for n in names[1:]), "".join(map(line, calls)))

    def environment(self, name, body):
        if name == "itemize":
            items = [self.blocks(item) for item in pieces(body, r"\\item\b")[1:]]
            return "<ul>%s</ul>" % "".join("<li>%s</li>" % (re.sub(r"\A<p>(.*)</p>\Z", r"\1", item, flags=re.S) if item.count("<p>") == 1 else item) for item in items)
        if name == "function":
            function, k = argument(body, 0) if body.lstrip().startswith("{") else (None, 0)
            return self.entry([function], [self.code(call) for call in re.findall(r"\\syntax\{(.*)\}", body[k:])])
        if name == "center":
            return self.blocks(body)
        if name in ("gather", "align"):
            inside = "gathered" if name == "gather" else "aligned"
            return '<div class="math">%s</div>' % self.formulas.add(r"\begin{%s}%s\end{%s}" % (inside, " ".join(body.split()), inside), "display")
        if name == "quote":
            return "<blockquote>%s</blockquote>" % self.blocks(body)
        if name in ("tabular", "tabularx"):
            _, k = argument(body, 0) if name == "tabularx" else ("", 0)
            columns, k = argument(body, k)
            return self.table(columns, body[k:])
        if name == "thebibliography":
            entries = "".join('<li id="%s">%s</li>' % (key, self.inline(said)) for key, said in self.references.items())
            self.say(entries)
            return '<ol class="references">%s</ol>' % entries
        self.unknown.add("\\begin{%s}" % name)
        return ""

    def table(self, columns, body):
        """The rows of a tabular: those before \\midrule are its head; a column in \\ttfamily is code."""
        columns = re.sub(r"@\{(?:[^{}]|\{[^{}]*\})*\}|[pm]\{[^{}]*\}", lambda m: "" if m.group(0)[0] == "@" else "p", columns)
        typewriter = [r"\ttfamily" in before for before, _ in re.findall(r"((?:>\{[^{}]*\})?)([lrcpX])", columns)]
        rows, head = [], 0
        for row in pieces(body, r"\\\\(?:\[[^\]]*\])?"):
            if r"\midrule" in row and not head:
                head = len(rows)
            row = re.sub(r"\\(?:top|mid|bottom)rule\b", "", row).strip()
            if row:
                rows.append(row)

        def cell(text, column, tag):
            wide = re.match(r"\\multicolumn\{(\d+)\}", text)
            if wide:
                _, k = argument(text, wide.end())
                return '<%s colspan="%s">%s</%s>' % (tag, wide.group(1), self.inline(argument(text, k)[0]), tag)
            plain = re.fullmatch(r"\\textrm\{(.*)\}", text, flags=re.S)
            code = text and typewriter[column] and not plain and not text.startswith(r"\pkg")
            return "<%s>%s</%s>" % (tag, "<code>%s</code>" % self.code(text) if code else self.inline(plain.group(1) if plain else text), tag)
        made = ["<tr>%s</tr>" % "".join(cell(c.strip(), j, "th" if i < head else "td") for j, c in enumerate(pieces(row, "&"))) for i, row in enumerate(rows)]
        self.say(" ".join(made).replace("</td>", " "))
        said = "".join(made[:head]) if re.sub(r"<[^>]*>", "", "".join(made[:head])).strip() else ""
        return '<div class="scroll"><table>%s<tbody>%s</tbody></table></div>' % ("<thead>%s</thead>" % said if said else "", "".join(made[head:]))

    # ---------- the examples ----------
    def file(self, name, kind):
        return self.folder / "examples" / (name + {"code": ".wl", "formula": ".tex", "text": ".txt", "picture": ".pdf", "diagrams": "_pictures.tex", "typeset": "_typeset.tex"}[kind])

    def example(self, name, ending):
        return (self.folder / "examples" / (name + ending)).read_text(encoding="utf-8").strip("\n")

    @staticmethod
    def code_block(code):
        return '<div class="code"><pre><code>%s</code></pre><button type="button" data-copy>Copy</button></div>' % Page.plain(code.strip("\n"))

    def output(self, name, kind):
        """What an example gave. A sum of diagrams is cut into its terms, which fill the lines of the page as the words of a text do."""
        file = self.file(name, kind)
        if kind == "formula":
            return '<div class="out">%s</div>' % self.formulas.add(" ".join(file.read_text(encoding="utf-8").split()), "display")
        if kind == "text":
            return '<pre class="out line"><code>%s</code></pre>' % html.escape(file.read_text(encoding="utf-8").strip("\n"), quote=False)
        if kind == "diagrams":
            return '<div class="out diagrams">%s</div>' % " ".join(self.formulas.add(term.strip(), "diagram") for term in file.read_text(encoding="utf-8").split(r"\allowbreak"))
        self.pictures[name] = picture = self.kept / ("%s-%s.svg" % (name, hashlib.sha1(file.read_bytes()).hexdigest()[:8]))
        if not picture.exists():
            picture.parent.mkdir(parents=True, exist_ok=True)
            if kind == "picture":
                subprocess.run(["pdftocairo", "-svg", "-noshrink", "-nocenter", str(file), str(picture)], check=True)
            else:                                                       # contractions drawn by simpler-wick, which finds its places in a second run
                svg = svg_from_latex(r"$\displaystyle %s$" % file.read_text(encoding="utf-8"), r"\usepackage{simpler-wick}", runs=2)
                picture.write_text(own_names(one_ink(svg), name), encoding="utf-8")
        width = float(re.search(r'viewBox="[\d.]+ [\d.]+ ([\d.]+)', picture.read_text(encoding="utf-8")).group(1))
        return '<figure class="out"><img src="pictures/%s.svg" width="%.0f" alt="What the example gives" loading="lazy"></figure>' % (name, width * (1.2 if kind == "picture" else 1.9))

    # ---------- a line ----------
    def words(self, text):
        """A title in plain words."""
        text = re.sub(r"\\texorpdfstring\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}", "", text)
        return html.unescape(re.sub(r"<[^>]*>", "", self.inline(re.sub(r"\$[^$]*\$", "", text)))).strip()

    def formula(self, latex):
        return self.formulas.add(" ".join(latex.split()), "line")

    def link(self, label, before=""):
        """A reference to a section: its number, with the word before it, leads there."""
        if label not in self.labels:
            self.unknown.add("\\ref{%s}" % label)
            return ""
        address, number, title = self.labels[label]
        name, _, part = address.partition("#")
        return '<a href="%s" title="%s">%s%s</a>' % ("#" + part if name == self.page.file and part else address, html.escape(self.words(title), quote=True), before, number)

    def cite(self, keys, more):
        numbers = []
        for key in keys.split(","):
            if key.strip() not in self.references:
                self.unknown.add("\\cite{%s}" % key)
                continue
            said = html.unescape(re.sub(r"<[^>]*>", "", re.sub("\0\\w+\0", "", self.inline(self.references[key.strip()]))))
            numbers.append('<a href="%s#%s" title="%s">%d</a>' % (self.labels["sec:references"][0].partition("#")[0], key.strip(), html.escape(said, quote=True), self.cited.index(key.strip()) + 1))
        return "[%s%s]" % (", ".join(numbers), ", " + self.inline(more) if more else "")

    def code(self, text):
        """Code inside a line: its characters as they are, without the signs that LaTeX needs."""
        out, k = [], 0
        while k < len(text):
            c = text[k]
            m = COMMAND.match(text, k) if c == "\\" else None
            if m:
                name, k = m.group(1) or m.group(2), m.end()
                if name in CHARACTERS:
                    out.append(html.escape(CHARACTERS[name], quote=False))
                    k += 2 * text.startswith("{}", k)
                elif name in ("emph", "textit", "textrm"):
                    inside, k = argument(text, k)
                    out.append(self.code(inside) if name == "textrm" else "<i>%s</i>" % self.code(inside))
                elif name not in SILENT:
                    self.unknown.add("\\%s in code" % name)
            elif c == "$":
                end = re.compile(r"(?<!\\)\$").search(text, k + 1).start()
                out.append(self.formula(text[k + 1:end]))
                k = end + 1
            else:
                out.append("" if c in "{}" else " " if c in "~\n" else html.escape(c, quote=False))
                k += 1
        return re.sub(r"\s+", " ", "".join(out))

    def inline(self, text):
        """A paragraph."""
        text = re.sub(r"\b(section|table)~\\ref\{([^}]*)\}", r"\\reference{\1}{\2}", text)
        out, k = [], 0
        while k < len(text):
            c = text[k]
            if c == "\\":
                m = COMMAND.match(text, k)
                name, start = m.group(1) or m.group(2), m.end()
                k = start
                if name in ACCENTS:
                    letter, k = argument(text, k)
                    out.append(unicodedata.normalize("NFC", letter + ACCENTS[name]))
                elif name in CHARACTERS:
                    out.append(html.escape(CHARACTERS[name], quote=False))
                    if text.startswith("{}", k):
                        k += 2
                elif name in CODE or name == "opt":
                    inside, k = argument(text, k)
                    out.append("<code>%s</code>" % self.code('"%s"' % inside if name == "opt" else inside).strip())
                    if inside[:1].isspace() or inside[:1] == "~":
                        out[-1] = " " + out[-1]
                elif name in ("emph", "textit", "textbf", "textrm", "smash"):
                    inside, k = argument(text, k)
                    out.append({"textbf": "<b>%s</b>", "textrm": "%s", "smash": "%s"}.get(name, "<i>%s</i>") % self.inline(inside))
                elif name == "href":
                    (address, said), k = arguments(text, k, 2)
                    out.append('<a href="%s">%s</a>' % (html.escape(address, quote=True), self.inline(said)))
                elif name == "url":
                    address, k = argument(text, k)
                    out.append('<a href="%s">%s</a>' % (html.escape(address, quote=True), html.escape(address.removeprefix("https://").rstrip("/"))))
                elif name == "reference":
                    (word, label), k = arguments(text, k, 2)
                    out.append(self.link(label, word + "\u00a0"))
                elif name == "ref":
                    label, k = argument(text, k)
                    out.append(self.link(label))
                elif name == "cite":
                    more, k = option(text, k)
                    keys, k = argument(text, k)
                    out.append(self.cite(keys, more))
                elif name == "texorpdfstring":
                    (drawn, _), k = arguments(text, k, 2)
                    out.append(self.inline(drawn))
                elif name in SILENT:
                    pass
                elif name in ("label", "phantomsection", "setlength", "renewcommand", "addcontentsline"):
                    _, k = arguments(text, k, {"label": 1, "phantomsection": 0, "addcontentsline": 3}.get(name, 2))
                else:
                    self.unknown.add("\\" + name)
            elif c == "$":
                end = re.compile(r"(?<!\\)\$").search(text, k + 1).start()
                after = re.compile(r"[,.;:)\]]*").match(text, end + 1)          # a formula is not parted from the sign after it, nor from the parenthesis before it
                before = "(" if out and out[-1].endswith("(") else ""
                if before:
                    out[-1] = out[-1][:-1]
                out.append('<span class="keep">%s%s%s</span>' % (before, self.formula(text[k + 1:end]), after.group(0)))
                k = after.end()
            elif c == "\3":
                end = text.index("\3", k + 1)
                out.append("<code>%s</code>" % html.escape(self.raw[int(text[k + 1:end])][1], quote=False))
                k = end + 1
            else:
                signs = re.compile(r"[ \n]*---[ \n]*|--|``|''|[{}~`'&<>]|[^\\$\3{}~`'&<>-]+|-", re.S).match(text, k)
                found = signs.group(0)
                out.append({"--": "–", "``": "“", "''": "”", "{": "", "}": "", "~": "\u00a0", "`": "‘", "'": "’"}.get(found) if found in ("--", "``", "''") or found in "{}~`'"
                           else " – " if found.strip() == "---" else html.escape(found, quote=False))
                k = signs.end()
        return re.sub(r"[ \n\t]+", " ", "".join(out))
