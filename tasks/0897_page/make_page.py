"""Writes ``index.html`` beside the pictures (``python tasks/0897_page/make_page.py [one file with the pictures inside]``)."""
import base64
import html
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from tools.vehicle_sheet import SCRIPT, STYLE                                              # noqa: E402

e = html.escape
ONE_FILE = len(sys.argv) > 1
B = "https://assets.palfinger.com/"
P = B + "importdata/product-data/"
ITEMS = [
    ("vans", "Vans with a little crane", "A folding crane of 1, 2 or 4 tm behind the cab or on a rear corner, with one leg, two or none. The app says what it costs: “The crane takes 0.65 m of the bed and 285 kg of the load”. "
     "Pickups are not there yet (task 0836e2); the same cranes go on their bed.",
     [("van_t2", "2 tm behind the cab, folded"), ("van_t4_work", "4 tm behind the cab, at work, two legs"), ("van_t1_corner", "1 tm on a rear corner, folded"), ("van_t1_bed", "1 tm on the other corner, lying over the bed"),
      ("van_t2_corner_work", "2 tm on a corner, at work")]),
    ("column", "Column crane with a winch", "150 to 1,000 kg, on any corner of the bed, winch by hand or electric; or beside the door inside a closed van. The doors of today’s plain vans cannot open yet: for the pictures of the inside they are left out, and in the app “At work” waits until they can.",
     [("van_col", "500 kg, folded"), ("van_col_bed", "The arm over the bed, electric winch"), ("van_col_work", "1,000 kg at work beside the van"), ("van_door_in", "Inside, beside the rear doors"), ("van_door_work", "The same, out of the door")]),
    ("sizes", "One truck, five sizes – and the largest", "Ten sizes now, 6 to 150 tm. The size decides the room behind the cab, how high it is, its weight and how many axles the truck needs. The largest needs five axles and stands at the rear.",
     [("size_xs", "6 tm"), ("size_t14", "14 tm"), ("size_t25", "25 tm"), ("size_t45", "45 tm"), ("size_xl", "70 tm"), ("size_t150", "150 tm at the rear, with a cabin"), ("size_t150_work", "150 tm at work, with its jib")]),
    ("kinds", "Four other kinds", "Each folded and at work.",
     [("timber", "Timber crane: folded in a Z, the driver on top"), ("timber_work", "Timber crane at work"), ("stiff", "Stiff telescopic boom: lies over the bed for the road"), ("stiff_work", "Stiff boom at work"),
      ("brick", "Brick crane on rails along the bed"), ("brick_work", "Brick crane rolled back, at work"), ("demount", "Taken off at the rear: on its frame"), ("demount_work", "The same at work with a pallet fork"), ("demount_off", "Taken off: its frame stays on the truck")]),
    ("hook", "The stowed hook, from close by", "The hook lies on a peg or along the boom. No part of a crane goes through another: looked at on the drawn shapes of 3,000 cranes chosen at random, folded, over the bed and at work, and on whole trucks and vans.",
     [("hook_van", "Van, 2 tm"), ("hook_col", "Column crane"), ("hook_t14", "14 tm"), ("hook_t45", "45 tm"), ("hook_t100", "100 tm at the rear"), ("hook_timber", "Timber crane: its grab rides on the bed"), ("hook_stiff", "Stiff boom")]),
    ("tools", "What hangs on it, where one works from", "New: brick clamp, timber and pipe grab, earth auger, basket, magnet; a high stand and a cabin; a second pair of legs under the rear end or before the bumper.",
     [("work_basket", "Basket for people"), ("work_magnet", "Timber crane with a magnet and a cabin"), ("work_auger", "Earth auger, second legs before the bumper"), ("work_pipe", "Pipe grab, high stand, second legs under the rear end")]),
    ("grey", "The shape alone, all in one grey", "Low sun from the side. Left Close-up, right Normal (what you see from 5 to 25 m).",
     [(f"grey_{k}_{lv}", f"{t}, {n}") for k, t in (("t25", "25 tm with a high seat"), ("van", "Van, 2 tm"), ("timber", "Timber crane")) for lv, n in (("close", "Close-up"), ("near", "Normal"))]),
]
KINDS = ("folding", "column", "door", "loader", "timber", "stiff", "brick", "demount")
REAL = [("Small cranes for vans: PALFINGER PC 1500, 2700, 3800", P + "loader-cranes/brochures/pc-kranreihe/kp-hpkpcrangem3-en.pdf"),
        ("PK 3200 to PK 4200", P + "loader-cranes/brochures/pk-reihe/kphpkpkrangem2en.pdf"),
        ("PK 15500, drawing", P + "loader-cranes/brochures/pk-15500/kppk15500m2enansicht.pdf"),
        ("PK 27002 SH, drawing", P + "loader-cranes/brochures/pk-27002-sh/pk-27002-sh-in-en.pdf"),
        ("PK 53002 SH, drawing", P + "loader-cranes/brochures/pk-53002-sh/kphpk53002sm2enansicht.pdf"),
        ("PK 1050 TEC", P + "loader-cranes/brochures/pk-1050-tec/KP-PK1050TECM1%2BEN_Ansicht.pdf"),
        ("PK 1650 TEC", B + "paldrive-images/attachments/PK%201650%20TEC_Brochure.pdf"),
        ("Timber and recycling cranes (Epsilon)", B + "importdata/asia/Segment%20webpage/Scrap/Recycling%20&%20Construction.pdf"),
        ("Stiff boom SPS 25000", B + "importdata/pap/products/sany-palfinger-cranes/sps-25000/SPS%2025000%20-%20compressed.pdf"),
        ("What hangs on them", P + "equipment/brochures/crane-tools/KP-CRANETOOLSM4%2BEN_web.pdf")]


