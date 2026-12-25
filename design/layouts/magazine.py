"""Magazine (rivista). White pages and flat blocks of colour, titles in a heavy serif. The opening is a cover in the colour of the package, with the contents;
beside it the formula, the line that one types and its result. Then every example in one of four compositions, chosen from its content:

    full    the title across the page, below it the formula on the left, line and result on the right; a long formula stands above the line, and the title on the left
    pair    two halves, one on a coloured ground; titles, formulas, lines and results are level. Only for results that are read well in half a page
    band    a band of colour, with a very large formula, then line and result side by side
    side    title, formula, line and comment on the left, a large picture on the right

Good for: up to ten examples of different kinds, to be read one after the other, with room for long formulas and rich pictures. Everything is in sight: the page is long.
A content may choose for one example: fit.magazine.composition = "band"; and fit.magazine.most = 3 is the largest scale of its result."""
import re
from itertools import groupby
from types import SimpleNamespace

import kit

FONTS = ("Titling 500", "Titling 800", "Text 400", "Text 400i", "Mono 500")
GREEK = "Code 500"                               # lends its Greek letters to the typed lines that have some: Mono has none

# The page is drawn 1440 pixels wide: twelve columns of 95 pixels, 20 between them, margins of 40. The stylesheet makes every measure follow the window, so that
# what fits here fits on any window of 960 pixels or more; on a narrower one the page is a single column.
#
# The room for each part of an example, as (width, height, largest scale); for the typed line the last number is the largest size of its letters, and where the slab reaches
# the right edge the width leaves 30 pixels for the bar that scrolls the window.
# A result is "ink" when it is a formula or a drawing in one ink, and a "picture" otherwise: that one has small letters of its own, and stays nearer to its size.
ROOM = {
    "opening": {"formula": (740, 105, 3.4), "line": (728, 80, 22), "ink": (740, 400, 4.0), "picture": (740, 400, 2.55)},
    "full":    {"formula": (880, 130, 4.6), "line": (844, 130, 30), "ink": (880, 470, 5.6), "picture": (900, 420, 3.5)},
    "band":    {"formula": (1360, 190, 8.6), "line": (759, 100, 29), "ink": (535, 205, 7.0), "picture": (535, 380, 2.8)},
    "side":    {"formula": (545, 110, 3.8), "line": (535, 100, 25), "ink": (750, 560, 5.0), "picture": (750, 750, 2.4)},
}
LEFT_COLUMN = (420, 130, 4.6)                    # of a full page, for a formula that stands beside the line and not above it
HALF_A_BAND = 760                                # a formula within this width leaves the right side of a band to the result
TALL_FORMULA = (740, 150, 4.6)                   # in the opening, over a result lower than LOW
LOW = 200

SMALLEST_LETTERS = 16.5                          # of a typed line: 12 pixels on a window of 1024
LINE_HEIGHT = 1.45
AS_THE_TEXT = 1.9                                # at this scale the letters of a picture, 10 points in LaTeX, are as large as those of the text
VERY_LARGE = 6                                   # the scale that makes a result worth a band
READABLE = 2.15                                  # a formula or a drawing smaller than this in half a page gets the whole page, if it grows there
VERY_WIDE = 2.6                                  # width over height of a picture that wants the wide column of a full page


def room_in_half(columns):
    """The room in half a page: the two halves of a pair have 6 and 6 columns, or 7 and 5, or 5 and 7."""
    width = 115 * columns - 46
    return {"formula": (width, 92, 3.6), "line": (width - 60, 80, 23), "ink": (width, 190, 4.8), "picture": (width - 34, 385, 2.8)}


# ---------- how large the parts of an example can be ----------

def is_photograph(page, source):
    return not kit.is_latex(source) and kit.file_of(page, source, "light").suffix != ".svg"


def nature(page, source):
    return "ink" if kit.in_one_ink(page, source) and not is_photograph(page, source) else "picture"


