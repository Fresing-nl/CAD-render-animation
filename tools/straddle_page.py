"""The owner's page of the straddling machines (task 0889e): the pictures (several can run side by side) and the page that shows them.

    ~/venv/bin/python tools/straddle_page.py --pictures boat_lift          # one machine's pictures into tasks/0889_page/e/img
    ~/venv/bin/python tools/straddle_page.py --page
"""
from __future__ import annotations

import argparse
import html
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "tasks", "0889_page", "e")
# (file, caption, choices, camera, level, grey)
P = {
    "boat_lift": ("Boat lift", "25 to 1,000 tonnes, open in front so a bow or a mast passes. The slings follow the hull; they work for your own boat model too.", [
        ("whole", "35 t with a motor boat", "tonnes=35,load=motor", "corner", "close", 0), ("rear", "From behind", "tonnes=35,load=motor", "rear", "close", 0), ("sail", "75 t with a sailing boat, driven from a cab", "tonnes=75,load=sail,driver=cab", "corner", "close", 0),
        ("slings", "Slings under the hull, close", "tonnes=35,load=motor", "4.2,-6.8,1.0 -2.2,-.6,1.3 34 .72", "close", 0), ("wheel", "A corner with its wheel", "tonnes=35,load=motor", "3.6,-5.8,1.5 -.1,-3,1.1 38 .72", "close", 0), ("blocks", "Hoist blocks", "tonnes=35,load=motor", "3.6,-6.0,3.6 -1.3,-2.5,4.3 42 .72", "close", 0),
        ("grey", "Close-up in grey: only shape and shadow", "tonnes=35,load=motor", "corner", "close", 1), ("near", "Normal in grey", "tonnes=35,load=motor", "corner", "near", 1), ("small", "25 t, empty, wheels crosswise", "tonnes=25,load=none,wheels=cross", "corner", "close", 0),
        ("big", "300 t, wheels turned to spin on the spot", "tonnes=300,load=motor,wheels=spot", "corner", "close", 0), ("huge", "1,000 t: 32 wheels, 16 slings", "tonnes=1000,load=motor", "corner", "close", 0)]),
    "straddle_container": ("Straddle carrier for containers", "Drives over a row of containers with one between its legs. It sets it on one, two or three others.", [
        ("whole", "Over two, with a 40-foot container", "", "corner", "close", 0), ("rear", "From behind", "", "rear", "close", 0), ("three", "Over three, empty, in a bend", "over=three,load=none,wheels=left", "corner", "close", 0),
        ("cab", "The cab: glass down to the floor", "", "5.8,-6.6,9.3 .3,-1.9,9.0 42 .72", "close", 0), ("wheel", "Four wheels a side, each steers", "", "4,-5.5,1.6 -1.5,-2,1.3 36 .72", "close", 0), ("top", "Engine, winches and walkways on top", "", "3,-9,16 -4,0,11.5 36 .72", "close", 0),
        ("grey", "Close-up in grey", "", "corner", "close", 1), ("near", "Normal in grey", "", "corner", "near", 1), ("one", "Over one, a 20-foot container, slanting", "over=one,load=box20,lift=3,wheels=crab", "rear", "close", 0)]),
    "straddle_industry": ("Straddle carrier for yards", "Concrete girders, steel or a container in chains, 20 to 100 tonnes. Its cross beams rise on masts out of the legs.", [
        ("whole", "35 t with a concrete girder", "", "corner", "close", 0), ("cab", "With a 20-foot container, cab low on the left", "load=box20,lift=1.5", "6.4,8.6,2.4 -2.6,0,2.3 36 .72", "close", 0), ("big", "100 t with a 40-foot container", "tonnes=100,load=box40,lift=1.2", "corner", "close", 0),
        ("mast", "Mast, lifting cylinder and chain", "load=box20,lift=1.5", "2.6,4.6,3.6 -.5,1.6,3.8 38 .72", "close", 0), ("wheel", "Wheel and engine", "", "3.6,-4.4,1.3 -.6,-1.9,1.2 36 .72", "close", 0), ("empty", "Empty, by radio, in a bend", "load=none,driver=radio,wheels=left", "corner", "close", 0),
        ("grey", "Close-up in grey", "", "corner", "close", 1), ("near", "Normal in grey", "", "corner", "near", 1)]),
    "yard_gantry": ("Gantry on tyres", "Five to ten rows of containers and a truck lane under it, three to six high. With a hook it serves a yard for steel or concrete.", [
        ("whole", "Six rows, one over five", "", "corner", "close", 0), ("rear", "From behind, with the way up", "", "rear", "close", 0), ("hook", "With a hook and a girder, sixteen wheels, crosswise", "use=hook,load=girder,tyres=sixteen,rows=8,wheels=cross", "corner", "close", 0),
        ("trolley", "The trolley and its cab, from below", "", "3,-2,17.5 -5,6,22 33 .72", "close", 0), ("wheel", "Wheels and engine", "", "7,19,3 -3,12,1.7 33 .72", "close", 0), ("top", "From above: trolley, rails, walkways", "", "14,-4,33 -3.6,5,20 34 .72", "close", 0),
        ("grey", "Close-up in grey", "", "corner", "close", 1), ("near", "Normal in grey", "", "corner", "near", 1), ("spot", "Five rows, one over three, turning on the spot", "wheels=spot,stack=3,rows=5,load=box20", "top", "close", 0)]),
}
LINKS = {                                           # makers' own sheets (tasks/0889/REF-heavy.md); no maker's page of a boat lift could be opened
    "straddle_container": [("Konecranes Noell, data sheet", "https://konecranes.com/system/files/2024-06/7583_konecranes_noell_straddle_carrier_technical_document_new_brand_v6.pdf")],
    "straddle_industry": [("Combilift SC3, brochure", "https://combilift.com/wp-content/uploads/2026/05/Combi-SC-Brochure-2019-Rev1.2.2.pdf"), ("Cometto MTH", "https://www.cometto.com/products/industrial-transporters/mth-straddle-carrier-for-trans-shipment-long-loads/")],
    "yard_gantry": [("Konecranes, data sheet", "https://konecranes.com/sites/default/files/2024-11/7681_rtg_technical_document_v7.pdf"), ("Liebherr, description", "https://www-assets.liebherr.com/media/bu-media/lhbu-mcc/downloads-and-brochures/brochures/lcc/liebherr-rtg-cranes-technical-description.pdf")]}


