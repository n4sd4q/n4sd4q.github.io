"""Writes design/fonts.css: the two typefaces of the websites, cut down to the characters the pages use and written into the
stylesheet itself (WOFF2 in base64), so that a page loads nothing from elsewhere and looks the same on every computer.

    python3 design/make_fonts.py        (needs TeX Live, for the fonts, and fontTools with brotli)

The text is set in TeX Gyre Pagella, the Palatino of the manuals and of the formulas, the code in Source Code Pro. Both may be
embedded and cut down: Pagella under the GUST Font License, Source Code Pro under the SIL Open Font License 1.1, which reserves
the name "Source" to the original files. The subsets therefore carry names of their own, and keep the copyright and the
license of the originals in their name tables.
"""
import base64
import io
import os
import subprocess
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fonts.css")

# (file in TeX Live, family name on the pages, weight, style)
FACES = [("texgyrepagella-regular.otf", "Family Text", 400, "normal"),
         ("texgyrepagella-italic.otf", "Family Text", 400, "italic"),
         ("texgyrepagella-bold.otf", "Family Text", 700, "normal"),
         ("SourceCodePro-Regular.otf", "Family Code", 400, "normal")]

# Latin with the accents of the names of people, Greek, and the signs of a page of physics
CHARACTERS = (set(range(0x20, 0x7F)) | set(range(0xA0, 0x180)) | set(range(0x391, 0x3CA)) | {0x3D1, 0x3D5, 0x3F5}
              | set(map(ord, "–—‘’“”„†‡•…′″⟨⟩←↑→↓↔−×·√∂∫∑∏∞≈≠≡≤≥∈⊗⊕∓±≪≫")))

# the names of a font that are read by people: the family (1, 16), the full name (4) and the PostScript name (6)
COPYRIGHT_AND_LICENSE = {0, 13, 14}


def face(filename, family, weight, style):
    """One @font-face rule, with the subset of the font inside it."""
    path = subprocess.run(["kpsewhich", filename], capture_output=True, text=True).stdout.strip()
    if not path:
        sys.exit("make_fonts.py: %s is not in this TeX Live" % filename)
    font = TTFont(path)
    options = subset.Options()
    options.layout_features = ["kern", "liga", "mark", "mkmk", "lnum", "onum", "tnum", "pnum"]
    options.name_IDs = ["*"]
    options.notdef_outline = True
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=CHARACTERS & set(font.getBestCmap()))
    subsetter.subset(font)
    # a name of its own for the subset; the copyright and the license stay
    label = {(400, "normal"): "Regular", (400, "italic"): "Italic", (700, "normal"): "Bold"}[weight, style]
    font["name"].names = [n for n in font["name"].names if n.nameID in COPYRIGHT_AND_LICENSE]
    for name_id, text in ((1, family), (2, label), (4, "%s %s" % (family, label)), (6, "%s-%s" % (family.replace(" ", ""), label))):
        font["name"].setName(text, name_id, 3, 1, 0x409)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames = ["%s-%s" % (family.replace(" ", ""), label)]
        top = cff.topDictIndex[0]
        top.FullName, top.FamilyName = "%s %s" % (family, label), family
    font.flavor = "woff2"
    data = io.BytesIO()
    font.save(data)
    size = len(data.getvalue())
    print("%-28s %3d characters %6.1f kB" % (filename, len(CHARACTERS & set(font.getBestCmap())), size / 1024))
    return ('@font-face { font-family: "%s"; font-weight: %d; font-style: %s; font-display: swap;\n  src: url(data:font/woff2;base64,%s) '
            'format("woff2"); }' % (family, weight, style, base64.b64encode(data.getvalue()).decode()))


def main():
    rules = [face(*f) for f in FACES]
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("/* fonts.css -- written by design/make_fonts.py: do not edit. Subsets of TeX Gyre Pagella (GUST Font License) and of\n"
                 "   Source Code Pro (SIL Open Font License 1.1), renamed as their licenses ask. */\n" + "\n".join(rules) + "\n")
    print("written design/fonts.css (%d kB)" % (os.path.getsize(OUT) // 1024))


if __name__ == "__main__":
    main()
