"""The picture that a chat or a social network shows for a link to a package, in the look of its front page: the cover on the left, on the right the result of the opening,
or the figure that the content calls `preview`.

    python3 social.py content/fermiwick OUT.png            1280 x 640 pixels; needs Firefox

GitHub takes it in the settings of the repository (Social preview), the page as image = "Logo/social_preview.png" in content.toml."""
import subprocess
import sys
import tempfile
from pathlib import Path

import kit

STYLE = """
* { box-sizing: border-box; margin: 0; }
body { width: 1280px; height: 640px; display: grid; grid-template-columns: 548px 1fr; overflow: hidden; background: #fff; font-family: Text, serif; }
.cover { padding: 54px 40px 48px 54px; display: flex; flex-direction: column; background: var(--main); color: #fff; }
.cover svg { width: 78px; height: 78px; }
h1 { margin-top: 26px; font: 800 %dpx/1 Titling, serif; }
p { margin-top: 20px; font-size: 32px; line-height: 1.24; }
.cover p:last-child { margin-top: auto; font-size: 22px; opacity: 0.9; }
.result { display: flex; align-items: center; justify-content: center; padding: 30px; }
.result svg { width: 100%%; height: 100%%; max-height: 540px; }
"""


def picture(folder, out):
    page = kit.load(folder)
    o = page.opening
    body = '<div class="cover"><div>%s</div><h1>%s</h1><p>%s</p><p>%s</p></div><div class="result">%s</div>' % (
        kit.logo(page), page.name, kit.prose(page.title), page.url.removeprefix("https://").rstrip("/"), kit.figure(page, kit.option(page, "preview", o.result), "light"))
    html = '<!doctype html><html lang="en"><meta charset="utf-8"><style>%s\n%s\n%s</style>%s</html>' % (
        kit.faces("Titling 800", "Text 400", "Text 400i"), kit.variables(page.colours), STYLE % min(86, 850 // len(page.name)), body)
    with tempfile.TemporaryDirectory() as folder_name:
        file = Path(folder_name, "social.html")
        file.write_text(html, encoding="utf-8")
        subprocess.run(["firefox", "--headless", "--no-remote", "--profile", folder_name, "--window-size=1280,640", "--screenshot", str(Path(out).resolve()), file.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    picture(Path(sys.argv[1]), sys.argv[2])
