"""The masts of the big forklifts and of the rough-ground one (task 0891c, group B): ``lift_mast.stand`` with heavy rails, two thick lifting cylinders
behind them and tilting cylinders from the chassis. What they lift to: the makers' sheets in ``tasks/0891/REF-trucks-big.md``."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..machine_arm import Move, Put, hose
from ..machine_frame import Arm, Field, Number, Option, Shape
from . import _lift as L                                              # noqa: F401
from ._kit import back_of, tool_scale
from .lift_mast import FREE, STAGES, Way, height, stand
from .truck_big_wheels import steering

SHIFT = .06                                                           # metres to each side
SIDE_SHIFT = Field("side", "Shifts the forks sideways", (Option("yes", "Yes", 3), Option("no", "No", 1)))


def sizes(v) -> dict:
    """The rails and the cylinders of one: ``s`` as the forks' own scale, so their hooks meet the carriage's bars."""
    s, t = tool_scale(v), v.lifts
    return {"s": s, "deep": float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.130, .155, .195, .25, .300, .318])), "wall": float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.055, .068, .080, .098, .135, .165])),
            "lift_r": .026 * s + .004, "tilt_r": float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.036, .044, .052, .066, .092, .108])), "wide": min(v.arm_wide - .04, float(np.interp(t, [2.5, 5, 9, 16, 28, 45], [.86, .96, 1.20, 1.36, 1.75, 2.0])))}


def back(v) -> float:
    """x of the outer rails' back."""
    q = sizes(v)
    return v.face - back_of(v) - .040 * q["s"] - .018 - q["deep"]


def gap(s) -> float:
    """Between the rails' back and the lifting cylinders: past the thickness of a big mast's ties."""
    return max(.024, .018 * s + .008)


def tilt(v) -> tuple:
    """The tilting cylinders: x and z of their foot on the chassis, the height of their pin on the mast. Before a low cab they are short and lie low."""
    f = dict(v.n)
    if v.place == "ship_cab":
        return -.20, round(f["tz"] - .10, 4), round(f["mz"] - .10, 4)
    return f["tx"], f["tz"], f["mz"]


def clear(v) -> float:
    """x behind which nothing of the mast comes, at the height of the front axle."""
    q = sizes(v)
    return back(v) - gap(q["s"]) - 2 * q["lift_r"]


def side(v) -> float:
    """How far the outer rails and the lifting cylinders behind them reach to the side."""
    q = sizes(v)
    return max(q["wide"] / 2, ears(v)[0] + ears(v)[1] + .016 + 2 * q["lift_r"])


def ears(v) -> tuple:
    """The ears it turns on: half their distance (inside the lifting cylinders), half a plate, their radius – as ``lift_mast`` draws them."""
    q = sizes(v)
    t = .012 * q["s"] + .006
    return q["wide"] / 2 - q["wall"] * .55 - q["lift_r"] - t - .016, t, .060 * q["s"] + .012


def pivot(v) -> tuple:
    """(x, z) it turns about: on the frame's front, just below the axle."""
    k = min(v.tyre_r / .56, 1.15)
    return .02, round(v.tyre_r * .985 - .128 * k - ears(v)[2] - .030, 4)


def cylinder_y(v) -> float:
    y, t, _r = ears(v)
    return y - t - .024 - 1.6 * sizes(v)["tilt_r"]


def way(v, kind) -> Way:
    q = sizes(v)
    n = int(v.stages)
    free = "full" if n > 2 else v.free
    lift = v.height or usual_lift(v, kind)
    fx, fz, mz = tilt(v)
    return Way(n, free, lift, q["s"], q["deep"], q["wall"], q["wide"], plate_of(v), foot=max(.07, .30 * v.tyre_r if kind == "rough" else .20 * v.tyre_r), tilt=pivot(v), ears=ears(v)[0], cylinders=(fx, cylinder_y(v), fz, mz, q["tilt_r"]), side=getattr(v, 'side', 'no') == "yes")


