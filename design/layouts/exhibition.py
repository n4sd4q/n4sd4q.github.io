"""Exhibition (mostra). A dark opening with the name of the package as large as its wall; then every example in a room of its own, as wide as the window,
where everything is large: the title, the formula, the line that one types, on a slab that crosses the room, and the result. The other sections are rooms too.

A room has always the same five parts in the same order: title, formula, line, result, comment. The stylesheet hangs them in one of four ways:
    wide       title and formula face each other, the line crosses the window, the comment is beside the result, or below it if the result is long
    triptych   formula, line and result side by side, each on its panel; title and comment above them
    offset     the title in a narrow column, the work in a wide one
    split      the line runs from the left edge towards the result, which fills the other half of the window

The composition, the ground and the sizes follow from the content. An example may ask for something else in content.toml:
    fit.exhibition.composition = "split"       one of the four above
    fit.exhibition.ground = "night"            white, tint, deep, main or night
    fit.exhibition.most = 5                    how many pixels a point of its result may become, in a window of 1440 (for the opening as well)

Good for: four to eight examples that do not look like each other, each with something worth seeing large. With many small ones the page becomes long: see night."""
import re
from functools import lru_cache

from PIL import ImageFont

import kit

FONTS = ("Grotesque 600", "Grotesque 700", "Text 400", "Text 400i", "Mono 500")

# Lengths are in hundredths of the window: a room keeps its proportions in every window, and exhibition.css turns them into pixels.
MARGIN = 2.8                                     # to the left and to the right of everything
FULL = 100 - 2 * MARGIN                          # from margin to margin
PIXEL = 100 / 1440                               # one pixel of the window for which the page is drawn
PHONE = (350, 420)                               # on a phone, the frame of a figure: this one in pixels

# How many pixels a point of a figure may become. A formula stands any enlargement; the lines of a drawing grow thick; a picture has small letters of its own;
# a photograph stops where its pixels are as large as those of the screen.
IN_A_ROOM = {"formula": 13.5, "drawing": 7, "picture": 3.7, "photograph": 4 / 3}
IN_THE_OPENING = {"formula": 9, "drawing": 5, "picture": 2.7, "photograph": 4 / 3}
ON_A_PHONE = {"formula": 6, "drawing": 3.5, "picture": 2.2, "photograph": 4 / 3}

GROUNDS = {"white": "light", "tint": "light", "deep": "dark", "main": "dark", "night": "dark"}


def wish(e, name, possible):
    """What an example asks of this layout, or nothing."""
    value = kit.option(kit.hints(e, "exhibition"), name)
    if value and value not in possible:
        raise SystemExit('"%s": fit.exhibition.%s is "%s", but it can only be %s' % (e.title, name, value, ", ".join(possible)))
    return value


# ---------- how large a thing may be ----------

def kind(page, source):
    """What a figure is: a formula and a drawing take the colour of the text around them, a picture and a photograph have colours of their own."""
    if kit.is_latex(source):
        return "formula"
    path = kit.file_of(page, source, "light")
    if path.suffix != ".svg":
        return "photograph"
    return "drawing" if "currentColor" in path.read_text(encoding="utf-8") else "picture"


def in_one_ink(page, source):
    return kind(page, source) in ("formula", "drawing")


def fitted(page, source, width, height, most):
    """The width that a figure takes in a frame of width x height."""
    return kit.scale_to_fit(page, source, width, height, most * PIXEL) * kit.natural_size(page, source)[0]


def facing(page, formula, width, height, most, whole):
    """The width of a formula beside something else: within `width`, or within the `whole` room if it is so long that its letters would be small."""
    return max(fitted(page, formula, width, height, most), fitted(page, formula, whole, height, 3))


def on_a_phone(page, source, most):
    """The same on a phone, in pixels."""
    return "%.0fpx" % (kit.scale_to_fit(page, source, *PHONE, most) * kit.natural_size(page, source)[0])


