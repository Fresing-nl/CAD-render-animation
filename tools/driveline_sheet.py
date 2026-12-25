"""The page of task 0896a: engines, gearboxes, electric drives – on stands, in the truck, in grey, at every level, every choice – and the steps in depth.

    ~/venv/bin/python tools/driveline_sheet.py --only 0/4          # a quarter of the pictures (four of these side by side: ~6 min on 4 cores)
    ~/venv/bin/python tools/driveline_sheet.py --only truck_tilted # these pictures (--fast: small, for looking)
    ~/venv/bin/python tools/driveline_sheet.py --page [--one FILE] # writes index.html from the pictures that are there; FILE = the same in one file
    ~/venv/bin/python tools/driveline_sheet.py --depth             # the table "piece, in front of or behind its neighbour, mm, ours"
"""
from __future__ import annotations

import argparse
import base64
import html
import math
import os
import re
import sys

import bpy  # noqa: F401 – first: it brings mathutils
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
OUT = os.path.join(HERE, "tasks", "0896_page", "a")

import chassis_sheet as C  # noqa: E402

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import drivelines_alone as A, modular, truck_frame as F  # noqa: E402

ENGINES = {e.id: e for e in F.modules("engine")}
BARE = ("rails", "axle", "wheel", "engine", "engine_below", "gearbox", "shafts", "cooling", "cooling_below", "exhaust")
ALL = (*BARE, "thing", "body", "cab", "crane")


def alone(shown, level="close", **k):
    sp = V.new("driveline", **{"shown": shown, **k})
    return A.make(sp, level).parts


def truck(cab="long_round", **k):
    sp = V.new("truck", design="truck_" + cab)
    return V.change(sp, **k) if k else sp


def parts(sp, level="close", kinds=BARE, tilt=0.0):
    """The truck's parts; ``tilt`` = its cab leaned forward, degrees."""
    lay, out = V.design_of(sp).frame.layout(sp), []
    a = math.radians(tilt)
    R, c = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]), np.array([lay.seam.front - .18, 0, lay.frame_z + .02])
    for p in lay.pieces():
        on_cab = p.kind == "cab" or p.module.id == "deflectors" or p.kind == "thing" and p.at[2] > 2.0
        if p.kind in kinds and (not on_cab or "cab" in kinds):
            ps = modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts
            out += [q.moved(R, c - R @ c) for q in ps] if tilt and on_cab else ps
    return out


def row(*items, step=1.9):
    """Several side by side across the picture."""
    return [q.moved(t=(0, step * ((len(items) - 1) / 2 - k), 0)) for k, ps in enumerate(items) for q in ps]


R_, L_ = (2.9, -2.4, 1.75), (2.9, 2.4, 1.9)                          # from ahead on the right, on the left
G_ = (-2.3, 1.9, 1.35)                                               # a gearbox from behind
P: dict = {}                                                         # name -> (parts, from, to, lens, grey, caption); from None = fitted round it, looking from the direction in "to"


def pic(name, make, look, caption, grey=False, at=None, lens=46):
    P[name] = (make, at, look, lens, grey, caption)


for _i, _t in (("six_13", "In-line six, 13 l, on its stand: exhaust side"), ("v8_16", "V8, 16 l: exhaust side")):
    pic(_i + "_r", lambda i=_i: alone(i), R_, _t)
    pic(_i + "_l", lambda i=_i: alone(i), L_, "The other side: inlet, fuel, air compressor, control unit")
    pic(_i + "_back", lambda i=_i: alone(i), (-2.6, 1.7, 1.3), "From behind, no gearbox on it: the flywheel in its open housing")
for _i in ("four_5", "six_9", "six_11", "six_16", "gas_13", "old_12"):
    pic(_i, lambda i=_i: alone(i), R_ if _i in ("six_16", "gas_13") else L_, ENGINES[_i].label)