def scale_of_formula(page, thing, room):
    return kit.scale_to_fit(page, "$" + thing.formula + "$", *room)


def size_of_letters(code, room):
    """The longest line fits the width of its slab; a piece of many lines has smaller letters, so that the slab stays low."""
    width, height, most = room
    low = height / (LINE_HEIGHT * len(code.strip().splitlines()))
    return min(kit.code_size(code, width, most), max(low, SMALLEST_LETTERS))


def line_fits(code, room):
    """True if the longest line fits the width of its slab with letters that can still be read."""
    return kit.code_size(code, room["line"][0], SMALLEST_LETTERS) == SMALLEST_LETTERS


def measure(page, thing, room):
    """The scale of the formula, the size of the typed letters and the scale of the result, for an example or for the opening, in the room of a composition."""
    width, height, most = room[nature(page, thing.result)]
    most = kit.option(kit.hints(thing, "magazine"), "most", most)
    return SimpleNamespace(formula=scale_of_formula(page, thing, room["formula"]), letters=size_of_letters(thing.code, room["line"]),
                           result=kit.scale_to_fit(page, thing.result, width, height, most))


# ---------- the HTML of an example, the same in every composition ----------

def scaled(page, source, tone, scale, classes=""):
    """A figure that carries its own width and its scale: the stylesheet makes of them the width on the window."""
    return kit.figure(page, source, tone, "--w:%.1f;--k:%.2f" % (kit.natural_size(page, source)[0], scale), 'class="drawn%s"' % classes)


def result(page, thing, tone, scale):
    """The figure of a result; with `narrow` in the content also the same result arranged for a phone, and the stylesheet shows one of the two."""
    slim = kit.option(thing, "narrow")
    return scaled(page, thing.result, tone, scale, " roomy" if slim else "") + (scaled(page, slim, tone, scale, " slim") if slim else "")


def title(text, tag="h2"):
    """A title that carries the length of its longest word: it may take several lines, but a word must fit in one."""
    longest = max(len(word) for word in kit.bare(text).replace("-", " ").replace("–", " ").split())
    return '<%s style="--longest:%d">%s</%s>' % (tag, longest, kit.prose(text), tag)


def parts(page, thing, tone, size, caption=""):
    """The formula, the line that one types, with the complete input closed under it, and the result: always in this order. The labels say it once, in the opening;
    below only a result that needs a name has one."""
    label = lambda text: '<span class="label">%s</span>' % kit.prose(text) if text else ""
    first = thing is page.opening
    return """<div class="formula">%s%s</div>
<div class="typed" style="--size:%.1f;--characters:%d">%s<pre><code>%s</code></pre>%s</div>
<figure class="result %s">%s%s%s</figure>""" % (
        label("Formula" if first else ""), scaled(page, "$" + thing.formula + "$", tone, size.formula),
        size.letters, kit.longest_line(thing.code), label("Input"), kit.plain(thing.code.strip()).replace("-&gt;", '<span class="arrow">-&gt;</span>'), kit.whole_input(thing),
        nature(page, thing.result), label(kit.option(thing, "label", "Result" if first else "")), result(page, thing, tone, size.result), caption)


def example(page, e, classes, ground, size):
    """Title, formula, line, result, comment, on a ground that also decides which version of the figures is shown."""
    tone = "light" if ground in ("white", "tint") else "dark"
    number = '<p class="number">%s<small>%s</small></p>' % (kit.prose(e.number), kit.prose(e.unit)) if kit.option(e, "number") else ""
    return '<section class="example %s on-%s" id="%s">\n%s\n%s\n<div class="comment"><p>%s</p>%s</div>\n</section>' % (
        classes, ground, kit.slug(e.title), title(e.title), parts(page, e, tone, size), kit.prose(e.text), number)


# ---------- the compositions ----------

def full(page, examples, ground):
    """The formula stands beside the line, in the narrow column, if it keeps its size there."""
    e = examples[0]
    size = measure(page, e, ROOM["full"])
    beside = scale_of_formula(page, e, LEFT_COLUMN)
    if beside < 0.85 * size.formula:
        return example(page, e, "full above", ground, size)
    size.formula = beside
    return example(page, e, "full beside", ground, size)


