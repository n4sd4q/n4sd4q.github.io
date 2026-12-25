"""Magazine with a stage: the look of magazine.py, one example at a time. The contents on the cover choose the example shown on the plate beside them, and what the package does,
the installation and the rest follow at once.

Without JavaScript, on paper and for a search engine every example is on the page, one under the other beside the cover. With it one is shown at a time: a click on its name, the arrow
keys, the links at its foot or an address that ends with its name choose it; a word looked for in the page is found in the others too, and opens the one that has it.

A content gives a name to its first example, that of the opening, for the contents: [opening] title = "..."."""
import kit
import magazine as base

# as on the plate of magazine.py, a little lower: under the result there is the comment too
ROOM = {"formula": (740, 105, 3.4), "line": (728, 110, 22), "ink": (740, 330, 4.0), "picture": (740, 400, 2.55)}

SCRIPT = """
// one example at a time: the contents of the cover choose it
(function () {
  var stage = document.querySelector('.stage');
  if (!stage) return;
  var names = [].slice.call(stage.querySelectorAll('.contents a'));
  var plates = names.map(function (a) { return document.getElementById(a.hash.slice(1)); });
  var now = -1;
  stage.classList.add('one');
  names.forEach(function (a, k) {
    a.setAttribute('role', 'tab'); a.setAttribute('aria-controls', plates[k].id); a.parentNode.setAttribute('role', 'presentation');
    plates[k].setAttribute('role', 'tabpanel');
  });
  stage.querySelector('.contents').setAttribute('role', 'tablist');
  function show(k, moved) {
    k = (k + plates.length) % plates.length;
    if (k !== now) {
      plates.forEach(function (p, j) { if (j === k) p.removeAttribute('hidden'); else p.setAttribute('hidden', 'until-found'); });
      names.forEach(function (a, j) { a.setAttribute('aria-selected', j === k); a.tabIndex = j === k ? 0 : -1; });
      now = k;
    }
    if (moved) history.replaceState(null, '', k ? '#' + plates[k].id : location.pathname + location.search);
  }
  // on a phone, and when the plate begins above the window, the example chosen is brought to the top
  function reach() {
    var top = plates[now].getBoundingClientRect().top;
    if (top < 0 || top > innerHeight * 0.6) plates[now].scrollIntoView({ block: 'start' });
  }
  names.forEach(function (a, k) { a.addEventListener('click', function (e) { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); show(k, true); reach(); }); });
  stage.querySelector('.contents').addEventListener('keydown', function (e) {
    var step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key], k = e.key === 'Home' ? 0 : e.key === 'End' ? plates.length - 1 : step ? now + step : null;
    if (k === null) return;
    e.preventDefault(); show(k, true); names[now].focus();
  });
  stage.addEventListener('click', function (e) {
    var step = e.target.closest('.turn');
    if (step) { e.preventDefault(); show(now + (step.classList.contains('back') ? -1 : 1), true); reach(); }
  });
  plates.forEach(function (p, k) { p.addEventListener('beforematch', function () { show(k, true); }); });
  function address() { var k = plates.findIndex(function (p) { return '#' + p.id === decodeURIComponent(location.hash); }); if (k >= 0) { show(k); stage.scrollIntoView({ block: 'start' }); } return k; }
  addEventListener('hashchange', address);
  if (address() < 0) show(0);
})();"""


def plate(page, thing, name, text, near):
    """An example on the plate: its name, formula, line and result, the comment, and the way to the one before and to the next."""
    size = base.measure(page, thing, ROOM)
    if size.result * kit.natural_size(page, thing.result)[1] < base.LOW:
        size.formula = base.scale_of_formula(page, thing, base.TALL_FORMULA)
    turns = "".join('<a class="turn %s" href="#%s"><span>%s</span> %s</a>' % (side, kit.slug(other), word, kit.prose(other)) for side, word, other in (("back", "Previous", near[0]), ("on", "Next", near[1])))
    return """<section class="plate on-white" id="%s">
%s
%s
<div class="comment"><p>%s</p></div>
<p class="turns">%s</p>
</section>""" % (kit.slug(name), base.title(name), base.parts(page, thing, "light", size), kit.prose(text), turns)


def stage(page):
    """The cover with title and contents; beside it the plates, one for each example."""
    o = page.opening
    first = kit.option(o, "title") or kit.option(o, "label")
    shown = [(first, o, o.caption + ("" if o.caption.endswith(".") else "."))] + [(e.title, e, e.text) for e in page.examples]
    names = [name for name, _, _ in shown]
    contents = "".join('<li><a href="#%s">%s</a></li>' % (kit.slug(n), kit.prose(n)) for n in names)
    plates = "\n".join(plate(page, thing, name, text, (names[k - 1], names[(k + 1) % len(names)])) for k, (name, thing, text) in enumerate(shown))
    return """<header class="opening stage" id="examples">
<div class="cover on-main"><div class="stays">%s<p class="lead">%s</p><nav aria-label="Examples"><p class="over">Examples</p><ul class="contents">%s</ul></nav></div></div>
<div class="plates">
%s
</div>
</header>""" % (base.title(page.title, "h1"), kit.prose(page.lead), contents, plates)


def build(page):
    """What the package does (the first section of the content) and the installation come before everything else."""
    first, *others = [kit.notes(s, page, "light") for s in kit.option(page, "sections", [])]
    body = "\n".join([base.bar(page), stage(page), "<main>", first, kit.install(page), *others, kit.documents(page), "</main>", kit.family(page)])
    return base.document(page, body, ("magazine.css", "magazine_stage.css"), SCRIPT)
