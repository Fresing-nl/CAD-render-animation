"""Task 0577: the draft pictures into the pick page – each card's ``src`` (a draft under the given folder, as the
draft scripts wrote it) as tasks/0577_page/img/<id>.jpg, 1280 x 720, JPEG 85 (ImageMagick).

    python3 tasks/0577/collect.py <folder the drafts were written under, e.g. /home/user>"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1]
IMG = os.path.join(HERE, "..", "0577_page", "img")
os.makedirs(IMG, exist_ok=True)
for c in json.load(open(os.path.join(HERE, "cards.json"), encoding="utf-8"))["cards"]:
    src = os.path.join(ROOT, c["src"])
    if not os.path.isfile(src):
        print("missing", c["id"], src)
        continue
    subprocess.run(["convert", src, "-resize", "1280x720^", "-gravity", "center", "-extent", "1280x720", "-strip",
                    "-quality", "85", os.path.join(IMG, c["id"] + ".jpg")], check=True)
    print("ok", c["id"])
