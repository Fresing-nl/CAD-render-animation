"""Task 0892c: writes c/index.html – pictures in c/img/ (pictures_c.py), measured sizes from c/measured_*.json, words from here.

    ~/venv/bin/python tasks/0892_page/make_page_c.py"""
import glob
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import make_page as P  # noqa: E402
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

P.B = C = os.path.join(HERE, "c")
e = html.escape
D = "https://medialibrary.damen.com/"
# id, heading, what she is, what can be chosen, {picture: caption}
BOATS = json.load(open(os.path.join(C, "boats.json")))


def figures(name, says):
    q = [(f"{name}_{k}.jpg", t) for k, t in says.items() if os.path.exists(os.path.join(C, "img", f"{name}_{k}.jpg"))]
    return '<div class="two">' + "".join(P.img(*x) for x in q) + "</div>"


def measured():
    out = ""
    label = {b["id"]: b["label"] for b in BOATS}
    for f in sorted(glob.glob(os.path.join(C, "measured_*.json"))):
        for name, rows in json.load(open(f)).items():
            T = [(n, f"{r:.2f} m", f"{o:.2f} m", f"{round((o - r) * 1000):+d} mm") for n, r, o in rows]
            worst = max(abs(int(q[3][:-3])) for q in T)
            out += f"<details><summary>{e(label.get(name, name))}: {len(T)} sizes, the largest difference {worst} mm</summary>{P.table(T, ('Size', 'Real', 'Ours', 'Difference'))}</details>"
    return out


def main():
    body = ""
    for k, b in enumerate(BOATS, 1):
        links = " · ".join(f'<a href="{u}">{e(t)}</a>' for t, u in b["links"])
        body += (f'<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{k}" data-id="{e(b["label"].lower())}"><h2>{k} · {e(b["label"])}, {e(b["sizes"])}</h2></label><p>{e(b["says"])}</p>{figures(b["id"], b["pictures"])}'
                 f'<p><b>To choose:</b> {e(b["choose"])}</p><p>Real ones: {links}</p><input type="text" data-n="{k}" placeholder="A remark on the {e(b["label"].lower())} (optional)" aria-label="A remark on the {e(b["label"].lower())}"></section>')
    review = open(os.path.join(C, "review.html")).read()
    body += f'<section class="d"><h2>How close they are to the real ones</h2><p>Measured in the finished models against the makers’ drawings.</p>{measured()}<h3>A second AI that did not build them looked at the pictures</h3>{review}'
    body += f'<h3>Triangles, as shown</h3>{P.table(json.load(open(os.path.join(C, "triangles.json"))), ("Boat", "Close-up", "Normal", "Light", "Far"))}</section>'
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Crew and fast boats</title><meta name="claude:search" content="Sixteen boats drawn in the computer, with pictures: crew vessels, landing craft, pilot, rescue, patrol and survey boats, rubber boats, lifeboats. Tick each one that is good enough, write a remark, copy the picks at the bottom."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{P.MORE}</style></head><body>'
            f'<header class="band top"><div class="in"><h1>Crew and fast boats</h1><p>{len(BOATS)} boats in the look of the crew vessel you liked. Tick each one that is good enough to be offered in the app; write a remark where something still gives her away. '
            'Copy your picks at the bottom and paste them in the chat. All pictures are made with the web machine’s processor. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0892c"))}</script></body></html>\n')
    open(os.path.join(C, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
