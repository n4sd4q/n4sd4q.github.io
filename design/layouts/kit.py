"""What the layouts have in common: the content of a page, its figures, the typefaces, the sections that every page has, the scripts.

A layout is a module with one function, build(page), that returns the HTML of the page. It composes the opening and the examples in its own way;
the other sections (kit.sections, kit.documents, kit.install, kit.family) have the same HTML in every layout, and only the stylesheet differs."""
import base64
import html
import re
import subprocess
import unicodedata
import tomllib
from pathlib import Path
from types import SimpleNamespace

import typeset

HERE = Path(__file__).resolve().parent


# ---------- the content of a page ----------

def attributes(value):
    """Tables become objects, so that one writes page.opening.code instead of page["opening"]["code"]."""
    if isinstance(value, dict):
        return SimpleNamespace(**{key: attributes(v) for key, v in value.items()})
    return [attributes(v) for v in value] if isinstance(value, list) else value


def load(folder, site=None):
    """The content.toml of a folder. A formula is LaTeX; a result is the name of a figure, or LaTeX between dollars.
    The content has the true addresses of the sites; those of what is near the page become relative. Without `site` the pages of a layout are together in a
    folder, NAME.html; `site` is the folder where the front page goes as index.html, beside its guides, with a folder like it for each of its relatives."""
    folder = Path(folder)
    page = attributes(tomllib.loads((folder / "content.toml").read_text(encoding="utf-8")))
    page.folder = folder
    page.shown = set()                       # the figures already on the page: a second one refers to the first
    near = {}
    for other in folder.parent.glob("*/content.toml"):
        near[tomllib.loads(other.read_text(encoding="utf-8")).get("url", "")] = other.parent
    for relative in option(page, "family", []):
        if relative.url in near:
            relative.url = "../%s/index.html" % site_name(near[relative.url]) if site else near[relative.url].name + ".html"
    for document in option(page, "documents", []):
        name = document.url.removeprefix(option(page, "url"))
        if "{pages}" in document.kind:                          # the number of pages is that of the file, in the repository of the package
            document.kind = document.kind.replace("{pages}", pages_of(HERE.parents[2] / page.sources.repository / name))
        if site and (Path(site) / name).exists():
            document.url = name
    return page


