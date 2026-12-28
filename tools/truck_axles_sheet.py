"""The page of task 0896b: driven axles, axle sets, springs empty and loaded, crossed axles on the rig, every option of every choice.

    ~/venv/bin/python tools/truck_axles_sheet.py --only 0/4      # a quarter of the pictures (four side by side: a few minutes on 4 cores)
    ~/venv/bin/python tools/truck_axles_sheet.py --only hub,single
    ~/venv/bin/python tools/truck_axles_sheet.py --page [--one FILE]     # index.html from the pictures that are there; FILE = the same in one file

It borrows its scene, camera and materials from ``chassis_sheet.py``.
"""
from __future__ import annotations

import argparse
import base64
import copy
import html
import os
import re
import sys

import bpy  # noqa: F401 – first: it brings mathutils
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
OUT = os.path.join(HERE, "tasks", "0896_page", "b")

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import truck_frame as F  # noqa: E402
import chassis_sheet as C  # noqa: E402

AXLES = ("rails", "axle")
BARE = ("rails", "axle", "wheel")
COVERS = ("GUARD", "FLAP", "FENDER")


def truck(**k):
    k.setdefault("axles", "4x2")
    k = {"body": "flat", "left": [], "right": [], "behind": [], "rear": [], **k}
    why = None
    for cab in ("long_round", "site"):
        sp = V.new("truck", design="truck_" + cab)
        try:
            for n in ("axles", "body", *[n for n in k if n not in ("axles", "body")]):
                sp = V.change(sp, **{n: k[n]})
        except ValueError as e:
            why = e
            continue
        if all(V.value(sp, n) == v for n, v in k.items() if n not in ("left", "right", "behind", "rear")):           # (nothing gave way)
            return sp
        why = ValueError(f"{cab}: {({n: V.value(sp, n) for n, v in k.items() if V.value(sp, n) != v})}")
    raise why


def layout(sp):
    return V.design_of(sp).frame.layout(sp)


def bare(sp, kinds=AXLES, level="close"):
    return [q for q in C.parts(sp, level, kinds) if not any(w in q.name for w in COVERS)]


def corner(k, high=.50, near=1.0, side=1, front=False, dx=0.0):
    """A camera at the rear corner of axle ``k`` (or before it)."""
    return lambda lay: ((lay.xs[k][0] + (2.1 if front else -2.1) * near + dx, side * .95 * near, high), (lay.xs[k][0] + dx, side * .05, .63), 34)


def under(k, dx=0.0, near=1.0):
    return lambda lay: ((lay.xs[k][0] - 1.15 * near + dx, 1.25 * near, -1.30 * near), (lay.xs[k][0] + dx, .05, .52), 30)


def side(k, dx=0.0):
    return lambda lay: ((lay.xs[k][0] + dx + .25, 3.3, .86), (lay.xs[k][0] + dx, 0, .70), 42)


def show(kind, k=1, kinds=AXLES, view=None, grey=False, level="close", **own):
    return (lambda: (lambda sp: (bare(sp, kinds, level), layout(sp)))(truck(**own))), view or corner(k), grey


STEEL = {"axles": "4x2", "springs": "steel"}
P = {}


def add(group, name, caption, what):
    P[name] = (group, caption, *what)


# --- driven axles
G = "Driven axles"
for name, label, own, k in (("single", "Single reduction: a large housing with one large crown wheel", {"axles": "4x2"}, 1),
                            ("hub", "Hub reduction: a smaller housing with more road free under it, planet gears in the hubs", {"axles": "4x2", "final_drive": "hub"}, 1),
                            ("tandem", "Two driven axles: the first has a gear case and hands the shaft on to the second", {"axles": "6x4"}, 1),
                            ("tandem_hub", "The same with hub reduction, on leaves", {"axles": "6x4", "final_drive": "hub", "springs": "leaves"}, 1),
                            ("front_driven", "Driven steered front axle: a joint in a ball at each end, the shaft beside the oil pan", {"axles": "4x4", "springs": "steel"}, 0),
                            ("oil", "Front axle with oil motors in its hubs: no shaft, the frame stays as low as ever", {"axles": "4x2", "front_drive": "hydraulic"}, 0),
                            ("electric", "Electric axle: two motors on the housing, no propeller shaft", {"axles": "4x2", "left": ["traction"], "final_drive": "electric"}, 1)):
    dx = -.45 if "tandem" in name else 0.0
    add(G, name, label + ". From the rear corner", show("axle", k, view=corner(k, near=1.25 if dx else 1.0, dx=dx, side=1), **own))
    add(G, name + "_below", "… and from below", show("axle", k, view=under(k, dx, 1.2 if dx else 1.0), **own))
