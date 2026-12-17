"""
For developers only: redraws the pin pictures Setup Map shows (tools/pin_images/*.png)
from assets/icons.js, so they match the map. Run it after changing an icon or color there:

    python3 tools/make_pin_images.py

Needs Google Chrome (or Chromium / Microsoft Edge) installed. County staff never need this.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from location_types import ALL_ICONS, OTHER_ICON

TOOLS_DIR = Path(__file__).resolve().parent
ICONS_JS = TOOLS_DIR.parent / "assets" / "icons.js"
OUT_DIR = TOOLS_DIR / "pin_images"
HEIGHT = 40
WIDTH = round(HEIGHT * 32 / 42)  # same shape as the pins on the map

PAGE = """<!doctype html>
<html style="background:transparent"><body style="margin:0;background:transparent">
<script src="{icons_js}"></script>
<div id="pin" style="line-height:0"></div>
<script>
  const name = new URLSearchParams(location.search).get("icon");
  document.getElementById("pin").innerHTML = MapIcons.pinSvg(name, {height});
</script>
</body></html>
"""


def find_browser() -> str:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for path in candidates:
        if Path(path).exists():
            return path
    raise SystemExit("Could not find Google Chrome, Chromium or Microsoft Edge.")


def main() -> None:
    browser = find_browser()
    OUT_DIR.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "pin.html"
        page.write_text(PAGE.format(icons_js=ICONS_JS.as_uri(), height=HEIGHT), encoding="utf-8")
        for icon in (*ALL_ICONS, OTHER_ICON):
            out = OUT_DIR / f"{icon}.png"
            subprocess.run(
                [
                    browser, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--default-background-color=00000000", "--allow-file-access-from-files",
                    f"--user-data-dir={Path(tmp) / 'profile'}",
                    f"--window-size={WIDTH},{HEIGHT}", f"--screenshot={out}",
                    f"{page.as_uri()}?icon={icon}",
                ],
                check=True,
                capture_output=True,
                timeout=60,
            )
            print(f"  {out.relative_to(TOOLS_DIR.parent)}")
    print(f"Done: {len(ALL_ICONS) + 1} pictures.")


if __name__ == "__main__":
    sys.exit(main())
