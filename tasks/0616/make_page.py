"""Task 0616: puts the prototype's numbers into the pick page and copies its pictures (1600 px wide) and the clip.

    ~/venv/bin/python tasks/0616/make_page.py        # after experiments.py --pictures --clip
"""

import json
import os
import re
import shutil

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(HERE), "0616_page")
PICTURES = ("kinds", "compensation", "limits", "leads", "a_frame", "two_cranes", "deck_plan", "ahc_frame")


def main():
    with open(os.path.join(HERE, "data.json"), encoding="utf-8") as f:
        d = json.load(f)
    with open(os.path.join(HERE, "frames.json"), encoding="utf-8") as f:
        frames = json.load(f)
    data = {"frames": frames, "a": {"rows": d["a_frame"]["rows"]}}
    path = os.path.join(PAGE, "index.html")
    with open(path, encoding="utf-8") as f:
        page = f.read()
    blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    page, n = re.subn(r"/\*DATA\*/.*?/\*END\*/", lambda m: "/*DATA*/" + blob + "/*END*/", page, count=1, flags=re.S)
    assert n == 1, "the page has no DATA line"
    os.makedirs(os.path.join(PAGE, "img"), exist_ok=True)
    for name in PICTURES:
        im = Image.open(os.path.join(HERE, "img", name + ".png")).convert("RGB")
        w = 1600 if name != "ahc_frame" else 1280
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        if name not in ("kinds", "deck_plan"):                # these two lose their few coloured marks
            im = im.quantize(colors=128, dither=Image.Dither.NONE)
        im.save(os.path.join(PAGE, "img", name + ".png"), optimize=True)
        page = re.sub(r'(<img src="img/%s\.png"[^>]*?) width="\d+" height="\d+"' % name,
                      lambda m, im=im: '%s width="%d" height="%d"' % (m.group(1), im.width, im.height), page)
    shutil.copyfile(os.path.join(HERE, "img", "ahc.mp4"), os.path.join(PAGE, "img", "ahc.mp4"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    print("page:", os.path.getsize(path) // 1024, "kB;",
          sum(os.path.getsize(os.path.join(PAGE, "img", n)) for n in os.listdir(os.path.join(PAGE, "img"))) // 1024, "kB of pictures")


if __name__ == "__main__":
    main()