def pair(page, examples, ground):
    """The half with the longer line is wider, because a line cannot be broken and a picture can be smaller. Formulas and lines have the same size on both sides."""
    first, second = examples
    columns = 6
    if kit.longest_line(first.code) > 1.3 * kit.longest_line(second.code):
        columns = 7
    if kit.longest_line(second.code) > 1.3 * kit.longest_line(first.code):
        columns = 5
    one, other = measure(page, first, room_in_half(columns)), measure(page, second, room_in_half(12 - columns))
    one.formula = other.formula = min(one.formula, other.formula)
    one.letters = other.letters = min(one.letters, other.letters)
    return '<div class="pair" style="--first:%d">\n%s\n%s\n</div>' % (columns, example(page, first, "half", ground, one), example(page, second, "half", "white", other))


def band(page, examples, ground):
    """A long formula crosses the page; beside a short one there is room for the result."""
    e = examples[0]
    size = measure(page, e, ROOM["band"])
    width = size.formula * kit.natural_size(page, "$" + e.formula + "$")[0]
    return example(page, e, "band" if width > HALF_A_BAND else "band short", ground, size)


def side(page, examples, ground):
    """The coloured ground is only that of the result."""
    return example(page, examples[0], "side", ground, measure(page, examples[0], ROOM["side"]))


COMPOSITIONS = {"full": full, "pair": pair, "band": band, "side": side}


# ---------- the choice of the compositions and of their grounds ----------

def composition_for(page, e):
    """The composition that an example asks for; "pair" if it can share the page with another one."""
    wish = kit.option(kit.hints(e, "magazine"), "composition")
    if wish and wish not in COMPOSITIONS:
        raise SystemExit("%s: there is no composition called %s in magazine: %s" % (page.folder, wish, ", ".join(COMPOSITIONS)))
    if wish:
        return wish
    half = room_in_half(6)
    width, height = kit.natural_size(page, e.result)
    # a picture whose letters would be smaller than the text in half a page: it needs a side of the page, or all of it
    if nature(page, e.result) == "picture" and kit.scale_to_fit(page, e.result, *half["picture"]) < AS_THE_TEXT:
        return "side" if width < VERY_WIDE * height and line_fits(e.code, ROOM["side"]) else "full"
    # a long formula, or many diagrams: small in half a page, they grow on the whole one
    if nature(page, e.result) == "ink":
        there, here = kit.scale_to_fit(page, e.result, *ROOM["full"]["ink"]), kit.scale_to_fit(page, e.result, *half["ink"])
        if here < READABLE and there > 1.15 * here:
            return "full"
    # a formula so short that it can be set very large
    if kit.is_latex(e.result) and kit.scale_to_fit(page, e.result, *ROOM["band"]["ink"]) > VERY_LARGE and line_fits(e.code, ROOM["band"]):
        return "band"
    # half a page is enough if the line fits its slab, and the letters of the formula are not smaller than those of the text
    return "pair" if line_fits(e.code, half) and scale_of_formula(page, e, half["formula"]) >= AS_THE_TEXT else "full"


def compose(page):
    """The examples in their order, as [(composition, examples), ...]. Those that can share the page go two by two; of an odd number of them, the first has a full page."""
    blocks = []
    for name, run in groupby(page.examples, key=lambda e: composition_for(page, e)):
        run = list(run)
        if name == "pair" and len(run) % 2:
            blocks.append(("full", [run.pop(0)]))
        number = 2 if name == "pair" else 1
        blocks += [(name, run[k:k + number]) for k in range(0, len(run), number)]
    return blocks


def grounds_for(page, name, source):
    """The coloured grounds on which a result can stand in a composition, the best first: one ink on the two colours of the package, a picture in colours, which is drawn twice,
    for the dark and for the light, on the night. A photograph stays on white."""
    if is_photograph(page, source) or name == "full" and nature(page, source) == "picture":
        return []
    if nature(page, source) == "picture":
        return ["night"]
    return [] if name == "side" else ["deep", "main"]