for _i, _s in (("auto_12", "stand"), ("auto_12_retarder", "stand"), ("automatic", "stand"), ("manual", "stand")):
    pic("box_" + _i, lambda i=_i, s=_s: alone(i, support=s), G_, F.module("gearbox", _i).label)
pic("box_front", lambda: alone("auto_12"), (2.0, 1.9, 1.2), "The clutch inside its housing")
for _i, _t in (("pump", "Power take-off with a pump"), ("transfer", "Transfer box: the shaft to the front axle leaves below"), ("both", "Both")):
    pic("on_" + _i, lambda i=_i: alone("auto_12", on_box=i), (-2.3, -1.9, 1.2), "On the gearbox: " + _t)
for _i, _t in (("gearbox", "With the gearbox"), ("coolers", "With the coolers"), ("all", "With gearbox and coolers")):
    pic("with_" + _i, lambda i=_i: alone("six_13", with_it=i), R_, _t)
pic("power", lambda: alone("electric"), L_, "Electric: what stands in the engine's place, with orange high-voltage cables")
pic("motor", lambda: alone("motor"), G_, "Motor with its gears, inverter on top")
pic("electric_all", lambda: alone("electric", with_it="all"), (3.1, 2.6, 2.2), "Electric, complete")
pic("axle_motors", lambda: alone("axle_motors"), (1.9, -2.2, 1.5), "Motors at the driven axle")
pic("fuel_cell", lambda: alone("fuel_cell"), R_, "Fuel cell with its compressor, humidifier and hydrogen pipes")
pic("treatment", lambda: alone("treatment", support="pallet"), (1.5, 2.1, 1.5), "Exhaust treatment")
for _i, _t in (("stand", "On a stand"), ("pallet", "On a pallet"), ("hook", "In the hook"), ("none", "On nothing")):
    pic("support_" + _i, lambda i=_i: alone("six_11", support=i), R_, _t)
for _i, _t in (("grey", "Grey green"), ("blue", "Blue"), ("green", "Green"), ("bare", "Bare aluminium")):
    pic("colour_" + _i, lambda i=_i: alone("six_13", engine_colour=i), L_, _t)
for _i, _t in (("clean", "Clean"), ("used", "Used"), ("oily", "Oily")):
    pic("state_" + _i, lambda i=_i: alone("six_13", engine_state=i), R_, _t)
    pic("state_box_" + _i, lambda i=_i: alone("auto_12", engine_state=i), G_, _t)