def raw(name):
    return open(os.path.join(HERE, "img", name + ".jpg"), "rb").read()


def size(name):
    d, i = raw(name), 2
    while d[i + 1] not in (0xC0, 0xC1, 0xC2):
        i += 2 + struct.unpack(">H", d[i + 2:i + 4])[0]
    h, w = struct.unpack(">HH", d[i + 5:i + 9])
    return w, h


def src(name):
    return "data:image/jpeg;base64," + base64.b64encode(raw(name)).decode() if ONE_FILE else f"img/{name}.jpg"


def pic(name, text):
    w, h = size(name)
    return f'<figure onclick="this.classList.toggle(&quot;big&quot;)"><img src="{src(name)}" width="{w}" height="{h}" loading="lazy" alt="{e(text)}"><figcaption>{e(text)}</figcaption></figure>'


def all_of(kind):
    """Every option of every choice of one kind: small pictures out of one sheet."""
    d = json.load(open(os.path.join(HERE, "img", f"all_{kind}.json"), encoding="utf-8"))
    rows_high = -(-d["count"] // 5)
    out, shown = [], {}
    for r in d["rows"]:
        cells = []
        for o in r["options"]:
            at = o["at"]
            if at is None:
                cells.append(f'<div class="o none"><p>{e(o["why"])}</p><span>{e(o["name"])}</span></div>')
                continue
            same = f' <i>looks the same as “{e(shown[at])}”</i>' if at in shown else ""
            shown.setdefault(at, o["name"] if r["choice"] != "Stands" else o["name"])
            x, y = at % 5, at // 5
            pos = f"{x * 25}% {0 if rows_high == 1 else y * 100 / (rows_high - 1):.3f}%"
            cells.append(f'<div class="o"><div class="s k_{kind}" style="background-position:{pos}" role="img" aria-label="{e(o["name"])}"></div><span>{e(o["name"])}{" (usual)" if o["usual"] else ""}{same}</span></div>')
        out.append(f'<h4>{e(r["choice"])}</h4><div class="os">{"".join(cells)}</div>')
    css = f'.k_{kind}{{background-image:url("{src("all_" + kind)}");background-size:500% {rows_high * 100}%}}'
    n = sum(len(r["options"]) for r in d["rows"])
    return css, f'<details><summary>{e(d["label"])}: {n} options</summary>{"".join(out)}</details>'


def page():
    each = "".join(
        f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{i}"><h2>{n} · {e(t)}: good like this</h2></label><p>{e(more)}</p>'
        f'<div class="two">{"".join(pic(*q) for q in pics)}</div><input type="text" data-n="{n}" placeholder="What must change? (optional)" aria-label="What must change in {e(t)}"></section>'
        for n, (i, t, more, pics) in enumerate(ITEMS, 1))
    css, sheets = zip(*(all_of(k) for k in KINDS))
    n = len(ITEMS) + 1
    each += (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="all"><h2>{n} · All options: good like this</h2></label>'
             f'<p>Every option of every choice, named as in the app. Click a crane to open its list. Of a number the smallest, a middle and the largest are shown. What is seen best at work or over the bed is shown so. An option that looks no different says so.</p>{"".join(sheets)}'
             f'<input type="text" data-n="{n}" placeholder="What must change? (optional)" aria-label="What must change in the options"></section>')
    real = "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in REAL)
    more = (".two figure{cursor:zoom-in}.two figure.big{grid-column:1/-1;cursor:zoom-out}.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.band a{color:var(--green)}ul{margin:0;padding-left:20px}li{margin:4px 0}"
            "details{border-top:1px solid #8884;padding:10px 0}summary{cursor:pointer;font-weight:600}h4{margin:16px 0 6px}.os{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}"
            ".o span{display:block;font-size:14px;margin-top:3px}.s,.o.none p{aspect-ratio:1.6;margin:0}.o.none p{border:1px dashed #8888;padding:10px;font-size:13px;overflow:auto}@media(max-width:800px){.two{grid-template-columns:1fr}}" + "".join(css))
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0897a – Cranes from very small to very large</title><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<style>{STYLE}{more}</style></head><body><header class="band top"><div class="in"><h1>0897a – Cranes from very small to very large</h1><p>Tick what is good, write what must change, press Copy my picks and paste the line in the chat. '
            "Click a picture to see it large.</p><p>The cabs, vans, beds and wheels are the first simple ones; other tasks replace them. Look at the cranes here.</p></div></header>"
            f'<main class="band"><div class="in">{each}<h2>Real ones to compare with</h2><p>Only links; their sizes were read there, the shapes and the badge are our own. The stiff booms of 10 and 13 tm, the crane on rails, the crane that is taken off and the column cranes are partly estimates: no sheet of those could be read.</p><ul>{real}</ul></div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy my picks</button></div></div><script>{SCRIPT.replace("__TASK__", json.dumps("0897a"))}</script></body></html>\n')


if __name__ == "__main__":
    open(sys.argv[1] if ONE_FILE else os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(page())