def border(page, source):
    """The empty border that LaTeX leaves around a figure (3 points, see typeset.py), in percent of its width. The stylesheet takes it away, so that
    a formula begins exactly under the first letter of the title, however large it is."""
    return 0 if kind(page, source) == "photograph" else 100 * 3 / kit.natural_size(page, source)[0]


@lru_cache
def typeface(name):
    return ImageFont.truetype(kit.HERE / "fonts" / (name + ".woff2"), 1000)


def ems(text, face="grotesque-700"):
    """The width of a text, in units of the size of its letters, measured on the typeface itself."""
    return typeface(face).getlength(kit.bare(text)) / 1000


def title_size(title, width, most):
    """The longest word must fit in its column."""
    return min(most, width / max(ems(word) for word in title.split(" ")))


def line_size(code, width, most, height=7.6):
    """The longest line fits its slab, and all the lines together are not higher than `height`, or the slab would be a wall of text."""
    lines = len(code.strip().splitlines())
    return kit.code_size(code, width, min(most, max(1.3, height / lines)))


def number_size(e, width, most):
    return min(most, width / ems(e.number, "text-400")) if kit.option(e, "number") else 0


# ---------- the four compositions: what each one asks of an example, and the sizes that it gives ----------

def suitable(page, e):
    """The compositions that suit an example. Wide suits all of them, the others ask for something."""
    width, height = kit.natural_size(page, e.result)
    shape = width / height
    one_ink = in_one_ink(page, e.result)
    longest, lines = kit.longest_line(e.code), len(e.code.strip().splitlines())
    names = ["wide"]
    # three things side by side: few and short lines, a result that is not too long, no number to show
    if longest <= 40 and lines <= 3 and shape <= (5 if one_ink else 2) and not kit.option(e, "number"):
        names.append("triptych")
    # the narrow column takes room from the work: a formula does not suffer from it, a picture or a long row of diagrams would
    if one_ink and shape <= 5 and longest <= 62:
        names.append("offset")
    # the result has half of the window, which is about square
    if longest <= 57 and shape <= (2.5 if one_ink else 1.7):
        names.append("split")
    return names


def wide(page, e, formula, most):
    narrow, gap, high = 22, 5, 33                                                 # the narrowest comment, the space beside it, the height of the result
    beside = fitted(page, e.result, FULL - gap - narrow, high, most)
    alone = fitted(page, e.result, FULL, high, most)
    small = beside < 5 * PIXEL * kit.natural_size(page, e.result)[0]              # less than five pixels for a point
    below = small and alone > 1.25 * beside
    comment = min(32, max(narrow, FULL - gap - beside))
    formula_width = facing(page, formula, 42, 10.2, 5.5, FULL - gap - min(48, 5 * ems(e.title)))     # what a title on one line leaves
    return "wide below" if below else "wide", {
        "title": title_size(e.title, FULL - formula_width - 4, 5), "formula": formula_width, "line": line_size(e.code, FULL, 3.1),
        "result": alone if below else beside, "comment": comment, "number": number_size(e, comment, 5 if below else 13)}


def triptych(page, e, formula, most):
    formula_width = fitted(page, formula, 20.4, 9, 4.5)
    line = line_size(e.code, 34.4, 1.68)
    first = formula_width + 2 * MARGIN                                            # the panels are as wide as what they hold, the rest is for the result
    second = 0.602 * line * kit.longest_line(e.code) + 2 * MARGIN
    third = 100 - first - second
    return "triptych", {
        "title": title_size(e.title, 55, 5), "formula": formula_width, "line": line, "result": fitted(page, e.result, third - 2 * MARGIN, 28, most),
        "number": number_size(e, 35, 5), "columns": "%.2ffr %.2ffr %.2ffr" % (first, second, third)}


