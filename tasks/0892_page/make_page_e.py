"""Task 0892e: writes e/index.html – pictures in e/img/<type>_<shot>.jpg, sizes from e/measured_*.json, triangles from e/triangles_*.json (count_offshore.py), the independent look from e/review.html.

    ~/venv/bin/python tasks/0892_page/make_page_e.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import make_page as P  # noqa: E402
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
P.B = B = os.path.join(HERE, "e")
SHEET = "https://medialibrary.damen.com/"
# id, title, a line about sizes and what she can have, [(picture, what it shows)], [(words, link)]
SHIPS = json.load(open(os.path.join(B, "ships.json")))


def ship(k, s, m, n):
    i = s["id"]
    q = [(f"{i}_{a}.jpg", t) for a, t in s["pictures"] if os.path.exists(os.path.join(B, "img", f"{i}_{a}.jpg"))]
    pics = "".join(P.pair(*((a, t, k == 1 and j == 0) for a, t in q[j:j + 2])) for j in range(0, len(q), 2))
    rows = [(w, f"{real:g} m", f"{ours:.2f} m", f"{ours - real:+.2f} m") for name, w, real, ours, _lim in m if name == i]
    size = f"<details><summary>Sizes against the maker's drawing: {len(rows)}, the largest difference {max(abs(float(r[3][:-2])) for r in rows):.2f} m</summary>{P.table(rows, ('Size', 'Drawing', 'Ours', 'Difference'))}</details>" if rows else ""
    t = n["triangles"].get(i)
    tri = f"<details><summary>Triangles: {t['Close-up'][0]:,} close up, {t['Light'][0]:,} from afar</summary>{P.table([(a, f'{b[0]:,}', f'{b[1]:,}', f'{b[2]:,}') for a, b in t.items()], ('Level', 'As shown', 'Heaviest set-up', 'Limit'))}</details>" if t else ""
    links = "".join(f'<li><a href="{e(u)}">{e(w)}</a></li>' for w, u in s["links"])
    return (f'<section class="d" id="d{k}"><label class="h"><input type="checkbox" value="{k}" data-id="{e(i)}"><h2>{k} · {e(s["title"])}</h2></label><p>{e(s["says"])}</p>'
            f'<input type="text" data-n="{k}" placeholder="A remark on this one (optional)" aria-label="A remark on {e(s["title"])}">{pics}{size}{tri}<details><summary>The real ones</summary><ul>{links}</ul></details></section>')


def main():
    look = os.path.join(B, "review.html")
    n = {"triangles": {f[10:-5]: json.load(open(os.path.join(B, f))) for f in sorted(os.listdir(B)) if f.startswith("triangles_")}, "review": open(look).read() if os.path.exists(look) else ""}
    m = [r for f in sorted(os.listdir(B)) if f.startswith("measured_") for r in json.load(open(os.path.join(B, f)))]
    top = "".join(f'<a href="#d{k}"><img src="img/{s["id"]}_bow.jpg" alt="" width="1200" height="750"><b>{k} · {e(s["title"])}</b></a>' for k, s in enumerate(SHIPS, 1))
    body = (f'<section><p>Tick a ship when she is good enough. Below each one you can write what still gives her away. Then press "Copy my picks" and paste the line in the chat.</p><div class="all">{top}</div></section>'
            + "".join(ship(k, s, m, n) for k, s in enumerate(SHIPS, 1))
            + f'<section class="d"><h2>Someone who did not build them looked at the pictures</h2>{n.get("review", "")}</section>')
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Boats: offshore ships, coasters, barges, jack-ups</title><meta name="claude:search" content="A picture page of eleven drawn ships: supply ships, an anchor handler, a standby ship, coasters, a flat barge and jack-ups. You tick the ones that look real enough, write a remark, and copy your picks."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{P.MORE}.all{{grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr));margin-bottom:26px}}@media(max-width:600px){{.all{{grid-template-columns:1fr 1fr;gap:10px;font-size:14px}}}}.d input[type=text]{{margin-bottom:12px}}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Offshore ships, coasters, barges, jack-ups</h1><p>All pictures are made with the web machine’s processor. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0892e"))}</script></body></html>\n')
    open(os.path.join(B, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
