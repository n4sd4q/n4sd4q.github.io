"""Magazine with the examples as cards, after what the package does and the installation: every result is in sight, small, with its name; a card opens the whole example over the page.
Without JavaScript the examples follow the cards, one under the other."""
import kit
import magazine as base
import magazine_stage as stage

CARD = {"ink": (350, 170, 3.0), "picture": (370, 200, 2.4)}                 # the room of a result on a card: width, height, largest scale

SCRIPT = """
// a card opens its example in a window over the page; the address says which one it is
(function () {
  var sheet = document.querySelector('.sheet'), cards = [].slice.call(document.querySelectorAll('.card')), all = cards.map(function (c) { return document.getElementById(c.hash.slice(1)); }), home = document.querySelector('.whole-examples'), now = -1;
  if (!sheet || !sheet.showModal) return;
  home.hidden = true;
  function open(k) {
    k = (k + all.length) % all.length;
    if (now >= 0) home.insertBefore(all[now], all[now + 1] || null);
    now = k; sheet.appendChild(all[k]); if (!sheet.open) sheet.showModal(); sheet.scrollTop = 0;
    history.replaceState(null, '', '#' + all[k].id);
  }
  cards.forEach(function (c, k) { c.addEventListener('click', function (e) { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); open(k); }); });
  sheet.addEventListener('close', function () { var k = now; home.insertBefore(all[k], all[k + 1] || null); now = -1; history.replaceState(null, '', location.pathname + location.search); cards[k].focus(); });
  sheet.addEventListener('click', function (e) {
    var step = e.target.closest('.turn');
    if (step) { e.preventDefault(); open(now + (step.classList.contains('back') ? -1 : 1)); }
    if (e.target === sheet || e.target.closest('.shut')) sheet.close();
  });
  sheet.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight') open(now + 1); if (e.key === 'ArrowLeft') open(now - 1); });
  function address() { var k = all.findIndex(function (p) { return '#' + p.id === decodeURIComponent(location.hash); }); if (k >= 0) open(k); }
  addEventListener('hashchange', address); address();
})();"""


def cards(page):
    names = [e.title for e in page.examples]
    small = "".join('<a class="card" href="#%s"><h3>%s</h3><span class="small %s">%s</span></a>' % (kit.slug(e.title), kit.prose(e.title), base.nature(page, e.result),
        base.scaled(page, e.result, "light", kit.scale_to_fit(page, e.result, *CARD[base.nature(page, e.result)]))) for e in page.examples)
    whole = "\n".join(stage.plate(page, e, e.title, e.text, (names[k - 1], names[(k + 1) % len(names)])) for k, e in enumerate(page.examples))
    return """<section class="cards on-white" id="examples"><h2>Examples</h2><div class="grid">%s</div></section>
<div class="whole-examples">
%s
</div>
<dialog class="sheet" aria-label="Example"><button type="button" class="shut">Close</button></dialog>""" % (small, whole)


def cover(page):
    """The opening without the contents: the cards show them."""
    import re
    return re.sub(r'<nav aria-label="Examples">.*?</nav>', '<p class="ways"><a href="#examples">Examples</a><a href="guides/index.html">Guides</a><a href="guides/functions.html">Functions</a></p>', base.opening(page), flags=re.S)


def build(page):
    first, *others = [kit.notes(s, page, "light") for s in kit.option(page, "sections", [])]
    body = "\n".join([base.bar(page), cover(page), "<main>", first, kit.install(page), cards(page), *others, kit.documents(page), "</main>", kit.family(page)])
    return base.document(page, body, ("magazine.css", "magazine_stage.css"), SCRIPT)