def plate_of(v) -> float:
    t = v.lifts
    return round(v.width * .985 if t >= 10 else min(v.width * .92, 2.4) + .02 if t > 5.1 else min(v.width * .82, 1.40), 3)


def usual_lift(v, kind) -> float:
    return {"mid": 3.6, "heavy": 4.0, "steel": 4.0, "low": 2.0, "rough": 3.7}[kind]


def work_of(kind, most2, most3):
    def work(v):
        bad, n = [], int(v.stages)
        lift = v.height or usual_lift(v, kind)
        if n > 2 and v.free == "small":
            bad.append(("Three sections always come with full free lift", ("free", "stages")))
        if n > 2 and v.lifts > 32.1:
            bad.append(("Above 32 t the mast has two sections", ("stages",)))
        most = most2 if n == 2 else most3
        if lift > most + 1e-6:
            bad.append((f"{('Two', 'Three')[n - 2]} sections lift to at most {most:g} m here, not {lift:g}", ("height", "stages")))
        return {"height": round(float(lift), 3)}, bad
    return work


def moved(path, d):
    return lambda at, p: np.asarray(path(at, p)) - (d, 0.0, 0.0)


def rig_of(kind, back_, forth):
    def rig(v, base):
        o = way(v, kind)
        r = stand(v, base, o)
        r.moves = [Move("lift", "Forks at", 0.0, o.lift, "m", .01, .10), Move("tilt", "Mast tilted back", -forth, back_, "°", .5)]
        (fx, _z, mz), y, x0 = tilt(v), cylinder_y(v) - 1.6 * o.s * .06 - .01, back(v)
        for i, c in enumerate(r.lines):
            if c.id == "tilt_hose":                                   # from a block on the beam the tilting cylinders push from, over the axle, to one on the mast's middle tie
                q, yh = sizes(v)["tilt_r"], cylinder_y(v) - max(.05, sizes(v)["tilt_r"] + .045)
                high = next(u.v["high"] for u in r.puts if u.shape == "lm_rails" and u.v["part"] == 0)
                a, b = (fx + 1.5 * q - .002, yh, tilt(v)[1] - 2.4 * q - .051), (back(v) - .018 * o.s - .002, yh, o.foot + .53 * high)
                r.puts = [u for u in r.puts if u.shape != "lm_anchor" or u.v["part"] != 2]                      # (the block the small ones end theirs on)
                r.puts += [Put("big_block", {}, base, a, "arm"), Put("big_block", {}, "mast", b, "arm", (-1, 1))]
                r.lines[i] = hose(c.id, c.name, base, (base, (a[0] + .044, yh, a[2])), (1, 0, .3), ("mast", (b[0] - .044, yh, b[2])), (-1, 0, -.6), .010, 1.06)
            elif c.shape == "chain":
                r.lines[i] = replace(c, v={**c.v, "thick": min(c.v["thick"], .0105)})
        dx = gap(o.s) - .024
        for c in r.rams if dx > 0 else ():
            if c.id.startswith("lift_"):
                c.a, c.b = ((n, (x - dx, y, z)) for n, (x, y, z) in (c.a, c.b))
        db = .010 + .024 * max(o.s - 1, 0)                            # a big carriage's bars are thick: the free lift's cylinder stands further back
        for i, c in enumerate(r.lines):
            if c.id.startswith("free_"):
                r.lines[i] = replace(c, path=moved(c.path, db))
        for c in r.rams:
            if c.id == "free_lift":
                c.a, c.b = ((n, (x - db, y, z)) for n, (x, y, z) in (c.a, c.b))
        for i, u in enumerate(r.puts):
            if u.on == "free":
                r.puts[i] = replace(u, at=(u.at[0] - db, *u.at[1:]))
            if u.shape == "lm_bracket" and dx > 0:
                r.puts[i] = replace(u, v={**u.v, "long": round(u.v["long"] + dx, 3)}, at=(u.at[0] - dx, *u.at[1:]))
        r.puts.append(Put("big_shoe", {"high": round(.46 * o.s, 3), "thick": round(.040 * o.s, 3), "wide": round(o.wide - 2 * (o.n - 1) * (o.wall + .006) - 2 * o.wall, 3), "r": round(o.s, 3)}, "carriage", (v.face - back_of(v), 0.0, .05), "arm"))
        steering(v, r)
        if o.side:
            r.moves.append(Move("side", "Forks to the left", -SHIFT, SHIFT, "m", .01))
        return r
    return rig


