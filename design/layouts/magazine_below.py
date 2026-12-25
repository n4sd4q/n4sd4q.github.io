"""Magazine with the examples in a panel of their own, after what the package does and the installation: their names on the left, one example at a time on the right.
The cover is that of magazine.py, with its example fixed; its contents lead to the panel."""
import kit
import magazine as base
import magazine_stage as stage


def panel(page):
    names = [e.title for e in page.examples]
    contents = "".join('<li><a href="#%s">%s</a></li>' % (kit.slug(n), kit.prose(n)) for n in names)
    plates = "\n".join(stage.plate(page, e, e.title, e.text, (names[k - 1], names[(k + 1) % len(names)])) for k, e in enumerate(page.examples))
    return """<section class="stage below" id="examples">
<div class="cover on-white"><div class="stays"><nav aria-label="Examples"><h2>Examples</h2><ul class="contents">%s</ul></nav></div></div>
<div class="plates">
%s
</div>
</section>""" % (contents, plates)


def build(page):
    first, *others = [kit.notes(s, page, "light") for s in kit.option(page, "sections", [])]
    body = "\n".join([base.bar(page), base.opening(page), "<main>", first, kit.install(page), panel(page), *others, kit.documents(page), "</main>", kit.family(page)])
    return base.document(page, body, ("magazine.css", "magazine_stage.css"), stage.SCRIPT)
