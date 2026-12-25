"""Markdown as GitHub writes it, turned into HTML with the formulas set by LaTeX: headings, paragraphs, lists, tables, code, pictures, $formulas$.

    text = Page(markdown, link, picture, formulas)
    text.html, text.headings        the page, and its sections as (level, title, anchor)

`formulas` is a Formulas object (formulas.py), shared by many pages."""
import html
import re


def from_github(latex):
    """GitHub reads the Markdown before the formulas, which are written accordingly in its pages: back to plain LaTeX."""
    for github, plain in (("^{\\ast}", "^*"), ("\\\\{", "\\{"), ("\\\\}", "\\}"), ("\\thinspace ", "\\,")):
        latex = latex.replace(github, plain)
    return latex


# ---------- blocks ----------
def blocks(text):
    """The parts of a page in their order: (kind, content). Kinds: heading, code, math, table, list, html, p."""
    out, lines, i = [], re.sub(r"<!--.*?-->", "", text, flags=re.S).split("\n"), 0
    while i < len(lines):
        line, j = lines[i], i + 1
        if not line.strip():
            i += 1
            continue
        fence = re.match(r"```\s*(\w*)\s*$", line)
        if fence:
            while not lines[j].startswith("```"):
                j += 1
            body = "\n".join(lines[i + 1:j])
            out.append(("math", " ".join(body.split())) if fence.group(1) == "math" else ("code", (fence.group(1), body)))
            i = j + 1
            continue
        if line.startswith("$$"):
            while not (" ".join(lines[i:j]).rstrip().endswith("$$") and len(" ".join(lines[i:j]).strip()) > 2):
                j += 1
            out.append(("math", from_github(" ".join(lines[i:j]).strip()[2:-2])))
            i = j
            continue
        if re.match(r"#+ ", line):
            out.append(("heading", (len(line) - len(line.lstrip("#")), line.lstrip("#").strip())))
            i = j
            continue
        while j < len(lines) and lines[j].strip() and not lines[j].startswith("```"):          # the rest goes on until an empty line or a fence
            j += 1
        chunk, i = lines[i:j], j
        if line.startswith("|"):
            cells = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row.strip()[1:-1])] for row in chunk]
            out.append(("table", [cells[0]] + cells[2:]))
        elif re.match(r"\s*([-*]|\d+\.) ", line):
            items = []                                                                            # [indentation, text]
            for l in chunk:
                m = re.match(r"(\s*)(?:[-*]|\d+\.) (.*)", l)
                if m:
                    items.append([len(m.group(1)), m.group(2)])
                else:
                    items[-1][1] += " " + l.strip()
            out.append(("list", items))
        elif re.match(r"\s*<(?!(code|i|b|sub|sup)\b)", line):
            out.append(("html", "\n".join(chunk)))
        elif re.fullmatch(r"!\[[^\]]*\]\([^)\s]+\)", " ".join(l.strip() for l in chunk)):
            says, address = re.match(r"!\[([^\]]*)\]\(([^)\s]+)\)", " ".join(l.strip() for l in chunk)).groups()
            out.append(("html", '<img src="%s" alt="%s">' % (address, html.escape(says, quote=True))))
        else:
            out.append(("p", " ".join(l.strip() for l in chunk)))
    return out


# ---------- lines ----------
SUPER, SUB = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")), dict(zip("₀₁₂₃₄₅₆₇₈₉", "0123456789"))


def inline(text, link, formulas):
    """A paragraph: `code`, $formulas$, [links](address), **bold**, *italic*, and the HTML that it has."""
    held = []

    def hold(piece):
        held.append(piece)
        return "\1%d\1" % (len(held) - 1)

    def code(m):
        body = m.group(2)
        return hold("<code>%s</code>" % html.escape(body.strip() if body.startswith(" ") and body.endswith(" ") else body, quote=False))
    text = re.sub(r"(`+)(.+?)(?<!`)\1(?!`)", code, " ".join(text.split()))
    text = re.sub(r"(\(?)\$([^$]+)\$([,.;:)]*)", lambda m: hold('<span class="keep">%s%s%s</span>' % (m.group(1), formulas.add(from_github(m.group(2)), "line"), m.group(3))), text)
    text = re.sub(r"</?[A-Za-z][^>]*>", lambda m: hold(m.group(0)), text)
    text = re.sub(r"(?<=\w)'", "’", re.sub(r'"([^"]*)"', r"“\1”", text))
    text = re.sub(r"(?<=\d) (?=\d{3}\b)", "\u00a0", text)
    text = re.sub(r"&(?![A-Za-z]+;|#\d+;)", "&amp;", text).replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: hold('<a href="%s">' % html.escape(link(m.group(2)), quote=True)) + m.group(1) + hold("</a>"), text)
    for signs, tag in ((SUPER, "sup"), (SUB, "sub")):
        text = re.sub("[%s]+" % "".join(signs), lambda m: "<%s>%s</%s>" % (tag, "".join(signs[c] for c in m.group(0)), tag), text)
    text = re.sub(r"(?<=[A-Za-zΑ-Ωα-ωϕ])_([A-Za-z0-9]{1,5})(?!\w)", r"<sub>\1</sub>", text)               # S_int, written so in a text without formulas
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![^\W\d])(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)   # after a figure too: 2*t*
    while "\1" in text:
        text = re.sub("\1(\\d+)\1", lambda m: held[int(m.group(1))], text)
    return text


