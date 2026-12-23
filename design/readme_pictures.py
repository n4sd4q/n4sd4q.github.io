"""Draws the pictures of the README of a package from its code: readme_pictures.wl runs the blocks of the README and exports the
result of each block followed by <img src="Documentation/readme_NAME.svg">; here every picture becomes an SVG whose ink and curves
follow the light and the dark theme of GitHub. The website writes the same files into the page, with its own colours. The
pictures are always those of the code shown: run it again when the code changes.
    python3 Development/readme_pictures.py [NAME ...]         (all of them, or those given)
    python3 Development/readme_pictures.py --theme FILE.svg ... (drawings of pdftocairo made elsewhere: only their colours)"""
import json
import os
import re
import subprocess
import sys
import tempfile

from family_site import compact

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


# the colours of the pictures that change with the theme, {class: (on a light page, on a dark one)}: those of the indices of Summa and
# those of the lines of FunctionalDiagrams; family.css has the same, as --ix1 and so on
INKS = {"ix1": ("#c0392b", "#ff9385"), "ix2": ("#1f6fb2", "#86bdf2"), "ix3": ("#2e7d32", "#92d497"), "ix4": ("#a35a00", "#f0b765"),
        "ix5": ("#7b3fa0", "#cfa6ea"), "ix6": ("#00796b", "#74d2c4"), "ix7": ("#ad1457", "#f590b8"), "ix8": ("#455a64", "#b3c1c9"),
        "warm": ("#d9541e", "#ff9a6b")}


def percent(colour):
    return [int(colour[i:i + 2], 16) / 2.55 for i in (1, 3, 5)]


def contrast(value, page):
    """The contrast of a colour (in percent) with a page, as WCAG defines it."""
    light = lambda c: sum(w * (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4) for w, x in zip((0.2126, 0.7152, 0.0722), [v / 100 for v in c]))
    a, b = sorted((light(value), light(percent(page))))
    return (b + 0.05) / (a + 0.05)


def colours(package):
    with open(os.path.join(HERE, "palette.json"), encoding="utf-8") as fh:
        palette = json.load(fh)
    return next(c for c in palette[package] if c["label"] == palette["chosen"][package])


def as_svg(pdf):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftocairo", "-svg", pdf, os.path.join(tmp, "picture.svg")], check=True)
        with open(os.path.join(tmp, "picture.svg"), encoding="utf-8") as fh:
            return fh.read()


def themed(svg, name, accent, tint):
    """An SVG of pdftocairo: black becomes the colour of the text, white that of the page, the accent and the inks (INKS) classes, so
    that they change with the theme. The other colours stay. If all of them read on both themes (a plot whose colour follows a
    quantity) the picture lies on the page; otherwise it has a white card when the theme is dark."""
    rgb = percent(accent)
    inks = {name: percent(light) for name, (light, _) in INKS.items()}

    def paint(m):
        value = [float(x) for x in re.findall(r"[\d.]+", m.group(2))]
        if max(value) < 1:
            return '%s="currentColor"' % m.group(1)
        if all(abs(a - b) < 0.6 for a, b in zip(value, rgb)):
            return 'class="accent-%s"' % m.group(1)
        name = next((n for n, ink in inks.items() if all(abs(a - b) < 0.6 for a, b in zip(value, ink))), None)
        return 'class="%s-%s"' % (name, m.group(1)) if name else m.group(0)

    svg = re.sub(r'(fill|stroke)="rgb\(([^)]*)\)"', paint, svg)
    svg = re.sub(r'<path fill-rule="evenodd" fill="rgb\(100%, 99\.99\d*%, 100%\)"[^>]*/>\s*', "", svg)      # the page of the front end
    svg = re.sub(r'<path[^>]*stroke="rgb\(50%, 50%, 50%\)"[^>]*>', grid_line, svg)
    # the other greys, those of the lines that join a label to its curve, are the ink of the page made lighter
    svg = re.sub(r'stroke="rgb\((\d+\.\d+)%, \1%, \1%\)" stroke-opacity="1"',
                 lambda m: 'stroke="currentColor" stroke-opacity="%.2f"' % (1 - float(m.group(1)) / 100), svg)
    others = {c for c in re.findall(r'(?:fill|stroke)="(rgb\([^)]*\))"', svg) if c != "rgb(100%, 100%, 100%)"}
    read = lambda c: contrast([float(x) for x in re.findall(r"[\d.]+", c)], "#ffffff") > 1.5 and contrast([float(x) for x in re.findall(r"[\d.]+", c)], "#0d1117") > 2.4
    used = [n for n in INKS if re.search(r'class="%s-(?:fill|stroke)"' % n, svg)]
    if others and not all(map(read, others)):      # its own colours: black stays black
        print("  %s has colours of its own: %s" % (name, ", ".join(sorted(others)[:3])))
        svg = svg.replace('"currentColor"', '"#1f2328"')
        own = "".join(".%s-stroke { stroke: %s; } .%s-fill { fill: %s; } " % (n, INKS[n][0], n, INKS[n][0]) for n in used)
        style = ("<style>.accent-stroke { stroke: %s; } .accent-fill { fill: %s; } %s@media (prefers-color-scheme: dark) "
                 "{ svg { background: #fff; } }</style>" % (accent, accent, own))
    else:
        svg = re.sub(r'(fill|stroke)="rgb\(100%, 100%, 100%\)"', r'class="paper-\1"', svg)
        look = "svg { color: %s; } .accent-stroke { stroke: %s; } .accent-fill { fill: %s; } .paper-stroke { stroke: %s; } .paper-fill { fill: %s; }"
        own = ["".join(" .%s-stroke { stroke: %s; } .%s-fill { fill: %s; }" % (n, INKS[n][k], n, INKS[n][k]) for n in used) for k in (0, 1)]
        style = "<style>%s @media (prefers-color-scheme: dark) { %s }</style>" % (      # the text and the page of GitHub
            look % ("#1f2328", accent, accent, "#ffffff", "#ffffff") + own[0], look % ("#e6edf3", tint, tint, "#0d1117", "#0d1117") + own[1])
    return re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + "\n" + style, compact(svg), count=1)