add(G, "hubs", "Hubs beside each other: half shaft, planet gears, front: bearing cap, planet gears, oil motor", (lambda: (hubs(), None), ((.45, 4.9, .80), (0, 0, .52), 48), False))
add(G, "hubs_grey", "The same in grey", (lambda: (hubs(), None), ((.45, 4.9, .80), (0, 0, .52), 48), True))
add(G, "locks_rear", "Differential locks on the rear axles: a small air cylinder on each housing, one more between the two axles", show("axle", 1, kinds=("axle",), view=lambda lay: ((lay.xs[1][0] + 1.35, 1.05, 1.45), (lay.xs[1][0] - .30, .0, .60), 40), axles="6x4", final_drive="hub", springs="steel"))
add(G, "locks_none", "No locks: the cylinders are gone", show("axle", 1, kinds=("axle",), view=lambda lay: ((lay.xs[1][0] + 1.35, 1.05, 1.45), (lay.xs[1][0] - .30, .0, .60), 40), axles="6x4", final_drive="hub", springs="steel", locks="none"))
add(G, "locks_all", "On all driven axles: the front axle has one, too", show("axle", 0, kinds=("axle",), view=lambda lay: ((-.70, .22, 1.10), (-.08, -.08, .58), 28), axles="4x4", locks="all", springs="steel"))

# --- springs
G = "Springs at the rear"
REAR = (("air", "4x2"), ("air", "6x4"), ("air_two", "4x2"), ("steel", "4x2"), ("steel", "6x4"), ("leaves", "4x2"), ("leaves", "6x4"), ("rubber", "6x4"), ("hydraulic", "4x2"))
for kind, ax in REAR:
    label = next(o[1] for o in F.SPRINGS if o[0] == kind)
    many = ax == "6x4"
    words = {("air", "6x4"): "eight bellows under two axles", ("steel", "6x4"): "one pack a side on a pivot between two axles", ("leaves", "6x4"): "one pack a side on a pivot between two axles"}.get((kind, ax), "")
    n = f"rear_{kind}{'_two_axles' if many else ''}"
    dx = -.68 if many else 0.0
    for load in (0, 1):
        own = {"axles": ax, "springs": kind, **({"load": 14.0 if many else 9.0} if load else {})}
        text = f"{label}{', ' + words if words else ''}. " + ("Loaded with 14 t" if many and load else "Loaded with 9 t" if load else "Empty")
        add(G, n + ("_loaded" if load else ""), text, show("axle", 1, view=side(1, dx), **own))
G = "Springs in front"
for f, label in (("steel", "Steel, parabolic leaves"), ("leaves", "Steel, leaves in a pack"), ("air", "Air"), ("independent", "Independent wheels, double arms"), ("hydraulic", "Hydraulic, with levelling")):
    add(G, "front_" + f, label, show("axle", 0, view=lambda lay: ((2.0, 2.1, .95), (0, .15, .60), 40), axles="4x2", springs_front=f))
    add(G, f"front_{f}_below", "… and from below", show("axle", 0, view=lambda lay: ((1.2, 1.35, -1.25), (0, .05, .5), 30), axles="4x2", springs_front=f))