def offset(page, e, formula, most):
    column, indent = 30, 5                                                        # the narrow column, and how far the work is from it
    work = 100 - column - indent - MARGIN
    return "offset", {
        "title": title_size(e.title, column - MARGIN, 4.4), "formula": facing(page, formula, 48, 9, 4.9, work), "line": line_size(e.code, work, 2.5),
        "result": fitted(page, e.result, 58, 27, most), "number": number_size(e, column - MARGIN, 7)}


def split(page, e, formula, most):
    wanted = 0.602 * 1.62 * kit.longest_line(e.code) + 2 * MARGIN                 # the half that holds the line grows with it, up to a point
    first = min(54, max(46, wanted))
    column = first - 2 * MARGIN
    return "split", {
        "title": title_size(e.title, column, 5), "formula": fitted(page, formula, column, 9, 4.2), "line": line_size(e.code, column, 2.05),
        "result": fitted(page, e.result, 100 - first - 2 * MARGIN, 47, most), "number": number_size(e, column, 9),
        "columns": "%.2ffr %.2ffr" % (first, 100 - first)}


COMPOSITIONS = {"wide": wide, "triptych": triptych, "offset": offset, "split": split}


def measure(page, e, composition):
    """The class of the room of an example in a composition, and all its sizes."""
    most = kit.option(kit.hints(e, "exhibition"), "most", IN_A_ROOM[kind(page, e.result)])
    return COMPOSITIONS[composition](page, e, "$" + e.formula + "$", most)


# ---------- the rhythm of the page: which composition, and on which ground ----------

def worth(sequence, sizes):
    """How good a sequence of compositions is. Each room is worth the size of its result, 1 if it is the largest that it can be; a composition that
    comes back costs 1 if it is that of the room before, 1/2 if there is a room between the two, and so on."""
    total = 0
    for place, name in enumerate(sequence):
        total += sizes[place][name]
        for distance in range(1, place + 1):
            if sequence[place - distance] == name:
                total -= 1 / distance
                break
    return total


def choose_compositions(page):
    """The best sequence among those that suit the examples. It grows by one example at a time, and only the best beginnings go on: with many examples
    the sequences would be millions."""
    sizes = []
    for e in page.examples:
        asked = wish(e, "composition", COMPOSITIONS)
        widths = {name: measure(page, e, name)[1]["result"] for name in ([asked] if asked else suitable(page, e))}
        sizes.append({name: width / max(widths.values()) for name, width in widths.items()})
    sequences = [()]
    for place in range(len(sizes)):
        longer = [sequence + (name,) for sequence in sequences for name in sizes[place]]
        sequences = sorted(longer, key=lambda sequence: worth(sequence, sizes), reverse=True)[:500]
    return sequences[0]


def grounds_for(page, e, composition):
    """A result in one ink stands on any ground. A picture in colours either stands on the ground of the room, which must be white or night, or, in the
    triptych and in split, has a wall of its own, that a coloured ground sets off."""
    if in_one_ink(page, e.result):
        return list(GROUNDS)
    return ["white", "night"] if composition in ("wide", "offset") else ["tint", "deep", "main"]


def choose_ground(used, allowed, tone=""):
    """Light and dark take turns, beginning with a light ground because the opening is dark; each time the one not seen for the longest time returns."""
    tone = tone or ("dark" if used and GROUNDS[used[-1]] == "light" else "light")
    of_that_tone = [name for name in GROUNDS if GROUNDS[name] == tone]
    last_seen = {name: place for place, name in enumerate(used)}
    return min([name for name in of_that_tone if name in allowed] or of_that_tone, key=lambda name: last_seen.get(name, -1))


def wall(page, source, ground):
    """A picture in colours hangs on white, or on the night of the package if it has a version for the dark: on another ground some of its lines would fade.
    The name of its wall; nothing if the ground of the room is right as it is."""
    if in_one_ink(page, source) or ground == "white":
        return ""
    for_paper = kind(page, source) == "picture" and kit.file_of(page, source, "dark") == kit.file_of(page, source, "light")
    name = "white" if GROUNDS[ground] == "light" or for_paper else "night"
    return "" if name == ground else name