def words(text):
    """The words of a piece of Markdown, without its marks: for the titles, the anchors and the search."""
    text = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", re.sub(r"<[^>]+>", "", text))
    return " ".join(re.sub(r"[`*$]", "", text).split())


def anchor(title):
    """The name that GitHub gives to a section."""
    return re.sub(r"[^\w\- ]", "", words(title).lower()).replace(" ", "-")


# ---------- a page ----------
class Page:
    def __init__(self, text, link, picture, formulas):
        """`link` turns an address of the source into one of the site, `picture` the <img> of the source into that of the page."""
        self.headings, self.texts, out = [], [["", ""]], []         # texts: (anchor of the section, its words), for the search
        parts = blocks(text)
        say = lambda t: inline(t, link, formulas)
        for k, (kind, body) in enumerate(parts):
            after_code = k > 0 and parts[k - 1][0] == "code" and parts[k - 1][1][0] == "mathematica"
            if kind == "heading":
                level, title = body
                self.headings.append((level, title, anchor(title)))
                self.texts.append([anchor(title), words(title)])
                out.append('<h%d id="%s"><a href="#%s">%s</a></h%d>' % (level, anchor(title), anchor(title), say(title), level))
                continue
            if kind == "code" and body[0] == "mathematica":
                out.append('<div class="code"><pre><code>%s</code></pre><button type="button" data-copy>Copy</button></div>' % self.plain(body[1]))
            elif kind == "code":
                out.append('<pre class="%s"><code>%s</code></pre>' % ("out" if after_code else "shell", html.escape(body[1], quote=False)))
            elif kind == "math":
                out.append('<div class="%s">%s</div>' % ("out" if after_code else "math", formulas.add(body, "display")))
            elif kind == "html" and re.match(r"\s*</?details", body):       # a part that opens with a click
                out.append(body.strip())
            elif kind == "html":
                out.append('<figure%s>%s</figure>' % (' class="out"' if after_code else "", re.sub(r'<img\b(?:[^>"]|"[^"]*")*>', lambda m: picture(m.group(0)), re.sub(r"</?p\b[^>]*>", "", body), flags=re.S)))
            elif kind == "table":
                head = "" if not any(body[0]) else "<thead><tr>%s</tr></thead>" % "".join("<th>%s</th>" % say(c) for c in body[0])
                out.append('<div class="scroll"><table>%s<tbody>%s</tbody></table></div>' % (head, "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % say(c) for c in row) for row in body[1:])))
            elif kind == "list":
                out.append(self.nested(body, say))
            else:
                out.append("<p>%s</p>" % say(body))
            if kind in ("p", "list", "table"):
                self.texts[-1][1] += " " + words(body if kind == "p" else " ".join(t if kind == "list" else " ".join(t) for t in ([i[1] for i in body] if kind == "list" else body)))
        self.html = "\n".join(out)

    @staticmethod
    def plain(code):
        """Code in one ink; only the comments step back."""
        return "".join('<i>%s</i>' % html.escape(p, quote=False) if p.startswith("(*") else html.escape(p, quote=False) for p in re.split(r"(\(\*.*?\*\))", code, flags=re.S))

    @staticmethod
    def nested(items, say):
        out, levels = [], []
        for indent, text in items:
            while levels and indent < levels[-1]:
                out.append("</li></ul>")
                levels.pop()
            if not levels or indent > levels[-1]:
                out.append("<ul><li>")
                levels.append(indent)
            else:
                out.append("</li><li>")
            out.append(say(text))
        return "".join(out) + "</li></ul>" * len(levels)