# --- sets
G = "Axle sets that are new"
for i in ("4x4", "6x6", "8x6", "8x8", "10x8", "8x4_pusher"):
    add(G, "set_" + i, F.module("axles", i).label + (" (was there; now with its transfer box and more room under the frame)" if i in ("4x4", "6x6") else ""), show("set", 0, kinds=BARE, view="set", axles=i))
add(G, "set_8x4_tractor", "8 x 4 with a fifth wheel, two steered axles", show("set", 0, kinds=(*BARE, "body"), view="set", axles="8x4", body="tractor"))
add(G, "set_8x4_pusher_tractor", "8 x 4 with a fifth wheel, lifting axle in front", show("set", 0, kinds=(*BARE, "body"), view="set", axles="8x4_pusher", body="tractor"))
add(G, "drive_8x8", "8 x 8 from below: transfer box behind the second axle, one shaft on to the front", show("set", 1, kinds=BARE, view=lambda lay: ((-3.6, 2.6, -2.5), (-2.3, 0, .5), 28), axles="8x8", springs="leaves"))

# --- on the rig: the app's own joints in Blender, a kerb of 160 mm under one front wheel and the rear wheel across from it
G = "Over a kerb, axles crossed (set up with the app's own joints)"
KERB = .16
RIDES = {"kerb": ({"axles": "4x2", "springs": "steel"}, None, lambda x: ((4.2, 7.6, 1.55), (-1.9, 0, .85), 34), "A truck on leaf springs, one front wheel and the rear wheel across from it on a kerb of 160 mm"),
         "kerb_front": ({"axles": "4x2", "springs": "steel"}, "bare", lambda x: ((3.2, .55, .62), (0, 0, .62), 44), "Its front axle, seen from the front: the leaves follow their side, body and tyres left out"),
         "kerb_rear": ({"axles": "4x2", "springs": "steel"}, "bare", lambda x: ((x[1] - 3.0, .9, .70), (x[1], 0, .62), 42), "Its rear axle, from behind"),
         "kerb_tandem": ({"axles": "6x4", "springs": "leaves", "final_drive": "hub"}, "bare", lambda x: ((x[1] - .68, 4.3, .80), (x[1] - .68, 0, .62), 44), "Two driven axles on one pack: the pack turns on its pivot, one axle up, one down"),
         "kerb_bellows": ({"axles": "4x2"}, "bare", lambda x: ((x[1] - 3.0, .9, .70), (x[1], 0, .62), 42), "On air: one side's bellows long, the other side's short"),
         "kerb_independent": ({"axles": "4x2", "springs_front": "independent"}, "bare", lambda x: ((3.2, .25, .62), (0, 0, .62), 44), "Independent front wheels: each moves by itself"),
         "kerb_8x8": ({"axles": "8x8", "springs": "leaves", "body": "tipper"}, None, lambda x: ((4.8, 9.6, 1.7), (-2.9, 0, .95), 36), "8 x 8 with a tipper: four axles, each at its own angle")}
PLATE = "fifth_wheel_rocks"
RIDES[PLATE] = ({"axles": "6x4", "body": "tractor"}, "bare", lambda x: ((x[1] - 1.9, 2.5, 1.75), (x[1] - .15, 0, 1.05), 40), "The fifth wheel's plate rocks on its two pins, here 7 degrees to the rear")
for n, (_own, _bare, _view, text) in RIDES.items():
    P[n] = (G, text, None, None, False)