def choose_grounds(page, blocks):
    """The ground of every composition: the first coloured one that does not touch the same colour above or below, or white. The choice begins where there is less of it."""
    sections = kit.option(page, "sections", [])
    above = "main"                               # the cover
    below = "main"                               # the installation, or the first section if there is one
    if sections:
        below = "tint" if sections[0].kind in ("terms", "table") else "white"
    grounds = [above] + ["white"] * len(blocks) + [below]
    for name in ("side", "band", "pair", "full"):
        for k, block in enumerate(blocks, 1):
            # a full page is coloured only between two white ones: the colour is a pause in the reading, not the rule
            if block[0] == name and (name != "full" or grounds[k - 1] == grounds[k + 1] == "white"):
                free = [g for g in grounds_for(page, name, block[1][0].result) if g not in (grounds[k - 1], grounds[k + 1])]
                grounds[k] = free[0] if free else "white"
    return grounds[1:-1]


# ---------- the page ----------

def bar(page):
    """The name, the links to the parts of the page, to its documentation and to the repository, the relatives, the button."""
    link = '<a%s href="%s">%s</a>'
    links = [link % ("", "#examples", "Examples")]
    showcase = "guides/showcase.html" if kit.option(page.sources, "showcase") else next((d.url for d in page.documents if kit.option(d, "short") == "Showcase"), "#documentation")
    documents = [("Guides", "guides/index.html"), ("Manual", "manual/index.html"), ("Functions", "guides/functions.html"), ("Showcase", showcase)]
    links += [link % (' class="more"', file, name) for name, file in documents]                       # on a phone the list of the documents, at the end of the page, is enough
    links += [link % (' class="less"', "#documentation", "Documentation"), link % ("", page.repository, "GitHub")]
    relatives = [link % ("", r.url, r.name) for r in kit.option(page, "family", [])]
    return """<nav class="bar on-white" aria-label="Main"><a class="name" href="#">%s%s</a>
<div class="links">%s</div><div class="relatives"><div>%s</div></div><a class="button" href="#install">Install</a></nav>""" % (kit.logo(page), page.name, "".join(links), "".join(relatives))


def opening(page):
    """The cover with title and contents; beside it, on the plate, formula, line and result."""
    o = page.opening
    size = measure(page, o, ROOM["opening"])
    if size.result * kit.natural_size(page, o.result)[1] < LOW:
        size.formula = scale_of_formula(page, o, TALL_FORMULA)
    contents = "".join('<li><a href="#%s">%s</a></li>' % (kit.slug(e.title), kit.prose(e.title)) for e in page.examples)
    caption = "<figcaption>%s</figcaption>" % kit.prose(o.caption)
    return """<header class="opening" id="opening">
<div class="cover on-main"><div>%s<p class="lead">%s</p></div><nav aria-label="Examples"><ul>%s</ul></nav></div>
<div class="plate on-white">%s</div>
</header>""" % (title(page.title, "h1"), kit.prose(page.lead), contents, parts(page, o, "light", size, caption))


def build(page):
    blocks = compose(page)
    examples = [COMPOSITIONS[name](page, together, ground) for (name, together), ground in zip(blocks, choose_grounds(page, blocks))]
    body = "\n".join([bar(page), opening(page), '<main>\n<div id="examples">', *examples, "</div>",
                      kit.sections(page), kit.install(page), kit.documents(page), "</main>", kit.family(page)])
    return document(page, body)


def document(page, body, stylesheets=("magazine.css",), script=""):
    """The page, with the Greek letters of the typed lines only if there are some."""
    typed = "".join(re.findall(r"<code>(.*?)</code>", body, re.S))
    return kit.document(page, stylesheets, FONTS if typed.isascii() else FONTS + (GREEK,), body, script)
