"""Builds a page in one of the layouts.

    python3 build.py                                  lists the layouts
    python3 build.py exhibition content/summa         writes pages/exhibition/summa.html
    python3 build.py all --into FOLDER                every content in every layout, FOLDER/LAYOUT/NAME.html (without --into, in pages/)
    python3 build.py night my_folder -o index.html    a page of your own: my_folder has content.toml, logo.svg and figures/
    python3 build.py exhibition --site site           the front pages site/NAME/index.html, beside the documentation that docs.py writes there

The page is one HTML file that loads nothing from elsewhere; open it with a double click, or put it on any server."""
import argparse
import importlib
from pathlib import Path

import kit

HERE = Path(__file__).resolve().parent

# the module of each layout, the Italian name used while it was designed, and its character
LAYOUTS = {
    "night": ("notturno", "black opening, the examples on a bench with a tab for each, light sections below"),
    "exhibition": ("mostra", "dark opening with the name very large, then every example in a room of its own, across the window"),
    "magazine": ("rivista", "white pages, blocks of colour, serif titles, two examples side by side"),
    "magazine_stage": ("rivista con palco", "the magazine with one example at a time, chosen from the contents of the cover"),
    "magazine_below": ("rivista con riquadro", "the magazine with the examples in a panel of their own, after the installation"),
    "magazine_cards": ("rivista con schede", "the magazine with the examples as cards that open"),
    "bench": ("banco", "the night layout in daylight: a field of colour and a white bench"),
    "notebook": ("bianco", "a notebook on paper: one column, almost no colour"),
}


def page_of(layout, folder, site=None):
    """The HTML of a page: a content in a layout. `site` is the folder of its site, if the guides are there."""
    return importlib.import_module(layout).build(kit.load(folder, site))


def main():
    arguments = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arguments.add_argument("layout", nargs="?", help="one of: " + ", ".join(LAYOUTS) + ", or all")
    arguments.add_argument("content", nargs="*", help="folders with content.toml; every folder of content/ if there is none")
    arguments.add_argument("-o", "--output", help="the file to write, for a single page")
    arguments.add_argument("--into", type=Path, default=HERE / "pages", help="the folder of the pages, when there is no -o and no --site")
    arguments.add_argument("--site", type=Path, help="write NAME/index.html in this folder, with the links to the guides that are there")
    a = arguments.parse_args()
    if not a.layout:
        for name, (italian, character) in LAYOUTS.items():
            print("%-11s %-9s %s" % (name, italian, character))
        return
    names = {alias: name for name, (alias, _) in LAYOUTS.items()} | {name: name for name in LAYOUTS}
    if a.layout != "all" and a.layout not in names:
        raise SystemExit("There is no layout called %s: %s" % (a.layout, ", ".join(LAYOUTS)))
    chosen = list(LAYOUTS) if a.layout == "all" else [names[a.layout]]
    folders = [Path(c) for c in a.content] or sorted(p.parent for p in (HERE / "content").glob("*/content.toml"))
    if a.output and len(chosen) * len(folders) > 1:
        raise SystemExit("-o is for one page at a time")
    for layout in chosen:
        for folder in folders:
            out = Path(a.output) if a.output else a.site / kit.site_name(folder) / "index.html" if a.site else a.into / layout / (folder.name + ".html")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page_of(layout, folder, a.site and out.parent), encoding="utf-8")
            print("%s (%d kB)" % (out, out.stat().st_size // 1024))


if __name__ == "__main__":
    main()