@L.drawn("arm")
def shoe(m, v):
    """The blocks between carriage and fork bars, the lower ones with bronze to slide on. x = 0 the bars' front."""
    if m.light:
        return
    s, t = v.r, v.thick
    for z, h in ((.095 * s, .085 * s), (v.high - .045 * s, .075 * s)):
        m.two(L.rbox("SLIDE SHOE", "blackpaint", (t * .28 + .006, .11 * s, h), (-t * .86 - .001, v.wide * .30, z), .004, 1 if m.close else 0), L.rbox("SLIDE SHOE", "brass", (t * .10, .115 * s, h * .5), (-t * .80, v.wide * .30, z), .002, 0))


@L.drawn("arm")
def block(m, v):
    """What a hose ends on: a block bolted flat on the steel behind it (x = 0), its fitting to the front."""
    if m.light:
        return
    m.add(L.rbox("HOSE BLOCK", "zinc", (.034, .058, .044), (.017, 0, 0), .004, 2 if m.close else 0), L.turned("HOSE FITTING", "zinc", [(0, .050), (.013, .050), (.015, .046), (.015, .030), (0, .030)], 6 if not m.close else 12).moved(np.array([[0, 1.0, 0], [-1, 0, 0], [0, 0, 1]])))
    if m.close:
        m.add(L.few([L.bolt((.034, y, .010), (1, 0, 0), .005) for y in (.021, -.021)]))


ASKS = ("lifts", "face", "arm_wide", "width", "tyre_r", "nose", "n", "place", "clear", "wheelbase", "rear_r", "rear_w", "tyre_w", "steer")
FIELDS = (STAGES, Number("height", "Lifts to", 2.0, 7.0, .05), FREE)          # (the big ones move each fork by itself instead)
STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0, "tilt": 0.0}}


def arm(i, label, kind, back_, forth, most2, most3, wide):
    return Arm(i, label, None, asks=ASKS, work=work_of(kind, most2, most3), rig=rig_of(kind, back_, forth), high=lambda v: height(way(v, kind)), wide=wide, gives=("lifts_forks",), stands=STANDS, fields=FIELDS + ((SIDE_SHIFT,) if kind in ("mid", "rough") else ()),
               moves=(Move("lift", "Forks at", 0.0, 7.0, "m", .01, .10), Move("tilt", "Mast tilted back", -15.0, 15.0, "°", .5), Move("side", "Forks to the left", -SHIFT, SHIFT, "m", .01)))


MODULES = (Shape("big_block", "Block a hose ends on", block, asks=()), Shape("big_shoe", "Slide shoes", shoe, asks=("high", "thick", "wide", "r")), arm("big_mast", "Heavy mast", "mid", 10.0, 6.0, 6.0, 6.6, .80), arm("heavy_mast", "Heavy mast with thick cylinders", "heavy", 10.0, 5.0, 6.0, 6.6, 1.0), arm("steel_mast", "Short thick mast", "steel", 10.0, 5.0, 6.5, 6.0, 1.2),
           arm("ship_mast", "Low mast for ships", "low", 8.0, 5.0, 3.0, 3.0, 1.2), arm("rough_mast", "Mast that tilts far", "rough", 12.0, 10.0, 5.6, 7.0, .74))
