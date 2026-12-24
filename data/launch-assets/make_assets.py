#!/usr/bin/env python3
"""Regenerate the DevHunt/TinyLaunch assets from the local site files.

Renders site/ with a local headless Chromium (no live site visit, no
account): the logo is the site favicon identity (satellite emoji on
#171221, from site/favicon.svg) at square sizes; screenshots are real
renders of the local site. Requires Pillow and a Chromium headless
shell (set CHROME=/path/to/chrome-headless-shell if not auto-found).
"""
import glob
import os
import shutil
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "..", "site")
PORT = 8791


def find_chrome():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for pattern in (
        os.path.expanduser(
            "~/.cache/ms-playwright/chromium_headless_shell-*/"
            "chrome-headless-shell-linux64/chrome-headless-shell"
        ),
        os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux/chrome"),
    ):
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[-1]
    for name in ("chromium", "chromium-browser", "google-chrome"):
        if shutil.which(name):
            return shutil.which(name)
    sys.exit("No headless Chromium found; set CHROME=/path/to/binary")


def shoot(chrome, url, out, width, height):
    subprocess.run(
        [chrome, "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
         f"--window-size={width},{height}", "--virtual-time-budget=8000",
         f"--screenshot={out}", url],
        check=True, capture_output=True, timeout=120,
    )
    print("wrote", out, os.path.getsize(out), "bytes")


def main():
    chrome = find_chrome()
    tmp = os.path.join(HERE, ".tmp-assets")
    os.makedirs(tmp, exist_ok=True)

    logo_html = os.path.join(tmp, "logo.html")
    with open(logo_html, "w", encoding="utf-8") as fh:
        fh.write(
            "<!doctype html><html><head><meta charset='utf-8'><style>"
            "*{margin:0;padding:0}body{width:1024px;height:1024px;"
            "background:#171221;display:flex;align-items:center;"
            "justify-content:center}div{font-size:620px;line-height:1;"
            "font-family:'Noto Color Emoji',sans-serif}</style></head>"
            "<body><div>\U0001F4E1</div></body></html>"
        )
    shoot(chrome, "file://" + logo_html,
          os.path.join(HERE, "logo-1024.png"), 1024, 1024)
    logo = Image.open(os.path.join(HERE, "logo-1024.png"))
    for size in (512, 220):
        logo.resize((size, size), Image.LANCZOS).save(
            os.path.join(HERE, f"logo-{size}.png"), optimize=True)

    handler = partial(SimpleHTTPRequestHandler, directory=SITE)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}"
    try:
        shoot(chrome, base + "/",
              os.path.join(HERE, "screenshot-1-home.png"), 1600, 1000)
        # Tall renders, cropped to the service grid / table below the fold.
        for name, path in (("cards", "/"), ("table", "/?view=table&free=yes")):
            tall = os.path.join(tmp, f"tall-{name}.png")
            shoot(chrome, base + path, tall, 1600, 2800)
            Image.open(tall).crop((0, 930, 1600, 1930)).save(
                os.path.join(
                    HERE,
                    "screenshot-2-cards.png" if name == "cards"
                    else "screenshot-3-table.png"),
                optimize=True)
        shoot(chrome, base + "/changes/",
              os.path.join(HERE, "screenshot-4-changes.png"), 1600, 1000)
    finally:
        server.shutdown()
    shutil.copyfile(os.path.join(SITE, "og.png"),
                    os.path.join(HERE, "banner-og-1200x630.png"))
    shutil.rmtree(tmp)
    for name in sorted(os.listdir(HERE)):
        if name.endswith(".png"):
            path = os.path.join(HERE, name)
            print(name, Image.open(path).size, os.path.getsize(path))


if __name__ == "__main__":
    main()
