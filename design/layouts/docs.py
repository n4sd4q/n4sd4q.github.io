"""The documentation pages: the guides, written in Markdown (for instance the wiki of a repository), and the list of the functions of a Mathematica package.
White pages for reading, whatever the layout of the front page: the text in one column, an index on the side, a field to search in all the pages.

    python3 docs.py content/fermiwick --guides REPOSITORY/wiki --kernels REPOSITORY/FermiWick/Kernel/*.wl -o OUT

writes everything in OUT/guides: a page for each guide (index.html is Home.md), functions.html, the stylesheet, the search. The guides are listed as in
_Sidebar.md: **Title** of a group, then its pages, - [Name](Page-Name). The front page of the site is OUT/index.html (build.py)."""
import argparse
import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import kit
import usage
from kit import option
from manual import Manual
from markdown import Formulas, Page, anchor, blocks, inline, words
from typeset import one_ink, own_names, svg_from_latex

FONTS = ("Text 400", "Text 400i", "Text 700", "Code 400")

SEARCH = """
// the search: every section of the guides and every function is an entry of PAGES (search.js); an entry must have all the words.
// A dash is a hyphen, and the British and the American spelling of the words that occur here are the same
(function () {
  var field = document.getElementById('query'), list = document.getElementById('results');
  if (!field || !window.PAGES) return;
  field.parentNode.hidden = false;
  var fold = function (t) { return t.toLowerCase().replace(/[\\u2010-\\u2013]/g, '-').replace(/\\u2019/g, "'").replace(/iz/g, 'is').replace(/(col|neighb|behavi)our/g, '$1or'); };
  PAGES.forEach(function (e) { e.title = fold(e.t); e.words = fold(e.k); });
  function show() {
    var whole = fold(field.value.trim()), words = whole.split(/\\s+/).filter(Boolean);
    list.textContent = '';
    if (!words.length) return;
    var found = PAGES.filter(function (e) { return words.every(function (w) { return e.words.indexOf(w) >= 0 || e.words.indexOf(w.replace(/-/g, '') || w) >= 0; }); });
    // the title that is what was typed comes first, then those that have its first word
    var rank = function (e) { return e.title === whole ? 2 : +(e.title.indexOf(words[0]) >= 0); };
    found.sort(function (a, b) { return rank(b) - rank(a); });
    found.slice(0, 12).forEach(function (e) {
      var item = list.appendChild(document.createElement('li')), link = item.appendChild(document.createElement('a'));
      link.href = e.u; link.textContent = e.t;
      item.appendChild(document.createElement('span')).textContent = e.p;
    });
    if (!found.length) list.appendChild(document.createElement('li')).textContent = 'Nothing found';
    if (found.length > 12) list.appendChild(document.createElement('li')).textContent = 'and ' + (found.length - 12) + ' more';
  }
  field.addEventListener('input', show);
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && !/input|textarea/i.test(document.activeElement.tagName)) { e.preventDefault(); field.focus(); }
    if (e.key === 'Escape' && document.activeElement === field) { field.value = ''; show(); }
  });
  show();
})();"""


class Site:
    """What all the documentation pages of a package share: the bar, the index on the side, the stylesheet."""

    def __init__(self, page, guides):
        self.page, self.groups = page, guides                    # guides: [(title of the group, [(name, file)])]
        self.manual = next((d for d in page.documents if d.name == "Manual"), None)

    def bar(self, here):
        links = [("Guides", "index.html"), ("Functions", "functions.html")] + ([("Manual (PDF)", self.manual.url)] if self.manual else []) + [("GitHub", self.page.repository)]
        return '<div class="bar"><nav aria-label="Main"><a class="name" href="../index.html">%s%s</a>%s</nav></div>' % (kit.logo(self.page), self.page.name, "".join(
            '<a href="%s"%s>%s</a>' % (url, ' aria-current="page"' if name == here else "", name) for name, url in links))

    def side(self, current=None, sections=()):
        """The search, and the guides in their groups; under the current one, its sections."""
        inside = "<ul>%s</ul>" % "".join('<li><a href="#%s">%s</a></li>' % (a, html.escape(words(t))) for level, t, a in sections if level == 2)
        groups = "".join("<h2>%s</h2><ul>%s</ul>" % (title, "".join('<li><a href="%s"%s>%s</a>%s</li>' % (
            target, ' aria-current="page"' if target == current else "", name, inside if target == current and sections else "") for name, target in items)) for title, items in self.groups)
        return """<aside><div class="search" hidden><input type="search" id="query" placeholder="Search" aria-label="Search the guides and the functions" autocomplete="off" spellcheck="false"><ul id="results" aria-live="polite"></ul></div>
<nav aria-label="Guides">%s</nav></aside>""" % groups

    def write(self, out, title, description, here, side, body):
        icon = base64.b64encode((self.page.folder / "logo.svg").read_bytes()).decode()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