def pictures(kind, only=(), width=720):
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    for name, _cap, choices, cam, level, grey in P[kind][2]:
        if only and name not in only:
            continue
        shot = ["--shot", cam] if "," not in cam else ["--cam", cam]
        subprocess.run([sys.executable, os.path.join(HERE, "straddle_sheet.py"), "--kind", kind, "--set", choices, *shot, "--level", level, *(["--grey"] if grey else []), "--out", os.path.join(OUT, "img"), "--name", f"{kind}_{name}",
                        "--width", str(width), "--samples", "16"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tail = (cam if "," not in cam else "cam1") + ("_grey" if grey else "")
        os.replace(os.path.join(OUT, "img", f"{kind}_{name}_{tail}.jpg"), os.path.join(OUT, "img", f"{kind}_{name}.jpg"))


def page():
    """The page: one section a machine, tick, remark, one line to copy. Style and script are those of the earlier pick pages."""
    old = open(os.path.join(os.path.dirname(HERE), "tasks", "0836_page", "d1", "index.html"), encoding="utf-8").read()
    css, script = old.partition("<style>")[2].partition("</style>")[0], old.rpartition("<script>")[2].partition("</script>")[0].replace('N="0836d1"', 'N="0889e"')
    from struct import unpack

    def size(f):
        b, i = open(f, "rb").read(), 2
        while i < len(b):
            m, n = b[i + 1], unpack(">H", b[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xC3:
                h, w = unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + n
        return 0, 0

    def fig(kind, name, cap):
        w, h = size(os.path.join(OUT, "img", f"{kind}_{name}.jpg"))
        return f'<figure><img src="img/{kind}_{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{html.escape(P[kind][0] + ": " + cap)}"><figcaption>{html.escape(cap)}</figcaption></figure>'
    body, firsts = [], []
    for n, (kind, (title, about, shots)) in enumerate(P.items(), 1):
        firsts.append(f'<a href="#d{n}"><img src="img/{kind}_whole.jpg" alt="{title}"><b>{n} · {title}</b></a>')
        links = "".join(f'<a href="{u}">{html.escape(t)}</a>' for t, u in LINKS.get(kind, ()))
        body.append(f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{kind}"><h2>{n} · {title}</h2></label><p>{html.escape(about)}</p><div class="six">'
                    + "".join(fig(kind, s[0], s[1]) for s in shots) + f'</div>{"<p class=real>The real ones to compare with: " + links + "</p>" if links else ""}'
                    f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    clip = '<section class="band"><div class="in"><h2>How they move</h2><video controls preload="metadata" playsinline src="clip.mp4" poster="img/clip.jpg" width="640" height="360"></video><p>A boat out of the water and driven off; a container picked and stacked by the carrier; the gantry takes one off a trailer. The film runs three to five times as fast as such machines are. The water and the yard are only for this film.</p></div></section>'
    text = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Straddling machines: do they look right?</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}'
            'video{display:block;width:100%;max-width:960px;height:auto;border-radius:4px;background:#1a2027;margin-bottom:10px}.real a{color:inherit;margin-right:16px;display:inline-block;padding:6px 0}</style></head><body><header class="band top"><div class="in">'
            '<h1>Straddling machines: do they look right?</h1><p>Tick every machine that is good as it is. For one that is not, leave it unticked and write what to change. Then press Copy my picks and paste the line in the chat.</p>'
            '<p>Shapes and sizes follow makers’ data sheets; colours and badge are our own. They look right; they are no transport plan.</p></div></header>'
            f'<section class="band"><div class="in"><h2>The four machines</h2><div class="all">{"".join(firsts)}</div></div></section>{clip}<main class="band"><div class="in">{"".join(body)}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything missing? (optional)" aria-label="Anything missing"><button id="copy" type="button">Copy my picks</button></div></div>'
            f'<script>{script}</script></body></html>')
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pictures", default="", choices=("", *P))
    p.add_argument("--only", default="", help="names of some of its pictures")
    p.add_argument("--page", action="store_true")
    q = p.parse_args()
    if q.pictures:
        pictures(q.pictures, q.only.split(",") if q.only else ())
    if q.page:
        page()
