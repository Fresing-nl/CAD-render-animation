"""Study 0396 E: N sines in a vertex shader in the web machine's Chromium (software GL – a proxy, NOT a phone).

    ~/venv/bin/python tasks/0396/web/measure_web.py   -> results/web_sines.json
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

page_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sines.html")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page(viewport={"width": 960, "height": 540})
    pg.goto("file://" + page_path)
    res = pg.evaluate("runAll()")
    b.close()
print(res)
common.save("web_sines", dict(rows=res, note="Chromium headless with SwiftShader (software GL on the web machine's "
                                             "processor): only the ratio between 16, 32 and 64 waves means anything"))
