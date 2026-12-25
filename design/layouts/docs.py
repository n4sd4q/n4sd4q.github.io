"""The documentation pages of a Mathematica package: its guides, written in Markdown, its manual, written in LaTeX, and the list of its functions.
White pages for reading, whatever the layout of the front page: the text in one column, an index on the side, a field to search in all the pages.

    python3 docs.py content/fermiwick REPOSITORY -o OUT

writes OUT/guides, a page for each guide, functions.html, the stylesheet, the search; and OUT/manual, the pages of the manual. Where the sources are in the
repository is said in [sources] of content.toml. The first guide is README.md, which lists the others in groups: - Title of a group, then its pages,
- [Name](Page-Name.md): what it is about. The front page of the site is OUT/index.html (build.py)."""
import argparse
import base64
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import kit
import usage
from formulas import Formulas
from kit import option
from latex import Document, argument
from manual import Manual
from markdown import Page, anchor, blocks, inline, words
from typeset import one_ink, own_names

FONTS = ("Text 400", "Text 400i", "Text 700", "Code 400")

SEARCH = """
// the search: every section of the guides and of the manual and every function is an entry of PAGES (search.js); an entry must have all the words.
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
    var found = PAGES.filter(function (e) { return words.every(function (w) { return e.words.indexOf(w) >= 0 || e.words.indexOf(w.replace(/-/g, '') || w) >= 0
      || (/^[a-z]{3,}(-[a-z]{3,})+$/.test(w) && w.split('-').every(function (p) { return e.words.indexOf(p) >= 0; })); }); });     // third-order: third, order
    // the title that is what was typed comes first, then those that have its first word
    var rank = function (e) { return e.title === whole ? 2 : +(e.title.indexOf(words[0]) >= 0); };
    found.sort(function (a, b) { return rank(b) - rank(a); });
    found.slice(0, 12).forEach(function (e) {
      var item = list.appendChild(document.createElement('li')), link = item.appendChild(document.createElement('a'));
      link.href = '../' + e.u; link.textContent = e.t;
      item.appendChild(document.createElement('span')).textContent = e.p;
    });
    if (!found.length) list.appendChild(document.createElement('li')).textContent = 'Nothing found';
    if (found.length > 12) list.appendChild(document.createElement('li')).textContent = 'and ' + (found.length - 12) + ' more';
  }
  // the index on the side shows the page that is open
  var here = document.querySelector('aside nav [aria-current]'), aside = document.querySelector('aside');
  if (here && here.offsetTop > aside.clientHeight / 2) aside.scrollTop = here.offsetTop - 120;
  field.addEventListener('input', show);
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && !/input|textarea/i.test(document.activeElement.tagName)) { e.preventDefault(); field.focus(); }
    if (e.key === 'Escape' && document.activeElement === field) { field.value = ''; show(); }
  });
  show();
})();"""


