"""Writes the typefaces of the layouts as WOFF2 files, cut down to the characters of a page of physics:  python3 make_fonts.py
Needs TeX Live, where the originals are, and fontTools with brotli. The licenses (see LICENSES.md) let one embed and cut them down;
two of them reserve the name of the original, so every subset has a name of its own and keeps the copyright and the license inside."""
import subprocess
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent

# family on the pages: (file in TeX Live, weight, style)
FACES = {
    "Humanist": [("Ysabeau-Regular.otf", 400, "normal"), ("Ysabeau-Italic.otf", 400, "italic"), ("Ysabeau-Medium.otf", 500, "normal"),
                 ("Ysabeau-SemiBold.otf", 600, "normal"), ("Ysabeau-Bold.otf", 700, "normal")],
    "Grotesque": [("CooperHewitt-Semibold.otf", 600, "normal"), ("CooperHewitt-Bold.otf", 700, "normal")],
    "Titling": [("Alegreya-Medium.otf", 500, "normal"), ("Alegreya-ExtraBold.otf", 800, "normal")],
    "Text": [("texgyrepagella-regular.otf", 400, "normal"), ("texgyrepagella-italic.otf", 400, "italic"), ("texgyrepagella-bold.otf", 700, "normal")],
    "Mono": [("IBMPlexMono-Medium.otf", 500, "normal")],
    "Code": [("SourceCodePro-Regular.otf", 400, "normal"), ("SourceCodePro-Medium.otf", 500, "normal")],
}

# Latin with the accents of the names of people, Greek, and the signs of a page of physics
CHARACTERS = (set(range(0x20, 0x7F)) | set(range(0xA0, 0x180)) | set(range(0x391, 0x3CA)) | {0x3D1, 0x3D5, 0x3F5}
              | set(map(ord, "–—‘’“”„†‡•…′″⟨⟩←↑→↓↔−×·√∂∫∑∏∞≈≠≡≤≥∈⊗⊕∓±≪≫⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉ħ\u202f")))
COPYRIGHT_AND_LICENSE = {0, 13, 14}


def write(family, source, weight, style):
    path = subprocess.run(["kpsewhich", source], capture_output=True, text=True).stdout.strip()
    if not path:
        raise SystemExit("make_fonts.py: %s is not in this TeX Live" % source)
    font = TTFont(path)
    options = subset.Options()
    options.layout_features = ["kern", "liga", "mark", "mkmk", "lnum", "onum", "tnum", "pnum"]
    options.name_IDs = ["*"]
    options.notdef_outline = True
    cut = subset.Subsetter(options)
    cut.populate(unicodes=CHARACTERS & set(font.getBestCmap()))
    cut.subset(font)
    # a name of its own; the copyright and the license stay
    label = "%d%s" % (weight, " Italic" if style == "italic" else "")
    names = font["name"]
    names.names = [n for n in names.names if n.nameID in COPYRIGHT_AND_LICENSE]
    full = "Layouts %s %s" % (family, label)
    for number, text in ((1, "Layouts " + family), (2, label), (4, full), (6, full.replace(" ", ""))):
        names.setName(text, number, 3, 1, 0x409)
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames = [full.replace(" ", "")]
        cff.topDictIndex[0].FullName, cff.topDictIndex[0].FamilyName = full, "Layouts " + family
    font.flavor = "woff2"
    out = HERE / ("%s-%d%s.woff2" % (family.lower(), weight, "i" if style == "italic" else ""))
    font.save(out)
    print("%-22s from %-28s %5.1f kB" % (out.name, source, out.stat().st_size / 1024))


if __name__ == "__main__":
    for family, faces in FACES.items():
        for source, weight, style in faces:
            write(family, source, weight, style)
