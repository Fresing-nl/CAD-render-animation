"""Task 0892b: writes b/index.html – pictures in b/img/, the measured table from b/measured.json (measure_ctv.py).

    ~/venv/bin/python tasks/0892_page/make_page.py"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from tools.vehicle_sheet import SCRIPT, STYLE  # noqa: E402

e = html.escape
B = os.path.join(HERE, "b")
MORE = """.two{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:18px}.two figure{margin:0}.one{margin-bottom:18px}h3{font-size:19px;margin:26px 0 10px}
.wide{overflow-x:auto;margin-bottom:18px}table{border-collapse:collapse;font-size:15px;width:100%;max-width:900px}th,td{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--line);vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}a{color:light-dark(#1a5fa0,#8cc4f5)}details{margin-bottom:14px}summary{cursor:pointer;font-weight:600;min-height:32px}
ol,ul{margin:0 0 14px;padding-left:22px;max-width:75ch}li{margin-bottom:5px}.top a{color:#a9d3f7}
@media(max-width:800px){.two{grid-template-columns:1fr}body{padding-bottom:210px}h1{font-size:28px}td,th{padding-right:8px;font-size:14px}}"""

SIZES = {}


def size(name):
    from struct import unpack
    d = open(os.path.join(B, "img", name), "rb").read()
    i = 2
    while True:
        k, n = d[i + 1], unpack(">H", d[i + 2:i + 4])[0]
        if 0xC0 <= k <= 0xC3:
            h, w = unpack(">HH", d[i + 5:i + 9])
            return w, h
        i += 2 + n


def img(name, says, first=False):
    w, h = size(name)
    return f'<figure><a href="img/{name}"><img src="img/{name}" width="{w}" height="{h}" {"" if first else "loading=lazy "}alt="{e(says)}"></a><figcaption>{e(says)}</figcaption></figure>'


def pair(*q):
    return f'<div class="two">{"".join(img(*x) for x in q)}</div>'


def table(rows, head):
    return ('<div class="wide"><table><thead><tr>' + "".join(f'<th{" class=n" if k else ""}>{e(h)}</th>' for k, h in enumerate(head)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td{" class=n" if k else ""}>{e(str(c))}</td>' for k, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")


def measured(name="measured.json"):
    m = json.load(open(os.path.join(B, name)))
    out, groups = "", {}
    for g, n, real, ours, *_ in m["out"]:
        groups.setdefault(g, []).append((n, f"{real:.2f} m", f"{ours:.2f} m", f"{round((ours - real) * 1000):+d} mm"))
    for g, rows in groups.items():
        worst = max(abs(int(r[3][:-3])) for r in rows)
        out += f"<details><summary>{e(g)}: {len(rows)} sizes, the largest difference {worst} mm</summary>{table(rows, ('Size', 'Real', 'Ours', 'Difference'))}</details>"
    rows = [(n, f"{real:g}{'°' if u == '°' else ' m' if u else ''}", f"{ours:.1f}°" if u == "°" else f"{ours:.2f} m" if u else f"{ours:g}", f"{ours - real:+.1f}°" if u == "°" else f"{round((ours - real) * 1000):+d} mm" if u else "same") for n, real, ours, _l, u in m["glass"]]
    out += f"<details open><summary>Windows: {len(rows)} sizes, the largest difference {max(abs(int(r[3][:-3])) for r in rows if r[3].endswith('mm'))} mm and {max(abs(float(r[3][:-1])) for r in rows if r[3].endswith('°'))}°</summary>{table(rows, ('Size', 'Real', 'Ours', 'Difference'))}</details>"
    rows = [(n, "not on the drawing" if real is None else f"{real} mm", f"{ours} mm") for n, real, ours in m["depth"]]
    return out + f"<details><summary>Steps in depth: what stands in front of what</summary>{table(rows, ('Piece', 'Real', 'Ours'))}</details>"


WORK = (("The tug she follows most, 16.8 m: drawings and a photo", "https://medialibrary.damen.com/m/6f16341d89af7432/original/Stan-Tug-1606.pdf"),
        ("A sister of 10.7 m with a deck crane, many photos", "https://medialibrary.damen.com/m/6585d4a3c029cf12/original/used-stan-tugboat-1004-for-sale-damen-trading-07611.pdf"),
        ("A tug of 14.9 m", "https://medialibrary.damen.com/asset/b8618923-35db-4dca-b8d9-25c6aeaab778/used-tugboat-damen-trading-07833.pdf"),
        ("A tender of 15 m", "https://medialibrary.damen.com/m/35bc7956fb85f87d/original/damen-product-sheet-stan-tender-1504.pdf"))


def work_boat(n):
    tri = table([(k, f"{v[0]:,}", f"{v[1]:,}", f"{v[2]:,}") for k, v in n["work"].items()], ("Level", "As shown", "Heaviest set-up", "Limit"))
    links = "".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in WORK)
    p = lambda *q: pair(*(("w_" + a, *b) for a, *b in q))                                              # noqa: E731
    return f"""<section class="d" id="d2"><label class="h"><input type="checkbox" value="1" data-id="work boat"><h2>1 · Steel work boat, 16.8 m</h2></label>
<p>New. Tick the box if she is good enough. Otherwise say below what still gives her away.</p>
<input type="text" data-n="2" placeholder="A remark on the work boat (optional)" aria-label="A remark on the work boat">
<h3>Before and after</h3>
{p(("before_bow.jpg", "Before: bow"), ("bow.jpg", "Now: bow", True))}{p(("before_stern.jpg", "Before: stern"), ("stern.jpg", "Now: stern"))}{p(("before_side.jpg", "Before: side"), ("side.jpg", "Now: side"))}{p(("before_above.jpg", "Before: from above"), ("above.jpg", "Now: from above"))}
<h3>Close by</h3>
{p(("wheelhouse.jpg", "Wheelhouse"), ("roof.jpg", "On the roof"))}{p(("crane.jpg", "Deck crane, folded; towing posts and hook"), ("crane_work.jpg", "Deck crane at work over the side"))}{p(("deck.jpg", "Working deck aft"), ("foredeck.jpg", "Foredeck"))}{p(("bowfender.jpg", "Bow fender and anchor"), ("set_20.jpg", "20 m, orange, without tyres"))}
<h3>At dusk</h3>
{p(("dusk.jpg", "Bow at dusk, lamps on"), ("dusk_stern.jpg", "Stern at dusk"))}
<h3>Out of the water</h3>
{p(("dry_bow.jpg", "Bow"), ("dry_stern.jpg", "Stern: propellers in rings, rudders"))}
<h3>All in grey: only the shape</h3>
{p(("grey.jpg", "Close-up"), ("grey_near.jpg", "Normal"))}{p(("grey_house.jpg", "Wheelhouse, Close-up"), ("grey_deck.jpg", "Working deck, Close-up"))}{p(("bow_near.jpg", "Normal in colour"))}
<p>Length 16 to 20 m, width up to 8 m, with or without crane, winches, old tyres and people, colours, wear.</p>
<h3>How close she is to the real one</h3><p>Measured in the finished model against the maker’s drawing. Goal: outline within 50 mm, windows within 30 mm and 2°.</p>{measured("measured_work.json")}
<p><b>Different on purpose</b>, so that nobody can name her: the deck crane, the old tyres, the lamps and the things on deck, the name and the colours.</p>
<h3>Someone who did not build her looked at the pictures</h3>{n["work_review"]}
<h3>Triangles</h3>{tri}
<h3>The real ones</h3><ul>{links}</ul></section>"""


def main():
    links = "".join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in (
        ("Crew vessel 26 m, drawings and photos (her outline, wheelhouse and deck)", "https://medialibrary.damen.com/m/1144b11f77d1a383/original/fast-crew-supplier-2610-damen-trading-07758.pdf"),
        ("A sister, seen from aft", "https://medialibrary.damen.com/m/561ca5b9d65bd40f/original/fcs-2610-for-sale-damen-trading-07757.pdf"),
        ("A sister with the yellow deck crane, seen from above", "https://medialibrary.damen.com/asset/db48706e-4970-4557-96eb-9ba238402f4a/fcs-2610-damen-trading-07832.pdf"),
        ("Another yard's crew vessel 25 m (cabin front, bow under water)", "https://medialibrary.damen.com/asset/3e3fbbc4-3036-4d04-919b-741b61136396/crew-transfer-vessel-damen-trading-07830.pdf"),
        ("A third one", "https://medialibrary.damen.com/m/7e283f67ee338706/original/ctv-for-sale-damen-trading-07751.pdf")))
    n = json.load(open(os.path.join(B, "numbers.json")))
    tri = table([(k, f"{v[0]:,}", f"{v[1]:,}", f"{v[2]:,}") for k, v in n["triangles"].items()], ("Level", "As shown", "Heaviest set-up", "Limit"))
    body = f"""{work_boat(n)}<section class="d" id="d1"><h2>2 · Crew vessel with a long foredeck, 25 m</h2>
<p>You approved her on 25 December. She is here for comparison; since then only the ends of her fenders were made smoother.</p>
<h3>Before and after</h3>
{pair(("before_bow.jpg", "Before: bow"), ("bow.jpg", "Now: bow", True))}{pair(("before_stern.jpg", "Before: stern"), ("stern.jpg", "Now: stern"))}{pair(("before_side.jpg", "Before: side"), ("side.jpg", "Now: side"))}{pair(("before_above.jpg", "Before: from above"), ("above.jpg", "Now: from above"))}
<h3>Close by</h3>
{pair(("wheelhouse.jpg", "Wheelhouse and cabin front"), ("bowfender.jpg", "Bow fender"))}{pair(("crane.jpg", "Deck crane, folded"), ("crane_work.jpg", "Deck crane at work"))}{pair(("deck.jpg", "Foredeck, from the bow platform"), ("aft.jpg", "Aft deck"))}
<h3>At dusk</h3>
{pair(("dusk.jpg", "Bow at dusk, lamps on"), ("dusk_stern.jpg", "Stern at dusk"))}
<h3>Out of the water</h3>
{pair(("dry_bow.jpg", "Bow, with the thrusters"), ("dry_stern.jpg", "Stern, with screws and rudders"))}
<h3>All in grey: only the shape</h3>
{pair(("grey.jpg", "Close-up"), ("grey_near.jpg", "Normal"))}{pair(("grey_house.jpg", "Wheelhouse, Close-up"), ("grey_house_near.jpg", "Wheelhouse, Normal"))}{pair(("grey_deck.jpg", "Foredeck, Close-up"), ("bow_near.jpg", "Normal in colour"))}
<h3>Other sizes and set-ups</h3>
{pair(("set_20.jpg", "20 m, orange, no crane, two life rafts"), ("set_28.jpg", "28 m, green, two cranes and a container"))}
<p>Length 20 to 28 m, width 8.5 to 10.8 m, crane or cranes, container, blocks or tubes as bow fender, screws or water jets, seats, life rafts, mast, colours, wear, with or without people.</p>
</section>
<section class="d"><h2>How close she is to the real one</h2><p>Measured in the finished model against the maker's drawing. Goal: outline within 50 mm, windows within 30 mm and 2°.</p>{measured()}
<p><b>Different on purpose</b>, so that nobody can name her: the cabin has a door and wide dark windows at the front, the bow is rounded under water, the mast is a different one, and so are name and colours.</p>
<h3>Someone who did not build her looked at the pictures</h3>{n["review"]}
<h3>Triangles</h3>{tri}
<h3>The real ones</h3><ul>{links}</ul></section>"""
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Boats: the look, proven on two</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{MORE}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Boats: the look, proven on two</h1><p>New: the steel work boat, at the top. Under her the crew vessel you approved. All pictures are made with the web machine’s processor. Click a picture to see it large.</p></div></header>'
            f'<main class="band"><div class="in">{body}</div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0892b"))}</script></body></html>\n')
    open(os.path.join(B, "index.html"), "w").write(page)


if __name__ == "__main__":
    main()