# ---------- the HTML ----------

def style(sizes):
    """The sizes as variables of the stylesheet: --formula, --line ... Those that are zero are left out."""
    written = lambda value: value if isinstance(value, str) else "%.2f" % value
    return ";".join("--%s:%s" % (name, written(value)) for name, value in sizes.items() if value)


def phone_sizes(page, thing, formula):
    """What the stylesheet needs in a narrow window, where the parts are one under the other: widths of figures in pixels, letters in hundredths of the window."""
    return {"formula-on-a-phone": on_a_phone(page, formula, 3.2),
            "result-on-a-phone": on_a_phone(page, thing.result, ON_A_PHONE[kind(page, thing.result)]),
            "line-on-a-phone": kit.code_size(thing.code, 89, 99),
            "number-on-a-phone": number_size(thing, 89, 99)}


def slab(thing):
    """The line that one types, and the complete input folded under it."""
    return '<div class="line"><pre class="typed"><code>%s</code></pre>%s</div>' % (kit.plain(thing.code.strip()), kit.whole_input(thing))


def result(page, source, ground):
    """The result, on a wall of its own if it needs one."""
    hangs_on = wall(page, source, ground)
    return '<div class="result%s">%s</div>' % (" on-" + hangs_on if hangs_on else "", kit.figure(page, source, GROUNDS[ground]))


def room(page, e, composition, ground):
    formula = "$" + e.formula + "$"
    classes, sizes = measure(page, e, composition)
    sizes |= {"formula-border": border(page, formula), "result-border": border(page, e.result)} | phone_sizes(page, e, formula)
    number = '<p class="number"><b>%s</b> %s</p>' % (kit.prose(e.number), kit.prose(e.unit)) if kit.option(e, "number") else ""
    return """<section class="room %s on-%s" style="%s">
<h2>%s</h2>
<div class="formula">%s</div>
%s
%s
<div class="comment">%s<p>%s</p></div>
</section>""" % (classes, ground, style(sizes), kit.prose(e.title), kit.figure(page, formula, GROUNDS[ground]), slab(e), result(page, e.result, ground), number, kit.prose(e.text))


def section(page, s, ground, goes_on):
    """A section of the content on its ground, with the sizes of its title and of its pieces of code. The kit writes it: one at a time, and not all together
    with kit.sections, because the ground of each depends on the one before. `goes_on`: it shares the room of the section before it."""
    sizes = {"title": title_size(s.title, 30 - MARGIN, 4.4)}
    if s.kind == "table":
        names = "\n".join(name for name, explanation in s.rows)
        sizes["code"] = kit.code_size(names, 24.4, 1.9)
    elif s.kind == "columns":
        pieces = "\n".join(c.code for c in s.columns)
        sizes = {"title": title_size(s.title, 55, 5), "code": kit.code_size(pieces, 100 / len(s.columns) - 2 * MARGIN, 7)}
        walls = [wall(page, c.figure, ground) for c in s.columns]
        if any(walls):
            sizes["wall"] = "#fff" if "white" in walls else "var(--night)"
    elif s.kind == "prose":
        code = [p[0] for p in s.paragraphs if isinstance(p, list)]                 # a paragraph that is a list of one string is code
        sizes["code"] = kit.code_size("\n".join(code), 58, 1.25) if code else 0
    return '<div class="on-%s%s" style="%s">%s</div>' % (ground, " goes-on" if goes_on else "", style(sizes), kit.notes(s, page, GROUNDS[ground]))


def name_lines(name):
    """The name on one line; a long one on two, broken before a capital or at a space, where the two parts are most alike."""
    breaks = [match.start() for match in re.finditer(r"(?<=[a-z0-9])(?=[A-Z])|\s", name)]
    if ems(name) < 6.5 or not breaks:
        return [name]
    best = min(breaks, key=lambda place: max(ems(name[:place]), ems(name[place:])))
    return [name[:best], name[best:].strip()]


