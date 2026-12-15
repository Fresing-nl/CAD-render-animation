"""Task 0744: writes the pick page ``tasks/0744_page/index.html`` from ``page_template.html``: the pictures and the clip
from ``tasks/0744/img/`` as data addresses (one file, works offline) and the prototype's reference numbers from
``tasks/0744/data.json`` (the page check compares the page's own sums and simulation with them)."""

import base64
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.dirname(HERE)
OUT = os.path.join(os.path.dirname(TASK), "0744_page", "index.html")
TYPES = {".png": "image/png", ".mp4": "video/mp4", ".gif": "image/gif"}


def main():
    with open(os.path.join(HERE, "page_template.html"), encoding="utf-8") as f:
        html = f.read()

    def img(mo):
        name = mo.group(1)
        with open(os.path.join(TASK, "img", name), "rb") as g:
            raw = g.read()
        return "data:%s;base64,%s" % (TYPES[os.path.splitext(name)[1]], base64.b64encode(raw).decode())

    html = re.sub(r"\{\{img:([^}]+)\}\}", img, html)
    with open(os.path.join(TASK, "data.json"), encoding="utf-8") as f:
        d = json.load(f)
    ref = dict(hand=d["hand"], release={k: v for k, v in d["release"].items() if k.startswith(("case2_zeta", "frame50"))})
    html = html.replace("/*DATA*/null", json.dumps(ref, separators=(",", ":")))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(OUT, round(len(html) / 1024), "KB")


if __name__ == "__main__":
    main()