class Site:
    """What all the documentation pages of a package share: the bar, the index on the side, the stylesheet. The pages are in OUT/guides and in OUT/manual."""

    def __init__(self, page, out):
        self.page, self.out = page, out
        self.pdfs, self.chapters = [d for d in page.documents if d.url.endswith(".pdf")], option(page.sources, "showcase")

    def bar(self, here):
        showcase = ["../guides/showcase.html"] if self.chapters else [self.near(d.url) for d in self.pdfs if d.short == "Showcase"]
        links = [("Guides", "../guides/index.html"), ("Manual", "../manual/index.html"), ("Functions", "../guides/functions.html"), *(("Showcase", url) for url in showcase),
                 ("GitHub", self.page.repository)]
        return '<div class="bar"><nav aria-label="Main"><a class="name" href="../index.html">%s<span>%s</span></a>%s</nav></div>' % (kit.logo(self.page), self.page.name, "".join(
            '<a href="%s"%s>%s</a>' % (url, ' aria-current="page"' if name == here else "", name) for name, url in links))

    def near(self, url):
        """The address of a page of the site from a page of the documentation; what is not made here (a PDF may be only on the server) keeps its whole address."""
        own = self.page.url.rstrip("/") + "/"
        file, mark, section = url[len(own):].partition("#")
        file += "index.html" if file == "" or file.endswith("/") else ""
        made = file == "index.html" or file.split("/")[0] in ("guides", "manual") or (self.out / file).exists()
        return "../" + file + mark + section if url.startswith(own) and made else url

    def side(self, title, index):
        """The search, the index of the pages, and the documents in one file."""
        pdfs = "".join('<li><a href="%s">%s</a>, %s%s</li>' % (self.near(d.url), d.short, d.kind.partition(", ")[2], ', <a href="../guides/showcase.html">by chapter</a>' if d.short == "Showcase" and self.chapters else "")
                       for d in self.pdfs)
        return """<aside><div class="search" hidden><input type="search" id="query" placeholder="Search" aria-label="Search the guides, the manual and the functions" autocomplete="off" spellcheck="false"><ul id="results" aria-live="polite"></ul></div>
<nav%s aria-label="%s">%s</nav>%s</aside>""" % (' class="names"' if title == "Functions" else ' class="whole"' if title == "Manual" and option(self.page.manual, "whole", False) else "", title, index, '<nav class="pdfs" aria-label="PDF"><h2>PDF</h2><ul>%s</ul></nav>' % pdfs if pdfs else "")

    def write(self, file, title, description, here, side, body):
        """A page: `file` is its place in OUT, guides/NAME.html or manual/NAME.html; `here` is the name in the bar of the part that it belongs to."""
        icon = base64.b64encode((self.page.folder / "logo.svg").read_bytes()).decode()
        (self.out / file).parent.mkdir(parents=True, exist_ok=True)
        (self.out / file).write_text("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
%s
<link rel="icon" href="data:image/svg+xml;base64,%s">
<link rel="stylesheet" href="../guides/docs.css">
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
<script src="../guides/search.js"></script>
<script>%s%s
</script>
</body>
</html>
""" % (html.escape(title), html.escape(description, quote=True), kit.shared(self.page, title, description, file.removesuffix("index.html")), icon, self.bar(here), side, body, kit.COPY, SEARCH), encoding="utf-8")


def humps(name):
    """A name of a function that may go on in a new line, where a word begins in it."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", "<wbr>", name)


def cut(text, most=155):
    """The beginning of a text, up to the end of a word."""
    return text if len(text) <= most else text[:most + 1].rsplit(" ", 1)[0].rstrip(",;:(–-") + " …"