def opening(page):
    """On the colour of the package its name and what it is; on the dark a formula, the line and the result."""
    o = page.opening
    show, column = 62 - 2 * MARGIN, 38 - 2 * MARGIN                                # the two sides, without their margins
    formula = "$" + o.formula + "$"
    lines = name_lines(page.name)
    title = re.sub(r"\b([a-z]{1,3}) ", "\\1\u00a0", page.title)                    # a line does not end with "of" or "the"
    most = kit.option(kit.hints(o, "exhibition"), "most", IN_THE_OPENING[kind(page, o.result)])
    sizes = {"name": column / max(ems(part) - 0.035 * len(part) for part in lines),    # its letters are closer by 0.035, see the stylesheet
             "title": title_size(title, column, 3.2),
             "formula": facing(page, formula, 45, 9, 4, show - 2),
             "line": line_size(o.code, show, 1.72, 4.1),
             "result": fitted(page, o.result, show - 2, 34, most),
             "formula-border": border(page, formula)} | phone_sizes(page, o, formula)
    return """<section class="opening" style="%s">
<div class="name"><strong>%s</strong><h1>%s</h1><p>%s</p><a class="button" href="#install">Install</a></div>
<div class="show on-night">
<div class="formula">%s</div>
%s
%s
<p class="caption">%s</p>
</div>
</section>""" % (style(sizes), "".join("<span>%s</span>" % part for part in lines), kit.prose(title), kit.prose(page.lead),
                 kit.figure(page, formula, "dark"), slab(o), result(page, o.result, "night"), kit.prose(o.caption))


def bar(page):
    """The package and its relatives on the left, the parts of the page on the right."""
    link = '<li class="far"><a href="%s">%s</a></li>'
    relatives = "".join(link % (r.url, r.name) for r in kit.option(page, "family", []))
    parts = link % ("#examples", "Examples") + link % ("#documentation", "Documentation") + link % (page.repository, "GitHub")
    return """<header class="top">
<ul aria-label="Packages"><li><a href="#" aria-current="page">%s<span>%s</span></a></li>%s</ul>
<nav aria-label="This page"><ul>%s<li><a class="install-link" href="#install">Install</a></li></ul></nav>
</header>""" % (kit.logo(page), page.name, relatives, parts)


def installation(page):
    longest = max((step.code for step in page.install.steps), key=kit.longest_line)
    return '<div class="on-main" style="--code:%.2f">%s</div>' % (kit.code_size(longest, FULL, 1.54), kit.install(page))


def build(page):
    sections = kit.option(page, "sections", [])
    grounds, rooms, halls = [], [], []
    for e, composition in zip(page.examples, choose_compositions(page)):
        allowed = grounds_for(page, e, composition)
        if not sections and e is page.examples[-1]:
            allowed = [name for name in allowed if name != "main"]                # the installation follows, and it is on main
        grounds.append(wish(e, "ground", GROUNDS) or choose_ground(grounds, allowed))
        rooms.append(room(page, e, composition, grounds[-1]))
    for place, s in enumerate(sections):
        goes_on = place > 0 and s.kind == sections[place - 1].kind == "prose"          # paragraphs after paragraphs: one room for all of them
        last = all(t.kind == "prose" for t in sections[place:])                        # the installation follows, on a dark ground
        if not goes_on:
            grounds.append(choose_ground(grounds, ["white", "tint", "deep", "night"], "light" if last else ""))
        halls.append(section(page, s, grounds[-1], goes_on))
    body = "\n".join([bar(page), "<main>", opening(page), '<div id="examples">', *rooms, "</div>", *halls, installation(page),
                      '<div class="on-white">%s</div>' % kit.documents(page), "</main>", kit.family(page)])
    # the typewriter face has no Greek letters: a page that types some takes them from Code, whose letters are as wide
    greek = re.search("<code>[^<]*[\u0370-\u03ff]", body)
    return kit.document(page, "exhibition.css", FONTS + ("Code 500",) if greek else FONTS, body)