pic("truck_tilted", lambda: parts(truck(engine_seen="whole"), kinds=ALL, tilt=58), (.12, 0, 1.12), "Cab tilted: the 13 l under it, exhaust side", at=(-1.7, -3.5, 2.75), lens=33)
pic("truck_tilted_v8", lambda: parts(truck("long_square", engine="v8_16", engine_seen="whole"), kinds=ALL, tilt=58), (.12, 0, 1.12), "The V8, from the other side", at=(-1.7, 3.5, 2.75), lens=33)
pic("truck_below", lambda: parts(truck(), kinds=ALL), (-.9, 0, .7), "From below: oil pan, gearbox, propeller shaft", at=(1.6, 2.3, -1.5), lens=27)
pic("truck_arch", lambda: [q for q in parts(truck(), kinds=ALL) if not (q.V[:, 0].mean() > -.6 and q.V[:, 1].mean() > .7 and any(w in q.name for w in ("TYRE", "TREAD", "RIM", "HUB", "WHEEL", "NUT", "VALVE")))], (-.05, .2, .82), "Through the wheel arch, the wheel taken off", at=(.35, 3.4, .75), lens=52)
pic("truck_arch_wheel", lambda: parts(truck(), kinds=ALL), (-.05, .2, .75), "The same with its wheel on", at=(.7, 3.6, .75), lens=50)
pic("truck_frame", lambda: parts(truck("long_square", axles="6x4", engine_seen="whole")), (-1.6, 0, .85), "Without its cab: engine, gearbox, shaft to two driven axles", at=(3.4, 5.0, 3.4), lens=36)
pic("truck_gas", lambda: parts(truck(left=["gas"], right=["gas"], engine_seen="whole"), kinds=(*BARE, "thing")), (-.8, 0, .85), "On gas, with its bottles", at=(3.4, -4.2, 2.8), lens=38)
pic("truck_electric", lambda: parts(truck("electric", engine_seen="whole"), kinds=(*BARE, "thing")), (-.9, 0, .8), "Electric: motor in the frame", at=(3.4, 4.2, 3.0), lens=38)
pic("truck_electric_axle", lambda: [q for q in parts(truck("electric", engine="electric_axle"), kinds=("rails", "axle", "gearbox")) if not any(w in q.name for w in ("GUARD", "FLAP"))], (-3.6, 0, .6), "Electric: motors at the driven axle, seen from behind below", at=(-6.0, 2.3, -.4), lens=40)
pic("truck_hydrogen", lambda: parts(truck(left=[], right=[], behind=["hydrogen"], engine_seen="whole"), kinds=(*BARE, "thing")), (-.7, 0, 1.2), "Fuel cell, hydrogen bottles behind the cab", at=(3.9, -4.4, 3.0), lens=36)
pic("truck_transfer", lambda: parts(truck("site", axles="6x6"), kinds=("rails", "axle", "engine_below", "gearbox", "shafts", "cooling_below")), (-.95, 0, .62), "Driven front axle: transfer box, shafts to all three axles, pump for the tipper", at=(-3.0, -2.3, -.9), lens=36)
pic("truck_long", lambda: parts(truck("long_square", axles="4x2", body="box", wheelbase=6.2), kinds=("rails", "axle", "gearbox", "shafts", "engine_below")), (-3.2, 0, .68), "A long wheelbase: centre bearings carry the shaft", at=(-1.6, 3.0, -1.5), lens=27)
pic("grey_six_close", lambda: alone("six_13"), R_, "Close-up, grey, low sun", grey=True)
pic("grey_six_normal", lambda: alone("six_13", "near"), R_, "Normal, grey, low sun", grey=True)
pic("grey_v8_close", lambda: alone("v8_16"), L_, "V8, Close-up", grey=True)
pic("grey_v8_normal", lambda: alone("v8_16", "near"), L_, "V8, Normal", grey=True)
pic("grey_box_close", lambda: alone("auto_12"), G_, "Gearbox, Close-up", grey=True)
pic("grey_box_normal", lambda: alone("auto_12", "near"), G_, "Gearbox, Normal", grey=True)
pic("grey_power", lambda: alone("electric"), L_, "Electric, Close-up", grey=True)
pic("grey_truck", lambda: parts(truck(engine_seen="whole"), kinds=ALL, tilt=58), (.12, 0, 1.12), "In the truck, Close-up", grey=True, at=(-1.7, -3.5, 2.75), lens=33)
_FAR = "from where it is meant to be seen"
pic("level_close", lambda: parts(truck(engine_seen="whole")), (-.1, 0, 1.0), f"Close-up {_FAR}: 3 m", at=(2.4, -2.1, 1.7), lens=40)
pic("level_near", lambda: parts(truck(engine_seen="whole"), "near"), (-.1, 0, 1.0), f"Normal {_FAR}: 12 m", at=(8.8, -8.0, 2.8), lens=62)
pic("level_light", lambda: parts(truck(engine_seen="whole"), "light"), (-.9, 0, 1.0), f"Traffic {_FAR}: 40 m", at=(29.0, -27.0, 5.0), lens=110)
pic("level_below_close", lambda: parts(truck(), kinds=ALL), (-.55, 0, .7), "Closed cab, from below, Close-up", at=(.7, 1.5, -1.7), lens=26)
pic("level_below_near", lambda: parts(truck(), "near", ALL), (-.55, 0, .7), "Closed cab, from below, Normal: only what shows is there", at=(.7, 1.5, -1.7), lens=26)