def ride(n, small=""):
    """The truck set up on its wheels in Blender, its axles crossed, standing on kerbs."""
    import fresing_render
    own, only, view, _text = RIDES[n]
    s = C.scene(1300, 760)
    fresing_render.register()
    from fresing_render.blender import joints, vehicle_rig, vehicles
    from fresing_render.core import vehicle_rig as R
    root = vehicles.add(s, truck(**own), parts=True)
    text = vehicles.rig(root)
    rig = vehicle_rig.set_up(s, root, text)
    js, axles = vehicle_rig.joints_of(s, rig), text["axles"]
    s.view_layers[0].update()
    mine = {o[vehicles.PART]: o for o in vehicles._own_objects(root) if vehicles.PART in o}
    before = {k: np.linalg.inv(np.array(o.matrix_world)) for k, o in mine.items()}
    pair, kerbs = n == "kerb_tandem", []
    for i, a in enumerate(axles):
        for side in a["sides"]:
            up = (side == "L") == (i % 2 == 0) if not pair else i == 1
            joints.set_value(js[R.key(i, side, "travel")], 0.0 if n == PLATE or pair and i == 0 else KERB / 2 if up else -KERB / 2)
            w = a["sides"][side]["wheel"]["at"]
            if up and not only:
                kerbs.append((w[0], np.sign(w[1]) * (abs(w[1]) + .05)))
    if n == PLATE:
        joints.set_value(js["plate"], -.12)
    root.location.z += KERB / 2 if n != PLATE else 0.0
    s.view_layers[0].update()
    move = {k: np.array(o.matrix_world) @ before[k] for k, o in mine.items()}
    fresing_render.unregister()                                       # the joints' places, on the shapes of the Close-up level
    s = C.scene(1300, 760)
    ps = C.parts(truck(**own), "close", (*AXLES, "body") if n == PLATE else AXLES) if only else C.parts(truck(**own), "close", {q.kind for q in layout(truck(**own)).pieces()})
    ps = [q for q in ps if not only or not any(w in q.name for w in COVERS)]
    out = []
    for q in ps:
        M = move.get(q.node, move["body"])
        q = copy.copy(q)
        q.V, q.N = q.V @ M[:3, :3].T + M[:3, 3], q.N @ M[:3, :3].T
        out.append(q)
    C.show(s, out)
    col = bpy.data.collections.new("kerbs")
    s.collection.children.link(col)
    for x, y in kerbs:
        me = bpy.data.meshes.new("kerb")
        X, Y, H = .60, .42, KERB
        me.from_pydata([(x + a * X, y + b * Y, c * H) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        me.materials.append(C.material("k", True))
        col.objects.link(bpy.data.objects.new("kerb", me))
    at, aim, lens = view([a["sides"]["L"]["wheel"]["at"][0] for a in axles])
    if small:
        s.render.resolution_percentage, s.cycles.samples = 50, 12
    C.shoot(s, os.path.join(small or OUT, n + ".jpg"), at, aim, lens, False)


# --- grey, levels
G = "The grey test and the levels"
GREY = {"axles": "6x6", "springs": "leaves"}
for level, text in (("close", "Close-up"), ("near", "Normal")):
    P["grey_" + level] = (G, text + ", grey, low sun", (lambda lv=level: (C.parts(truck(**GREY), lv, BARE), layout(truck(**GREY)))), lambda lay: ((-7.6, 3.5, 1.7), (-4.6, 0, .65), 40), True)
    P["grey_below_" + level] = (G, text + " from below", (lambda lv=level: (C.parts(truck(**GREY), lv, BARE), layout(truck(**GREY)))), lambda lay: ((-2.2, 2.2, -2.3), (-4.4, 0, .5), 30), True)


def hubs(level="close"):
    from fresing_render.core.vehicles import modular
    from fresing_render.core.vehicles.chassis.wheel import wheel
    out, shape = [], F.module("shape", "wheel")
    for k, (twin, hub_drive) in enumerate(((True, ""), (True, "planets"), (False, ""), (False, "planets"), (False, "motor"))):
        v = modular.values(shape, {}, {"tyre_r": .5378, "tyre_w": .315, "rim_r": .2858, "rim": "steel", "tread": "road", "twin": twin, "driven": twin, "hubs": "plain", "hub_drive": hub_drive}).at(level, False)
        out += [q.moved(t=(1.4 - .70 * k, 0, .5378)) for q in wheel(v).parts if not q.name.startswith(("TYRE", "TREAD"))]
    return out


def draw(names, small=False):
    for n in names:
        _g, _text, make, view, grey = P[n]
        if n in RIDES:
            ride(n, small)
            continue
        ps, lay = make()
        h = 760
        if view == "set":
            m = (lay.end + 1.0) / 2
            at, aim, lens, h = (m + 1.5, 24.0, 3.4), (m, 0, .60), 900 / (1.0 - lay.end) * .78, 420
        else:
            at, aim, lens = view(lay) if callable(view) else view
            h = 420 if n.startswith("hubs") else 760
        s = C.scene(1300, h)
        if small:
            s.render.resolution_percentage, s.cycles.samples = 50, 12
        C.show(s, ps, grey)
        C.shoot(s, os.path.join(OUT if not small else small, n + ".jpg"), at, aim, lens, grey)


REAL = (("Volvo FMX 8x6 rigid, hub reduction (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx86rf3l_gbr_eng.pdf"),
        ("Volvo FMX 6x6 rigid (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx66r3l_gbr_eng.pdf"),
        ("Volvo FMX 4x4 rigid (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx44r3l_gbr_eng.pdf"),
        ("Volvo FH 8x4 tractor, lifting axle in front (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fh84tp3a_gbr_eng.pdf"),
        ("Volvo single hub reduction axle (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RSH1370F_Eng_03_333186914.pdf"),
        ("Volvo tandem hub reduction axle (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RTH2610F_Eng_02_1875362.pdf"),
        ("Volvo single reduction axle (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RSS1344C_Eng_01_331202088.pdf"),
        ("Volvo parabolic front leaves (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/FST-PAR3_Eng_04_338152563.pdf"),
        ("Volvo tandem on leaves (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RADD-TR2_Eng_02_1685312.pdf"))

# every choice as the app names it -> the picture that shows it
OPTIONS = (("springs", F.SPRINGS, {"air": "rear_air", "steel": "rear_steel", "leaves": "rear_leaves", "air_two": "rear_air_two", "rubber": "rear_rubber_two_axles", "hydraulic": "rear_hydraulic"}),
           ("springs_front", F.SPRINGS_FRONT, {"auto": "front_air", "steel": "front_steel", "leaves": "front_leaves", "air": "front_air", "independent": "front_independent", "hydraulic": "front_hydraulic"}),
           ("final_drive", F.FINAL, {"auto": "single", "single": "single", "hub": "hub", "electric": "electric"}),
           ("locks", F.LOCKS, {"rear": "locks_rear", "all": "locks_all", "none": "locks_none"}),
           ("front_drive", [(o.id, o.label) for o in F.PULLED.options], {"none": "front_air_below", "hydraulic": "oil_below"}))


def field_name(sp, i):
    return next(f.label for f in V.fields(sp) if f.id == i)


def table() -> list:
    """What each kind brings, worked out from the shapes: (what, frame's upper edge empty and loaded, free under the axle, travel down/up, tonnes on the axles empty)."""
    out = []
    rows = [("4x2", {"springs": o[0]}, o[1], 1) for o in F.SPRINGS if o[0] != "rubber"] + [("6x4", {"springs": "rubber"}, "Rubber blocks on a walking beam (6x4)", 1), ("4x2", {"springs_front": "independent"}, "Independent wheels in front", 0),
            ("4x2", {"final_drive": "hub"}, "Hub reduction (4x2, air)", 1), ("4x2", {"final_drive": "electric", "left": ["traction"]}, "Electric axle (4x2, air)", 1), ("4x2", {"front_drive": "hydraulic"}, "Oil motors in the front hubs (4x2)", 0)]
    rows += [(a, {}, F.module("axles", a).label, 0) for a in ("4x4", "6x6", "8x6", "8x8", "10x8")]
    for a, own, label, k in rows:
        e = layout(truck(axles=a, **own))
        f = layout(truck(axles=a, load=14.0 if e.axles.count > 2 else 6.0 if "left" in own else 9.0, **own))
        q = e.axle_facts()[k]
        mm = lambda v: f"{v * 1000:.0f}"        # noqa: E731
        out.append((label, mm(e.frame_z), mm(f.frame_z), mm(q["clear"]), f"{mm(q['travel'][0])} / {mm(q['travel'][1])}", f"{e.more():+.2f}" if own else f"whole truck {sum(e.axles.kerb):.1f}"))
    return out


def page(one=False) -> str:
    from vehicle_sheet import SCRIPT, STYLE
    esc = html.escape

    def src(n):
        if not one:
            return n + ".jpg"
        with open(os.path.join(OUT, n + ".jpg"), "rb") as f:
            return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()

    def fig(n, text=""):
        text = text or P[n][1]
        return f'<figure><img src="{src(n)}" alt="{esc(text)}" loading="lazy"><figcaption>{esc(text)}</figcaption></figure>'
    groups = {}
    for n, q in P.items():
        groups.setdefault(q[0], []).append(n)
    body, sp = [], truck()
    for k, (title, names) in enumerate(groups.items(), 1):
        body.append(f'<section class="d"><label class="h"><input type="checkbox" value="{k}" data-id="g{k}"><h2>{k}. {esc(title)}</h2></label><div class="two">{"".join(fig(n) for n in names)}</div>'
                    f'<input type="text" data-n="{k}" aria-label="Remark on {esc(title)}" placeholder="What should be different?"></section>')
    small = "".join(f'<h3>{esc(field_name(sp, i))}</h3><div class="small">{"".join(fig(shown[o[0]], o[1]) for o in opts)}</div>' for i, opts, shown in OPTIONS)
    rows = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in q) + "</tr>" for q in table())
    real = "".join(f'<li><a href="{u}">{esc(t)}</a></li>' for t, u in REAL)
    more = """.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.small{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line)}.t{overflow-x:auto}a{color:inherit}@media(max-width:800px){.two{grid-template-columns:1fr}}"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hub reduction, all-wheel drive, springs</title><meta name="claude:search" content="Picture page of a truck's driven axles, axle sets and springs, empty and loaded, and crossed axles over a kerb. Tick what is good, write remarks, copy the picks."><style>{STYLE}{more}</style></head><body>
<header class="band top"><div class="in"><h1>Hub reduction, all-wheel drive, springs</h1><p>Tick what is good. Write a remark where something should be different. Then press Copy my picks and paste it in the chat.</p>
<p>Wheels, mudguards and bodies are left out where they would hide the axle.</p></div></header>
<main class="band"><div class="in">{"".join(body)}
<section class="d"><h2>Every choice, named as in the app</h2>{small}</section>
<section class="d"><h2>What each one brings</h2><p>Measured on our shapes, in millimetres. The weight is against air springs with single reduction, in tonnes; for springs, locks and motors it is an estimate. An axle set has its own weight, without cab extras and body.</p><div class="t"><table><thead><tr><th>Choice</th><th>Frame, empty</th><th>Frame, loaded</th><th>Free under the axle</th><th>Axle down / up</th><th>Weight</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section class="d"><h2>The real ones beside it</h2><p>Links only. Badge and name are our own.</p><ul>{real}</ul></section>
</div></main>
<div id="bar"><div class="in"><input type="text" id="note" aria-label="Note" placeholder="Anything else?"><button id="copy" type="button">Copy my picks</button><div id="out"></div></div></div>
<script>{SCRIPT.replace("__TASK__", "'0896b'")}</script></body></html>
"""


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--small", default="", help="a folder: half as large and quick, to look at while drawing")
    a.add_argument("--page", action="store_true")
    a.add_argument("--one", default="")
    o = a.parse_args()
    os.makedirs(o.small or OUT, exist_ok=True)
    if o.only:
        m = re.fullmatch(r"(\d+)/(\d+)", o.only)
        draw(list(P)[int(m[1])::int(m[2])] if m else o.only.split(","), o.small)
    if o.page:
        with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
            f.write(page())
    if o.one:
        with open(o.one, "w", encoding="utf-8") as f:
            f.write(page(True))


if __name__ == "__main__":
    main()
