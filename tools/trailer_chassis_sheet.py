"""The page of task 0884d: what is under a trailer – frames, axles, legs, drawbars, boxes, lamps – as pictures, and the measured steps in depth.

    ~/venv/bin/python tools/trailer_chassis_sheet.py --only 0/4          # a quarter of the pictures (four side by side: ~6 min on 4 cores)
    ~/venv/bin/python tools/trailer_chassis_sheet.py --only low_flat     # these pictures
    ~/venv/bin/python tools/trailer_chassis_sheet.py --page [--one FILE] # writes index.html from the pictures that are there; FILE = the same in one file
    ~/venv/bin/python tools/trailer_chassis_sheet.py --depth             # the table "piece, in front of or behind its neighbour, mm, ours"

Scene, light and the grey test are ``chassis_sheet.py``'s (0883e). Bodies and loads are left out: they come from their own tasks.
"""
from __future__ import annotations

import argparse
import base64
import html
import os
import re
import sys

import bpy  # noqa: F401 – first: it brings mathutils
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
OUT = os.path.join(HERE, "tasks", "0884_page", "d")

import chassis_sheet as C  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import modular, spec, trailer_frame as F  # noqa: E402

STARTS = [d.id for d in spec.designs_of("", False) if spec.get(d.kind).group == "trailer"]


def trailer(d, **k):
    """A start with these choices (one after the other: the first makes room for the next)."""
    sp = V.new(spec.design(d).kind, design=d)
    for name, value in k.items():
        sp = V.change(sp, **{name: value})
    return sp


def find(starts=(), **k):
    for d in (*starts, *STARTS):
        try:
            sp = trailer(d, **k)
        except (ValueError, KeyError):
            continue
        return sp
    raise ValueError(k)


def layout(sp):
    return F.FRAME.layout(sp)


def parts(sp, level="close", kinds=None, skip=("body", "load"), only=None, x=0.0, y=0.0):
    """Placed parts; ``kinds`` / ``skip`` = kinds of modules, ``only`` = module ids."""
    out = []
    for p in layout(sp).pieces():
        if (kinds is None or p.kind in kinds) and p.kind not in skip and (only is None or p.module.id in only):
            out += [q.moved(t=(x, y, 0)) for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts if len(q.T)]
    return out


def hung(sp, truck="truck_long_round", level="close", skip=()):
    """The trailer behind a truck: its king pin or eye on the truck's coupling."""
    t = truck if isinstance(truck, dict) else V.new("truck", design=truck)
    lay, how = V.design_of(t).frame.layout(t), layout(sp).hitch()
    at = lay.coupling()[how[0]][0]
    from fresing_render.core.vehicles import truck_frame
    pull = [q for p in lay.pieces() for q in modular.placed(modular.model_of(p, level, False, truck_frame.BUDGET), p).parts if len(q.T)]
    return pull + parts(sp, level, skip=skip, x=at - how[1][0])


def town():
    """A lorry with a drawbar coupling."""
    return V.change(V.change(V.new("truck", design="truck_town"), body="flat"), rear=["lamps", "underrun", "drawbar_low"])


def train():
    """Truck, link trailer and a semi-trailer on the link's fifth wheel (25.25 m)."""
    link, semi = trailer("trailer_link_box", legs="up"), trailer("semi_curtain_long", legs="up")
    ps = hung(link)
    x = layout(link).couplings()["fifth_wheel"][0] + _shift(ps, link)
    return ps + parts(semi, skip=(), x=x - layout(semi).hitch()[1][0])