GROUPS = (("Two engines, both sides", "engines", "six_13_r six_13_l six_13_back v8_16_r v8_16_l v8_16_back"), ("The other engines", "more", "four_5 six_9 six_11 six_16 gas_13 old_12"),
          ("Gearboxes", "boxes", "box_auto_12 box_auto_12_retarder box_automatic box_manual box_front on_pump on_transfer on_both"), ("Electric and fuel cell", "electric", "power motor electric_all axle_motors fuel_cell treatment"),
          ("In the truck", "truck", "truck_tilted truck_tilted_v8 truck_below truck_arch truck_arch_wheel truck_frame truck_gas truck_electric truck_electric_axle truck_hydrogen truck_transfer truck_long"),
          ("By itself: what it stands on, what goes with it", "alone", "support_stand support_pallet support_hook support_none with_gearbox with_coolers with_all"),
          ("Colours", "colours", "colour_grey colour_blue colour_green colour_bare"), ("Clean, used, oily", "state", "state_clean state_used state_oily state_box_clean state_box_used state_box_oily"),
          ("The grey test", "grey", "grey_six_close grey_six_normal grey_v8_close grey_v8_normal grey_box_close grey_box_normal grey_power grey_truck"), ("The levels", "levels", "level_close level_near level_light level_below_close level_below_near"))
REAL = (("Volvo 13 l engine (PDF with photo)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/D13K460_Eng_011_338836626.pdf"), ("Volvo 16 l engine (PDF with photo)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/D16K750,%20EU6DS_Eng_06_313657624.pdf"),
        ("Volvo 5 l engine with its coolers (PDF with photo)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/D5K240_Eng_02_337548995.pdf"), ("Scania 13 l engine, drawing with sizes (PDF)", "https://www.scania.com/content/dam/group/press-and-media/exhibitions---events/eurosatory-2026/dc13-engine-leaflet.pdf"),
        ("Scania V8, drawing with sizes (PDF)", "https://www.scania.com/content/dam/group/press-and-media/exhibitions---events/eurosatory-2026/di16-engine-leaflet.pdf"), ("Volvo twelve-speed gearbox (PDF with photo)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/AT2612_Eng_02_324367762.pdf"),
        ("Volvo's automatic gearbox (PDF with photo)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/AL306_Eng_08_306012346.pdf"), ("Scania's electric motors with gearbox (PDF with photos)", "https://www.scania.com/content/dam/www/market/no/scania-winter/scania-winter-2025/EV%20transmissions%202025-01-16_Ove.pdf"))


CLOSER = ("with_", "electric_all", "box_", "on_", "motor", "axle_motors", "grey_box", "state_box", "treatment", "six_", "v8_", "four_", "gas_", "old_", "colour_", "state_clean", "state_used", "state_oily", "power", "fuel_cell", "grey_six", "grey_v8", "grey_power")


def draw(names, fast=False):
    for n in names:
        make, at, look, lens, grey, _text = P[n]
        ps = make()
        if at is None:                                                # fitted: the whole thing fills the picture
            V_ = np.concatenate([q.V for q in ps if n == "support_hook" or not any(w in q.name for w in ("CHAIN", "HOOK", "LIFTING RING"))])
            if n.startswith(CLOSER):                                  # the engine fills it, its stand runs out of the picture
                V_ = V_[V_[:, 2] > (.62 if V_[:, 2].max() > 1.6 else .50)]
            c = (V_.min(0) + V_.max(0)) / 2
            d = np.array(look, float) - [0, 0, .75]
            d /= np.linalg.norm(d)
            right = np.cross([0, 0, 1.0], d)
            right /= np.linalg.norm(right)
            up, far = np.cross(d, right), 0.0
            q = V_ - c
            for axis, half in ((right, 18 / lens), (up, 18 / lens * 760 / 1300)):
                far = max(far, float((np.abs(q @ axis) / half + q @ d).max()))
            at, look = c + d * far * 1.06, c
        s = C.scene(1300, 760)
        if fast:
            s.render.resolution_percentage, s.cycles.samples = 60, 14
        C.show(s, ps, grey)
        C.shoot(s, os.path.join(OUT, n + ".jpg"), tuple(map(float, at)), tuple(map(float, look)), lens, grey)


