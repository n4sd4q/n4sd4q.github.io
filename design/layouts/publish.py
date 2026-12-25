"""Writes the sites: for each package of content/ its front page, its guides and the list of its functions; and the page that gathers the packages.

    python3 publish.py                         everything in site/, to be looked at: open site/index.html
    python3 publish.py --publish               where the sites are served from, the repositories next to this one: index.html, 404.html (the page of an address that does
                                               not exist) and guides/ in that of each package, index.html and 404.html in this one
    python3 publish.py --check                 are the pages in the repositories what their sources give? exits with 1 if they are not
    python3 publish.py --publish fermiwick     one package only
    options: --layout magazine (see build.py), --into FOLDER instead of site/

The words of a front page are here, in content/NAME/content.toml. The rest comes from the repository of the package, as [sources] says there: the guides are the
Markdown pages of its wiki, the functions the usage messages of its kernel, their examples those of its manual. Needs Python 3.11 with Pillow; pdflatex and
pdftocairo only for the formulas that are new."""
import argparse
import filecmp
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
import hub
import kit

LAYOUT = "magazine_stage"                              # the layout of the published pages
HUB = "https://n4sd4q.github.io/"                    # the page that gathers the packages
HERE = Path(__file__).resolve().parent
OWN = HERE.parents[1]                                 # this repository: design/layouts is in it
REPOSITORIES = OWN.parent                             # the folder where the repositories are side by side


def package(name, out, layout):
    """The site of a package in out/REPOSITORY: first the guides and the functions, then the front page, which links them."""
    folder = HERE / "content" / name
    sources = kit.load(folder).sources
    repository = REPOSITORIES / sources.repository
    if not repository.is_dir():
        raise SystemExit("%s: there is no folder %s" % (name, repository))
    site = out / sources.repository
    done = subprocess.run([sys.executable, HERE / "docs.py", folder, "--guides", repository / sources.guides, "--kernels", *(repository / k for k in sources.kernels),
                           "--manual", repository / sources.manual, "-o", site], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit("%s: %s" % (name, done.stdout + done.stderr))
    site.mkdir(parents=True, exist_ok=True)
    (site / "index.html").write_text(build.page_of(layout, folder, site), encoding="utf-8")
    page = kit.load(folder)
    (site / "404.html").write_text(kit.missing(page.name, page.colours.main, [("The front page", page.url), ("The guides", page.url + "guides/"), ("The functions", page.url + "guides/functions.html")]
                                               + [("The manual (PDF)", d.url) for d in page.documents if d.name == "Manual"] + [("The other packages", HUB)]), encoding="utf-8")
    return done.stdout.strip().replace(str(out) + "/", "")


def everything(names, out, layout):
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(lambda name: package(name, out, layout), names):
            print(line)
    (out / "index.html").write_text(hub.build(HERE / "content" / "hub.toml", layout, True), encoding="utf-8")
    pages = [kit.load(HERE / "content" / name) for name in sorted(p.parent.name for p in (HERE / "content").glob("*/content.toml"))]
    (out / "404.html").write_text(kit.missing("Packages for theoretical physics", "#1c1c22", [("The page of the packages", HUB)] + [(p.name, p.url) for p in pages]), encoding="utf-8")


def places(names, out, gathering):
    """What was made and where it is published: (file or folder, its place). `gathering`: also the page that gathers the packages."""
    pairs = [(out / part, OWN / part) for part in ("index.html", "404.html")] if gathering else []
    for name in names:
        repository = kit.load(HERE / "content" / name).sources.repository
        pairs += [(out / repository / part, REPOSITORIES / repository / part) for part in ("index.html", "404.html", "guides")]
    return pairs


def differences(made, published):
    """The files that are not the same in two places."""
    if made.is_file():
        return [] if published.exists() and filecmp.cmp(made, published, shallow=False) else [published]
    files = {p.relative_to(made) for p in made.rglob("*") if p.is_file()} | {p.relative_to(published) for p in published.rglob("*") if p.is_file()}
    return [published / f for f in sorted(files) if not ((made / f).exists() and (published / f).exists() and filecmp.cmp(made / f, published / f, shallow=False))]


def main():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("names", nargs="*", help="folders of content/; all of them if there is none")
    arguments.add_argument("--publish", action="store_true")
    arguments.add_argument("--check", action="store_true")
    arguments.add_argument("--layout", default=LAYOUT, choices=build.LAYOUTS)
    arguments.add_argument("--into", type=Path, default=HERE / "site")
    a = arguments.parse_args()
    names = a.names or sorted(p.parent.name for p in (HERE / "content").glob("*/content.toml"))
    if not (a.publish or a.check):
        everything(names, a.into, a.layout)
        sys.exit(subprocess.run([sys.executable, HERE / "check_links.py", a.into]).returncode)
    with tempfile.TemporaryDirectory() as work:
        everything(names, Path(work), a.layout)
        pairs = places(names, Path(work), not a.names)
        if a.check:
            old = [f for pair in pairs for f in differences(*pair)]
            for file in old[:12]:
                print("not up to date: %s" % file.relative_to(REPOSITORIES))
            print("%d files are not what the sources give: python3 publish.py --publish" % len(old) if old else "the published pages are what the sources give")
            sys.exit(bool(old))
        for made, place in pairs:
            if made.is_dir():
                if place.exists() and not (place / "search.js").exists():
                    raise SystemExit("%s exists and was not written by this program" % place)
                shutil.rmtree(place, ignore_errors=True)
                shutil.copytree(made, place)
            else:
                shutil.copyfile(made, place)
            print("written: %s" % place.relative_to(REPOSITORIES))


if __name__ == "__main__":
    main()