# --------------------------------------------------------------------------------------------- where the camera stands
def fit(ps, look, lens, w, h, room=1.06):
    """(from, to) that show all of ``ps`` seen from the direction ``look``."""
    P = np.concatenate([p.V for p in ps])
    aim = (P.min(0) + P.max(0)) / 2
    d = np.asarray(look, float) / np.linalg.norm(look)
    right = np.cross([0, 0, 1.0], d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    for _k in range(4):
        q = P - aim
        a, b, c = q @ right, q @ up, q @ d
        tw, th = 18 / lens / room, 18 / lens * h / w / room
        far = max((np.abs(a) / tw + c).max(), (np.abs(b) / th + c).max())
        s, t = a / (far - c), b / (far - c)
        aim = aim + right * (s.max() + s.min()) / 2 * far * .9 + up * (t.max() + t.min()) / 2 * far * .9
    return aim + d * far, aim


SMALL = (600, 375)
SIDE_LOW, FRONT, BELOW, REAR = (.35, 1.0, .10), (1.0, .75, .38), (.45, .85, -.62), (-1.0, .55, .30)


def around(d, y, z, sp):
    """A place on a trailer, ``d`` metres behind its king pin."""
    return layout(sp).first - d, y, z


def lengths():
    out = []
    for k, L in enumerate((8.0, 10.4, 13.6)):
        sp = trailer("semi_flat_long", length=L)
        out += parts(sp, y=3.4 * (1 - k), x=-layout(sp).first)
    return out


def tyres(rim):
    """Every tyre with this rim, in a row, on trailers that carry it."""
    out, x = [], 0.0
    for o in V.DESIGNS_TYRES if hasattr(V, "DESIGNS_TYRES") else _tyres():
        sp = find(tyre=o, rim=rim)
        lay = layout(sp)
        p = next(p for p in lay.pieces() if p.kind in ("wheel", "wheels"))
        ps = [q for q in modular.placed(modular.model_of(p, "close", False, F.BUDGET), p).parts]
        lo, hi = np.min([q.V.min(0) for q in ps], 0), np.max([q.V.max(0) for q in ps], 0)
        if (lo[1] + hi[1]) < 0:                                       # (the left one: its outside to the camera)
            p = next(q for q in lay.pieces() if q.kind == p.kind and q.side > 0) if hasattr(p, "side") else p
        out += [q.moved(t=(x - lo[0], -hi[1], -lo[2])) for q in ps]
        x += hi[0] - lo[0] + .14
    return out


def _tyres():
    f = next(f for f in V.fields(trailer("semi_flat_long")) if f.id == "tyre")
    return [o.id for o in f.options]


def tyre_names():
    f = next(f for f in V.fields(trailer("semi_flat_long")) if f.id == "tyre")
    return "; ".join(o.label for o in f.options)


BIG = {                                                                 # name -> (parts, from, to, lens, grey, caption)
    "low_flat": (lambda: hung(trailer("semi_flat_long", legs="up")), "semi_flat_long", (4.3, .95, .36), (8.6, -.50, .84), 22, False, "Flat bed behind a truck, the camera 34 cm above the road: beams with holes, cross bearers, spare wheel in its basket, air tanks, axles"),
    "low_container": (lambda: hung(trailer("semi_container_long", legs="up", load="none"), truck="truck_long_round"), "semi_container_long", (3.4, 1.05, .30), (8.8, -.40, .80), 25, False, "Container chassis: the narrow frame with its twist locks, pipes along the beam, a round mudguard for each wheel"),
    "low_deep": (lambda: hung(trailer("semi_low_deep", legs="up")), "semi_low_deep", (16.6, 1.5, .28), (12.6, -.30, .70), 24, False, "Deep bed, from behind: twin tyres on axles that steer, the knuckles with their rods, the beams of the bogie"),
    "below_axles": (lambda: parts(trailer("semi_flat_long")), "semi_flat_long", (5.2, 1.2, -1.6), (7.2, .1, .7), 26, False, "Straight up from below: trailing arms on their brackets, air bellows, dampers, brake cylinders, hoses with slack, members between the beams"),
    "legs_alone": (lambda: parts(trailer("semi_flat_long")), "semi_flat_long", (.2, 3.0, .75), (2.7, 0, .72), 32, False, "Alone on its legs: gearbox and crank on the right one, the shaft across, braces, rocking feet"),
    "pin": (lambda: parts(trailer("semi_flat_long")), "semi_flat_long", (-2.6, 1.7, .52), (.5, 0, 1.12), 30, False, "The front from low down: rubbing plate with the king pin, hose heads with their lids, sockets"),
    "lengths": (lengths, None, (5.2, 11.0, 6.0), (-4.9, .1, .3), 40, False, "One flat bed at three lengths: 8.0, 10.4 and 13.6 m. Bearers, holes, rings and side guards are repeated; nothing is stretched"),
    "side": (lambda: parts(trailer("semi_flat_long", edge=["tape", "lashing_rail", "rings"], left=["tool_box", "chocks", "side_guard"])), "semi_flat_long", (4.0, 3.6, 1.05), (6.6, .7, .78), 27, False, "Tool box on its straps, wheel chocks, side guard, lashing rail, reflecting tape, rings"),
    "rear": (lambda: parts(trailer("semi_flat_long")), "semi_flat_long", (14.4, 2.0, 1.0), (11.8, .2, .74), 34, False, "The rear: lamp bar on its arms, number plate, triangles, rubber arms, mud flaps"),
    "heavy": (lambda: parts(trailer("semi_heavy_flat")), "semi_heavy_flat", (3.5, 3.1, .42), (6.4, .4, .72), 27, False, "Heavy modules: turntable, bent arm, its ram and the steering rod of each pair of wheels"),
    "neck": (lambda: parts(trailer("semi_low_deep")), "semi_low_deep", (-1.3, 3.6, 2.4), (1.8, 0, .95), 32, False, "Goose neck: ram with its pins, boxes with doors, tread plate, two rams it stands on alone"),
    "drawbar": (lambda: parts(trailer("trailer_turning_flat")), "trailer_turning_flat", (-.7, 2.7, 1.6), (1.9, 0, .78), 33, False, "Drawbar that turns the front axle: eye with its flange, parked hoses, the turning ring under the bed"),
    "car": (lambda: parts(trailer("trailer_car_flat")), "trailer_car_flat", (-.9, 1.8, 1.15), (1.3, 0, .42), 34, False, "Behind a car: ball head with its handle, rubber bellow, hand brake, jockey wheel"),
}
GREY = {
    "grey_low_close": ("close", "semi_flat_long", (4.3, .95, .36), (8.6, -.50, .84), 22, "Close-up"),
    "grey_low_normal": ("near", "semi_flat_long", (4.3, .95, .36), (8.6, -.50, .84), 22, "Normal"),
    "grey_below_close": ("close", "semi_flat_long", (5.2, 1.2, -1.6), (7.2, .1, .7), 26, "Close-up, from below"),
    "grey_below_normal": ("near", "semi_flat_long", (5.2, 1.2, -1.6), (7.2, .1, .7), 26, "Normal, from below"),
    "grey_side_close": ("close", "semi_low_ramps", (3.4, 6.2, 1.15), (6.0, 0, .70), 27, "Close-up, low bed"),
    "grey_side_normal": ("near", "semi_low_ramps", (3.4, 6.2, 1.15), (6.0, 0, .70), 27, "Normal, low bed"),
}
BIG.update({n: ((lambda lv=lv, d=d: parts(trailer(d), lv)), d, at, aim, lens, True, cap + ", grey, low sun") for n, (lv, d, at, aim, lens, cap) in GREY.items()})
BIG["colour_normal"] = (lambda: parts(trailer("semi_flat_long"), "near"), "semi_flat_long", (-2.0, 9.5, 2.0), (6.0, 0, .75), 36, False, "Normal, from about 12 m, in colour")
BIG["colour_light"] = (lambda: parts(trailer("semi_flat_long"), "light"), "semi_flat_long", (-14.0, 24.0, 4.0), (5.6, 0, .75), 60, False, "Traffic, from 30 m (it is meant for 25 to 120 m)")

KINDS = (("semi_box_long", "truck_long_round"), ("semi_curtain_long", "truck_long_round"), ("semi_flat_long", "truck_long_round"), ("semi_container_long", "truck_long_round"), ("semi_low_ramps", "truck_long_round"), ("semi_low_deep", "truck_long_round"),
         ("semi_tank_fuel", "truck_long_round"), ("semi_tipper_box", "truck_long_round"), ("semi_long_flat", "truck_long_round"), ("semi_heavy_flat", "truck_long_round"), ("semi_heavy_bridge", "truck_long_round"), ("semi_long_pole", "truck_long_round"))


def label(role, i):
    return F.module(role, i).label


def _options():
    """{name: (parts, look, caption)}: every option of every choice this task draws, small."""
    out = {}

    def put(n, make, look, text, **k):
        out[n] = (make, look, text, k)
    for m in F.modules("frame"):
        put(f"frame_{m.id}", lambda i=m.id: parts(find(frame=i), kinds=("frame",)), BELOW, m.label)
    for o, text in (("slope", "Down to the bed: a slope"), ("wall", "Down to the bed: a step")):
        put(f"slope_{o}", lambda o=o: parts(find(("semi_low_ramps",), frame_slope=o), kinds=("front", "frame")), (.7, 1, .45), text)
    for o, text in (("body", "Paint of the frame: as the body"), ("dark", "Paint of the frame: dark")):
        put(f"paint_{o}", lambda o=o: parts(find(("semi_container_long",), frame_paint=o), kinds=("frame",)), BELOW, text)
    for m in F.modules("front"):
        if m.make:
            put(f"front_{m.id}", lambda i=m.id: parts(find(front=i), kinds=("front",)), (.8, 1, .35), m.label)
        else:
            put(f"front_{m.id}", lambda i=m.id: parts(find(("semi_flat_long",) if i == "straight" else ("trailer_turning_flat",), front=i), kinds=("frame", "coupling", "shape"), only={"ladder", "king_pin", "drawbar", "head", "nose_lamps"}), (.7, 1, .28), m.label)
    for m in F.modules("coupling"):
        put(f"coupling_{m.id}", lambda i=m.id: parts(find(coupling=i), kinds=("coupling",)), (.7, .9, -.75) if m.id == "king_pin" else (.75, 1, .55), m.label)
    for m in F.modules("axle"):
        put(f"axle_{m.id}", lambda i=m.id: first(find(axle=i), ("axle", "axles")), (1.0, .50, .32), m.label)
    for o in options("steering"):
        put(f"steering_{o.id}", lambda i=o.id: first(find(("semi_low_ramps",), steering=i), ("axle", "axles"), i != "stiff"), (1.0, .38, -.30), o.label)
    for o in options("lift"):
        put(f"lift_{o.id}", lambda i=o.id: parts(find(("semi_curtain_long",), lift=i), kinds=("wheel", "axle", "shape"), only={"wheel", "beam", "guard", "guard_wide", "flap"}), (.10, 1, .10), "Lifted: " + o.label[0].lower() + o.label[1:] + (" (3 cm off the road)" if o.id != "none" else ""))
    for o in options("guards"):
        put(f"guards_{o.id}", lambda i=o.id: parts(find(("semi_curtain_long",), guards=i), kinds=("wheel", "shape"), only={"wheel", "guard", "guard_wide", "flap"}), (.5, 1, .40), "Mudguards: " + o.label[0].lower() + o.label[1:])
    for m in F.modules("stand"):
        if m.make:
            put(f"stand_{m.id}", lambda i=m.id: parts(find(stand=i), kinds=("legs",)), (.8, 1, .22), m.label)
        else:
            put(f"stand_{m.id}", lambda: parts(find(("trailer_turning_flat",), stand="none"), kinds=("coupling", "axle", "wheel")), (.7, 1, .4), m.label)
    where = {"side": "left", "under": "under", "rear": "rear", "edge": "edge"}
    for m in F.modules("thing"):
        if m.id in ("headboard", "ramps", "tail_lift", "power_unit", "winch"):          # (0884e, f, h)
            continue
        look = (.5, 1, .25) if m.where != "rear" else (-1, .7, .35)
        put(f"thing_{m.id}", lambda i=m.id, w=where[m.where]: one(find(**{w: [i]}), i), look, m.label)
    for q in ("2", "3", "1"):
        put(f"bars_{q}", lambda q=q: one(find(left=[["side_guard", {"bars": q}]]), "side_guard"), (.5, 1, .25), "Side guard, bars: " + {"1": "one", "2": "two", "3": "three"}[q])
    put("tanks_1", lambda: one(find(under=[["air_tanks", {"number": "1"}]]), "air_tanks"), (.5, 1, .25), "Air tanks, number: one")
    for m in F.modules("lamps"):
        put(f"lamps_{m.id}", lambda i=m.id: parts(find(lamps=i), kinds=("lamps",)), (-1, .35, .16), m.label)
    for i in ("arms", "board", "bracket", "marker"):
        put(f"shape_{i}", lambda i=i: one(find(("semi_low_ramps",), permit="yes", widen=.3) if i != "arms" else find(("semi_flat_long",)), i), (-1, .6, .25) if i in ("arms", "board") else (.6, 1, .3), label("shape", i))
    return out


def options(field):
    for d in STARTS:
        f = next((f for f in V.fields(trailer(d)) if f.id == field), None)
        if f:
            return f.options
    return ()


def first(sp, kinds, turned=False):
    """One axle: the last one (it is the one that steers), or the first."""
    ps = sorted((p for p in layout(sp).pieces() if p.kind in kinds), key=lambda p: p.at[0], reverse=not turned)
    return [q for q in modular.placed(modular.model_of(ps[0], "close", False, F.BUDGET), ps[0]).parts if len(q.T)]


def one(sp, i):
    """This module once: the first place it stands (both sides of an edge thing: the left one)."""
    p = next(p for p in layout(sp).pieces() if p.module.id == i)
    ps = [q for q in modular.placed(modular.model_of(p, "close", False, F.BUDGET), p).parts if len(q.T)]
    left = [q for q in ps if q.V[:, 1].min() > 0]
    return left if p.kind == "edge" and left else ps


OPTIONS = _options()
WIDE = {"tyres_steel": (lambda: tyres("steel"), (0.06, 1, .10), "Rims of steel, painted. From right to left: "), "tyres_alu": (lambda: tyres("alu"), (.06, 1, .10), "Rims of aluminium. The same tyres: ")}
MORE = {"kind_trailer_centre_box": (lambda: hung(trailer("trailer_centre_box", legs="up"), town()), (.42, 1, .16), "Trailer with its axles in the middle"), "kind_trailer_turning_flat": (lambda: hung(trailer("trailer_turning_flat"), town()), (.42, 1, .16), "Trailer with a turning front axle"),
        "kind_link": (train, (.42, 1, .16), "Link trailer with a second trailer on it")}
TRUCKED = {f"kind_{d}": (lambda d=d, t=t: hung(trailer(d, legs="up"), t), (.42, 1, .16), spec.design(d).title) for d, t in KINDS} | MORE
NAMES = [*BIG, *TRUCKED, *WIDE, *OPTIONS]
GROUPS = (("A low camera under three trailers", "low", ["low_flat", "low_container", "low_deep", "below_axles"]), ("Every kind behind a truck", "kinds", list(TRUCKED)), ("Alone on its legs, front and rear", "alone", ["legs_alone", "pin", "rear", "side"]),
          ("One trailer at three lengths", "lengths", ["lengths"]), ("Necks, drawbars, heavy modules", "special", ["neck", "heavy", "drawbar", "car"]),
          ("Frame, front and coupling: every option, seen from below", "frames", [n for n in OPTIONS if n.startswith(("frame_", "slope_", "paint_", "front_", "coupling_"))]),
          ("Axles, steering, lifting, mudguards: every option", "axles", [n for n in OPTIONS if n.startswith(("axle_", "steering_", "lift_", "guards_"))]), ("Tyres and rims: every option", "tyres", list(WIDE)),
          ("What it stands on: every option", "stands", [n for n in OPTIONS if n.startswith("stand_")]), ("Boxes, tanks, guards, along the bed: every option", "things", [n for n in OPTIONS if n.startswith(("thing_", "bars_", "tanks_"))]),
          ("Lamps and boards: every option", "lamps", [n for n in OPTIONS if n.startswith(("lamps_", "shape_"))]), ("The grey test and the levels", "grey", [*GREY, "colour_normal", "colour_light"]))
SMALLS = {"kinds", "frames", "axles", "stands", "things", "lamps"}
REAL = (("Goldhofer, low loaders and heavy modules (PDF)", "https://www.goldhofer.com/fileadmin/downloads/BRO_TT/EN/BRO_SEMITRAILER_EN.pdf"),
        ("Goldhofer, trailers with a turning drawbar (PDF)", "https://www.goldhofer.com/fileadmin/downloads/BRO_TT/EN/BRO_TRAILSTAR_EN.pdf"),
        ("Krone Profi Liner, semi-trailer with curtain sides", "https://www.krone-trailer.com/produkte/planensattelauflieger/profi-liner/"),
        ("BPW, an axle that follows by itself", "https://www.bpw.de/en/products/components-systems/bpw-active-reverse-control"))



def text(n):
    if n in BIG:
        return BIG[n][6]
    if n in WIDE:
        return WIDE[n][2] + tyre_names()
    return (TRUCKED.get(n) or OPTIONS[n])[2]


def draw(names):
    for n in names:
        path = os.path.join(OUT, n + ".jpg")
        if n in BIG:
            make, d, at, aim, lens, grey, _text = BIG[n]
            ps = make()
            s = C.scene(1200, 680)
            s.cycles.samples = 12
            s.view_settings.exposure = 1.0 if n in ("low_flat", "grey_low_close", "grey_low_normal") else .45 if n.startswith("low_") else 0
            if d:                                                     # places are metres behind the king pin; behind a truck the trailer moved
                sp = trailer(d)
                x = layout(sp).first
                if n.startswith("low_"):
                    x += _shift(ps, sp)
                at, aim = (x - at[0], *at[1:]), (x - aim[0], *aim[1:])
        else:
            make, look = (TRUCKED.get(n) or WIDE.get(n) or OPTIONS[n])[:2]
            ps, lens, grey = make(), 50 if n in OPTIONS else 60, False
            size = SMALL if n in OPTIONS else (1300, 330) if n in WIDE else (1000, 300)
            at, aim = fit(ps, look, lens, *size)
            if look[2] >= 0:
                at[2] = max(at[2], .12)
            s = C.scene(*size)
            s.cycles.samples = 10
        C.show(s, ps, grey)
        C.shoot(s, path, tuple(map(float, at)), tuple(map(float, aim)), lens, grey)


def _shift(ps, sp):
    """How far the trailer was moved to hang on the truck: its rear end tells."""
    return min(q.V[:, 0].min() for q in ps) - min(q.V[:, 0].min() for q in parts(sp, "light"))


# --------------------------------------------------------------------------------------------- the steps in depth, measured on the shapes
def depth() -> list:
    """[(piece, its neighbour, real mm, where from, ours in mm)]"""
    P = {}

    def pts(d, module, name, **k):
        ps = P.setdefault((d, module, str(k)), [q for p in layout(trailer(d, **k)).pieces() if p.module.id == module for q in modular.model_of(p, "close", False, F.BUDGET).parts])
        got = [q.V for q in ps if q.name == name]
        return np.concatenate(got)
    f = "semi_flat_long"
    mm = lambda a: round(float(a) * 1000)                                                               # noqa: E731
    left = lambda A: A[A[:, 1] > 0]                                                                      # noqa: E731
    web, fl = left(pts(f, "ladder", "GIRDER WEB")), left(pts(f, "ladder", "GIRDER FLANGE"))
    pin, plate = pts(f, "king_pin", "KING PIN"), pts(f, "king_pin", "SKID PLATE")
    guard, tyre, rim, hub = pts(f, "side_guard", "SIDE GUARD"), pts(f, "wheel", "TYRE"), pts(f, "wheel", "RIM"), pts(f, "wheel", "HUB")
    box = {n: pts(f, "tool_box", n, left=["tool_box"])[:, 1].max() for n in ("TOOL BOX", "TOOL BOX LID", "TOOL BOX CATCH")}
    ring = {n: left(pts(f, "rings", n))[:, 1].max() for n in ("LASHING PLATE", "LASHING RING")}
    lamp, bar = pts(f, layout(trailer(f)).R.id, "REAR LAMP"), pts(f, layout(trailer(f)).R.id, "UNDERRUN BAR")
    leg, inner, foot = left(pts(f, "square", "LEG")), left(pts(f, "square", "LEG INNER")), left(pts(f, "square", "LEG FOOT"))
    return [
        ("Beam, width of its flange", "–", "120 – 150", "estimate", mm(fl[:, 1].max() - fl[:, 1].min())),
        ("Beam's flange", "in front of the web", "55 – 70", "estimate", mm(fl[:, 1].max() - web[:, 1].max())),
        ("Beam, web", "–", "4 – 8", "estimate", mm(web[:, 1].max() - web[:, 1].min())),
        ("King pin, neck", "–", "50.8 (2 inch)", "ISO 337", mm(2 * np.hypot(*pin[np.abs(pin[:, 2] - pin[:, 2].min() - .030) < .02][:, :2].T).min()) if len(pin) else 0),
        ("King pin", "below its plate", "84", "ISO 337", mm(plate[plate[:, 2] < plate[:, 2].min() + .002][:, 2].min() - pin[:, 2].min())),
        ("Leg, inner tube", "inside the outer one, each side", "8 – 16", "estimate", mm((leg[:, 1].max() - leg[:, 1].min() - inner[:, 1].max() + inner[:, 1].min()) / 2)),
        ("Leg's foot", "wider than the leg, each side", "50 – 90", "estimate", mm((foot[:, 1].max() - foot[:, 1].min() - leg[:, 1].max() + leg[:, 1].min()) / 2)),
        ("Hub", "in front of the rim's edge", "60 – 100", "estimate: rim with 120 offset", mm(hub[:, 1].max() - rim[:, 1].max())),
        ("Rim's edge", "behind the tyre's wall", "15 – 40", "estimate", mm(tyre[:, 1].max() - rim[:, 1].max())),
        ("Side guard, bar", "–", "100 high, 25 – 30 deep", "estimate", f"{mm(np.ptp(guard[guard[:, 2] > np.median(guard[:, 2])][:, 2]))} high, {mm(np.ptp(guard[:, 1]))} deep"),
        ("Side guard", "behind the bed's side", "at most 120", "UN R73", mm(1.275 - guard[:, 1].max())),
        ("Tool box's door", "in front of the box", "8 – 20", "estimate", mm(box["TOOL BOX LID"] - box["TOOL BOX"])),
        ("Tool box's catch", "in front of the door", "8 – 20", "estimate", mm(box["TOOL BOX CATCH"] - box["TOOL BOX LID"])),
        ("Lashing ring", "in front of its plate", "8 – 20", "estimate", mm(ring["LASHING RING"] - ring["LASHING PLATE"])),
        ("Rear lamp's glass", "in front of the lamp bar", "20 – 50", "estimate", mm(bar[:, 0].min() - lamp[:, 0].min())),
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
        return f'<figure><img src="{src(n)}" alt="{esc(text(n))}" loading="lazy"><figcaption>{esc(text(n))}</figcaption></figure>'
    body = []
    for k, (title, key, names) in enumerate(GROUPS, 1):
        cls = "few" if key in SMALLS else "wide" if key in ("tyres", "lengths") else "two"
        body.append(f'<section class="d"><label class="h"><input type="checkbox" value="{k}" data-id="{key}"><h2>{k}. {esc(title)}</h2></label><div class="{cls}">{"".join(fig(n) for n in names)}</div>'
                    f'<input type="text" data-n="{k}" aria-label="Remark on {esc(title)}" placeholder="What should be different?"></section>')
    real = "".join(f'<li><a href="{u}">{esc(t)}</a></li>' for t, u in REAL)
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(str(c))}</td><td>{esc(d)}</td><td>{e}</td></tr>" for a, b, c, d, e in depth())
    more = """.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.few{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:14px;margin-bottom:14px}.wide{display:grid;gap:14px;margin-bottom:14px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line)}.t{overflow-x:auto}a{color:inherit}@media(max-width:800px){.two{grid-template-columns:1fr}}"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Under the bed: trailers from below</title><style>{STYLE}{more}</style></head><body>
<header class="band top"><div class="in"><h1>Under the bed: trailers from below</h1><p>Tick what is good. Write a remark where something should be different. Then press Copy my picks and paste it in the chat.</p>
<p>Bodies are left out in most pictures: they come from their own tasks. So do headboard, ramps, tail lift, power unit and winch.</p></div></header>
<main class="band"><div class="in">{"".join(body)}
<section class="d"><h2>The real ones beside it</h2><p>Links only. Badge and name on ours are our own.</p><ul>{real}</ul></section>
<section class="d"><h2>Steps in depth, measured</h2><p>"Ours" is measured on the shape. "Estimate" is Claude's own, not a maker's number.</p><div class="t"><table><thead><tr><th>Piece</th><th>Where</th><th>Real, mm</th><th>From</th><th>Ours, mm</th></tr></thead><tbody>{rows}</tbody></table></div></section>
</div></main>
<div id="bar"><div class="in"><input type="text" id="note" aria-label="Note" placeholder="Anything else?"><button id="copy" type="button">Copy my picks</button><div id="out"></div></div></div>
<script>{SCRIPT.replace("__TASK__", "'0884d'")}</script></body></html>
"""


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--missing", action="store_true", help="only the pictures that are not there yet")
    a.add_argument("--page", action="store_true")
    a.add_argument("--one", default="")
    a.add_argument("--depth", action="store_true")
    o = a.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if o.only:
        m = re.fullmatch(r"(\d+)/(\d+)", o.only)
        draw([n for n in NAMES[int(m[1])::int(m[2])] if not o.missing or not os.path.exists(os.path.join(OUT, n + ".jpg"))] if m else o.only.split(","))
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