# --------------------------------------------------------------------------------------------- the steps in depth, measured on the shapes
def depth() -> list:
    """[(piece, its neighbour, real mm, where from, ours in mm)]"""
    six, v8, box, cell = alone("six_13", support="none", with_it="coolers"), alone("v8_16", support="none"), alone("auto_12", support="none"), alone("electric", support="none")

    def pts(ps, name, keep=None):
        X = np.concatenate([q.V for q in ps if q.name == name])
        return X if keep is None else X[keep(X)]
    mm = lambda a: round(float(a) * 1000)                                                                # noqa: E731
    lo, hi = (lambda ps, n, a, k=None: pts(ps, n, k)[:, a].min()), (lambda ps, n, a, k=None: pts(ps, n, k)[:, a].max())        # noqa: E731
    top = max(q.V[:, 2].max() for q in six if "COVER" in q.name)
    body = [q for q in six if q.name not in ("WATER TANK", "WATER TANK CAP") and not q.name.startswith(("COOLER", "RADIATOR", "CHARGE AIR", "CONDENSER", "WATER", "HOSE", "DRYER", "AIR COND", "AIR INTAKE", "FAN", "EXHAUST", "TANK"))]
    B = np.concatenate([q.V for q in body])
    Bv = np.concatenate([q.V for q in v8 if not q.name.startswith(("FAN", "CHARGE", "AIR INTAKE", "ENGINE FOOT", "ENGINE MOUNT"))])
    return [
        ("13 l six: height, pan to cover", "–", "1,070 – 1,160", "Scania sheets", mm(top - lo(six, "OIL PAN", 2))),
        ("13 l six: length without its fan", "–", "1,370 – 1,400", "Scania sheets", mm(B[:, 0].max() - B[:, 0].min())),
        ("V8: length without its fan", "–", "1,405", "Scania sheet", mm(Bv[:, 0].max() - Bv[:, 0].min())),
        ("V8: width over the exhaust", "–", "1,106", "Scania sheet", mm(2 * np.abs(np.concatenate([pts(v8, "EXHAUST MANIFOLD"), pts(v8, "VALVE COVER")])[:, 1]).max())),
        ("Fan's blades", "behind the radiator's core", "120 – 200", "photo", mm(lo(six, "RADIATOR", 0) - hi(six, "FAN BLADE", 0))),
        ("Fan's tips", "inside the shroud's ring", "15 – 30", "photo", mm((hi(six, "FAN SHROUD RING", 1)) - hi(six, "FAN BLADE", 1))),
        ("Turbo", "out from the block's side", "250 – 330", "photo", mm(-lo(six, "TURBO TURBINE", 1) - hi(six, "ENGINE BLOCK", 1))),
        ("Exhaust manifold", "out from the head", "60 – 110", "photo", mm(-lo(six, "EXHAUST MANIFOLD", 1, lambda X: X[:, 0] > hi(six, "TURBO TURBINE", 0) + .15) - hi(six, "CYLINDER HEAD", 1))),
        ("Oil pan's bolts", "below the rail they hold", "8 – 14", "photo", mm(lo(six, "PAN RAIL", 2) - lo(six, "PAN BOLT", 2))),
        ("Pan's rail", "out from the pan", "15 – 30", "photo", mm(hi(six, "PAN RAIL", 1) - hi(six, "OIL PAN", 1))),
        ("Bolts round the clutch housing", "in front of its rim", "8 – 14", "photo", mm(np.ptp(pts(box, "BELL BOLT")[:, 0]))),
        ("Ribs of the inverter", "above its lid", "8 – 15", "photo", mm(hi(cell, "INVERTER RIB", 2) - hi(cell, "INVERTER LID", 2))),
    ]


