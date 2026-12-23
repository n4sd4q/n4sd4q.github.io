"""Every relative link of the pages in a folder must lead to a file, and every #section to an anchor:  python3 check_links.py site"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
pages = {p.resolve(): p.read_text(encoding="utf-8") for p in root.rglob("*.html")}
anchors = {p: set(re.findall(r'\bid="([^"]+)"', text)) for p, text in pages.items()}
bad = set()
for page, text in pages.items():
    for address in re.findall(r'<(?:a|link|script|img)\b[^>]*?\b(?:href|src)="([^"]+)"', text):
        if re.match(r"[a-z]+:", address):
            continue
        name, _, section = address.partition("#")
        target = (page.parent / name).resolve() if name else page
        if not target.exists():
            bad.add((page.relative_to(root.resolve()), address, "no such file"))
        elif section and target in anchors and section not in anchors[target]:
            bad.add((page.relative_to(root.resolve()), address, "no such section"))
for problem in sorted(bad, key=str):
    print("  ", *problem)
print("%d pages, %d links that lead nowhere" % (len(pages), len(bad)))
sys.exit(bool(bad))
