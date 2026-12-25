"""Magazine with a stage: the look of magazine.py, one example at a time. The contents on the cover choose the example shown on the plate beside them; what the package does and the
installation follow at once.

The examples are all in the page, one under the other beside the cover: so they are without JavaScript, on paper and for a search engine. The script shows one at a time. It is chosen by a
click on its name, by the arrow keys, by the address of the page (#its-title), on a phone by the two links at its foot; a word looked for in the page is found in the others too, and opens
the one that has it. Clicks go into the history of the browser, the arrow keys do not.

What a content has for this layout: [opening] title = "..." names the first example; in the opening and in each example task = "..." is what one gets from the package in a case like this (34 characters
at most) and short = "..." the name of the example (30): the two columns of the contents, which are so the list of what the package is for. contents = ["...", "..."] are the words above the two
columns. A third item in a row of a section of terms is the title of the example that shows it. fit.magazine_stage.tall = true in the opening: its result keeps its size, also when the
first screen does not hold it whole."""
import kit
import magazine as base

# the room of each part on the plate, as in magazine.py: (width, height, largest scale). It is lower than on the plate of magazine.py: under the result there is the comment
ROOM = {"formula": (740, 100, 3.2), "line": (728, 110, 22), "ink": (740, 300, 4.0), "picture": (740, 360, 2.4)}
TALL_FORMULA = (740, 130, 4.2)                    # over a result lower than base.LOW
AS_THE_TEXT = 1.9                                 # the letters of a drawing are never smaller than those of the text: many diagrams may be taller than the room

SCRIPT = """
// one example at a time. This stands right after the examples: at the end of a page of a megabyte they would all be seen for a moment
(function () {
  var stage = document.querySelector('.stage'), list = stage.querySelector('.contents'), names = [].slice.call(list.querySelectorAll('a')), last = names.length, now = -1;
  var plates = names.map(function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
  // the row at the foot, for a phone: a single one for all the examples, so that the focus is not lost with the example that goes
  var turns = document.createElement('p');
  turns.className = 'turns';
  turns.innerHTML = '<a class="turn back"><small>Previous</small><b></b></a><span></span><a class="turn on"><small>Next</small><b></b></a>';
  stage.querySelector('.plates').appendChild(turns);
  var back = turns.firstChild, on = turns.lastChild, count = turns.querySelector('span');
  stage.classList.add('one');
  list.setAttribute('role', 'tablist'); list.setAttribute('aria-orientation', 'vertical');
  names.forEach(function (a, k) {
    a.id = 'tab-' + plates[k].id; a.setAttribute('role', 'tab'); a.setAttribute('aria-controls', plates[k].id); a.parentNode.setAttribute('role', 'presentation');
    plates[k].setAttribute('role', 'tabpanel'); plates[k].setAttribute('aria-labelledby', a.id);
  });
  function point(link, k) {
    k = (k + last) % last; link.href = names[k].hash; link.querySelector('b').innerHTML = names[k].lastChild.innerHTML;
    link.setAttribute('aria-label', link.firstChild.textContent + ': ' + names[k].lastChild.textContent);
  }
  function show(k) {
    if (k === now) return;
    now = k;
    plates.forEach(function (p, j) { if (j === k) p.removeAttribute('hidden'); else p.setAttribute('hidden', 'until-found'); });
    names.forEach(function (a, j) { a.setAttribute('aria-selected', j === k); a.tabIndex = j === k ? 0 : -1; });
    count.textContent = (k + 1) + ' / ' + last; point(back, k - 1); point(on, k + 1);
  }
  function choose(k, how) { k = (k + last) % last; show(k); history[how](null, '', '#' + plates[k].id); }
  // the page moves only if the title of the example is above the window, or low in it
  function reach() { var top = plates[now].getBoundingClientRect().top; if (top < 0 || top > innerHeight * 0.6) plates[now].scrollIntoView(); }
  function plain(e) { return !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button); }
  function which(hash) { var id = decodeURIComponent(hash.slice(1)); return plates.findIndex(function (p) { return p.id === id; }); }
  stage.addEventListener('click', function (e) {
    var a = e.target.closest('.contents a, .turn');
    if (!a || !plain(e)) return;
    e.preventDefault(); choose(which(a.hash), 'pushState'); reach();
  });
  list.addEventListener('keydown', function (e) {
    if (!plain(e)) return;
    var step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], k = e.key === 'Home' ? 0 : e.key === 'End' ? last - 1 : step ? now + step : null;
    if (k === null) return;
    e.preventDefault(); choose(k, 'replaceState'); names[now].focus();
  });
  plates.forEach(function (p, k) { p.addEventListener('beforematch', function () { choose(k, 'replaceState'); }); });
  function address() { var k = which(location.hash); if (k >= 0) { show(k); reach(); } else if (!location.hash) show(0); }
  addEventListener('hashchange', address);
  address(); if (now < 0) show(0);
})();"""


