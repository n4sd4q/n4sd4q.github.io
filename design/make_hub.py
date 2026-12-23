"""Writes index.html, the page that gathers the packages (https://n4sd4q.github.io/), from README.md, which says what each one is,
and from the repositories of the packages next to this one: the first picture of their README, their version, their tests. How the
page looks is common to all of them: family_site.py, family.css, fonts.css and palette.json, in this folder.

    python3 design/make_hub.py            # writes index.html; the packages are looked for in ../NAME
    python3 design/make_hub.py --check    # exits with 1 if index.html is not what the sources give
"""
import json
import os
import re

import family_site as site

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACKAGES = ["FunctionalDiagrams", "FermiWick", "Summa"]
# what the picture of each package shows, and its width on the page (px)
CAPTIONS = {"FunctionalDiagrams": ("The functional Φ[*G*], and its derivatives: the self-energy and the irreducible vertex.", 880),
            "FermiWick": ("Wick's theorem for four operators, in a state with singlet pairing.", 700),
            "Summa": ("The specific heat of the Ising model on a torus: one contraction for each size.", 680)}


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as fh:
        return fh.read()


def colours_of_packages():
    """The colour of each package in its own part of the page, light and dark."""
    palette = json.loads(read(HERE, "palette.json"))
    chosen = {name: next(c for c in palette[name] if c["label"] == palette["chosen"][name]) for name in PACKAGES}
    light = "\n".join("#%s { %s }" % (name, site.colour_of(chosen[name], "light")) for name in PACKAGES)
    dark = lambda scope: "\n".join("%s #%s { %s }" % (scope, name, site.colour_of(chosen[name], "dark")) for name in PACKAGES)
    return "\n%s\n%s\n@media (prefers-color-scheme: dark) {\n%s\n}\n" % (
        light, dark(':root[data-theme="dark"]'), dark(':root:not([data-theme="light"])'))


def facts(folder):
    """The version of a package and the number of its tests, as its repository states them."""
    info = next(p for p in (os.path.join(folder, os.path.basename(folder), "PacletInfo.wl"), os.path.join(folder, "PacletInfo.wl"))
                if os.path.exists(p))
    readme = site.Readme(os.path.join(folder, "README.md"))
    return (site.need(r'"Version" -> "([^"]+)"', read(info), "the version of " + folder).group(1),
            site.need(r"RunTests\.wls?`, (\d+) tests\)", readme.section("Checks"), "the tests of " + folder).group(1), readme)


def package(name, readme, link):
    """The part of a package: its name with its mark in the margin, what it is, one of its results, where its documents are."""
    folder = os.path.join(os.path.dirname(ROOT), name)
    version, tests, own = facts(folder)
    text, links = [b[1] for b in site.blocks(readme.section(name)) if b[0] == "p"]
    tagline, about = site.need(r"^(.+?): (.+)$", text, "what %s is" % name).groups()
    caption, width = CAPTIONS[name]
    chunk = next(b[1] for b in site.blocks(own.head)[1:] if b[0] == "html" and "Documentation/" in b[1])
    chunk = re.sub(r'width="\d+"', 'width="%d"' % width, chunk)
    home = site.HUB + name + "/"
    documents = "".join('<li><a href="%s">%s</a></li>' % (site.esc(url), text) for text, url in re.findall(r"\[(.+?)\]\((.+?)\)", links))
    return f"""<section class="package" id="{name}"><div class="page">
<h2>{site.mark(read(ROOT, "logos", name + "_badge.svg"))}<a href="{home}">{name}</a></h2>
<p class="tagline">{site.inline(tagline, link)}</p>
<figure class="plate">{site.picture(folder, chunk)}<figcaption>{site.inline(caption, link)}</figcaption></figure>
<div class="text"><p>{site.inline(about[:1].upper() + about[1:], link)}</p></div>
<ul class="links">{documents}</ul>
<p class="facts">Version {version}, {tests} tests.</p>
</div></section>"""


if __name__ == "__main__":
    readme = site.Readme(os.path.join(ROOT, "README.md"))
    link = site.Links(site.OWNER + "/n4sd4q.github.io", site.HUB)
    css, colours = site.stylesheet("Hub")
    title = site.need(r"^# (.+)$", readme.head, "the title of the README", re.M).group(1)
    first = next(b[1] for b in site.blocks(readme.head) if b[0] == "p")
    tagline, about = site.need(r"^(.+?)\. (.+?) The \[website\].*$", first, "the first paragraph of the README").groups()
    body = f"""{site.top([(name, "#" + name) for name in PACKAGES], [("GitHub", site.OWNER)])}
<main id="main">
{site.cover(site.title(title, read(ROOT, "logos", "Hub_badge.svg")), site.inline(tagline, link), site.inline(about, link), "hub")}
{chr(10).join(package(name, readme, link) for name in PACKAGES)}
</main>
<footer class="foot joined"><div class="page"><p>{site.inline(" ".join(readme.section("License").split()), link)}</p></div></footer>"""
    comment = ("The page that gathers the packages, written by design/make_hub.py from README.md and from the repositories of the packages:\n"
               "     edit those, then run python3 design/make_hub.py.")
    page = site.page(title + ", in the Wolfram Language", site.one_line(re.sub(r"[*`]", "", tagline)) + ".", site.HUB,
                     site.icon_link(ROOT, "logos", "Hub_small.svg"), css + colours_of_packages(), colours, body, comment)
    site.write(page, os.path.join(ROOT, "index.html"))
