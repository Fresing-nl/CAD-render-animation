"""The owner's page of the other carriers (task 0889b): the pictures (two kinds can run side by side) and the page that shows them.

    ~/venv/bin/python tools/carrier_page.py --pictures pot_carrier          # one machine's pictures into tasks/0889_page/b/img
    ~/venv/bin/python tools/carrier_page.py --page
"""
from __future__ import annotations

import argparse
import html
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "tasks", "0889_page", "b")
SIZES = "27,-15,11 -6,9,0 40 .56"
# kind: (title, what it is, [(file, caption, choices, shot or camera, level, grey)])
P = {
    "yard_transporter": ("Yard transporter", "One long table for sections of a ship, 50 to 1,000 tonnes. Every wheel pair steers; a cab hangs under one end or both.", [
        ("whole", "300 t, empty", "", "corner", "close", 0), ("load", "With a section of a ship", "load=section", "corner", "close", 0), ("smooth", "The other look: smooth sides", "look=smooth", "corner", "close", 0),
        ("sizes", "Three sizes side by side: 50, 300 and 1,000 t", "tonnes=50;tonnes=300;tonnes=1000", SIZES, "close", 0), ("bend", "Wheels in a bend", "wheels=left", "corner", "close", 0), ("rear", "From behind", "", "rear", "close", 0)]),
    "steel_table": ("Steel works carrier", "Drives under a pallet, rises and carries it off: slabs, coils. The cab stands high at the front, or low so that the whole carrier fits under.", [
        ("whole", "Empty, high cab", "", "corner", "close", 0), ("load", "Slabs", "load=slabs", "corner", "close", 0), ("smooth", "Coils, low cabs, smooth sides", "load=coils,cab=low,look=smooth", "corner", "close", 0), ("low", "Low cabs, empty", "cab=low", "corner", "close", 0)]),
    "pot_carrier": ("Slag pot carrier", "Backs up round a pot, two arms lift it, two cylinders tip it out over the rear. 60 to 170 tonnes in the six real sizes.", [
        ("whole", "80 t, empty, arms down", "tonnes=80", "rear", "close", 0), ("load", "With its pot", "tonnes=80,load=pot", "rear", "close", 0), ("tip", "Tipping", "tonnes=80,load=pot,raised=26,tip=100", "rear", "close", 0), ("smooth", "170 t, bent, the other look", "tonnes=170,load=pot,look=smooth,bend=25", "corner", "close", 0)]),
    "slab_carrier": ("Slab carrier", "Backs over a pile of slabs; four tongs grip it and lift it off the floor. 60 to 200 tonnes.", [
        ("whole", "120 t, empty", "", "corner", "close", 0), ("load", "With its slabs", "load=slabs", "rear", "close", 0), ("smooth", "200 t, bent, the other look", "tonnes=200,load=slabs,look=smooth,bend=20", "corner", "close", 0)]),
    "beam_carrier": ("Bridge beam carriers", "Two carriers that share one long beam: 100 to 900 tonnes, 6 to 40 m apart.", [
        ("whole", "Empty", "", "corner", "close", 0), ("load", "With an I-girder", "load=i", "corner", "close", 0), ("close", "One of the two, close", "load=i", "8,-8.5,3.6 -1.2,0,1.5 40 .62", "close", 0), ("smooth", "900 t with a railway bridge's box girder, the other look", "tonnes=900,load=box,look=smooth", "corner", "close", 0)]),
    "reel_carrier": ("Reel carrier", "Rollers and side posts hold one standing reel, 3 to 11.4 m across, 50 to 400 tonnes.", [
        ("whole", "Empty", "", "corner", "close", 0), ("load", "With a full reel", "load=full", "corner", "close", 0), ("smooth", "An empty reel, the other look", "load=empty,look=smooth", "rear", "close", 0)]),
    "tube_carrier": ("Tube carrier", "Saddles for one large tube, or bunks for a pile of pipes. 30 to 400 tonnes.", [
        ("whole", "Empty, with saddles", "", "corner", "close", 0), ("load", "One large tube", "load=tube", "corner", "close", 0), ("smooth", "A pile of pipes, the other look", "load=pipes,look=smooth", "corner", "close", 0)]),
    "factory_platform": ("Factory platform", "Small solid wheels, a plate that rises 20 cm. 5 to 100 tonnes, driven with a radio box or from a small cab.", [
        ("whole", "40 t, empty", "", "corner", "close", 0), ("load", "With a press", "load=press", "corner", "close", 0), ("smooth", "With a cab, plate up, the other look", "look=smooth,driver=cab,lift=.2", "corner", "close", 0)]),
    "factory_robot": ("Platform without driver", "Finds its way by itself: scanners at two corners, strips of light, stop buttons. 5 to 150 tonnes.", [
        ("whole", "30 t, empty", "", "corner", "close", 0), ("load", "With a press", "load=press", "corner", "close", 0), ("smooth", "150 t with coils, the other look", "tonnes=150,load=coils,look=smooth", "corner", "close", 0)]),
    "air_platform": ("Platform on air cushions", "Floats on a film of air over a smooth floor. 20 to 400 tonnes in the seven real sizes; the large ones have the hose on a reel.", [
        ("whole", "100 t, empty", "", "corner", "close", 0), ("load", "With a transformer", "load=transformer", "corner", "close", 0), ("smooth", "300 t, hose on a reel, the other look", "tonnes=300,look=smooth", "corner", "close", 0)]),
    "cassette_platform": ("Cassette carrier with its tug", "Backs into a steel cassette, lifts it off the floor and pulls it aboard a ship. 40, 62 and 90 tonnes.", [
        ("whole", "62 t, empty", "", "corner", "close", 0), ("load", "With coils", "load=coils", "corner", "close", 0), ("smooth", "Two containers, the other look", "load=containers,look=smooth", "rear", "close", 0)]),
    "roll_trailer": ("Roll trailer with its tug", "A flat trailer with small wheels only at its rear; the tug hooks a gooseneck into it. 20, 40 and 62 feet, 40 to 120 tonnes.", [
        ("whole", "40 feet, empty", "feet=40", "corner", "close", 0), ("load", "40 feet with two containers", "feet=40,load=containers", "corner", "close", 0), ("smooth", "62 feet with three containers in a bend, the other look", "feet=62,load=containers,look=smooth,bend=20", "corner", "close", 0)]),
}
for _k, _v in P.items():
    _c = next(s for s in _v[2] if s[0] == "load")
    _v[2].extend([("grey", "Close-up in grey: only shape and shadow", _c[2], _c[3], "close", 1), ("near", "Normal in grey", _c[2], _c[3], "near", 1)])