def listed(folder):
    """The guides as README.md lists them: [(title of a group, [(name, file, what it is about)])]."""
    groups = []
    plain = lambda text: re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", " ".join(text.split())).replace("`", "").replace("*", "").replace("$", "")
    for m in re.finditer(r"^- (\w.*)$|^  - \[([^\]]+)\]\(([\w-]+)\.md\):[ \n]+(.*(?:\n {4,}(?!- ).*)*)", (folder / "README.md").read_text(encoding="utf-8"), re.M):
        if m.group(1):
            groups.append((m.group(1), []))
        else:
            groups[-1][1].append((m.group(2), m.group(3), plain(m.group(4))[0].upper() + plain(m.group(4))[1:]))
    return groups


def linked(body, addresses):
    """The names of the functions lead to their descriptions, {name: address}: the first mention in each section, outside the blocks of code, the titles and the
    other links; not in the entry of the function itself."""
    out = []
    for section in re.split(r'(?=<h2|<h3 class="call")', body):
        met = set(re.findall(r'\bid="([^"]*)"', section.split("</h", 1)[0]))

        def link(m):
            name = m.group(1)
            if name not in addresses or name in met or m.group(2).startswith("::"):      # name::message is a message, not a call
                return m.group(0)
            met.add(name)
            return '<code><a class="function" href="%s">%s</a>%s</code>' % (addresses[name], name, m.group(2))
        out.append(re.sub(r"<pre.*?</pre>|<a\b.*?</a>|<h\d.*?</h\d>|<code>(%s)([^<]*)</code>" % usage.NAME, lambda m: link(m) if m.group(1) else m.group(0), section, flags=re.S))
    return "".join(out)


def file_of(name):
    """The page of a guide: README.md is the first one."""
    return "index.html" if name == "README" else name.lower() + ".html"


def neighbours(pages, k):
    """The way to the pages before and after the k-th of [(name, file)]."""
    return '<nav class="near" aria-label="Previous and next">%s%s</nav>' % tuple(
        '<a class="%s" href="%s"><span>%s</span>%s</a>' % (side, pages[j][1], word, pages[j][0]) if 0 <= j < len(pages) else "<span></span>"
        for side, word, j in (("back", "Previous", k - 1), ("on", "Next", k + 1)))


def guides(site, folder, addresses):
    """A page for each guide, in the order in which README.md, the first one, lists them. Gives the entries of the search."""
    page, out, entries = site.page, site.out, []
    groups = listed(folder)
    order = [("Overview", "README")] + [(name, source) for _, items in groups for name, source, _ in items]
    about = {source: said for _, items in groups for _, source, said in items}
    missing = {p.stem for p in folder.glob("*.md")} - {source for _, source in order}
    if missing:
        raise SystemExit("docs.py: README.md does not list %s" % ", ".join(sorted(missing)))
    formulas = Formulas(page.folder / "figures" / "guides_formulas.json")

    def link(target):
        name, _, section = target.partition("#")
        if name.endswith(".md") and (folder / name).exists():
            return file_of(name[:-3]) + ("#" + section if section else "")
        return site.near(target).removeprefix("../guides/")

    def index(current, headings):
        """The guides in their groups; under the current one, its sections."""
        inside = "".join('<li><a href="#%s">%s</a></li>' % (a, html.escape(words(t))) for level, t, a in headings if level == 2)
        return "".join("<h2>%s</h2><ul>%s</ul>" % (title, "".join('<li><a href="%s"%s>%s</a>%s</li>' % (
            file_of(source), ' aria-current="page"' if source == current else "", name, "<ul>%s</ul>" % inside if source == current and inside else "") for name, source, _ in items))
            for title, items in groups)

    def picture(tag):
        get = lambda key: (re.search(r'\s%s="([^"]*)"' % key, tag, re.S) or [None, ""])[1]
        source, says = folder / get("src"), html.escape(html.unescape(" ".join(get("alt").split())), quote=True)
        if source.suffix == ".svg":                                 # a drawing goes into the page, in the ink of the text
            svg = re.sub(r'<rect [^>]*\brx="[^>]*/>', "", source.read_text(encoding="utf-8"), count=1)       # without the white card that GitHub needs on dark pages
            drawn = own_names(one_ink(re.sub(r"<style>.*?</style>\s*", "", svg[svg.index("<svg"):], flags=re.S)), source.stem).strip()
            return drawn.replace("<svg ", '<svg role="img" aria-label="%s" ' % says, 1)
        (out / "guides" / "images").mkdir(exist_ok=True)
        shutil.copyfile(source, out / "guides" / "images" / source.name)
        return '<img src="images/%s" %salt="%s" loading="lazy">' % (source.name, 'width="%s" ' % get("width") if get("width") else "", says)

    pages = []
    for name, source in order:                                      # first all the pages, so that their formulas are typeset in one run
        text = (folder / (source + ".md")).read_text(encoding="utf-8")
        if source == "README":                                      # its title, and the note for those who read it on GitHub
            text = re.sub(r"\A# .*\n\s*(> .*\n)*", "", text)
        pages.append((name, source, Page(text, link, picture, formulas)))
    for k, (name, source, text) in enumerate(pages):
        title = "Guides" if source == "README" else name
        body = formulas.fill("<h1>%s</h1>\n%s\n%s" % (title, linked(text.html, addresses), neighbours([(n, file_of(s)) for n, s, _ in pages], k)))
        site.write("guides/" + file_of(source), "%s: %s" % (page.name, title), cut(about.get(source) or words(text.texts[0][1]) or title), "Guides",
                   site.side("Guides", index(source, text.headings)), body)
        entries += [entry("guides/" + file_of(source), a, words(next(t for _, t, b in text.headings if b == a)) if a else title, title if a else "Guide", title + " " + said)
                    for a, said in text.texts]
    formulas.save()
    site.index = index(None, ())
    return entries


def entry(file, section, title, page, said):
    """A result of the search: its address, its title, the page where it is, and the words that find it, each once."""
    return {"u": file + ("#" + section if section else ""), "t": title, "p": page, "k": " ".join(dict.fromkeys(re.sub(r"[^\w$.'’‐–-]+", " ", said.lower()).split()))}


def by_task(folder, names):
    """The table of the FAQ that says which function one needs for what, its names as links: a newcomer knows the task, not the function."""
    faq = folder / "FAQ.md"
    found = faq.exists() and re.search(r"^## Which function[^\n]*\n(.*?)(?=^## |\Z)", faq.read_text(encoding="utf-8"), re.S | re.M)
    table = found and next((body for kind, body in blocks(found.group(1)) if kind == "table"), None)
    if not table:
        return ""
    cell = lambda text: re.sub(r"<code>([^<]*)</code>", lambda m: "<code>%s</code>" % re.sub(usage.NAME, lambda n: '<a href="#%s">%s</a>' % (
        n.group(0), n.group(0)) if n.group(0) in names else n.group(0), m.group(1)), inline(text, lambda address: "faq.html" if address.startswith("#") else re.sub(r"\.md(?=#|$)", ".html", address.lower()), None))
    return '<h2 id="by-task">By task</h2>\n<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>\n' % (
        "".join("<th>%s</th>" % cell(c) for c in table[0]), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % cell(c) for c in row) for row in table[1:]))


def example(manual, document, name):
    """The example of a function in the manual, with what it needs from those before it, and what it gave."""
    title = manual.first(name)
    if not title:
        return ""
    kind = manual.output(title)
    return document.code_block(manual.alone(title)) + (document.output(title, kind).replace('src="pictures/', 'src="../manual/pictures/') if kind else "")


def functions(site, folder, kernels, manual, document):
    """What each function does: first the table by task, then the messages in groups, with links between them, each with an example and the way to its entry in the
    manual. Gives the entries of the search."""
    page = site.page
    groups = usage.groups_of(kernel.read_text(encoding="utf-8") for kernel in kernels)
    names = {name for items in groups.values() for name, _ in items}
    index = "".join('<h2><a href="#%s">%s</a></h2><ul>%s</ul>' % (anchor(g), html.escape(g), "".join('<li><a href="#%s">%s</a></li>' % (n, n) for n, _ in items)) for g, items in groups.items())
    loading = option(page.install, "loading") or " ".join(dict.fromkeys(step.code.split("\n")[0] for step in page.install.steps if step.code.startswith("Needs")))
    body = "<h1>Functions</h1>\n<p>What each of the %d functions and variables of %s does, by task and by name, with an example. The text is the one that <code>?</code> prints in Mathematica, as in <code>?%s</code>. %s</p>\n" % (
        len(names), page.name, next(iter(groups.values()))[0][0], kit.prose("The options and the details are in the [manual](../manual/index.html). The examples run after ``%s``." % loading))
    body += by_task(folder, names)

    def described(name, text):
        more = '<a class="more" href="../manual/%s">Manual</a>' % document.address[name] if name in document.address else ""
        return '<div class="entry" id="%s"><h3><a href="#%s">%s</a>%s</h3>%s%s</div>' % (name, name, name, more, usage.described(text, names, name), example(manual, document, name))
    body += "\n".join('<section><h2 id="%s">%s</h2>\n%s</section>' % (anchor(g), html.escape(g), "\n".join(described(n, text) for n, text in items)) for g, items in groups.items())
    site.write("guides/functions.html", "%s: functions" % page.name, "What each of the %d functions and variables of %s does" % (len(names), page.name), "Functions",
               site.side("Functions", index), document.formulas.fill(body))
    return [entry("guides/functions.html", n, n, "Function", n + " " + text) for items in groups.values() for n, text in items]


def manual_pages(site, document, addresses):
    """The manual: a page for each section after a first one with the contents, or one page for all of it. Gives the entries of the search."""
    page, entries = site.page, []
    title = lambda p: ("%s. " % p.number if p.number else "") + p.plain
    listed = [("Contents", "index.html")] * (not document.whole) + [(title(p), p.file) for p in document.pages if not document.whole]

    def in_parts(items, before):
        """The sections in the parts of the manual, [manual] parts: [title, number of its first section]. `before`: how many of the items come before the first section."""
        starts = [("", 0)] + [(name, k - 1 + before) for name, k in option(page.manual, "parts", [])]
        ends = [k for _, k in starts[1:]] + [len(items)]
        return [(name, items[k:end]) for (name, k), end in zip(starts, ends) if items[k:end]]

    def under(p):
        """The sections of a page, and the functions that each one describes."""
        return "".join("%s%s" % ('<li><a href="#%s">%s</a>' % (heading[2], html.escape(heading[1])) if heading else "<li>", (
            '<ul class="calls">%s</ul>' % "".join('<li><a href="#%s">%s</a></li>' % (n, humps(n)) for n in names) if names and not (heading and names == [heading[1]]) else "") + "</li>") for heading, names in p.under)

    def index(current):
        if document.whole:
            return "<ul>%s</ul>" % under(document.pages[0])
        return "".join("%s<ul>%s</ul>" % ("<h2>%s</h2>" % part if part else "", "".join('<li><a href="%s"%s>%s</a>%s</li>' % (file, ' aria-current="page"' if file == current else "", html.escape(name), "".join(
            "<ul>%s</ul>" % under(p) for p in document.pages if p.file == file == current and p.under)) for name, file in items)) for part, items in in_parts(listed, 1))
    if not document.whole:
        inside = lambda p: ['<a href="%s#%s">%s</a>' % (p.file, h[2], html.escape(h[1])) for h, _ in p.under if h] or ['<a href="%s#%s"><code>%s</code></a>' % (p.file, n, humps(n)) for _, names in p.under for n in names]
        contents = "\n".join('%s<ul class="contents">%s</ul>' % ("<h2>%s</h2>\n" % part if part else "", "".join('<li><a href="%s">%s</a>%s</li>' % (
            p.file, html.escape(title(p)), "<span>%s</span>" % " · ".join(inside(p)) if p.under else "") for p in items)) for part, items in in_parts(document.pages, 0))
        first = "<h1>Manual</h1>\n<p>%s</p>\n%s\n%s" % (kit.prose(page.manual.lead), contents, neighbours(listed, 0))
        site.write("manual/index.html", "%s: manual" % page.name, kit.bare(page.manual.lead), "Manual", site.side("Manual", index("index.html")), first)
    for k, p in enumerate(document.pages):
        head = "<h1>Manual</h1>\n<p>%s</p>" % kit.prose(page.manual.lead) if document.whole else '<h1>%s%s</h1>' % ('<span class="number">%s</span>' % p.number if p.number else "", document.inline(p.title))
        body = document.formulas.fill("%s\n%s\n%s" % (head, linked(p.html, {n: a.removeprefix(p.file) if a.startswith(p.file + "#") else a for n, a in addresses.items()}),
                                                      "" if document.whole else neighbours(listed, k + 1)))
        said = cut(" ".join(next((s for _, s in p.texts if len(s) > 40), p.plain).split()))
        site.write("manual/" + p.file, "%s manual%s" % (page.name, ": " + p.plain if p.plain else ""), kit.bare(page.manual.lead) if document.whole else said, "Manual", site.side("Manual", index(p.file)), body)
        words_of = {a: t for _, t, a in p.headings}
        for a, s in p.texts:
            entries.append(entry("manual/" + p.file, a, words_of.get(a) or (s.split("  ")[0].split(",")[0] if a else p.plain or "Manual"), "Manual" + (": " + p.plain if a and p.plain else ""), p.plain + " " + s))
    for name, picture in document.pictures.items():
        (site.out / "manual" / "pictures").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(picture, site.out / "manual" / "pictures" / (name + ".svg"))
    return entries


def showcase(site, document, source):
    """The showcase of a package is one document, a PDF to read in order: a page with its chapters, each of which opens it where it begins. The chapters are read in
    its LaTeX source, the pages where they begin in the PDF, beside it. Gives the entries of the search."""
    page, pdf = site.page, next(d for d in site.pdfs if d.short == "Showcase")
    found = subprocess.run(["pdfinfo", "-dests", source.with_suffix(".pdf")], capture_output=True, text=True, check=True).stdout
    begins = {name: int(number) for number, name in re.findall(r'^\s*(\d+) .*"((?:sub)?section\.[\w.]+)"', found, re.M)}
    parts, number, count = [], 0, 0
    text = re.sub(r"(?<!\\)%[^\n]*", "", source.read_text(encoding="utf-8")).split(r"\begin{document}", 1)[1].replace(r"\renewcommand{\section}", "")
    for m in re.finditer(r"\\(partheading|section|subsection)(?![a-zA-Z*])", text):
        title, k = argument(text, m.end())
        if m.group(1) == "partheading":
            parts.append((argument(text, k)[0], []))
        elif m.group(1) == "section":
            number, count = number + 1, 0
            parts[-1][1].append((number, title, begins["section.%d" % number], []))
        else:
            count += 1
            parts[-1][1][-1][3].append((title, begins["subsection.%d.%d" % (number, count)]))
    leads = lambda said, at: '<a href="%s#page=%d">%s</a>' % (site.near(pdf.url), at, said)
    chapters = "\n".join('<h2 id="%s"><a href="#%s">%s</a></h2>\n<ul class="contents">%s</ul>' % (anchor(name), anchor(name), name, "".join('<li>%s<span class="at">%d</span>%s</li>' % (
        leads("%d. %s" % (n, document.inline(title)), at), at, "<span>%s</span>" % " · ".join(leads(document.inline(t), a) for t, a in inside) if inside else "") for n, title, at, inside in items))
        for name, items in parts)
    lead = kit.prose(page.showcase.lead.replace("{pages}", re.search(r"\d+", pdf.kind).group(0)).replace("{pdf}", site.near(pdf.url)))
    site.write("guides/showcase.html", "%s: the chapters of the showcase" % page.name, kit.bare(lead), "Showcase", site.side("Guides", site.index),
               document.formulas.fill("<h1>Showcase</h1>\n<p>%s</p>\n%s" % (lead, chapters)))
    return [entry("guides/showcase.html", anchor(name), document.words(title), "Showcase", " ".join([document.words(title)] + [document.words(t) for t, _ in inside]))
            for name, items in parts for _, title, _, inside in items]


def main():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("content", type=Path, help="the folder of the content of the site (content.toml, logo.svg)")
    arguments.add_argument("repository", type=Path, help="the folder of the package, with the sources named in content.toml")
    arguments.add_argument("-o", "--output", required=True, type=Path)
    a = arguments.parse_args()
    page = kit.load(a.content)
    sources, site = page.sources, Site(page, a.output)
    for part in ("guides", "manual"):
        shutil.rmtree(a.output / part, ignore_errors=True)
        (a.output / part).mkdir(parents=True)
    folder, kernels = a.repository / sources.guides, [a.repository / k for k in sources.kernels]
    names = {name for items in usage.groups_of(k.read_text(encoding="utf-8") for k in kernels).values() for name, _ in items}
    document = Document(a.repository / sources.manual, Formulas(a.content / "figures" / "manual_formulas.json"), option(page.manual, "whole", False), option(page.manual, "leave", ()), names,
                        a.content / "figures" / "manual")
    entries = guides(site, folder, {name: "functions.html#" + name for name in names})
    entries += functions(site, folder, kernels, Manual(a.repository / sources.manual), document)
    entries += manual_pages(site, document, document.address)
    if site.chapters:
        entries += showcase(site, document, a.repository / site.chapters)
    document.formulas.save()
    (a.output / "guides" / "search.js").write_text("// what the search of the documentation looks at: address, title, page, words\nvar PAGES = %s;\n" % json.dumps(entries, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (a.output / "guides" / "docs.css").write_text(kit.faces(*FONTS) + "\n" + kit.variables(page.colours) + "\n" + (kit.HERE / "docs.css").read_text(encoding="utf-8"), encoding="utf-8")
    count = lambda part: len(list((a.output / part).glob("*.html")))
    print("%s: %d guides, %d functions, %d pages of the manual, %d entries of the search" % (a.output, count("guides") - 1, len(names), count("manual"), len(entries)))


if __name__ == "__main__":
    main()