%s
<link rel="icon" href="data:image/svg+xml;base64,%s">
<link rel="stylesheet" href="docs.css">
</head>
<body>
<a class="skip" href="#text">Skip to the text</a>
%s
<div class="frame">
%s
<main id="text">
%s
</main>
</div>
<script src="search.js"></script>
<script>%s%s
</script>
</body>
</html>
""" % (html.escape(title), html.escape(description, quote=True), kit.shared(self.page, title, description, "guides/" + ("" if out.name == "index.html" else out.name)), icon, self.bar(here), side, body, kit.COPY, SEARCH), encoding="utf-8")


def cut(text, most=155):
    """The beginning of a text, up to the end of a word."""
    return text if len(text) <= most else text[:most + 1].rsplit(" ", 1)[0].rstrip(",;:(–-") + " …"


def descriptions(wiki):
    """What each guide is about, {file: words}: the line that Home.md gives to it."""
    lines = re.findall(r"^\s*- \[[^\]]*\]\(([\w-]+)\):[ \n]+(.*(?:\n[ ]{4,}(?!- ).*)*)", (wiki / "Home.md").read_text(encoding="utf-8"), re.M)
    plain = lambda text: re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(text.split())).replace("`", "").replace("*", "").replace("$", "")
    return {name: plain(text)[0].upper() + plain(text)[1:] for name, text in lines}


def linked(body, names):
    """The names of the functions lead to their descriptions: the first mention in each section, outside the blocks of code, the titles and the other links."""
    out = []
    for section in re.split(r"(?=<h2)", body):
        met = set()

        def link(m):
            name = m.group(1)
            if name not in names or name in met or m.group(2).startswith("::"):          # name::message is a message, not a call
                return m.group(0)
            met.add(name)
            return '<code><a class="function" href="functions.html#%s">%s</a>%s</code>' % (name, name, m.group(2))
        out.append(re.sub(r"<pre.*?</pre>|<a\b.*?</a>|<h\d.*?</h\d>|<code>(%s)([^<]*)</code>" % usage.NAME, lambda m: link(m) if m.group(1) else m.group(0), section, flags=re.S))
    return "".join(out)


def guides(page, wiki, out, names=()):
    """A page for each guide, in the order of _Sidebar.md; Home.md is the first one. Gives the entries of the search."""
    wiki, entries = Path(wiki), []
    sidebar = (wiki / "_Sidebar.md").read_text(encoding="utf-8")
    file_of = lambda name: "index.html" if name == "Home" else name.lower() + ".html"
    groups = []
    for title, items in re.findall(r"^\*\*([^\[\]*]+)\*\*\n\n((?:- .*\n?)+)", sidebar, re.M):
        local = [(n, t) for n, t in re.findall(r"- \[([^\]]+)\]\(([^)]+)\)", items) if (wiki / (t + ".md")).exists()]
        if local:
            groups.append((title, [(n, file_of(t)) for n, t in local]))
    site = Site(page, groups)
    order = [("Overview", "Home")] + [(n, t) for title, items in re.findall(r"^\*\*([^\[\]*]+)\*\*\n\n((?:- .*\n?)+)", sidebar, re.M)
                                      for n, t in re.findall(r"- \[([^\]]+)\]\(([^)]+)\)", items) if (wiki / (t + ".md")).exists()]
    formulas, own = Formulas(page.folder / "figures" / "guides_formulas.json"), page.url.rstrip("/") + "/"

    def link(target):
        name, _, section = target.partition("#")
        if name and (wiki / (name + ".md")).exists():
            return file_of(name) + ("#" + section if section else "")
        here = target[len(own):] or "index.html"                    # a page or a file of the same site, if it is there (the PDFs may be only on the server)
        if target.startswith(own + "guides/"):
            return target[len(own + "guides/"):]
        return "../" + here if target.startswith(own) and (here == "index.html" or (out / here).exists()) else target

    def picture(tag):
        get = lambda key: (re.search(r'\s%s="([^"]*)"' % key, tag, re.S) or [None, ""])[1]
        source, says = wiki / get("src"), html.escape(html.unescape(" ".join(get("alt").split())), quote=True)
        if source.suffix == ".svg":                                 # a drawing goes into the page, in the ink of the text
            svg = re.sub(r'<rect [^>]*\brx="[^>]*/>', "", source.read_text(encoding="utf-8"), count=1)       # without the white card that GitHub needs on dark pages
            drawn = own_names(one_ink(re.sub(r"<style>.*?</style>\s*", "", svg[svg.index("<svg"):], flags=re.S)), source.stem).strip()
            return drawn.replace("<svg ", '<svg role="img" aria-label="%s" ' % says, 1)
        shutil.copyfile(source, out / "guides" / "images" / source.name)
        return '<img src="images/%s" %salt="%s" loading="lazy">' % (source.name, 'width="%s" ' % get("width") if get("width") else "", says)

    shutil.rmtree(out / "guides", ignore_errors=True)
    (out / "guides" / "images").mkdir(parents=True)
    pages = []
    for name, source in order:                                      # first all the pages, so that their formulas are typeset in one run
        text = (wiki / (source + ".md")).read_text(encoding="utf-8")
        if source == "Home":                                        # it begins with the name of the package, as a wiki does
            text = re.sub(r"\A# .*\n", "", text)
        pages.append((name, source, Page(text, link, picture, formulas)))
    about = descriptions(wiki)
    for k, (name, source, text) in enumerate(pages):
        target = file_of(source)
        near = '<nav class="near" aria-label="Previous and next guide">%s%s</nav>' % tuple(
            '<a class="%s" href="%s"><span>%s</span>%s</a>' % (side, file_of(pages[j][1]), word, pages[j][0]) if 0 <= j < len(pages) else "<span></span>"
            for side, word, j in (("back", "Previous", k - 1), ("on", "Next", k + 1)))
        title = "Guides" if source == "Home" else name
        body = formulas.fill("<h1>%s</h1>\n%s\n%s" % (title, linked(text.html, names), near))
        site.write(out / "guides" / target, "%s: %s" % (page.name, title), cut(about.get(source) or words(text.texts[0][1]) or title), "Guides", site.side(target, text.headings), body)
        entries += [{"u": target + ("#" + a if a else ""), "t": words(next(t for _, t, b in text.headings if b == a)) if a else title, "p": title if a else "Guide",
                     "k": (title + " " + said).lower()} for a, said in text.texts]
    if not any((out / "guides" / "images").iterdir()):
        (out / "guides" / "images").rmdir()
    formulas.save()
    return site, entries


def by_task(wiki, names):
    """The table of the FAQ that says which function one needs for what, its names as links: a newcomer knows the task, not the function."""
    faq = Path(wiki, "FAQ.md")
    found = faq.exists() and re.search(r"^## Which function[^\n]*\n(.*?)(?=^## |\Z)", faq.read_text(encoding="utf-8"), re.S | re.M)
    table = found and next((body for kind, body in blocks(found.group(1)) if kind == "table"), None)
    if not table:
        return ""
    cell = lambda text: re.sub(r"<code>([^<]*)</code>", lambda m: "<code>%s</code>" % re.sub(usage.NAME, lambda n: '<a href="#%s">%s</a>' % (
        n.group(0), n.group(0)) if n.group(0) in names else n.group(0), m.group(1)), inline(text, lambda address: "faq.html" if address.startswith("#") else address.lower().replace("#", ".html#", 1)
        if "." not in address.split("#")[0] else address, None))
    return '<h2 id="by-task">By task</h2>\n<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>\n' % (
        "".join("<th>%s</th>" % cell(c) for c in table[0]), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % cell(c) for c in row) for row in table[1:]))


def example(page, manual, name, formulas, out):
    """The example of a function in the manual, with what it needs from those before it, and what it gave."""
    title = manual and manual.first(name)
    if not title:
        return ""
    kind, file = manual.output(title) or (None, None)
    shown = ""
    if kind == "formula":
        shown = '<div class="out">%s</div>' % formulas.add(" ".join(file.read_text(encoding="utf-8").split()), True)
    elif kind == "text":
        shown = '<pre class="out"><code>%s</code></pre>' % html.escape(file.read_text(encoding="utf-8").strip(), quote=False)
    elif kind in ("picture", "diagrams"):
        target = out / "guides" / "functions" / (title + ".svg")
        target.parent.mkdir(parents=True, exist_ok=True)
        if kind == "picture":
            subprocess.run(["pdftocairo", "-svg", "-noshrink", "-nocenter", str(file), str(target)], check=True)
        else:                                                        # diagrams in TikZ, typeset once and kept with the content
            latex = file.read_text(encoding="utf-8")
            kept = page.folder / "figures" / "manual" / ("%s-%s.svg" % (title, hashlib.sha1(latex.encode()).hexdigest()[:8]))
            if not kept.exists():
                kept.parent.mkdir(parents=True, exist_ok=True)
                kept.write_text(svg_from_latex(r"\begin{varwidth}{13cm}\centering\lineskip=9pt\lineskiplimit=9pt\small $\displaystyle %s$\end{varwidth}" % latex, r"\usepackage{varwidth}\newcommand{\diagramgap}{\hskip 0.9em\relax}"
                                               r"\newcommand{\phbar}{\overline{\mathrm{ph}}}\newcommand{\ph}{\mathrm{ph}}\newcommand{\pp}{\mathrm{pp}}"), encoding="utf-8")
            shutil.copyfile(kept, target)
        width = float(re.search(r'viewBox="[\d.]+ [\d.]+ ([\d.]+)', target.read_text(encoding="utf-8")).group(1))
        shown = '<figure class="out"><img src="functions/%s.svg" width="%.0f" alt="What the example gives" loading="lazy"></figure>' % (title, width * (1.7 if kind == "diagrams" else 1.2))
    return '<div class="code"><pre><code>%s</code></pre><button type="button" data-copy>Copy</button></div>%s' % (Page.plain(manual.alone(title)), shown)


def functions(page, site, wiki, kernels, out, manual=None):
    """What each function does: first the table by task, then the messages in groups, with links between them, each with an example. Gives the entries of the search."""
    formulas = Formulas(page.folder / "figures" / "functions_formulas.json")
    groups = usage.groups_of(Path(k).read_text(encoding="utf-8") for k in kernels)
    names = {name for items in groups.values() for name, _ in items}
    index = "".join('<h2><a href="#%s">%s</a></h2><ul>%s</ul>' % (anchor(g), html.escape(g), "".join('<li><a href="#%s">%s</a></li>' % (n, n) for n, _ in items)) for g, items in groups.items())
    side = re.sub(r"<nav aria-label=\"Guides\">.*</nav>", lambda m: '<nav class="names" aria-label="Functions">%s</nav>' % index, site.side(), flags=re.S)
    more = " The [manual](%s) (%s) has the options and more examples." % (site.manual.url, site.manual.kind) if site.manual else ""
    if manual:
        loading = " ".join(dict.fromkeys(step.code.split("\n")[0] for step in page.install.steps if step.code.startswith("Needs"))) if not option(page.install, "loading") else page.install.loading
        more += " The examples run after ``%s``." % loading
    body = "<h1>Functions</h1>\n<p>The %d functions and variables of %s: the text that <code>?</code> prints in Mathematica, as in <code>?%s</code>.%s</p>\n" % (
        len(names), page.name, next(iter(groups.values()))[0][0], kit.prose(more))
    body += by_task(wiki, names)
    body += "\n".join('<section><h2 id="%s">%s</h2>\n%s</section>' % (anchor(g), html.escape(g), "\n".join(
        '<div class="entry" id="%s"><h3><a href="#%s">%s</a></h3>%s%s</div>' % (n, n, n, usage.described(text, names, n), example(page, manual, n, formulas, out)) for n, text in items)) for g, items in groups.items())
    body = formulas.fill(body)
    formulas.save()
    site.write(out / "guides" / "functions.html", "%s: functions" % page.name, "What each of the %d functions and variables of %s does" % (len(names), page.name), "Functions", side, body)
    return [{"u": "functions.html#" + n, "t": n, "p": "Function", "k": (n + " " + " ".join(text.split())).lower()} for items in groups.values() for n, text in items]


def main():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("content", help="the folder of the content of the site (content.toml, logo.svg)")
    arguments.add_argument("--guides", required=True, help="the folder of the Markdown pages")
    arguments.add_argument("--kernels", nargs="*", default=[], help="the sources of the package, for the list of its functions")
    arguments.add_argument("--manual", help="the LaTeX source of the manual, from which each function takes an example with its output (manual.py)")
    arguments.add_argument("-o", "--output", required=True, type=Path)
    a = arguments.parse_args()
    page = kit.load(a.content)
    names = {name for items in usage.groups_of(Path(k).read_text(encoding="utf-8") for k in a.kernels).values() for name, _ in items}
    site, entries = guides(page, a.guides, a.output, names)
    if a.kernels:
        entries += functions(page, site, a.guides, a.kernels, a.output, a.manual and Manual(a.manual))
    (a.output / "guides" / "search.js").write_text("// what the search of the documentation looks at: address, title, page, words\nvar PAGES = %s;\n" % json.dumps(entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (a.output / "guides" / "docs.css").write_text(kit.faces(*FONTS) + "\n" + kit.variables(page.colours) + "\n" + (kit.HERE / "docs.css").read_text(encoding="utf-8"), encoding="utf-8")
    print("%s: %d guides, %d functions, %d entries of the search" % (a.output, len(list((a.output / "guides").glob("*.html"))) - bool(a.kernels), sum(e["p"] == "Function" for e in entries), len(entries)))


if __name__ == "__main__":
    main()