LINKS = {                                           # makers' own sheets (tasks/0889/REF-heavy.md part 2)
    "yard_transporter": [("Cometto, shipyard transporter", "https://www.cometto.com/files/90569.pdf")],
    "steel_table": [("Cometto, steel works", "https://www.cometto.com/products/industrial-transporters/eth-etl-industry-elevating-transporter-steel-mill/"), ("Kress, brochure", "https://www.kresscarrier.com/Brochures/Industry%20Solutions%20Brochure_WEB.pdf")],
    "pot_carrier": [("Kamag, slag pot carrier", "https://www.tii-group.com/tii-kamag/our-solutions/slag-pot-carrier/kamag-slagpotcarrier-u-frame-version"), ("Kress, pot carriers", "https://www.kresscarrier.com/Brochures/Pot%20Carrier%20Brochure_WEB.pdf")],
    "slab_carrier": [("Kress, brochure", "https://www.kresscarrier.com/Brochures/Industry%20Solutions%20Brochure_WEB.pdf")],
    "factory_platform": [("Kamag, lift transporter", "https://www.tii-group.com/tii-kamag/our-solutions/lift-transporter/kamag-iht")],
    "air_platform": [("AeroGo, brochure", "https://www.aerogo.com/wp-content/uploads/2022/12/Air-Cushion-Vehicle-brochure-AV2022-2.pdf")],
    "roll_trailer": [("Roll trailer, encyclopedia", "https://en.wikipedia.org/wiki/Roll_trailer")]}

# a new version of the page keeps the ticks and remarks that are not copied yet
KEEP = """<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>e.type=="checkbox"?e.checked:e.value,f=()=>[...document.querySelectorAll("input[id]")];
h?.snapshot(()=>({_:f().map(e=>[e.id,v(e)])}));h?.ready(d=>d._?.forEach(([i,b])=>{const e=$(i);if(!e||v(e)===b)return;if(b===!!b)e.click();else{e.value=b;e.dispatchEvent(new Event("input",{bubbles:true}))}}))</script>"""