# --------------------------------------------------------------------------------------------- the page
def page(one=False) -> str:
    from vehicle_sheet import SCRIPT, STYLE
    esc = html.escape

    def src(n):
        if not one:
            return n + ".jpg"
        with open(os.path.join(OUT, n + ".jpg"), "rb") as f:
            return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()

    def fig(n):
        return f'<figure><img src="{src(n)}" alt="{esc(P[n][5])}" loading="lazy"><figcaption>{esc(P[n][5])}</figcaption></figure>'
    body = []
    for k, (title, key, names) in enumerate(GROUPS, 1):
        body.append(f'<section class="d"><label class="h"><input type="checkbox" value="{k}" data-id="{key}"><h2>{k}. {esc(title)}</h2></label><div class="two">{"".join(fig(n) for n in names.split())}</div>'
                    f'<input type="text" data-n="{k}" aria-label="Remark on {esc(title)}" placeholder="What should be different?"></section>')
    real = "".join(f'<li><a href="{esc(u)}">{esc(t)}</a></li>' for t, u in REAL)
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(str(c))}</td><td>{esc(d)}</td><td>{e}</td></tr>" for a, b, c, d, e in depth())
    more = """.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line)}.t{overflow-x:auto}a{color:inherit}@media(max-width:800px){.two{grid-template-columns:1fr}}"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Truck engines, gearboxes and electric drives</title><style>{STYLE}{more}</style></head><body>
<header class="band top"><div class="in"><h1>Truck engines, gearboxes and electric drives</h1><p>Tick what is good. Write a remark where something should be different. Then press Copy my picks and paste it in the chat.</p>
<p>The cabs here are the first ones; the new ones come from their own task.</p></div></header>
<main class="band"><div class="in">{"".join(body)}
<section class="d"><h2>The real ones beside it</h2><p>Links only. Volvo and Scania were looked at first; badge and name are our own.</p><ul>{real}</ul></section>
<section class="d"><h2>Sizes and steps in depth, measured</h2><p>"Ours" is measured on the shape. "Photo" is an estimate by eye from photographs, not a maker's number.</p><div class="t"><table><thead><tr><th>Piece</th><th>Where</th><th>Real, mm</th><th>From</th><th>Ours, mm</th></tr></thead><tbody>{rows}</tbody></table></div></section>
</div></main>
<div id="bar"><div class="in"><input type="text" id="note" aria-label="Note" placeholder="Anything else?"><button id="copy" type="button">Copy my picks</button><div id="out"></div></div></div>
<script>{SCRIPT.replace("__TASK__", "'0896a'")}</script></body></html>
"""


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--missing", action="store_true", help="only the pictures that are not there yet")
    a.add_argument("--fast", action="store_true", help="small and rough, for looking")
    a.add_argument("--out", default="", help="another folder for the pictures")
    a.add_argument("--page", action="store_true")
    a.add_argument("--one", default="")
    a.add_argument("--depth", action="store_true")
    o = a.parse_args()
    global OUT
    OUT = o.out or OUT
    os.makedirs(OUT, exist_ok=True)
    if o.only:
        m = re.fullmatch(r"(\d+)/(\d+)", o.only)
        draw([n for n in list(P)[int(m[1])::int(m[2])] if not o.missing or not os.path.exists(os.path.join(OUT, n + ".jpg"))] if m else o.only.split(","), o.fast)
    if o.depth:
        for r in depth():
            print("| " + " | ".join(str(c) for c in r) + " |")
    if o.page:
        with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
            f.write(page())
    if o.one:
        with open(o.one, "w", encoding="utf-8") as f:
            f.write(page(True))


if __name__ == "__main__":
    main()
