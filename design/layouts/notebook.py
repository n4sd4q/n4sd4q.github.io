"""Notebook (vecchio bianco). A page of a Mathematica notebook on paper: one column, the text in Palatino, the labels In[n]:= and Out[n]= in the margin and the
brackets of the cells on the right; the colour of the package only in the mark and in the links.

Good for: documentation, a guide to read from top to bottom, a page that will be printed. As a front page it says little at first sight."""
import kit

FONTS = ("Text 400", "Text 400i", "Text 700", "Code 400")
COLUMN = 700                                     # the widest a figure may be, in pixels


def sized(page, source, most, height=430):
    """A figure at the size of the text around it, or larger up to `most`, within the column."""
    k = kit.scale_to_fit(page, source, COLUMN, height, most)
    return kit.figure(page, source, "light", "width:%.0fpx" % (k * kit.natural_size(page, source)[0]))


def cell(number, code, result=""):
    """An input with its result, and the labels that Mathematica would give them."""
    line = '<div class="in"><span class="tag">In[%d]:=</span><pre><code>%s</code></pre></div>' % (number, kit.plain(code.strip()))
    if not result:
        return '<div class="cell">%s</div>' % line
    return '<div class="cell">%s<div class="out"><span class="tag">Out[%d]=</span>%s</div></div>' % (line, number, result)


def largest(page, source):
    return 2.4 if kit.in_one_ink(page, source) else 1.75


def build(page):
    o = page.opening
    top = '<nav class="top page" aria-label="Main"><a href="#examples">Examples</a>%s<a href="#documentation">Documentation</a><a href="#install">Installation</a><a class="far" href="%s">GitHub</a></nav>' % (
        "".join('<a href="#%s">%s</a>' % (kit.slug(s.title), s.title) for s in kit.option(page, "sections", []) if s.kind != "prose"), page.repository)
    opening = '<header class="opening page"><h1>%s%s</h1><p class="title">%s</p><p class="about">%s</p>%s%s<div class="shown">%s</div><p class="caption">%s</p>%s</header>' % (
        kit.logo(page), page.name, kit.prose(page.title), kit.prose(page.lead), sized(page, "$" + o.formula + "$", 2, 90), cell(1, o.code), sized(page, o.result, 2.1), kit.prose(o.caption), kit.whole_input(o))
    examples = []
    for number, e in enumerate(page.examples, 2):
        remark = '<p class="caption">%s: %s</p>' % (kit.prose(e.number), kit.prose(e.unit)) if kit.option(e, "number") else ""
        examples.append('<h3>%s</h3><p>%s</p><div class="formula">%s</div>%s%s' % (kit.prose(e.title), kit.prose(e.text), sized(page, "$" + e.formula + "$", 1.75, 90), cell(number, e.code, sized(page, e.result, largest(page, e.result))), remark + kit.whole_input(e)))
    body = "\n".join([top, opening, '<main class="page"><section class="examples" id="examples"><h2>Examples</h2>%s</section>' % "\n".join(examples),
                      kit.sections(page), kit.documents(page), kit.install(page), "</main>", kit.family(page)])
    return kit.document(page, "notebook.css", FONTS, body)
