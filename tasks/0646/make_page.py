"""Task 0646: the pick page `tasks/0646_page/index.html` from the renders in `tasks/0646/out/` and the numbers in
`results.jsonl` / `playback.jsonl`. Pictures: the 1920 x 1080 render (opens on a click), a 1100 px copy on the page and
a 100 % crop of the edge (960 x 540 out of the 1920 picture).

    python3 tasks/0646/make_page.py          (needs ImageMagick's `convert`)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_frame import esc, fig, page, pics, question, table, tick, ul, video  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
PAGE = os.path.join(ROOT, "tasks", "0646_page")
IMG = os.path.join(PAGE, "img")

# the 100 % crop per picture: (x, y) of a 960 x 540 window in the 1920 x 1080 render
CROPS = {
    "quay_calm": (150, 430), "quay_bft5": (150, 430), "quay_wall": (480, 300), "hull": (0, 300),
    "hull_close": (300, 380), "pile": (700, 250), "pile_close": (480, 420), "foot": (480, 270),
    "shore": (480, 400), "swash": (480, 430), "under": (480, 0), "above": (480, 270),
}


def results():
    """The last line per output file."""
    out = {}
    for name in ("results.jsonl", "playback.jsonl"):
        p = os.path.join(HERE, name)
        if not os.path.exists(p):
            continue
        for line in open(p):
            d = json.loads(line)
            key = d.get("out") or "playback:%s:%s" % (d["scene"], ",".join(d["proto"]))
            out[key] = d
    return out


R = results()


def res(name, sub=""):
    sub = sub if not sub or sub.endswith("/") else sub + "/"
    return R.get("tasks/0646/out/%s%s.jpg" % (sub, name), {})


def secs(name, sub=""):
    d = res(name, sub)
    return d.get("render_s")


def tm(name):
    """The timing run (960 x 540, 16 samples): mean render seconds of its two renders, set-up s, peak MB."""
    ds = [res("%s_%d" % (name, i), "time/") for i in (1, 2)]
    ds = [d for d in ds if d]
    if not ds:
        return None
    return {"s": sum(d["render_s"] for d in ds) / len(ds), "spread": max(d["render_s"] for d in ds) - min(d["render_s"] for d in ds),
            "proto_s": max(d["proto_s"] for d in ds), "peak_mb": max(d["peak_mb"] for d in ds), "n": len(ds)}


def ratio(after, before, sub=""):
    a, b = secs(after, sub), secs(before, sub)
    return "× %.2f" % (a / b) if a and b else "–"


def _convert(*args):
    subprocess.run(["convert", *args], check=True)


def prep(name, crop_key=None, sub=""):
    """Copies one render into img/ (full, page size, crop); returns (page src, full src, crop src or None)."""
    src = os.path.join(OUT, sub, name + ".jpg")
    if not os.path.exists(src):
        return None
    full = os.path.join(IMG, name + ".jpg")
    mid = os.path.join(IMG, name + "_m.jpg")
    if not os.path.exists(full) or os.path.getmtime(full) < os.path.getmtime(src):
        _convert(src, "-strip", "-quality", "80", full)
        _convert(src, "-strip", "-resize", "1100x", "-quality", "80", mid)
    crop = None
    key = crop_key or next((k for k in sorted(CROPS, key=len, reverse=True) if name.startswith(k)), None)
    if key in CROPS:
        x, y = CROPS[key]
        crop = os.path.join(IMG, name + "_c.jpg")
        if not os.path.exists(crop) or os.path.getmtime(crop) < os.path.getmtime(src):
            _convert(src, "-strip", "-crop", "960x540+%d+%d" % (x, y), "+repage", "-quality", "85", crop)
    rel = lambda p: os.path.relpath(p, PAGE) if p else None  # noqa: E731
    return rel(mid), rel(full), rel(crop)


def pair(before, after, cap_before, cap_after, crop=True, sub=""):
    """Before / after side by side, their 100 % crops under them (``sub``: the after picture's sub-folder)."""
    a, b = prep(before), prep(after, sub=sub)
    figs, crops = [], []
    for p, name, cap, sb in ((a, before, cap_before, ""), (b, after, cap_after, sub)):
        if p is None:
            figs.append('<p class="d">(%s – not rendered)</p>' % esc(name))
            continue
        figs.append(fig(p[0], cap, "h", full=p[1], alt=cap))
        if crop and p[2]:
            crops.append(fig(p[2], "100 % crop – " + cap, "h", alt="crop " + cap))
    return pics(*figs) + (pics(*crops) if crops else "")


def one(name, cap, cls="t", sub=""):
    p = prep(name, sub=sub)
    if p is None:
        return '<p class="d">(%s – not rendered)</p>' % esc(name)
    return fig(p[0], cap, cls, full=p[1], alt=cap)


def clip(name, cap):
    src = os.path.join(OUT, "clip_%s.mp4" % name)
    if not os.path.exists(src):
        return '<p class="d">(clip %s – not made)</p>' % esc(name)
    dst = os.path.join(IMG, "clip_%s.mp4" % name)
    shutil.copyfile(src, dst)
    poster = os.path.join(OUT, "c_%s_after" % name, "0024.jpg")
    pp = None
    if os.path.exists(poster):
        pp = os.path.join(IMG, "clip_%s_poster.jpg" % name)
        _convert(os.path.join(OUT, "c_%s_before" % name, "0024.jpg"), poster, "+append", "-quality", "75", pp)
    return video(os.path.relpath(dst, PAGE), cap, "w", poster=os.path.relpath(pp, PAGE) if pp else None)


def card(html):
    return '<div class="card">%s</div>' % html


# ---- the page --------------------------------------------------------------------------------------------------

def body():
    from page_text import build
    return build(globals())


def main():
    os.makedirs(IMG, exist_ok=True)
    html = page("0646 – the water at the edge: pick page", "water edge quay hull pile shore caustics underwater",
                body())
    with open(os.path.join(PAGE, "index.html"), "w") as fh:
        fh.write(html)
    size = sum(os.path.getsize(os.path.join(IMG, f)) for f in os.listdir(IMG))
    print("page written: %d bytes html, %d files / %.1f MB in img/" % (len(html), len(os.listdir(IMG)), size / 1e6))


if __name__ == "__main__":
    main()