def grid_line(m):
    """A grid line of the front end, a hairline in light grey, in the ink of the axes."""
    line = re.sub(r'stroke-width="[^"]*"', 'stroke-width="0.7"', m.group(0))
    return re.sub(r'stroke="[^"]*" stroke-opacity="[^"]*"', 'stroke="currentColor" stroke-opacity="0.7"', line)


def fonts(tmp):
    """A configuration of fontconfig with the fonts of the pages (they come with TeX Live), for the front end of Mathematica."""
    folders = []
    for font in ("texgyrepagella-regular.otf", "SourceCodePro-Regular.otf"):
        found = subprocess.run(["kpsewhich", font], capture_output=True, text=True).stdout.strip()
        if not found:
            raise SystemExit("%s not found: it comes with TeX Live" % font)
        folders.append("<dir>%s</dir>" % os.path.dirname(found))
    path = os.path.join(tmp, "fonts.conf")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><include>/etc/fonts/fonts.conf</include>%s</fontconfig>' % "".join(folders))
    return path


if __name__ == "__main__":
    package = next((d for d in sorted(os.listdir(ROOT)) if os.path.exists(os.path.join(ROOT, d, "PacletInfo.wl"))), "FunctionalDiagrams")
    look = colours(package)
    if sys.argv[1:2] == ["--theme"]:
        for path in sys.argv[2:]:
            with open(path, encoding="utf-8") as fh:
                svg = themed(fh.read(), os.path.basename(path), look["accent"], look["tint"])
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(svg)
        sys.exit()
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, ROOT=ROOT, PACKAGE=package, OUT=tmp, ACCENT=look["accent"], FONTCONFIG_FILE=fonts(tmp))
        if sys.argv[1:]:
            env["ONLY"] = " ".join(sys.argv[1:])
        run = subprocess.run(["wolfram", "-script", os.path.join(HERE, "readme_pictures.wl")], env=env, capture_output=True, text=True)
        print(run.stdout.strip())
        for name in sorted(os.listdir(tmp)):
            if name.endswith(".pdf"):
                target = os.path.join(ROOT, "Documentation", "readme_%s.svg" % name[:-4])
                with open(target, "w", encoding="utf-8") as fh:
                    fh.write(themed(as_svg(os.path.join(tmp, name)), name, look["accent"], look["tint"]))
                print("written Documentation/readme_%s.svg, %d kB" % (name[:-4], os.path.getsize(target) // 1024))