def pictures(kind, only=(), width=720):
    """Its pictures, all of one level and shade in one run of Blender."""
    img = os.path.join(OUT, "img")
    os.makedirs(img, exist_ok=True)
    for name, _cap, choices, cam, level, grey in P[kind][2]:
        if only and name not in only:
            continue
        shot = ["--shot", cam] if "," not in cam else ["--cam", cam]
        sets = [q for t in choices.split(";") for q in ("--set", t)] + (["--beside", "11"] if ";" in choices else [])
        subprocess.run([sys.executable, os.path.join(HERE, "carrier_sheet.py"), "--kind", kind, *sets, *shot, "--level", level, *(["--grey"] if grey else []), "--out", img, "--name", f"{kind}_{name}",
                        "--width", str(width), "--samples", "16"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.replace(os.path.join(img, f"{kind}_{name}_{cam if ',' not in cam else 'cam1'}{'_grey' if grey else ''}.jpg"), os.path.join(img, f"{kind}_{name}.jpg"))


def page():
    """One section a machine: tick, remark, one line to copy. Style and script are those of the earlier pick pages."""
    old = open(os.path.join(os.path.dirname(HERE), "tasks", "0836_page", "d1", "index.html"), encoding="utf-8").read()
    css, script = old.partition("<style>")[2].partition("</style>")[0], old.rpartition("<script>")[2].partition("</script>")[0].replace('N="0836d1"', 'N="0889b"')
    from PIL import Image

    def fig(kind, name, cap):
        w, h = Image.open(os.path.join(OUT, "img", f"{kind}_{name}.jpg")).size
        return f'<figure><img src="img/{kind}_{name}.jpg" width="{w}" height="{h}" loading="lazy" alt="{html.escape(P[kind][0] + ": " + cap)}"><figcaption>{html.escape(cap)}</figcaption></figure>'
    body, firsts = [], []
    for n, (kind, (title, about, shots)) in enumerate(P.items(), 1):
        firsts.append(f'<a href="#d{n}"><img src="img/{kind}_load.jpg" alt="{title}"><b>{n} · {title}</b></a>')
        links = "".join(f'<a href="{u}">{html.escape(t)}</a>' for t, u in LINKS.get(kind, ()))
        body.append(f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" id="t{n}" value="{n}" data-id="{kind}"><h2>{n} · {title}</h2></label><p>{html.escape(about)}</p><div class="six">'
                    + "".join(fig(kind, s[0], s[1]) for s in shots) + f'</div>{"<p class=real>The real ones to compare with: " + links + "</p>" if links else ""}'
                    f'<input type="text" id="r{n}" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    text = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Heavy carriers: do they look right?</title><meta name="claude:search" content="Pictures of twelve heavy self-propelled carriers for shipyards, factories, steel works and ports, empty and loaded, in colour and in grey. The reader ticks those that look right, writes remarks and copies one line of picks."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{css}'
            '.real a{color:inherit;margin-right:16px;display:inline-block;padding:6px 0}</style></head><body><header class="band top"><div class="in">'
            '<h1>Heavy carriers: do they look right?</h1><p>Tick every machine that is good as it is. For one that is not, leave it unticked and write what to change. Then press Copy my picks and paste the line in the chat.</p>'
            '<p>Sizes follow makers’ data where they publish it; the slab, cassette, reel, tube and beam carriers are partly estimated. Colours and badge are our own. They look right; they are no transport plan.</p></div></header>'
            f'<section class="band"><div class="in"><h2>The twelve machines</h2><div class="all">{"".join(firsts)}</div></div></section><main class="band"><div class="in">{"".join(body)}'
            '<section class="d"><h2>Left out as too rare</h2><p>Ladle carrier, tunnel supply vehicle, mining cassette carrier, platforms on wheels with rollers, anode and crucible carriers, rocket and antenna carriers. Write it below if you want one after all.</p></section></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything missing? (optional)" aria-label="Anything missing"><button id="copy" type="button">Copy my picks</button></div></div>'
            f'<script>{script}</script>{KEEP}</body></html>')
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
