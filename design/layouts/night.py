"""Night (notturno). A black opening: the claim on the left, on the right the formula, the line that one types and its result. Below, a bench with a tab
for each example, still on black; then light sections, a tint for the installation, black again for the foot.

Good for: many short examples, all of the same kind; the visitor chooses. Only one is seen at a time, so the first must be the best."""
import kit

FONTS = ("Humanist 400", "Humanist 400i", "Humanist 500", "Humanist 600", "Humanist 700", "Code 500", "Text 400", "Text 400i")

# widths and heights of the frames, in pixels of the full page: the figures are fitted into them
OPENING = (628, 330)
STAGE = (598, 290)

TABS = """
// the tabs of the bench: a click or the arrow keys choose an example; #p2 in the address opens the third
var tabs = [].slice.call(document.querySelectorAll('[role=tab]'));
function show(k) {
  tabs.forEach(function (tab, j) {
    tab.setAttribute('aria-selected', j === k); tab.tabIndex = j === k ? 0 : -1;
    document.getElementById('p' + j).hidden = j !== k;
  });
}
tabs.forEach(function (tab, k) {
  tab.onclick = function () { show(k); };
  tab.onkeydown = function (event) {
    var step = {ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1}[event.key];
    if (!step) return;
    event.preventDefault();
    var next = (k + step + tabs.length) % tabs.length;
    show(next); tabs[next].focus();
  };
});
if (/^#p\\d+$/.test(location.hash)) show(+location.hash.slice(2));"""


def largest(page, source):
    """How far a figure may be enlarged: a formula and a diagram may be large, a plot has small letters of its own."""
    return 3.8 if kit.in_one_ink(page, source) else 2.3


def opening(page, tone):
    o = page.opening
    width, height = OPENING
    formula = "$" + o.formula + "$"
    f = kit.scale_to_fit(page, formula, 0.92 * width, 110, 2.9)
    r = kit.scale_to_fit(page, o.result, 0.92 * width, height, 3.4)
    sized = lambda source, k: "width:%.0f%%" % (100 * k * kit.natural_size(page, source)[0] / width)
    return """<header class="opening"><div class="wrap pitch">
<figure>%s
<pre class="typed" style="font-size:%.1fpx">%s</pre>
%s
<figcaption>%s</figcaption>%s</figure>
<h1>%s</h1>
<div class="claim"><p>%s</p><div class="actions"><a class="button" href="#install">Install</a><a class="button ghost" href="#documentation">Documentation</a></div></div>
</div></header>""" % (kit.figure(page, formula, tone, sized(formula, f)), kit.code_size(o.code, 540, 15.5), kit.plain(o.code.strip()), kit.figure(page, o.result, tone, sized(o.result, r)), kit.prose(o.caption), kit.whole_input(o),
                      kit.prose(page.title), kit.prose(page.lead))


def example(page, e, tone):
    """The formula and the line side by side, the result below them, the comment on its right."""
    formula = "$" + e.formula + "$"
    f = kit.scale_to_fit(page, formula, 400, 110, 2.05)
    r = kit.scale_to_fit(page, e.result, *STAGE, kit.option(kit.hints(e, "night"), "most", largest(page, e.result)))
    sized = lambda source, k: "width:%.0fpx" % (k * kit.natural_size(page, source)[0])
    number = '<p class="number">%s<small>%s</small></p>' % (kit.prose(e.number), kit.prose(e.unit)) if kit.option(e, "number") else ""
    return """<div class="above"><div><span class="label">Formula</span>%s</div><div><span class="label">Input</span><pre style="font-size:%.1fpx">%s</pre>%s</div></div>
<div class="below"><figure><span class="label">%s</span>%s</figure><div class="words"><h2>%s</h2><p>%s</p>%s</div></div>""" % (
        kit.figure(page, formula, tone, sized(formula, f)), kit.code_size(e.code, 465, 18), kit.plain(e.code.strip()), kit.whole_input(e),
        kit.prose(kit.option(e, "label", "Result")), kit.figure(page, e.result, tone, sized(e.result, r)), kit.prose(e.title), kit.prose(e.text), number)


def bench(page, tone):
    buttons = "".join('<button role="tab" id="t%d" aria-controls="p%d" aria-selected="%s"%s>%s</button>' % (k, k, str(k == 0).lower(), "" if k == 0 else ' tabindex="-1"', kit.prose(e.title))
                      for k, e in enumerate(page.examples))
    panels = "".join('<div role="tabpanel" id="p%d" aria-labelledby="t%d"%s>%s</div>\n' % (k, k, "" if k == 0 else " hidden", example(page, e, tone)) for k, e in enumerate(page.examples))
    return '<section class="examples" id="examples" aria-label="Examples"><div class="wrap bench"><div class="tabs" role="tablist" aria-orientation="vertical">%s</div><div>%s</div></div></section>' % (buttons, panels)


def bar(page):
    """The bar in the colour of the package, always in sight."""
    links = [("Examples", "#examples")] + [(kit.option(s, "nav", s.title), "#" + kit.slug(s.title)) for s in kit.option(page, "sections", [])[:1]] + [("Documentation", "#documentation"), ("GitHub", page.repository)]
    return '<div class="stripe"><nav class="wrap" aria-label="Main"><a class="name" href="#">%s%s</a>%s<a class="button" href="#install">Install</a></nav></div>' % (
        kit.logo(page), page.name, "".join('<a href="%s">%s</a>' % (url, words) for words, url in links))


def build(page, tone="dark", classes=""):
    body = "\n".join([bar(page), opening(page, tone), "<main>", bench(page, tone), kit.sections(page), kit.documents(page), kit.install(page), "</main>", kit.family(page)])
    return kit.document(page, "night.css", FONTS, body, TABS, classes)