def address(page, title):
    """The address of an example in the page: "opening" for the first, whose title may have Greek letters; for the others that of the title, which READMEs and guides link."""
    return "opening" if title == kit.option(page.opening, "title") else kit.slug(title)


def plate(page, thing, title, text):
    """An example on the plate: title, formula, line, result, comment."""
    room = dict(ROOM)
    room["ink"] = (740, max(ROOM["ink"][1], AS_THE_TEXT * kit.natural_size(page, thing.result)[1]), ROOM["ink"][2])
    size = base.measure(page, thing, room)
    if size.result * kit.natural_size(page, thing.result)[1] < base.LOW:
        size.formula = base.scale_of_formula(page, thing, TALL_FORMULA)
    tall = " tall" if kit.option(kit.hints(thing, "magazine_stage"), "tall") else ""
    return '<section class="plate on-white%s" id="%s">\n%s\n%s\n<div class="comment"><p>%s</p></div>\n</section>' % (
        tall, address(page, title), base.title(title), base.parts(page, thing, "light", size), kit.prose(text))


def contents(page, examples):
    """The contents of the cover: a line for each example, what one gets and the name of the example."""
    def line(title, e):
        task = kit.option(e, "task")
        return '<li><a href="#%s">%s<span>%s</span></a></li>' % (address(page, title), "<b>%s</b> " % kit.prose(task) if task else "", kit.prose(kit.option(e, "short", title)))
    words = kit.option(page, "contents", ["Examples"])
    return '<p class="over">%s</p><ul class="contents%s">%s</ul>' % (
        " ".join("<span>%s</span>" % w for w in words), " tasks" if len(words) > 1 else "", "".join(line(title, e) for title, e, _ in examples))


def headline(page):
    """The title; `title` among the hints of the content is its largest size, in rem, for a title that would take one line too many."""
    most = kit.option(kit.hints(page, "magazine_stage"), "title")
    return base.title(page.title, "h1").replace('style="', 'style="--most:%srem;' % most, 1) if most else base.title(page.title, "h1")


def stage(page):
    """The cover with the title and the contents; beside it the plates, one for each example. The first is that of the opening."""
    o = page.opening
    examples = [(o.title, o, o.caption + ("" if o.caption.endswith(".") else "."))] + [(e.title, e, e.text) for e in page.examples]
    return """<header class="opening stage" id="examples">
<div class="cover on-main"><div class="stays">%s<p class="lead">%s</p><nav aria-label="Examples">%s</nav></div></div>
<div class="plates">
%s
</div>
</header>
<script>%s
</script>""" % (headline(page), kit.prose(page.lead), contents(page, examples), "\n".join(plate(page, e, title, text) for title, e, text in examples), SCRIPT)


def bar(page):
    """As in magazine.py, but for the first link: the examples are here, and it leads to what comes after them."""
    first = kit.option(page, "sections", [])[0]
    return base.bar(page).replace('<a href="#examples">Examples</a>', '<a href="#%s">%s</a>' % (kit.slug(first.title), kit.option(first, "nav", kit.bare(first.title))), 1)


def build(page):
    """After the cover the first section of the content, what the package does, and the installation; then the other sections and the documents."""
    first, *others = [kit.notes(s, page, "light") for s in kit.option(page, "sections", [])]
    body = "\n".join([bar(page), stage(page), "<main>", first, kit.install(page), *others, kit.documents(page), "</main>", kit.family(page)])
    return base.document(page, body, ("magazine.css", "magazine_stage.css"))
