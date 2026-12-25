#!/usr/bin/env python3
"""What is easily forgotten in a commit, checked without Mathematica (GitHub runs it on every push): one version everywhere; the number of tests on the badge
of the README is that of the last run; the manual and the showcase in PDF are made from the sources that are here; the links of the README and of the guides
lead to files and sections that exist, and README.md of the guides lists them all. Run from any folder:  python3 Development/check_consistency.py
A copy of the file of the common repository (github.com/n4sd4q/n4sd4q.github.io, design/): change it there."""
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = next(ROOT.glob("*/PacletInfo.wl")).parent.name                 # the folder of the paclet has the name of the package
GUIDES = ROOT / "Documentation" / "guides"
read = lambda path: (ROOT / path).read_text(encoding="utf-8")
problems = []


def slug(heading):
    """The anchor that GitHub gives to a heading: lower case, its letters, digits, hyphens and spaces, these as hyphens."""
    kept = "".join(c for c in re.sub(r"[`*$]", "", heading).strip().lower() if c in "-_ " or unicodedata.category(c)[0] in "LM" or unicodedata.category(c) == "Nd")
    return kept.replace(" ", "-")


# one version: every number x.y.z in the files that state it
version = re.search(r'"Version" -> "([^"]+)"', read(f"{NAME}/PacletInfo.wl")).group(1)
for file in ("CITATION.cff", "README.md", "Examples.wl", "Documentation/guides/Installation.md", f"Documentation/{NAME}_Manual.tex", f"Showcase/{NAME}_Showcase.tex"):
    stated = set(re.findall(r"(?<![\d.])v?(\d+\.\d+\.\d+)(?![\d.])", re.sub(r"^cff-version:.*", "", read(file), flags=re.M)))
    if stated != {version}:
        problems.append(f"{file} states {', '.join(sorted(stated)) or 'no version'}, the paclet is {version}")
if f'${NAME}Version = "{version}"' not in read(f"{NAME}/Kernel/{NAME}.wl"):
    problems.append(f"${NAME}Version is not {version}")
if f"## {version} " not in read("CHANGELOG.md"):
    problems.append(f"CHANGELOG.md has no section for {version}")

# the badge of the tests
ran = re.search(r"^(\d+) passed, 0 failed", read("Tests/RunTests.txt"), re.M)
if not ran or set(re.findall(r"tests-(\d+)%20passed|(\d+) tests passed", read("README.md"))) != {(ran.group(1), ""), ("", ran.group(1))}:
    problems.append("the tests on the badge of README.md are not those of Tests/RunTests.txt")

# the PDFs
made = subprocess.run(["sh", str(ROOT / "Development" / "pdf_sources.sh")], capture_output=True, text=True)
if made.returncode:
    problems.append(made.stdout.strip())

# the links between the files of the repository
headings = lambda text: {slug(h) for h in re.findall(r"^#+ (.*)$", re.sub(r"```.*?```", "", text, flags=re.S), re.M)}
pages = [ROOT / "README.md", *sorted(GUIDES.glob("*.md"))]
for page in pages:
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
    for target in sorted(set(re.findall(r'\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"', text))):
        target = "".join(target)
        own = re.match(rf"https://(?:github\.com/n4sd4q/{NAME}/(?:blob|tree)/main|n4sd4q\.github\.io/{NAME})/([^#?]*)", target)
        if own:
            if own.group(1) and not (ROOT / own.group(1)).exists():
                problems.append(f"{page.relative_to(ROOT)} links {target}, which is not in the repository")
        elif not re.match(r"[a-z]+:", target):
            file, _, section = target.partition("#")
            there = (page.parent / file) if file else page
            if not there.exists():
                problems.append(f"{page.relative_to(ROOT)} links {target}, which does not exist")
            elif section and there.suffix == ".md" and section not in headings(there.read_text(encoding="utf-8")):
                problems.append(f"{page.relative_to(ROOT)} links {target}: there is no such section")
listed = set(re.findall(r"^  - \[[^\]]+\]\(([\w-]+\.md)\):", (GUIDES / "README.md").read_text(encoding="utf-8"), re.M))
for page in pages[1:]:
    if page.name not in listed | {"README.md"}:
        problems.append(f"Documentation/guides/README.md does not list {page.name}")

print("\n".join(problems) if problems else f"consistent: {NAME} {version}, {ran.group(1)} tests, {len(pages) - 1} guides, two PDFs")
sys.exit(bool(problems))