def pages_of(pdf):
    """How many pages a PDF has, as a text."""
    if not pdf.exists():
        raise SystemExit("kit.py: there is no %s" % pdf)
    return re.search(r"^Pages:\s*(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True, check=True).stdout, re.M).group(1)


def site_name(folder):
    """The folder of a site beside the others: that of the repository from which it is served ([sources] in the content), or the name of the content."""
    return tomllib.loads((Path(folder) / "content.toml").read_text(encoding="utf-8")).get("sources", {}).get("repository", Path(folder).name)


def option(thing, name, default=""):
    return getattr(thing, name, default)


def hints(thing, layout):
    """What the content asks of one layout only, for instance the size of a figure: fit.night.height = 260."""
    return option(option(thing, "fit", SimpleNamespace()), layout, SimpleNamespace())


def slug(title):
    title = unicodedata.normalize("NFKD", re.sub(r"[~^]", "", title)); title = "".join(c for c in title if not unicodedata.combining(c))          # C~60~ is c60, Kekulé is kekule
    return re.sub(r"\W+", "-", title.lower()).strip("-")


def plain(text):
    """Characters that HTML would read as tags."""
    return html.escape(text, quote=False)


def prose(text):
    """The few marks allowed in a text: *italic*, **bold**, `code`, ^superscript^, ~subscript~, [words](address).
    Code with backticks inside stands between double ones: ``Needs["Summa`"]``."""
    code = []
    def keep(match):                     # code is set aside, so that a star or a caret in it is not read as a mark
        code.append(match.group(1))
        return "\0%d\0" % (len(code) - 1)
    text = plain(text)
    text = re.sub(r"``(.+?)``", keep, text)
    text = re.sub(r"`([^`]+)`", keep, text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    text = re.sub(r"\^([^^\s]+)\^", r"<sup>\1</sup>", text).replace("<sup>†</sup>", '<sup class="dagger">†</sup>')          # some typefaces draw it very small
    text = re.sub(r"~([^~\s]+)~", r"<sub>\1</sub>", text)
    return re.sub("\0(\\d+)\0", lambda m: "<code>%s</code>" % code[int(m.group(1))], text)


def bare(text):
    """The same text without marks, for the title of the window and the description of the page."""
    return re.sub(r"[`*^~]", "", text)


def longest_line(code):
    return max(len(line) for line in code.strip().splitlines())


def code_size(code, width, most):
    """The size of the letters with which the longest line of a piece of code fills `width`, and never more than `most`. A letter of a typewriter
    face is 0.6 of its size wide; the units are those of `width`."""
    return min(most, width / (0.602 * longest_line(code)))


def whole_input(thing):
    """Everything that an example needs, from Needs to the line shown: closed under the line, one click away, ready to be copied and run."""
    code = option(thing, "whole")
    if not code:
        return ""
    return '<details class="whole"><summary>Complete input</summary><div class="copyable"><pre><code>%s</code></pre><button type="button" data-copy>Copy</button></div></details>' % plain(code.strip())


# ---------- figures ----------

def is_latex(source):
    return source.startswith("$")


def file_of(page, source, tone):
    """The file of a figure. A name is looked for in figures/dark or figures/light, then in figures (drawings in one ink, photographs)."""
    folder = page.folder / "figures"
    if is_latex(source):
        return typeset.formula(source.strip("$"), folder)
    for path in [place / (source + end) for place in (folder / tone, folder) for end in (".svg", ".png", ".jpg", ".webp")]:
        if path.exists():
            return path
    raise SystemExit("%s: there is no figure called %s (see make_figures.py there)" % (page.folder, source))


def natural_size(page, source, tone="light"):
    """Width and height of a figure in the points of LaTeX, before any scaling."""
    path = file_of(page, source, tone)
    if path.suffix != ".svg":
        from PIL import Image
        return tuple(0.75 * side for side in Image.open(path).size)
    box = re.search(r'viewBox="([^"]*)"', path.read_text(encoding="utf-8")).group(1).split()
    return float(box[2]), float(box[3])


def in_one_ink(page, source):
    """True for formulas and for drawings in one ink, such as Feynman diagrams: their letters are small and may be enlarged much more than a plot."""
    path = file_of(page, source, "light")
    return path.suffix == ".svg" and "currentColor" in path.read_text(encoding="utf-8")


def scale_to_fit(page, source, width, height, most):
    """The factor that brings a figure into a frame of width x height, never larger than `most`."""
    w, h = natural_size(page, source)
    return min(width / w, height / h, most)


def figure(page, source, tone, style="", extra=""):
    """A figure, written into the page. `tone` is that of the ground on which it stands: "dark" or "light"."""
    path = file_of(page, source, tone)
    says = option(option(page, "alt", SimpleNamespace()), source, "") if not is_latex(source) else source.strip("$")
    label = html.escape(says, quote=True)
    if path.suffix != ".svg":
        kind = {".png": "png", ".jpg": "jpeg", ".webp": "webp"}[path.suffix]
        return '<img src="data:image/%s;base64,%s" alt="%s" style="%s" %s>' % (kind, base64.b64encode(path.read_bytes()).decode(), label, style, extra)
    text = path.read_text(encoding="utf-8")
    text = typeset.lighter(text[text.index("<svg"):].strip())
    opening, inside = re.match(r"(<svg[^>]*>)(.*)</svg>$", text, re.S).groups()
    name = "%s-%s" % (path.stem, tone)
    if name in page.shown:
        inside = '<use href="#%s"/>' % name
    else:
        page.shown.add(name)
        # the same picture for the two grounds has the same names inside: they are told apart by the tone
        inside = '<g id="%s">%s</g>' % (name, inside.replace(path.stem + "-", name + "-"))
    return "%s style=\"%s\" role=\"img\" aria-label=\"%s\" %s>%s</svg>" % (opening[:-1], style, label, extra, inside)


def logo(page, extra=""):
    """The mark of the package, as SVG; without its title, which would show as a tooltip."""
    return mark((page.folder / "logo.svg").read_text(encoding="utf-8"), extra)


def mark(svg, extra=""):
    svg = re.sub(r"<title>.*?</title>\s*", "", svg[svg.index("<svg"):], flags=re.S).strip()
    svg = re.sub(r'(<svg[^>]*?) width="[^"]*" height="[^"]*"', r"\1", svg, count=1)
    return svg.replace("<svg ", '<svg aria-hidden="true" %s ' % extra, 1)


# ---------- the sections that every layout has ----------

def example_link(page, title):
    """The link to the example with this title, in the same page: "opening" is that of the opening, for the layouts that let one come back to it."""
    first = title == option(page.opening, "title")
    e = page.opening if first else next((e for e in page.examples if e.title == title), None)
    if e is None:
        raise SystemExit("%s: there is no example called %s" % (page.folder, title))
    return '<a class="see" href="#%s">Example: %s</a>' % ("opening" if first else slug(title), prose(option(e, "short", title)))


def notes(section, page, tone):
    """A section of the content, by its kind:
    terms    a list of names with their explanation (what the package does)
    table    the same, with code for names (a list of common expressions)
    columns  two to four columns, each with a piece of code, a picture, a sentence
    prose    paragraphs; an item that is a list of one string is code, with a button to copy it"""
    title = '<h2>%s</h2>' % prose(section.title)
    lead = "<p class=\"lead\">%s</p>" % prose(section.lead) if option(section, "lead") else ""
    if section.kind in ("terms", "table"):
        name = (lambda t: "<code>%s</code>" % plain(t)) if section.kind == "table" else prose
        see = lambda row: " " + example_link(page, row[2]) if len(row) > 2 else ""
        inside = "<dl>%s</dl>" % "".join("<div><dt>%s</dt><dd>%s%s</dd></div>" % (name(row[0]), prose(row[1]), see(row)) for row in section.rows)
    elif section.kind == "columns":
        inside = '<div class="cols">%s</div>' % "".join(
            "<div><code>%s</code>%s<p>%s</p></div>" % (plain(c.code), figure(page, c.figure, tone), prose(c.text)) for c in section.columns)
    else:
        code = lambda text: '<div class="copyable"><pre><code>%s</code></pre><button type="button" data-copy>Copy</button></div>' % plain(text.strip())
        inside = '<div class="body">%s</div>' % "".join(code(p[0]) if isinstance(p, list) else "<p>%s</p>" % prose(p) for p in section.paragraphs)
    # the length of the longest piece of code, for the stylesheets that fit it in its column
    letters = ' style="--letters:%d"' % max(len(row[0]) for row in section.rows) if section.kind == "table" else ""
    return '<section class="note %s" id="%s"%s><div class="wrap"><header>%s%s</header>%s</div></section>' % (section.kind, slug(section.title), letters, title, lead, inside)


def sections(page, tones=None):
    """Every section of the content; `tones` says on which ground a kind stands, when it is not the light one."""
    return "\n".join(notes(s, page, (tones or {}).get(s.kind, "light")) for s in option(page, "sections", []))


def documents(page):
    rows = "".join('<li><a href="%s"><b>%s</b><span class="what">%s</span><span class="kind">%s</span></a></li>' % (d.url, d.name, prose(d.what), d.kind) for d in page.documents)
    return '<section class="documents" id="documentation"><div class="wrap"><h2>Documentation</h2><ul>%s</ul></div></section>' % rows


def install(page):
    steps = "".join('<p class="step">%s</p><div class="copyable"><code>%s</code><button type="button" data-copy>Copy</button></div>' % (
        prose(s.what), plain(s.code).replace("/", "/<wbr>")) for s in page.install.steps)            # an address breaks after its slashes
    note = "".join('<p class="remark">%s</p>' % prose(n) for n in (option(page.install, "note"), option(page.install, "facts")) if n)
    return '<section class="install" id="install"><div class="wrap"><h2>Installation</h2><div class="steps">%s%s</div></div></section>' % (steps, note)


def family(page):
    """The foot: who wrote the package, and its relatives, each in its own colour."""
    links = "".join('<a href="%s" style="background:%s">%s<span class="who"><b>%s</b><span>%s</span></span></a>' % (r.url, r.colour, mark((page.folder.parent / r.logo).read_text(encoding="utf-8")), r.name, prose(r.title)) for r in option(page, "family", []))
    return '<footer class="family"><div class="wrap"><p>%s</p>%s</div></footer>' % (prose(page.about), links)


# ---------- the page ----------

def faces(*wanted):
    """@font-face rules for the typefaces asked, "Text 400", "Text 400i" ..., with the files written inside: the page loads nothing."""
    rules = []
    for face in wanted:
        family_name, weight = face.split()
        data = base64.b64encode((HERE / "fonts" / ("%s-%s.woff2" % (family_name.lower(), weight))).read_bytes()).decode()
        rules.append('@font-face{font-family:"%s";font-weight:%s;font-style:%s;font-display:swap;src:url(data:font/woff2;base64,%s) format("woff2")}'
                     % (family_name, weight.rstrip("i"), "italic" if weight.endswith("i") else "normal", data))
    return "\n".join(rules)


def variables(colours):
    """The colours of the content as variables of the stylesheet: --main, --tint, --deep, --night ..."""
    return ":root{%s}" % "".join("--%s:%s;" % c for c in vars(colours).items())


COPY = """
// a button copies the code beside it; where the clipboard is not allowed (a page opened from a file) it selects the code
document.querySelectorAll('[data-copy]').forEach(function (button) {
  var word = button.textContent, code = button.parentElement.querySelector('code');
  button.addEventListener('click', function () {
    var say = function (t) { button.textContent = t; setTimeout(function () { button.textContent = word; }, 2000); };
    var select = function () { getSelection().selectAllChildren(code); say(document.execCommand('copy') ? 'Copied' : 'Selected'); };
    if (navigator.clipboard) navigator.clipboard.writeText(code.textContent).then(function () { say('Copied'); }, select); else select();
  });
});"""


def shared(page, title, description, part=""):
    """What a chat or a mail shows of a link to a page: title, description, address, and the picture of the package if it has one."""
    said = [("title", title), ("description", description), ("url", option(page, "url") + part), ("type", "website")]
    if option(page, "image"):
        said.append(("image", page.url + page.image))
    return "\n".join('<meta property="og:%s" content="%s">' % (name, html.escape(value, quote=True)) for name, value in said)


def missing(name, colour, links):
    """404.html, what GitHub shows at an address that does not exist: it can appear at any depth, so its links are whole addresses and it loads nothing."""
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>%s: page not found</title>
<style>
body { margin: 0; font: 19px/1.6 "Palatino Linotype", Palatino, Georgia, serif; color: #1c1c22; background: #fff; }
main { max-width: 34rem; margin: 18vh auto; padding: 0 24px; }
h1 { font-size: 1.7rem; font-weight: 400; }
a { color: %s; }
li { margin: 0.3rem 0; }
</style>
</head>
<body>
<main>
<h1>%s</h1>
<p>This page does not exist. You may be looking for:</p>
<ul>
%s
</ul>
</main>
</body>
</html>
""" % (name, colour, name, "\n".join('<li><a href="%s">%s</a></li>' % (url, words) for words, url in links))


def document(page, stylesheet, fonts, body, script="", classes=""):
    """The whole HTML file: one file, nothing loaded from elsewhere."""
    icon = base64.b64encode((page.folder / "logo.svg").read_bytes()).decode()
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s: %s</title>
<meta name="description" content="%s">
%s
<link rel="icon" href="data:image/svg+xml;base64,%s">
<style>
%s
%s
%s
</style>
</head>
<body class="%s">
%s
<script>%s%s
</script>
</body>
</html>
""" % (page.name, bare(page.title), html.escape(bare(page.lead), quote=True), shared(page, "%s: %s" % (page.name, bare(page.title)), bare(page.lead)), icon, faces(*fonts), variables(page.colours),
       "\n".join((HERE / s).read_text(encoding="utf-8") for s in ([stylesheet] if isinstance(stylesheet, str) else stylesheet)), classes, body, COPY, script)
