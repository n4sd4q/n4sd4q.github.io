"""The page that gathers some packages (or projects): what they are for, then one band for each, in its colour, with its first example.

    python3 hub.py content/hub.toml -o pages/hub.html                           the bands in the letters of the exhibition layout
    python3 hub.py content/hub.toml --letters magazine --site site              site/index.html, beside the folders of the packages

The words of the page are in the .toml; name, claim, colours and first example of each package come from its own content, so that nothing is written twice."""
import argparse
import base64
import tomllib
from pathlib import Path

import kit

# the letters of the titles, those of the layout of the front pages: (family, weight), and what the browser uses without them
LETTERS = {"exhibition": ("Grotesque", 700, '"Helvetica Neue", Arial, sans-serif'), "magazine": ("Titling", 800, "Georgia, serif"),
           "night": ("Humanist", 700, '"Gill Sans", sans-serif'), "bench": ("Humanist", 700, '"Gill Sans", sans-serif'), "notebook": ("Text", 400, "Palatino, serif")}


def band(page, near):
    """A package: on its colour the name, the claim and the links; on the dark the formula, the line and the result of its opening."""
    o, address = page.opening, near(page)
    formula = "$" + o.formula + "$"
    sized = lambda source, width, height, most: "width:%.0fpx" % (kit.scale_to_fit(page, source, width, height, most) * kit.natural_size(page, source)[0])
    height = kit.option(kit.hints(o, "hub"), "height", 350)
    result = lambda source, classes, width=700, height=height: kit.figure(page, source, "dark", sized(source, width, height, 3.6), 'class="%s"' % classes)
    slim = kit.option(o, "narrow")                   # the same result arranged for a phone
    links = [("Guides", address("guides/index.html")), ("Manual", address("manual/index.html")), ("Functions", address("guides/functions.html")), ("GitHub", page.repository)]
    return """<section class="band" style="%s">
<div class="who">%s<h2><a href="%s">%s</a></h2><p class="claim">%s</p><p>%s</p><p class="links"><a class="button" href="%s">Open the site</a>%s</p></div>
<div class="shown">%s<pre style="--size:%.1fpx;--characters:%d"><code>%s</code></pre>%s</div>
</section>""" % ("".join("--%s:%s;" % c for c in vars(page.colours).items()), kit.logo(page), address("index.html"), page.name, kit.prose(page.title), kit.prose(page.lead), address("index.html"),
                 "".join('<a href="%s">%s</a>' % (url, words) for words, url in links), kit.figure(page, formula, "dark", sized(formula, 700, 110, 3)), kit.code_size(o.code, 700, 18), kit.longest_line(o.code), kit.plain(o.code.strip()),
                 result(o.result, "roomy") + result(slim, "slim", 335, 2000) if slim else result(o.result, "roomy"))


def build(file, letters="exhibition", site=False):
    file = Path(file)
    hub = kit.attributes(tomllib.loads(file.read_text(encoding="utf-8")))
    packages = [kit.load(file.parent / name) for name in hub.packages]

    def near(page):
        """The address of a page of a package: in the folder beside this one, when the sites are together; otherwise where it is published."""
        return (lambda name: "%s/%s" % (kit.site_name(page.folder), name)) if site else (lambda name: page.url + name.removesuffix("index.html"))
    family, weight, fallback = LETTERS[letters.split("_")[0]]               # magazine_stage has the letters of magazine
    style = '%s\n%s\n:root{--titles:"%s",%s;--weight:%d}\n%s' % (kit.faces("%s %d" % (family, weight), "Text 400", "Text 400i", *(["Mono 500"] + ["Code 500"])), "", family, fallback, weight,
                                                              (kit.HERE / "hub.css").read_text(encoding="utf-8"))
    # the icon of the tab is the page itself: a band for each package, in its colour
    bands = "".join('<rect y="%d" width="30" height="10" fill="%s"/>' % (10 * k, page.colours.main) for k, page in enumerate(packages))
    icon = base64.b64encode(('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 30">%s</svg>' % bands).encode()).decode()
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
%s
<link rel="icon" href="data:image/svg+xml;base64,%s">
<style>
%s
</style>
</head>
<body>
<header><h1>%s</h1><p>%s</p></header>
<main>
%s
</main>
<footer><p>%s</p><a href="%s">GitHub</a></footer>
</body>
</html>
""" % (kit.bare(hub.title), kit.bare(hub.lead), kit.shared(hub, kit.bare(hub.title), kit.bare(hub.lead)), icon, style, kit.prose(hub.title), kit.prose(hub.lead), "\n".join(band(p, near) for p in packages), kit.prose(hub.about), hub.repository)


def main():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("content", help="the .toml of the page, in the folder that has those of the packages")
    arguments.add_argument("--letters", default="exhibition", choices=LETTERS, help="the layout of the front pages, for the letters of the titles")
    arguments.add_argument("-o", "--output", type=Path)
    arguments.add_argument("--site", type=Path, help="write index.html in this folder, which has a folder for each package")
    a = arguments.parse_args()
    out = a.output or (a.site or kit.HERE / "pages") / ("index.html" if a.site else "hub.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(a.content, a.letters, bool(a.site)), encoding="utf-8")
    print("%s (%d kB)" % (out, out.stat().st_size // 1024))


if __name__ == "__main__":
    main()
