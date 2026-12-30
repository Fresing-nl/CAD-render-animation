"""Pictures of one big ship for its page (task 0890b): afloat by day and at dusk, out of the water, in one grey, beside a quay with a person and a truck –
and through a camera fitted to a photo, for the comparison ``tasks/0890/SHIP-WAY.md`` describes.

    ~/venv/bin/python tools/ship_pictures.py --design heavy_transport --out <folder> --shots bow,side,stern --width 1200
    … --shots all | --set '{"load": "jacket", "length": 173}' | --level near | --scheme BLUE | --samples 32 | --size 0.5 (a quick look)
    … --cam '{"at": [180, 60, 45], "aim": [60, 0, 15], "lens": 45, "roll": 0}' --name fit     (several at once: {"<name>": {…, "look": "dusk"}, …})

A shot = (place, aim, lens in mm, look, what she carries or shows): ``SHOTS`` by the ship's own sizes. Water, foam and sky are this tool's own, not the app's sea.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]
SENSOR = 36.0
QUAY = 3.2                              # m over the water


def shots(s, lay):
    """{name: (at, aim, lens, look)} for a ship of size ``s``."""
    L, a, b, w = s.length, s.stern, s.bow, s.width / 2
    m, top = (a + b) / 2, s.height
    A = {q.id: q for q in lay.areas.values()}
    deck, fore = A["main"].z, A.get("fore", A["main"]).z
    h = lay.home
    hx, hy, hz = (h.at[0], h.at[1], h.at[2] + h.module.size(h.v)[2]) if h else (m, 0, top)
    hf = max(q[1] for q in h.boxes) if h else b
    near = b - 14 * (L / 217) ** .5
    return {
        "bow": ((b + .52 * L, .60 * L, QUAY + 1.7), (m + .17 * L, 0, .24 * top), 45, "day"),
        "side": ((m + .02 * L, 1.75 * L, 9.0), (m + .01 * L, 0, .30 * top), 58, "day"),
        "stern": ((a - .40 * L, .52 * L, QUAY + 4), (m - .12 * L, 0, .18 * top), 38, "day"),
        "above": ((b + .30 * L, -.62 * L, .62 * L), (m + .03 * L, 0, .0), 40, "day"),
        "bridge": ((hf + 24, hy + 26, hz + 5), (hf - 6, hy, hz - 5.5), 35, "day"),
        "house_side": ((hx - 16, hy + (w + 26), hz - 4), (hx - 1, hy + .3 * w, hz - 10), 30, "day"),
        "anchor": ((near + 20, w + 17, fore - 6), (near, .62 * w, fore - 6.2), 45, "day"),
        "deck": ((hx - 14, -.55 * w, deck + 9), (a + .30 * L, .10 * w, deck), 26, "day"),
        "deck_low": ((m - .06 * L, -.2 * w, deck + 1.7), (b - .1 * L, .1 * w, deck + 8), 24, "day"),
        "tower": ((a + 48, -.35 * w, deck + 6), (a + 4, .55 * w, deck + 8), 30, "day"),
        "foredeck": ((b + 5, -.35 * w, fore + 8), (hf - 4, .05 * w, fore + 3), 22, "day"),
        "dry_bow": ((b + .42 * L, .50 * L, 2.2 - s.deep), (m + .20 * L, 0, .10 * top), 38, "dry"),
        "dry_stern": ((a - .22 * L, .24 * L, 2.0 - s.deep), (a + .10 * L, 0, 0), 34, "dry"),
        "grey": ((b + .50 * L, .62 * L, .20 * L), (m + .14 * L, 0, .18 * top), 38, "grey"),
        "grey_house": ((hf + 34, hy + 34, hz + 3), (hf - 8, hy, hz - 9), 35, "grey"),
        "grey_deck": ((hx - 14, -.55 * w, deck + 9), (a + .30 * L, .10 * w, deck), 26, "grey"),
        "dusk": ((b + .46 * L, -.52 * L, 14), (m + .10 * L, 0, .26 * top), 38, "dusk"),
        "loaded": ((b + .40 * L, -.60 * L, .20 * L), (m + .02 * L, 0, .20 * top), 38, "day"),
        "ropes": ((b + 1, w + 15, fore + 3), (b - 11, .62 * w, fore + .2), 40, "quay"),
        "ropes_on": ((b - 15, .05 * w, fore + 3.6), (b - 9, .8 * w, fore + .3), 22, "quay"),
        "lifeboat": ((hx + 6, w + 13, fore + 7.5), (hx - 1, .70 * w, fore + 3.6), 34, "day"),
        "deck_crane": ((hx - 20, w + 12, fore + 12), (hx - 9, .72 * w, fore + 8.5), 32, "day"),
        "wheelhouse": ((hf + 7.0, hy + 5.0, hz - .2), (hf - 7, hy - .5, hz - 2.6), 32, "day"),
        "wheelhouse_dusk": ((hf + 12, hy - 9, hz + 1.0), (hf - 7, hy, hz - 2.8), 34, "dusk"),
        "scale": ((b + 26, w + 34, QUAY + 1.7), (b - 30, w - 6, 12), 28, "quay"),
    }


def car_shots(s, lay):
    """The same for a car carrier: her quay lies to starboard, where her ramps come down."""
    L, a, b, w, f = s.length, lay.form.stern, lay.form.bow, lay.beam / 2, lay.form
    v, top = lay.hull_put.v, lay.areas["main"].z
    from fresing_render.core.boats.ship_parts import car_hull as CH
    C, Q, q = CH.corner(v), CH.slot(v), v.quay
    h = lay.home
    hx, hz = h.at[0], h.at[2] + h.module.size(h.v)[2]
    hf = h.at[0] + h.v.long / 2
    m = C.mid + C.out * .5 * C.long
    k = L / 200
    return {
        "bow": ((b + .50 * L, .52 * L, 4.5), (.17 * L, 0, .40 * top), 45, "day"), "side": ((-.01 * L, 1.85 * L, 8.0), (-.01 * L, 0, .42 * top), 58, "day"),
        "stern": ((a - .36 * L, .44 * L, 7), (-.16 * L, 0, .42 * top), 38, "day"), "above": ((b + .25 * L, -.66 * L, .66 * L), (-.03 * L, 0, 0), 39, "day"),
        "quarter": ((a - .33 * L, -.31 * L, q + 7), (a + .08 * L, -.25 * w, .44 * top), 36, "day"),
        "ramp_down": ((a - 40 * k, -(w + 47 * k), q + 9), (a + 5 * k, -w - 3, q + 6), 32, "quay"), "ramp_man": (tuple(C.mid + C.out * (C.long + 9) + C.across * 7 + [0, 0, q + 1.75]), tuple(C.mid + C.across * -1 + [0, 0, C.z + 3.4]), 26, "quay"),
        "car_deck": (tuple(C.mid + C.out * 1.5 + C.across * -1.5 + [0, 0, C.z + 2.7]), tuple(C.mid - C.out * 24 + [0, 6 * k, C.z + 1.2]), 20, "quay"), "car_deck_in": ((a + 14 * k, -.30 * w, C.z + 2.3), (a + 45 * k, .25 * w, C.z + 1.3), 20, "quay"),
        "side_ramp": ((Q.x - 26 * k, -(w + 30 * k), q + 5), (Q.x + 1, -w, q + 7.5), 30, "quay"), "fans": ((hx - 20, .30 * w, top + 9), (a + .2 * L, .62 * w, top + .5), 24, "day"),
        "bridge": ((hf + 24, w + 14, hz + 4), (hf - 7, .35 * w, hz - 3.5), 34, "day"), "bridge_dusk": ((hf + 26, -(w + 2), hz + 2.5), (hf - 7, -.20 * w, hz - 3.0), 38, "dusk"), "funnel": ((a + 34, w + 24, top + 9), (a + 13, .6 * w, top + 2), 36, "day"),
        "lifeboat": ((a - 24, .30 * w, top + 2.5), (a + 4, .70 * w, top - 4.2), 40, "day"), "anchor": ((b + 26, w + 12, .30 * top), (b - 14, .40 * w, .36 * top), 48, "day"), "low_doors": ((.10 * L + 20, w + 17, 4), (.05 * L, w, 3.2), 32, "day"),
        "dry_bow": ((b + .42 * L, .46 * L, 2.2 - s.deep), (.20 * L, 0, .15 * top), 38, "dry"), "dry_stern": ((a - .22 * L, .24 * L, 2.0 - s.deep), (a + .10 * L, 0, .1 * top), 34, "dry"),
        "grey": ((b + .46 * L, .55 * L, .16 * L), (.14 * L, 0, .32 * top), 38, "grey"), "grey_quarter": ((a - .33 * L, -.31 * L, q + 7), (a + .08 * L, -.25 * w, .44 * top), 36, "grey"),
        "dusk": ((a - .42 * L, -.52 * L, 9), (a + .22 * L, 0, .46 * top), 40, "dusk"), "ropes": ((b + 14, -(w + 20), q + 9), (b - 12, -.55 * w, .30 * top), 38, "quay"), "ropes_stern": ((a - 19, w + 22, q + 8), (a + 4, .7 * w, .40 * top), 40, "quay"),
        "scale": ((b + 22, -(w + 42), q + 1.7), (b - 34, -w + 6, 11), 27, "quay"),
    }


def sand_shots(s, lay):
    """The same for a ship that carries sand: she lies low and is all pipes and gantries, so one stands closer and higher."""
    L, a, b, w, k = s.length, lay.form.stern, lay.form.bow, lay.beam / 2, s.length / 200
    A = {q.id: q for q in lay.areas.values()}
    d, fore, h = A["main"].z, A["fore"].z, lay.home
    hx, hf, hz = h.at[0], h.at[0] + h.v.long / 2, h.at[2] + h.module.size(h.v)[2]
    p = next((q for q in lay.puts if q.module.id == "suction_pipe"), None)
    y, x0, x1 = (p.at[1], p.at[0] - p.v.long / 2, p.at[0] + p.v.long / 2) if p else (-w, -.2 * L, .2 * L)
    e = 1 if y > 0 else -1
    return {
        "bow": ((b + .40 * L, .36 * L, 6), (.12 * L, 0, 5 * k), 48, "day"), "side": ((0, -1.62 * L, 10), (0, 0, 9 * k), 53, "day"), "stern": ((a - .34 * L, -.36 * L, 9), (-.10 * L, 0, 9 * k), 42, "day"),
        "above": ((b + .16 * L, -.46 * L, .40 * L), (-.02 * L, 0, 0), 38, "day"), "mid": ((x1 + .10 * L, e * (w + .16 * L), d + .10 * L), (.35 * x1, .3 * e * w, d + 1), 34, "day"),
        "pipe": ((x1 + 14 * k, e * (w + 24 * k), d + 9 * k), (x1 - 22 * k, e * w, d + 2 * k), 30, "day"), "head": ((x0 - 12 * k, e * (w + 20 * k), d + 7 * k), (x0 + 12 * k, e * w, d + 2.4 * k), 34, "day"),
        "hopper": ((hf + 3, .1 * w, d + 15 * k + 4), (hf + 52 * k, 0, d - 1), 26, "day"), "sand": ((.05 * L, .62 * w, d + 9 * k), (-.10 * L, -.1 * w, d - 2), 28, "day"),
        "bridge": ((hf + 26, w + 20, hz + 5), (hf - 6, 0, hz - 6), 38, "day"), "house_side": ((hx - 6, w + 48 * k + 8, hz - 2), (hx - 1, 0, hz - 13 * k), 36, "day"), "house_aft": ((a - 26 * k - 6, .5 * w + 20 * k, d + 13 * k + 3), (a + 11 * k, 0, d + 7 * k), 32, "day"), "bridge_dusk": ((hf + 28, -(w + 12), hz + 1), (hf - 7, 0, hz - 5), 38, "dusk"),
        "anchor": ((b + 20 * k, w + 20 * k, fore - 1), (b - 15 * k, .5 * w, fore - 3 * k), 42, "day"), "foredeck": ((b + 16 * k, -(w + 8 * k), fore + 12 * k), (b - 16 * k, 0, fore + 1.5 * k), 34, "day"), "bow_pipe": ((b + 13 * k, -11 * k, fore + 7 * k), (b - 2 * k, 0, fore + 3 * k), 38, "day"),
        "dry_bow": ((b + .34 * L, .36 * L, 2.2 - s.deep), (.18 * L, 0, 0), 38, "dry"), "dry_stern": ((a - .22 * L, .24 * L, 2.0 - s.deep), (a + .10 * L, 0, 0), 38, "dry"), "low": ((x0 - 30 * k, e * (w + 58 * k), -.55 * s.deep), (.1 * x0, e * w, -.5 * s.deep), 26, "dry"),
        "grey": ((b + .34 * L, .40 * L, .14 * L), (.11 * L, 0, 5 * k), 40, "grey"), "grey_pipe": ((x1 + 14 * k, e * (w + 24 * k), d + 9 * k), (x1 - 22 * k, e * w, d + 2 * k), 30, "grey"), "grey_house": ((hf + 30, w + 26, hz + 3), (hf - 9, 0, hz - 10 * k), 36, "grey"),
        "dusk": ((b + .32 * L, -.40 * L, 12), (.09 * L, 0, 6 * k), 42, "dusk"), "scale": ((b + 18, w + 30, QUAY + 1.7), (b - 30, w - 6, 8 * k + 2), 28, "quay"),
    }


def CG_(lay, _):
    """x of the place where one steps aboard."""
    from fresing_render.core.boats.ship_parts import pontoon_hull as PH
    return PH._gate_at(lay.form, lay.hull_put.v)


def cutter_shots(s, lay):
    """The same for a dredger with a cutter: low, short, all of it on her deck. ``k`` = her size, 1 for a hull of 50 m."""
    L, a, b, w, k = lay.length, lay.form.stern, lay.form.bow, lay.beam / 2, (lay.length / 50) ** .75
    p, z = lay.form.plan, lay.areas["main"].z
    tip, h = p.ladder - p.slot, lay.home
    m = (a - .06 * L + b + tip) / 2                                     # the middle of all of it, ladder and spuds too
    T = tip + L
    hx, hz = (h.at[0] + h.v.long / 2, h.at[2] + h.module.size(h.v)[2]) if h else (0, 8 * k)
    y0 = p.head + z
    # close by, on the ladder's own slope: what one sees from a small boat beside it, or from a crew boat under it
    from fresing_render.core.boats import cutter_head as CH
    from fresing_render.core.boats.ship_parts import cutter_ladder as CL
    put = next(q for q in lay.puts if q.module.id == "cutter_ladder")
    q = CL.sizes(put.v)
    on = lambda x, y, h: tuple(float(c) for c in q["at"]((x, y, h)) + [put.at[0], put.at[1], put.at[2]])      # noqa: E731
    air = "dry" if put.v.state == "dig" else "day"
    R, xb, xp, g = p.cutter, CH.block_at(p), CH.pump_place(p)[0], p.k
    sx, sy = a + p.spuds[0][0] - (.35 * p.stroke if p.stroke else 0), p.spuds[0][1]
    bm = next((q for q in lay.puts if q.module.id == "anchor_booms" and q.at[1] > 0), None)
    import numpy as np
    be = np.asarray(bm.at[:3], float) + bm.module.make.__globals__["boom"](bm.v)["wheel"] if bm else (b, w, z)
    dk = next((q for q in lay.puts if q.module.id == "cutter_deck"), None)
    vx = dk.at[0] + dk.v.bed / 2 - .35 - 3.7 * p.pipe - .2 * p.k - 1.8 if dk else 0
    from fresing_render.core.boats.ship_parts import cutter_deck as CD
    ha = next(((dk.at[0] + (q_[1] + q_[2]) / 2, dk.at[1] + float(q_[3])) for q_ in CD.works(dk.v)["all"] if q_[0] == "hatch"), (hx - 8, 0)) if dk and CD.is_below(dk.v) else (hx - 8, 0)
    from fresing_render.core.boats.ship_parts import cutter_house as CO
    cq = CO.plan(h.v) if h and h.module.id == "cutter_house" else {"x1": 0, "t": 3}
    cx, cz = (h.at[0] + cq["x1"], h.at[2] + cq["t"]) if h else (0, 3)
    near = {
        "crown": (on(p.ladder + 2.9 * R, 3.6 * R, 1.2 * R), on(p.ladder - .15 * R, 0, -.05 * R), 46, air), "mouth": (on(p.ladder + 4.4 * R, 1.0 * R, -.9 * R), on(p.ladder, 0, -.1 * R), 50, air),
        "side_block": (on(xb + 3.6 * g, 5.4 * g, 1.6 * g), on(xb - .4 * g, 1.0 * g, 0), 44, air), "pump": (on(xp + 3.4 * g, 7.2 * g, -2.6 * g), on(xp - .8 * g, 0, -.9 * g), 44, air),
        "pump_back": (on(xp - 5.4 * g, -4.6 * g, -2.6 * g), on(xp - .9 * g, 0, -1.1 * g), 50, air), "hinge": ((p.back + 3.6 * g, w + 1.0 * g, z + 3.4 * g), (p.back + .3 * g, .3 * g, z - .1 * g), 40, "day"),
        "reeving": ((b + 7.5 * g, 7.5 * g, z + p.head + .6 * g), (b + 4.2 * g, 0, z + p.head - 1.6 * g), 40, "day"), "grip": ((sx - 5.2 * g, sy + 4.6 * g, z + 3.1 * g), (sx, sy, z + 1.0 * g), 42, "day"),
        "carriage": ((sx + 5.4 * g, sy - 1.5 * g, z + 2.6 * g), (sx, sy, z + .1 * g), 34, "day"), "float": ((a - 1.6 * g, p.pipe_at[0] - 9 * g, z + 3.2 * g), (a - 5.4 * g, p.pipe_at[0], z - 1.0 * g), 34, "day"),
        "rest": ((p.back - 1.5 * g, w + 6.5 * g, z + 4.4 * g), (p.back + .6 * g, w - .8 * g, z + 2.4 * g), 34, "day"), "mast": ((b + 5.5 * g, w + 6.5 * g, z + 3.2 * g), (b - 3.6 * g, w - .8 * g, z + 1.8 * g), 34, "day"),
        "boom_end": ((be[0] + 2.6 * g, be[1] + 4.6 * g, be[2] + .9 * g), (be[0] - .1 * g, be[1], be[2] - .7 * g), 48, "day"), "gate": ((CG_(lay, 0) + 3.4, w + 4.6, z + 2.1), (CG_(lay, 0), w, z + .1), 34, "day"),
        "valve": ((vx + 2.6 * k, p.pipe_at[0] - 3.4 * k, z + 4.3 * k), (vx - .1, p.pipe_at[0], z + 2.95 * k), 34, "day"), "drums": ((p.back + 3.4 * g, .6 * g, z + 3.4 * g), (p.back - 2.2 * g, -.4 * g, z + .8 * g), 28, "day"),
        "console": ((cx - 1.20, .0, cz + 1.46), (cx - .35, 0, cz + 1.10), 11, "day"),
        "hatch": ((ha[0] - 2.8, ha[1] + 2.6, z + 3.0), (ha[0] + .1, ha[1], z + .2), 30, "day"),
    }
    return {
        **near, "bow": ((b + tip + .40 * T, .66 * T, 2.2 + 2.6 * k), (m + .13 * T, 0, .52 * y0), 44, "day"), "side": ((m, -1.55 * T, 3 + 3 * k), (m, 0, .42 * y0), 52, "day"), "stern": ((a - .48 * T, .46 * T, 3 + 3.5 * k), (m - .10 * T, 0, .36 * y0), 48, "day"),
        "above": ((b + .20 * T, -.62 * T, .52 * T), (m, 0, 0), 46, "day"), "top": ((m - .01, 0, 1.9 * T), (m, 0, 0), 60, "day"), "aft_above": ((a - .30 * T, .42 * T, .36 * T), (m - .06 * T, 0, 0), 44, "day"),
        "head": ((b + tip + 5.5 * k, 7.5 * k, z + 3.0 * k), (b + tip - 2.4 * k, 0, .6), 42, "day"), "frame": ((b + 12 * k, -(w + 9 * k), z + 4 * k), (b - 2 * k, 0, z + .42 * p.head), 32, "day"),
        "winches": ((p.back + 7 * k, w + 5 * k, z + 6.5 * k), (p.back - 3 * k, 0, z + .8 * k), 34, "day"), "house": ((hx + 13 * k, w + 11 * k, hz + 1.2 * k), (hx - 3 * k, 0, hz - 3.4 * k), 42, "day"),
        "bridge": ((hx + 6.5 * k, 4.8 * k, hz - .3), (hx - 2 * k, -.2, hz - 1.6), 34, "day"), "pumps": ((hx - 4 * k, w + 15 * k, hz + 3 * k), (hx - 13 * k, 0, z + 1.2 * k), 36, "day"), "pumps_low": ((hx - 5 * k, -(w + 9 * k), z + 4 * k), (hx - 13 * k, 0, z + 1.4 * k), 30, "day"),
        "spuds": ((a - 9 * k, w + 9 * k, z + 5.5 * k), (a + 3 * k, 0, z + 1.8 * k), 32, "day"), "deck": ((p.back - 1.0, -(w - .5), z + 1.7), (b, .2 * w, z + 1.6 * k), 22, "day"),
        "dry_bow": ((b + tip + .30 * T, .42 * T, 1.8 - s.deep), (m + .10 * T, 0, .16 * y0), 42, "dry"), "dig": ((m + .16 * T, -1.52 * T, -.10 * p.dig), (m + .02 * T, 0, -.10 * p.dig), 42, "dry"),
        "grey": ((b + tip + .40 * T, .56 * T, .22 * T), (m + .05 * T, 0, .20 * y0), 48, "grey"), "grey_side": ((m, -1.55 * T, 3 + 3 * k), (m, 0, .42 * y0), 52, "grey"), "grey_aft": ((a - .40 * T, -.42 * T, .24 * T), (m - .08 * T, 0, .20 * y0), 48, "grey"),
        "dusk": ((b + tip + .30 * T, -.52 * T, 5 + 3 * k), (m + .04 * T, 0, .30 * y0), 48, "dusk"),
    }


def inland_shots(s, lay):
    """The same for a ship on a river: small, low, her house aft."""
    L, a, b, w = s.length, lay.form.stern, lay.form.bow, lay.beam / 2
    k = L / 110
    h = lay.home
    hx, hf, hz = h.at[0], h.at[0] + h.v.long / 2, h.at[2]
    ha = hx - h.v.long / 2
    fz = max(q.z for q in lay.areas.values())
    dz = lay.areas["main"].z
    return {
        "bow": ((b + .36 * L, .36 * L, 4.8), (.20 * L, 0, .6), 42, "day"), "side": ((0, 1.70 * L, 5.0), (0, 0, 1.0), 57, "day"), "stern": ((a - .22 * L, .22 * L, 5.6), (a + .16 * L, 0, 1.3), 36, "day"),
        "above": ((b + .12 * L, -.50 * L, .50 * L), (-.02 * L, 0, 0), 36, "day"), "house": ((ha - 9 * k, w + 15 * k, 6.5), (hx + 1.5 * k, 0, 2.4), 34, "day"), "house_side": ((hx + 2, w + 21 * k, 4.6), (hx + 1, 0, 2.6), 34, "day"),
        "wheelhouse": ((hf + 5.5 * k, -(w + 2.2), hz + 5.2), (hf - 3.2 * k, -.2, hz + 3.0), 30, "day"), "wheelhouse_dusk": ((hf + 8 * k, w + 1.5, hz + 4.6), (hf - 3.0 * k, 0, hz + 2.9), 32, "dusk"),
        "car": ((ha - 2.5, w + 5.5, hz + 6.2), (ha + 4.3 * k, -.4, hz + 3.1), 30, "day"), "foredeck": ((b + 2.2, w + 3.6, fz + 4.2), (b - 5.5 * k, 0, fz + .5), 26, "day"), "anchor": ((b + 7 * k, w + 7 * k, 2.4), (b - 3 * k, .6 * w, .8), 40, "day"),
        "hold": ((hf + 1.5, -.75 * w, dz + 8.5), (.10 * L, .15 * w, dz), 24, "day"), "gangway": ((-.05 * L, w - .30, dz + 1.7), (.30 * L, w - .55, dz + .9), 26, "day"), "sterndeck": ((a - 5.5 * k, -(w + 2), dz + 4.6), (a + 4 * k, 0, dz + .6), 30, "day"),
        "manifold": ((-.02 * L - 7 * k, -(w + 3), dz + 5.2), (.06 * L, .1 * w, dz + 1.2), 30, "day"), "dry_bow": ((b + .22 * L, .24 * L, 1.0 - s.deep), (.32 * L, 0, -.8), 38, "dry"), "dry_stern": ((a - .11 * L, .12 * L, .7 - s.deep), (a + .05 * L, 0, -1.0), 36, "dry"),
        "grey": ((b + .32 * L, .34 * L, .10 * L), (.18 * L, 0, 0), 40, "grey"), "grey_house": ((ha - 9 * k, w + 15 * k, 6.5), (hx + 1.5 * k, 0, 2.4), 34, "grey"), "dusk": ((a - .16 * L, -.24 * L, 4.2), (a + .19 * L, 0, 1.4), 36, "dusk"),
        "loaded": ((b + .26 * L, -.33 * L, .12 * L), (.10 * L, 0, 1.2), 36, "day"), "scale": ((b + 11, -(w + 15), 5.6), (b - 11, w + 2, 1.4), 30, "quay"), "ropes": ((b + 5, w + 9, 5.2), (b - 5, .6 * w, 1.6), 38, "quay"),
    }


def cargo_shots(s, lay):
    """The same for a sea-going cargo ship: containers, bulk, oil, gas, general cargo."""
    L, a, b, w = s.length, lay.form.stern, lay.form.bow, lay.beam / 2
    h = lay.home
    hx, hz = h.at[0], h.at[2]
    hf, ha = hx + h.v.long / 2, hx - h.v.long / 2
    fu = next((p for p in lay.puts if p.field == "funnel"), None)
    dz, fz = lay.areas["main"].z, max(q.z for q in lay.areas.values())
    from fresing_render.core.boats.ship_parts import cargo_house as CH
    br = hz + CH._bridge_at(h.v)[4]                                      # the bridge's floor
    top = max(br + 8, dz + 12)
    fa = fu.at[0] - fu.v.long / 2 if fu else ha
    scale = ((b + 16, -(w + 24), 15.0), (b - 12, w + 4, 2.2), 30, "quay") if dz < 3 else ((b + 26, w + 34, QUAY + (1.7 if dz > 7 else 9.5)), (b - 30, w - 6, .42 * top), 28, "quay")         # (a low one is seen from the water, before the quay)
    return {
        "bow": ((b + .50 * L, .56 * L, QUAY + 2.0), (.14 * L, 0, .28 * top), 46, "day"), "bow_low": ((b + .30 * L, -.22 * L, 7), (.22 * L, 0, .32 * top), 36, "day"), "side": ((0, 2.2 * L, 12), (0, 0, .34 * top), 74, "day"),
        "stern": ((a - .36 * L, .46 * L, QUAY + 5), (-.14 * L, 0, .26 * top), 40, "day"), "above": ((b + .22 * L, -.62 * L, .62 * L), (-.01 * L, 0, .1 * top), 40, "day"),
        "house": ((hf + 1.1 * top, -(w + 1.0 * top), br + 9), (hx, 0, dz + .50 * (br - dz)), 34, "day"), "house_aft": ((fa - 1.0 * top, w + .9 * top, br + 4), (hx - 6, 0, dz + .50 * (br - dz)), 34, "day"),
        "bridge": ((hf + 15, -(.55 * w), br + 3.2), (hf - 4, .06 * w, br + 1.5), 34, "day"), "bridge_dusk": ((hf + 17, .60 * w, br + 2.6), (hf - 4, 0, br + 1.6), 34, "dusk"),
        "funnel": ((fa - 14, -(w + 16), br + 6), ((fu.at[0] if fu else hx), 0, br - 3), 36, "day"), "foredeck": ((b + 5, w + 12, fz + 10), (b - .055 * L, 0, fz + 1), 28, "day"), "anchor": ((b + .11 * L, w + .10 * L, 6), (b - .035 * L, .5 * w, .5 * fz), 42, "day"),
        "sterndeck": ((a - 15, -(w + 11), dz + 10), (a + 9, 0, dz + 1.4), 30, "day"), "boat": ((a - 13, w + 6, dz + 7.5), (a + .8, 0, dz + 4.0), 36, "day"),
        "deck": ((hf + 1, -.35 * w, br + 4.0), (.34 * L, .10 * w, dz + 3), 30, "day"), "deck_low": ((hf + .10 * L, w - .9, dz + 1.75), (hf + .30 * L, w - 2.6, dz + 2.2), 26, "day"), "deck_near": ((hf + .12 * L, -(w + .8 * w), dz + 1.0 * w), (hf + .19 * L, .1 * w, dz + 1.5), 30, "day"),
        "midships": ((.10 * L, -(w + 16), dz + 9), (.0, -.1 * w, dz + 1.5), 32, "day"), "load": ((.20 * L + 24, w + 30, dz + 14), (.10 * L, 0, dz + 7), 34, "day"),
        "dry_bow": ((b + .28 * L, .30 * L, 1.7 - s.deep), (.34 * L, 0, .0), 38, "dry"), "dry_stern": ((a - .16 * L, .15 * L, 1.7 - s.deep), (a + .05 * L, 0, -.15 * s.deep), 38, "dry"),
        "grey": ((b + .42 * L, .46 * L, .11 * L), (.12 * L, 0, .2 * top), 40, "grey"), "grey_house": ((hf + 1.1 * top, -(w + 1.0 * top), br + 9), (hx, 0, dz + .50 * (br - dz)), 34, "grey"), "dusk": ((a - .30 * L, -.40 * L, QUAY + 3), (-.12 * L, 0, .24 * top), 38, "dusk"),
        "scale": scale, "ropes": ((b + 11, w + 12, QUAY + 5), (b - 9, .5 * w, .75 * fz), 34, "quay"), "ropes_aft": ((a - 13, w + 13, QUAY + 5), (a + 8, .5 * w, .8 * dz), 34, "quay"),
    }


# --------------------------------------------------------------------------------------------- the sea
def _material(name):
    import bpy
    from fresing_render.blender.lamps import _N
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, _N(m.node_tree)


def sea(scene, hull, foam=1.0, calm=False):
    """Water about her: waves of about a metre (Blender's ocean), a line of foam where it laps at the plates, broken water along her side."""
    import bpy
    import numpy as np
    from mathutils.bvhtree import BVHTree
    me = bpy.data.meshes.new("sea")
    ob = bpy.data.objects.new("sea", me)
    scene.collection.objects.link(ob)
    o = ob.modifiers.new("o", "OCEAN")
    size, N = 170, 16
    o.geometry_mode, o.repeat_x, o.repeat_y, o.spatial_size, o.resolution, o.viewport_resolution = "GENERATE", 1, 1, size, N, N
    o.wave_scale, o.wind_velocity, o.wave_scale_min, o.choppiness, o.random_seed, o.time, o.wave_alignment = .72, 5.6, .03, 1.0, 4, 3.0, .45
    got = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    P = np.empty(3 * len(got.vertices), "f4")
    got.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    m = int(round(math.sqrt(len(P))))
    G = P.reshape(m, m, 3)
    G = G - [G[..., 0].mean(), G[..., 1].mean(), np.median(G[..., 2])]
    V_, F_, n = [], [], 0
    sx, sy = (G[0, -1] - G[0, 0])[:2], (G[-1, 0] - G[0, 0])[:2]
    steps = (1, 1, 2, 2, 4, 4, 8, 8)

    def ring(q):
        return np.unique(np.r_[np.arange(0, m, steps[q]), m - 1])
    for i_ in range(-6, 7):
        for j_ in range(-6, 7):
            k = ring(max(abs(i_), abs(j_)))
            g = G[np.ix_(k, k)] + np.r_[i_ * sx + j_ * sy, 0]
            for edge, i, j in (((0, slice(None)), i_, j_ - 1), ((-1, slice(None)), i_, j_ + 1), ((slice(None), 0), i_ - 1, j_), ((slice(None), -1), i_ + 1, j_)):
                kk = ring(max(abs(i), abs(j)))                                   # a finer tile's edge lies on its coarser neighbour's: no gap
                if len(kk) < len(k):
                    row = g[edge][np.searchsorted(k, kk)]
                    g[edge] = np.stack([np.interp(k, kk, row[:, q]) for q in range(3)], -1)
            c = len(k)
            i, j = np.meshgrid(np.arange(c - 1), np.arange(c - 1), indexing="ij")
            q = n + i * c + j
            V_.append(g.reshape(-1, 3))
            F_.append(np.stack([q, q + 1, q + c + 1, q + c], -1).reshape(-1, 4))
            n += c * c
    P = np.concatenate(V_)                                                       # one water: tiles share their edges, so the shading runs on
    _u, first, same = np.unique(np.round(P / .02).astype("i8"), axis=0, return_index=True, return_inverse=True)
    V_, F_, n = [P[first]], [same.ravel()[np.concatenate(F_)]], len(first)
    far = 30000.0
    V_.append(np.array([(-far, -far, -.9), (far, -far, -.9), (far, far, -.9), (-far, far, -.9)]))
    F_.append(np.array([(n, n + 1, n + 2, n + 3)]))
    P, F_ = np.concatenate(V_).astype("f4"), np.concatenate(F_)
    n = len(P)
    V, T = hull
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
    d = np.full(n, 99.0, "f4")
    lo, hi = V.min(0) - 16, V.max(0) + 16
    for i in np.nonzero((P[:, 0] > lo[0] - 60) & (P[:, 0] < hi[0]) & (P[:, 1] > lo[1]) & (P[:, 1] < hi[1]))[0]:
        got = tree.find_nearest((P[i, 0], P[i, 1], -.2))
        if got[0] is not None:
            d[i] = got[3]
    P[:, 2] *= (1 - .45 * np.exp(-(d / 14) ** 2)) * (.10 if calm else 1.0)
    me = bpy.data.meshes.new("sea")
    me.vertices.add(n)
    me.loops.add(4 * len(F_))
    me.polygons.add(len(F_))
    me.loops.foreach_set("vertex_index", F_.ravel().astype("i4"))
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(F_), 4, "i4"))
    me.vertices.foreach_set("co", P.ravel())
    me.update(calc_edges=True)
    if me.polygons[0].normal.z < 0:
        me.flip_normals()
    me.attributes.new("off", "FLOAT", "POINT").data.foreach_set("value", d)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob.data = me
    m, b = _material("sea")
    pos = b.new("ShaderNodeNewGeometry").outputs["Position"]

    def noise(scale, detail=4.0, rough=.6, vec=None, out=0):
        nd = b.new("ShaderNodeTexNoise")
        b.put(nd.inputs["Vector"], vec if vec is not None else pos)
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
        return nd.outputs[out]
    off = b.attr("GEOMETRY", "off", "Fac")
    head, tail = float(hull[0][:, 0].max()), float(hull[0][:, 0].min())
    swirl = b.v("ADD", pos, b.v("SCALE", b.v("SUBTRACT", noise(.16, 3, .6, out=1), (.5, .5, .5)), scale=6.0))
    ridge = lambda v: b.m("SUBTRACT", 1.0, b.m("ABSOLUTE", b.m("SUBTRACT", b.m("MULTIPLY", v, 2.0), 1.0)))             # noqa: E731
    lace = b.m("MULTIPLY", b.step(ridge(noise(.34, 5, .64, swirl)), .80, .97), b.step(noise(1.6, 5, .7), .36, .60))
    fade = b.m("SUBTRACT", 1.0, b.step(b.m("ADD", off, b.m("MULTIPLY", noise(.09, 3, .6), 7.0)), 3.5, 13.0))
    close = b.m("SUBTRACT", 1.0, b.step(b.m("ADD", off, b.m("MULTIPLY", noise(.33, 5, .7), 3.4)), 1.3, 2.9))
    f = b.m("MULTIPLY", b.m("MAXIMUM", b.m("MULTIPLY", close, b.step(noise(2.2, 6, .75), .40, .58)), b.m("MULTIPLY", b.m("MULTIPLY", lace, fade), .50)), b.m("MULTIPLY", foam * (.25 if calm else 1), b.m("ADD", .16, b.m("MULTIPLY", b.m("ADD", b.step(b.split(pos)[0], head - 26, head - 4), b.m("SUBTRACT", 1.0, b.step(b.split(pos)[0], tail - 6, tail + 10))), .84))), clamp=True)       # she makes hardly any way: foam at bow and stern, a thin line between
    crest = ridge(noise(1.0, 5, .62, b.v("ADD", b.v("MULTIPLY", pos, (.62, .36, 1.0)), b.v("SCALE", noise(.25, 2, .5, out=1), scale=1.1))))
    rip = ridge(noise(1.0, 4, .62, b.v("MULTIPLY", pos, (2.6, 1.5, 1.0))))
    small = b.m("ADD", b.m("MULTIPLY", b.m("POWER", crest, 2.2), .24), b.m("ADD", b.m("MULTIPLY", b.m("POWER", rip, 1.8), .055), b.m("MULTIPLY", noise(8.0, 3, .6), .012)))
    bp = b.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 1.0, 1.0
    b.put(bp.inputs["Height"], b.m("ADD", small, b.m("MULTIPLY", b.m("MULTIPLY", f, noise(4.0, 5, .75)), .25)))
    p, col = b.new("ShaderNodeBsdfPrincipled"), b.new("ShaderNodeMix", data_type="RGBA")
    b.put(col.inputs[0], f)
    b.put(col.inputs[6], (.030, .040, .026) if calm else (.006, .030, .040))
    b.put(col.inputs[7], (.70, .74, .74))
    b.put(p.inputs["Base Color"], col.outputs[2])
    b.put(p.inputs["Roughness"], b.m("ADD", .06, b.m("MULTIPLY", f, .75)))
    p.inputs["IOR"].default_value = 1.333
    b.put(p.inputs["Specular IOR Level"], b.m("SUBTRACT", .5, b.m("MULTIPLY", b.step(b.new("ShaderNodeCameraData").outputs["View Distance"], 250.0, 2500.0), .28)))        # (far away one looks at the waves' near sides)
    b.put(p.inputs["Normal"], bp.outputs[0])
    dull, mix = b.new("ShaderNodeBsdfDiffuse"), b.new("ShaderNodeMixShader")
    dull.inputs[0].default_value = (.030, .070, .098, 1)
    b.put(mix.inputs[0], b.m("MULTIPLY", b.step(b.new("ShaderNodeCameraData").outputs["View Distance"], 350.0, 2200.0), .80))
    b.nt.links.new(p.outputs[0], mix.inputs[1])
    b.nt.links.new(dull.outputs[0], mix.inputs[2])
    b.nt.links.new(mix.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    me.materials.append(m)
    return ob


def bank(scene, s):
    """The river's other side: stones, grass, a line of trees far enough to be only shapes."""
    import random
    r, out, P = random.Random(5), [], []
    from fresing_render.core.vehicles import kit
    for sd, y in ((-1, s.width / 2 + 95), (1, 235.0)):
        for n, a, b, h, c in (("stones", 0, 6, .7, (.16, .155, .14)), ("grass", 5, 60, 1.6, (.085, .125, .035)), ("field", 50, 1500, 3.2, (.10, .135, .045))):
            out.append(slab(scene, n, (-3000, 3000, *sorted((sd * (y + a), sd * (y + b))), -3, h), c))
        for k in range(330):
            x, h = -2000 + 12 * k + r.uniform(-4, 4), r.uniform(7, 15)
            if r.random() < .8:                                                 # (a crown of a few round heaps)
                for q, (g, t) in enumerate(((1.0, .0), (.66, .3), (.6, -.34))):
                    P.append(kit.revolve("TREE", "deck", [(0, .1 * h), (.20 * h * g, .20 * h), (.30 * h * g, .45 * h), (.24 * h * g, .74 * h * g), (0, .95 * h * g)], 8, "z", 60).moved(t=(x + t * h, sd * (y + 68 + r.uniform(0, 30)), 3.0)))
    drawn(scene, P, "trees", (.035, .060, .020))
    return [*(o for o in out if o is not None), scene.objects["trees"]]


def sky(scene, look, sun_turn):
    """The world by look; the sun stands beside the camera (``sun_turn`` = radians from +x)."""
    import bpy
    w = scene.world or bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    s, bg, o = nt.nodes.new("ShaderNodeTexSky"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
    s.sky_type = "MULTIPLE_SCATTERING"
    s.sun_elevation = math.radians({"dusk": .6, "grey": 42}.get(look, 34))
    s.sun_rotation = math.pi / 2 - sun_turn
    s.sun_size, s.air_density, s.aerosol_density = math.radians(1.6 if look != "dusk" else 1.0), 1.0, .35 if look != "dusk" else 2.0
    s.sun_intensity = .55 if look == "grey" else 1.0 if look != "dusk" else 1.0
    bg.inputs[1].default_value = {"dusk": .30, "grey": .17}.get(look, .145)
    last = s.outputs[0]
    if look not in ("dusk", "grey"):                                             # high cloud: a softer, paler sky
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        tc, sc, no, ra = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
        sc.inputs["Scale"].default_value = (1.0, 1.0, 3.6)
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Roughness"].default_value = 2.1, 12, .60
        ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value, ra.inputs["To Max"].default_value = .47, .70, .72
        nt.links.new(tc.outputs["Generated"], sc.inputs[0])
        nt.links.new(sc.outputs[0], no.inputs["Vector"])
        nt.links.new(no.outputs[0], ra.inputs[0])
        nt.links.new(ra.outputs[0], mix.inputs[0])
        nt.links.new(last, mix.inputs[6])
        mix.inputs[7].default_value = (6.0, 6.4, 7.0, 1)
        last = mix.outputs[2]
    if look == "grey":
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = .2
        nt.links.new(last, hs.inputs["Color"])
        last = hs.outputs[0]
    nt.links.new(last, bg.inputs[0])
    nt.links.new(bg.outputs[0], o.inputs[0])


def greyed(on):
    """Everything of the ship one matt grey (its glass stays glass): shapes and depth, no paint to hide behind."""
    import bpy
    g = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
    g.use_nodes = True
    p = next(n for n in g.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.36, .37, .38, 1), .55
    for me in bpy.data.meshes:
        if "fr_boat_shape" not in me:
            continue
        if on and "was" not in me:
            me["was"] = json.dumps([m.name if m else "" for m in me.materials])
            for i, m in enumerate(me.materials):
                if m and "glass" not in m.name and "clear" not in m.name:
                    me.materials[i] = g
            me.update_tag()                                                      # else the first grey picture may still show a part in its paint
        elif not on and "was" in me:
            for i, n in enumerate(json.loads(me["was"])):
                me.materials[i] = bpy.data.materials.get(n)
            del me["was"]


def look_at(cam, at, aim, lens, roll=0.0):
    from mathutils import Matrix, Vector
    at, aim = Vector(at), Vector(aim)
    cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
    cam.data.lens = lens


def slab(scene, name, box, colour, rough=.85):
    import bpy
    x0, x1, y0, y1, z0, z1 = box
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    m, b = _material(name)
    n = b.new("ShaderNodeTexNoise")
    b.put(n.inputs["Vector"], b.new("ShaderNodeNewGeometry").outputs["Position"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = .5, 8
    c = b.new("ShaderNodeMix", data_type="RGBA")
    b.put(c.inputs[0], n.outputs[0])
    b.put(c.inputs[6], tuple(q * .7 for q in colour))
    b.put(c.inputs[7], tuple(q * 1.25 for q in colour))
    p = b.new("ShaderNodeBsdfPrincipled")
    b.put(p.inputs["Base Color"], c.outputs[2])
    p.inputs["Roughness"].default_value = rough
    b.nt.links.new(p.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def drawn(scene, parts, name, colour, rough=.9):
    """Parts of ``core/vehicles/kit`` as one object."""
    import bpy
    from fresing_render.core.vehicles import kit
    q = kit.join(parts, name)
    me = bpy.data.meshes.new(name)
    me.from_pydata(q.V.tolist(), [], q.T.tolist())
    me.shade_smooth_by_angle(angle=math.radians(40)) if hasattr(me, "shade_smooth_by_angle") else me.shade_smooth()
    m, b = _material(name)
    pr = b.new("ShaderNodeBsdfPrincipled")
    pr.inputs["Base Color"].default_value, pr.inputs["Roughness"].default_value = (*colour, 1), rough
    b.nt.links.new(pr.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def quay(scene, s, lay):
    """A quay at her port side (to starboard, and as high as her ramps are set for, when she has a ramp) with a lorry and a person on it, her lines made fast to it."""
    import bpy
    from fresing_render.blender import props_scale, vehicles
    v = lay.hull_put.v
    sd, QUAY = (-1, v.quay) if hasattr(v, "quay") else (1, 1.9 if lay.hull_module.id == "river" else min(globals()["QUAY"], max(1.6, lay.areas["main"].z + .4)))
    y = (lay.beam if sd < 0 else s.width) / 2 + 3.0

    def slab(sc, name, box, colour):
        globals()["slab"](sc, name, box if sd > 0 else (box[0], box[1], -box[3], -box[2], *box[4:]), colour)
    was = set(bpy.data.objects)
    slab(scene, "quay", (s.stern - 200, s.bow + 300, y, y + 300, -14, QUAY), (.30, .295, .28))
    slab(scene, "kerb", (s.stern - 200, s.bow + 300, y, y + .4, QUAY, QUAY + .3), (.62, .42, .05))
    for x in range(int(s.stern), int(s.bow + 60), 15):
        slab(scene, "fender", (x, x + .8, y - 2.2, y, -2.5, QUAY - .2), (.012, .012, .013))
    posts = []
    for k, x in enumerate(range(int(s.stern - 30), int(s.bow + 90), 12)):        # joints between the slabs, bollards
        slab(scene, "joint", (x, x + .05, y + .4, y + 200, QUAY, QUAY + .004), (.05, .05, .05))
        if k % 2:
            posts.append(x + 6)
    for q in (6.4, 12.8, 30.0):
        slab(scene, "joint", (s.stern - 200, s.bow + 300, y + q, y + q + .05, QUAY, QUAY + .004), (.05, .05, .05))
    from fresing_render.core.boats import mooring, ship_frame as FR
    from fresing_render.core.vehicles import kit
    drawn(scene, [kit.revolve("BOLLARD", "black", [(0, 0), (.42, 0), (.42, .06), (.25, .10), (.21, .42), (.30, .60), (.33, .72), (.24, .82), (0, .86)], 24, "z", 40).moved(t=(x, sd * (y + 1.15), QUAY)) for x in posts], "bollard", (.02, .02, .02), .6)
    with kit.at_level("near"):
        ship = FR.joined(lay, "near")
    lines = mooring.lines(lay, ship, (y + 1.15, QUAY + .40), posts, sd)
    drawn(scene, mooring.parts(lines), "rope", (.42, .40, .33))
    from fresing_render.core import props_detail, vehicles as VC
    vehicles.add(scene, VC.new("truck"), (lay.form.bow - 26, sd * (y + 7), QUAY), 0.0)
    me = props_scale.make_mesh("PERSON", "person", dict(props_detail.PERSON_DEFAULTS), scene=scene)
    who = bpy.data.objects.new("person", me)
    scene.collection.objects.link(who)
    props_scale.ensure_modifier(who, scene)
    who.location, who.rotation_euler = (lay.form.bow - 5, sd * (y + 5.2), QUAY), (0, 0, math.radians(200))
    return [o for o in bpy.data.objects if o not in was]


def render(a):
    import bpy
    import numpy as np
    from fresing_render.blender import boats as B
    from fresing_render.core import boats as C
    from fresing_render.core.boats import ship_frame as FR
    scene = bpy.context.scene
    import glob
    import hashlib
    code = b"".join(open(p, "rb").read() for p in sorted(glob.glob(os.path.join(ROOT, "fresing_render/core/boats/**/*.py"), recursive=True)))
    B.FOLDER[0] = os.path.join(a.shapes, hashlib.sha1(code).hexdigest()[:12]) if a.shapes else ""      # (shapes are kept by their version: while drawing one, by its code)
    os.makedirs(a.out, exist_ok=True)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.sensor_width, cam.data.clip_end = SENSOR, 40000
    scene.collection.objects.link(cam)
    scene.camera = cam
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising, c.transparent_max_bounces, c.max_bounces = "CYCLES", a.samples, True, 24, 6
    c.sample_clamp_indirect = 6
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.width, round(a.width * a.shape), round(100 * a.size)
    r.image_settings.file_format, r.image_settings.quality = "JPEG", a.quality
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    d = C.design(a.design)
    base = C.change(C.new(d.kind, design=a.design), paint={"scheme": a.scheme or d.scheme}, dirt=a.dirt, **({"name": a.boat} if a.boat else {}))
    base = C.change(base, **json.loads(a.set))
    lay = FR.FRAME.layout(base)
    if lay.clashes:
        raise SystemExit(str(lay.clashes))
    s = lay.size()
    todo = (cutter_shots if lay.hull_module.id == "pontoon" else car_shots if hasattr(lay.hull_put.v, "side_ramp") else sand_shots if lay.hull_put.module.id == "dredger" else inland_shots if lay.hull_module.id == "river" else cargo_shots if lay.hull_module.id == "cargo" else shots)(s, lay)
    if a.cam:
        q = json.loads(a.cam)
        q = {a.name or "fit": q} if "at" in q else q                   # one camera, or several by name: {"left": {"at": …, "aim": …, "lens": …, "look": "dusk"}, …}
        todo.update({n: (c["at"], c["aim"], c["lens"], c.get("look") or a.look or "day", c.get("roll", 0)) for n, c in q.items()})
    names = list(q) if a.cam else list(todo) if a.shots == "all" else a.shots.split(",")
    names.sort(key=lambda n: todo[n][3])
    water = floor = kade = root = None
    shore = []
    lit = None
    for n in names:
        t = time.time()
        at, aim, lens, look, *roll = todo[n]
        look = a.look if a.look and not a.cam else look
        scene["fr_wx_sun_el"] = -4.0 if look == "dusk" else 40.0                      # (what the lamps go by)
        if root is None or lit != (look == "dusk"):
            if root:
                B.remove(scene, root)
            lit = look == "dusk"
            root = B.add(scene, {**base, "state": "UNDER_WAY" if lit else "AUTO"}, (0, 0, 0), level=a.level, lights=lit)
            m = lay.hull_put.v
            f = FR.form(m)
            G = f.solid((30, 80)).to_mesh64()
            hull = (np.asarray(G.vert_properties)[:, :3], np.asarray(G.tri_verts))
        greyed(look == "grey")
        if look in ("day", "dusk", "quay") and water is None:
            water = sea(scene, hull, calm=lay.hull_module.id == "river")
            if lay.hull_module.id == "river":
                shore = bank(scene, s)
        if look in ("dry", "grey") and floor is None:
            floor = slab(scene, "floor", (-3000, 3000, -3000, 3000, -s.deep - 1, -s.deep - .02), (.36, .36, .35))
        if look == "quay" and kade is None:
            kade = quay(scene, s, lay)
        for o, on in ((water, look in ("day", "dusk", "quay")), (floor, look in ("dry", "grey")), *((o, look in ("day", "dusk", "quay")) for o in shore), *((o, look == "quay") for o in kade or ())):
            if o is not None:
                o.hide_render = not on
        turn = math.atan2(at[1] - aim[1], at[0] - aim[0])
        sky(scene, look, turn + (math.radians(a.sun) if look != "dusk" else math.radians(150)))
        scene.view_settings.exposure = {"dusk": 1.0, "grey": -1.25}.get(look, -.55) + a.exposure
        look_at(cam, at, aim, lens, *roll)
        r.filepath = os.path.join(a.out, f"{a.name or n}.jpg" if len(names) == 1 and a.name else f"{n}{a.suffix}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"{n}: {time.time() - t:.0f} s", flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n, d in (("design", "heavy_transport"), ("out", None), ("shots", "bow"), ("level", "close"), ("scheme", ""), ("boat", ""), ("set", "{}"), ("cam", ""), ("look", ""), ("name", ""), ("suffix", ""), ("shapes", "")):
        p.add_argument("--" + n, default=d, required=d is None)
    for n, d in (("dirt", .35), ("shape", .5625), ("size", 1.0), ("sun", -42.0), ("exposure", 0.0)):
        p.add_argument("--" + n, type=float, default=d)
    for n, d in (("width", 1400), ("samples", 32), ("quality", 88)):
        p.add_argument("--" + n, type=int, default=d)
    a = p.parse_args(argv)
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    try:
        render(a)
    finally:
        fresing_render.unregister()
    return 0


if __name__ == "__main__":
    sys.exit(main())
