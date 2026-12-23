#!/usr/bin/env python3
"""How GitHub reads the formulas of a page: every $...$ and $$...$$ must come out whole in a <math-renderer>.
    python3 design/check_math.py PAGE.md ...        (asks GitHub's own Markdown, with gh)"""
import html, json, re, subprocess, sys

for page in sys.argv[1:]:
    text = open(page, encoding='utf-8').read()
    out = subprocess.run(['gh', 'api', 'markdown', '--input', '-'], input=json.dumps({'mode': 'gfm', 'text': text}), capture_output=True, text=True, check=True).stdout
    plain = re.sub(r'`[^`\n]*`', '', re.sub(r'```.*?```', '', text, flags=re.S))     # without the code
    wanted = [m.group(1) or m.group(2) for m in re.finditer(r'\$\$(.+?)\$\$|\$([^$\n]+?)\$', plain, re.S)]
    read = [html.unescape(re.sub('<[^>]+>', '', m)) for m in re.findall(r'<math-renderer[^>]*>(.*?)</math-renderer>', out, re.S)]
    bare = lambda t: re.sub(r'\s|\$|\\(?=[\\{}])', '', t)
    broken = [w for w in wanted if bare(w) not in {bare(r) for r in read}]
    print('%s: %d formulas, %d broken' % (page, len(wanted), len(broken)), *broken, sep='\n   ')
