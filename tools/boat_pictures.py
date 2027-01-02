"""Pictures of one boat for its page (task 0892b): afloat with foam at the hull by day and at dusk, out of the water, in grey – and through a
camera fitted to a photo, for the comparison ``tasks/0892/BOAT-WAY.md`` describes.

    ~/venv/bin/python tools/boat_pictures.py --design ctv_long_foredeck_2 --out <folder> --shots bow,side,stern,above --width 1400
    … --shots all | --level near | --set '{"length": 28}' | --load work_container | --scheme SKY_BLUE | --samples 48
    … --shots fit --cam '{"at": [40, 20, 3], "aim": [0, 0, 2], "lens": 60, "roll": 0}' --name fit_bow

A shot = (place, aim, lens in mm, look): ``SHOTS`` by the boat's own sizes. Water, foam and sky are this tool's own, not the app's sea.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

SENSOR = 36.0
LOOKS = ("day", "dusk", "dry", "grey")


def shots(s, shape=.625, design=None):
    """{name: (at, aim, lens, look, {set-up})} for a boat of size ``s``."""
    L, b, a = s.length, s.bow, s.stern
    m = (a + b) / 2
    tall = max(1.0, (s.height + 1.2) / (.80 * shape * L))                                       # a short boat with a tall mast: further off, and aimed higher
    out = {
        "bow": ((b + L * .62, L * .80, 3.4), (m + 1.2, 0, 2.6), 46, "day", {}),
        "side": ((m, L * 1.95, 4.2), (m, 0, 3.1), 62, "day", {}),
        "stern": ((a - L * .58, L * .72, 4.6), (m - 1.0, 0, 2.7), 46, "day", {}),
        "above": ((b + L * .34, -L * .62, L * .78), (m + .4, 0, 1.4), 46, "day", {}),
        "dusk": ((b + L * .55, -L * .78, 3.0), (m + .8, 0, 2.9), 44, "dusk", {}),
        "dusk_stern": ((a - L * .50, -L * .62, 4.0), (m - 1.0, 0, 3.0), 44, "dusk", {}),
        "wheelhouse": ((b - 4.2, 7.0, 6.3), (b - 18.2, 0, 5.5), 42, "day", {}),
        "bowfender": ((b + 6.2, 5.6, 4.6), (b - .9, 1.0, 3.0), 38, "day", {}),
        "crane": ((b - 13.6, -4.4, 4.3), (b - 7.9, 2.9, 3.9), 34, "day", {}),
        "crane_work": ((b - 1.0, -13.5, 6.2), (b - 7.4, 2.5, 4.3), 36, "day", {"lift": True}),
        "deck": ((b - 1.4, -2.9, 6.1), (b - 14.5, .7, 3.2), 26, "day", {}),
        "aft": ((a - 7.5, 3.0, 4.9), (a + 5.0, -.3, 3.3), 34, "day", {}),
        "dry_bow": ((b + L * .55, L * .72, .9), (m + 1.4, 0, 1.5), 44, "dry", {}),
        "dry_stern": ((a - L * .42, L * .46, .4), (a + 7.0, 0, 1.2), 40, "dry", {}),
        "grey": ((b + L * .62, L * .80, 3.4), (m + 1.2, 0, 1.9), 44, "grey", {}),
        "grey_house": ((b - 4.2, 7.0, 6.3), (b - 18.2, 0, 5.2), 42, "grey", {}),
        "grey_deck": ((b - 1.4, -2.9, 6.1), (b - 14.5, .7, 3.2), 26, "grey", {}),
    }
    if tall > 1:
        for n in ("bow", "side", "stern", "dusk", "dusk_stern", "grey"):
            at, aim, *rest = out[n]
            up = max(aim[2], s.height * .5 - .7)
            out[n] = (tuple(q + (p - q) * tall for p, q in zip(at[:2], aim[:2])) + (at[2] + (tall - 1) * 3,), (*aim[:2], up), *rest)
    out.update(OWN.get(design, lambda *q: {})(a, b, L))
    return out


#: Close-ups of a boat whose house and deck stand elsewhere: design -> f(stern, bow, length) -> shots that take the place of those above
OWN = {"work_boat_2": lambda a, b, L: {
    "wheelhouse": ((b - .2, 9.6, 5.6), (b - 6.0, 0, 3.6), 40, "day", {}),
    "bowfender": ((b + 6.0, 5.2, 3.6), (b - 1.2, .5, 1.3), 38, "day", {}),
    "crane": ((a + 1.4, 3.2, 4.0), (a + 7.4, -1.2, 2.2), 32, "day", {}),
    "crane_work": ((a - 9.5, 1.0, 5.2), (a + 6.0, -1.9, 2.9), 36, "day", {"lift": True}),
    "deck": ((a + 7.6, 1.6, 6.6), (a + 1.6, -.2, .8), 24, "day", {}),
    "aft": ((a - 7.0, 4.6, 4.2), (a + 5.0, -.2, 1.5), 36, "day", {}),
    "foredeck": ((b + 1.6, -3.6, 5.4), (b - 3.4, .2, 1.5), 30, "day", {}),
    "roof": ((a + 3.2, 6.4, 7.6), (a + 10.2, 0, 4.7), 40, "day", {}),
    "grey_house": ((b - .2, 9.6, 5.6), (b - 6.0, 0, 3.6), 40, "grey", {}),
    "grey_deck": ((a + 7.6, 1.6, 6.6), (a + 1.6, -.2, .8), 24, "grey", {}),
}}


def _offshore(tall, house, fore, craft=None):
    """Pictures of a ship of 40 to 100 m (task 0892e): ``tall`` = to her bridge roof over the water, ``house`` / ``fore`` = the middle of her house and of her fore deck as shares of her length,
    ``craft`` = where her rescue craft are."""
    def pictures(a, b, L):
        m, h, f, t = (a + b) / 2, a + house * L, a + fore * L, tall
        return {
            "bow": ((b + L * .60, L * .82, 6.0), (m + .02 * L, 0, t * .40), 44, "day", {}),
            "side": ((m, L * 1.50, 7.0), (m, 0, t * .42), 48, "day", {}),
            "stern": ((a - L * .56, L * .74, t * .80), (m - .02 * L, 0, t * .34), 45, "day", {}),
            "above": ((a - L * .30, -L * .58, L * .62), (m, 0, 2.0), 45, "day", {}),
            "dusk": ((b + L * .55, -L * .80, 5.0), (m, 0, t * .42), 43, "dusk", {}),
            "bridge": ((h + 24, 22, t + 5.0), (h - 1, 0, t - 1.0), 44, "day", {}),
            "house_aft": ((h - 34, 13, t * .85), (h - 4, 0, t * .48), 36, "day", {}),
            "deck": ((h - 9.0, -11.0, t + 3.0), (h - 27, 0, 1.5), 28, "day", {}),
            "craft": ((h - 16, 29, t * .75), (h - 7, 5, t * .30), 36, "day", {}) if craft is None else ((a + craft * L - 13, 17, t * 1.05), (a + craft * L - 1, 1, t * .42), 36, "day", {}),
            "aft": ((a - 13, 12, t * .62), (a + 8, 0, 2.0), 32, "day", {}),
            "foredeck": ((f + 13, 15, t + 1.0), (f, 0, t * .48), 34, "day", {}),
            "grey": ((b + L * .60, L * .82, 6.0), (m + .02 * L, 0, t * .38), 44, "grey", {}),
            "grey_stern": ((a - L * .56, L * .74, t * .80), (m - .02 * L, 0, t * .34), 45, "grey", {}),
        }
    return pictures


OWN.update({n: _offshore(*q) for n, q in {"supply_ship": (15.5, .77, .93), "supply_ship_back": (16.0, .74, .84), "supply_ship_flared": (13.0, .66, .88), "anchor_handler": (15.5, .70, .90), "standby_ship": (9.8, .24, .84, .50)}.items()})
OWN.update({
"coaster_low": lambda a, b, L: {
  "side": (((a + b) / 2, L * 1.45, 7.0), ((a + b) / 2, 0, 4.0), 47, "day", {}),
  "above": ((a - L * .30, -L * .52, L * .52), ((a + b) / 2 - .07 * L, 0, 1.0), 38, "day", {}),
  "bow": ((b + L * .42, L * .52, 8.0), ((a + b) / 2 + .05 * L, 0, 3.6), 40, "day", {}),
  "house": ((a + 27, 17, 8.5), (a + 10.5, 0, 4.2), 38, "day", {}),
  "poop": ((a - 9, 9, 9.0), (a + 8, -.3, 3.6), 32, "day", {}),
  "hatches": ((b - 26, 14, 11.5), (b - 44, 0, 2.6), 34, "day", {}),
  "foredeck": ((b - 17, -8.0, 9.0), (b - 5.5, 0, 3.6), 30, "day", {}),
  "bow_near": ((b + 12, 15, 3.4), (b - 7, 0, 2.6), 40, "day", {}),
},
"coaster_box": lambda a, b, L: {
  "side": (((a + b) / 2, L * 1.45, 7.0), ((a + b) / 2, 0, 4.0), 47, "day", {}),
  "above": ((a - L * .30, -L * .52, L * .52), ((a + b) / 2 - .07 * L, 0, 1.0), 38, "day", {}),
  "bow": ((b + L * .42, L * .52, 8.0), ((a + b) / 2 + .05 * L, 0, 3.6), 40, "day", {}),
  "house": ((a + 30, 20, 9.5), (a + 9.5, 0, 7.0), 36, "day", {}),
  "poop": ((a - 11, 10, 11.0), (a + 8, -.3, 5.6), 32, "day", {}),
  "hatches": ((b - 26, 15, 13.0), (b - 44, 0, 2.8), 34, "day", {}),
  "foredeck": ((b - 19, -8.5, 10.0), (b - 5.5, 0, 4.0), 30, "day", {}),
  "bow_near": ((b + 12, 16, 3.6), (b - 7, 0, 3.4), 38, "day", {}),
},
"coaster_wide": lambda a, b, L: {
  "side": (((a + b) / 2, L * 1.45, 7.0), ((a + b) / 2, 0, 4.0), 47, "day", {}),
  "above": ((a - L * .30, -L * .52, L * .52), ((a + b) / 2 - .07 * L, 0, 1.0), 38, "day", {}),
  "bow": ((b + L * .42, L * .52, 8.0), ((a + b) / 2 + .05 * L, 0, 3.6), 40, "day", {}),
  "house": ((a + 30, 21, 11.0), (a + 8.5, 0, 7.4), 36, "day", {}),
  "poop": ((a - 13, 11, 13.0), (a + 8, 0, 6.4), 32, "day", {}),
  "hatches": ((b - 25, 17, 15.0), (b - 43, 0, 3.4), 34, "day", {}),
  "foredeck": ((b - 19, -10, 12.0), (b - 6, 0, 4.8), 30, "day", {}),
  "bow_near": ((b + 13, 18, 4.2), (b - 8, 0, 3.6), 38, "day", {}),
}
})
OWN["flat_barge"] = lambda a, b, L: {"bow": ((b + L * .78, L * 1.02, 5.0), ((a + b) / 2 + .07 * L, 0, 1.6), 46, "day", {}), "stern": ((a - L * .78, L * 1.02, 5.6), ((a + b) / 2 - .07 * L, 0, 1.4), 46, "day", {}), "above": ((b + L * .40, -L * .74, L * .92), ((a + b) / 2, 0, 1.0), 46, "day", {}), "load": ((14, -20, 9), (2, -1, 2), 34, "day", {})}
OWN["jackup_barge"] = lambda a, b, L: {"work": ((-70, -62, 20), (0, 0, 8), 32, "day", {}), "deck": ((-34, -20, 14), (-6, -2, 4.5), 36, "day", {})}
OWN["jackup_ship"] = lambda a, b, L: {"work": ((-95, -88, 20), (0, 0, 14), 30, "day", {}), "deck": ((-46, 40, 30), (-6, -2, 6), 34, "day", {})}
def around(high, middle=None):
    """The same views for a boat of another shape (task 0892f): ``high`` = how high over the water what one looks at reaches, ``middle`` = where the eye goes (its height)."""
    def of(a, b, L):
        m, z = (a + b) / 2, high * .42 if middle is None else middle
        R = max(L, high * 2.3)                                                                        # a tall mast asks for more room
        k = max(.6, min(1.0, L / 14))
        zn = min(z, L * .12 + .6)                                                                      # close by one looks at her deck, not at her mast
        return {
            "bow": ((b + R * .62, R * .80, 1.0 + 2.4 * k), (m, 0, z), 46, "day", {}), "side": ((m, R * 1.95, 1.2 + 2.6 * k), (m, 0, z), 62, "day", {}), "stern": ((a - R * .58, R * .72, 1.4 + 3.2 * k), (m, 0, z), 46, "day", {}),
            "above": ((b + R * .34, -R * .62, R * .78), (m, 0, z * .4), 46, "day", {}), "dusk": ((b + R * .55, -R * .78, .9 + 2.0 * k), (m, 0, z), 44, "dusk", {}), "dusk_stern": ((a - R * .50, -R * .62, 1.2 + 2.6 * k), (m, 0, z), 44, "dusk", {}),
            "near_bow": ((b + L * .28, L * .42, min(1.0 + 2.6 * k, zn + .26 * L + .3)), (m + L * .12, 0, zn), 38, "day", {}), "near_stern": ((a - L * .30, -L * .44, min(1.4 + 3.0 * k, zn + .34 * L + .35)), (m - L * .14, 0, zn), 38, "day", {}), "down": ((m - L * .30, L * .34, zn + L * .42), (m, 0, zn * .5), 34, "day", {}),
            "dry_bow": ((b + L * .55, L * .72, .5 * k), (m, 0, zn * .5), 44, "dry", {}), "dry_stern": ((a - L * .42, L * .46, .3), (a + L * .3, 0, zn * .4), 40, "dry", {}), "grey": ((b + R * .62, R * .80, 1.0 + 2.4 * k), (m, 0, z), 44, "grey", {}),
            "grey_near": ((a - L * .30, -L * .44, min(1.4 + 3.0 * k, zn + .34 * L + .35)), (m - L * .14, 0, zn), 38, "grey", {})}
    return of


OWN.update(beam_trawler=around(12.5, 4.6), fishing_cutter=around(11.5, 3.4), motor_yacht=around(4.8, 1.9), sailing_yacht=around(19.9, 9.0), harbour_launch=around(2.9, 1.1), tour_boat=around(2.9, 1.0), houseboat=around(4.0, 1.6), river_ferry=around(8.5, 2.2),
           fire_boat=around(11, 3.6), sloop=around(1.6, .7), open_boat=around(1.6, .8), rowing_boat=around(1.0, .45), sailing_dinghy=around(5.9, 2.6), kayak=around(.9, .4), canoe=around(.9, .4), paddle_board=around(1.8, .8), jet_craft=around(1.5, .6))


def at_work(d, sp):
    """Her cranes at work and the people on deck clear of the hook, as far as she has such choices."""
    from fresing_render.core import boats as C
    if d.frame is None:
        return {**sp, "at_work": True}
    choice = lambda n: next((f for f in C.fields(sp) if f.id == n), None)                              # noqa: E731
    has = lambda e: any(f.id == "rest" and "work" in [o.id for o in f.options] for f in choice("cranes").option(e[0]).fields)         # noqa: E731
    got = [[*e, {}][:2] if isinstance(e, (list, tuple)) else [e, {}] for e in C.listed(sp, "cranes")]
    sp = C.change(sp, cranes=[[e[0], {**e[1], "rest": "work"}] if has(e) else e for e in got])
    f = choice("hull_people")
    return C.change(sp, hull_people="lift") if f is not None and "lift" in [o.id for o in f.options] else sp


def indoors(d, sp):
    """[(x, y, z, watt)]: lamps under her ceilings, from ``INDOORS`` of her house's file."""
    if d.frame is None:
        return getattr(sys.modules[d.make.__module__], "INDOORS", lambda sp: [])(sp)
    h = d.frame.layout(sp).home
    if h is None:
        return []
    own = [m for k, m in list(sys.modules.items()) if ".ship_parts." in k and hasattr(m, "INDOORS")                                                       # (the file that names her house)
           and any(q is h.module for q in (*getattr(m, "MODULES", ()), getattr(m, "MODULE", None)))]
    of = getattr(own[0] if own else sys.modules[h.module.make.__module__], "INDOORS", None)
    return [(x + h.at[0], y + h.at[1], z + h.at[2], w) for x, y, z, w in of(h.v)] if of else []


# --------------------------------------------------------------------------------------------- the sea
def sea(scene, hull, wind=5.0, foam=1.0, speed=0.0):
    """Water about her: waves of a few decimetres (Blender's ocean), foam and wet streaks where they lap at the hull."""
    import bpy
    import numpy as np
    me = bpy.data.meshes.new("sea")
    ob = bpy.data.objects.new("sea", me)
    scene.collection.objects.link(ob)
    o = ob.modifiers.new("o", "OCEAN")
    size, N = 60, 17
    o.geometry_mode, o.repeat_x, o.repeat_y, o.spatial_size, o.resolution, o.viewport_resolution = "GENERATE", 1, 1, size, N, N
    o.wave_scale, o.wind_velocity, o.wave_scale_min, o.choppiness, o.random_seed, o.time, o.wave_alignment = .30, wind, .02, 1.0, 7, 3.0, .35
    o.use_normals = False
    got = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    P = np.empty(3 * len(got.vertices), "f4")
    got.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    m = int(round(math.sqrt(len(P))))
    G = P.reshape(m, m, 3)                                                             # one tile, points in rows, that repeats
    G = G - [G[..., 0].mean(), G[..., 1].mean(), np.median(G[..., 2])]
    V_, F_, n = [], [], 0
    for a_ in range(-14, 15):
        for b_ in range(-14, 15):
            step = (1, 1, 1, 2, 4, 8, 8, 8)[min(max(abs(a_), abs(b_)), 7)]                  # (a ship of 100 m is looked at from 170 m: no seam before that)
            k = np.unique(np.r_[np.arange(0, m, step), m - 1])
            g = G[np.ix_(k, k)] + [0, 0, -.006 * (step - 1)]
            sx, sy = (G[0, -1] - G[0, 0])[:2], (G[-1, 0] - G[0, 0])[:2]
            g = g + np.r_[a_ * sx + b_ * sy, 0] if abs(sx[0]) > abs(sx[1]) else g + np.r_[a_ * sy + b_ * sx, 0]
            c = len(k)
            i, j = np.meshgrid(np.arange(c - 1), np.arange(c - 1), indexing="ij")
            q = n + i * c + j
            V_.append(g.reshape(-1, 3))
            F_.append(np.stack([q, q + 1, q + c + 1, q + c], -1).reshape(-1, 4))
            n += c * c
            if step > 1:                                                               # a flap under its neighbour: no gap where a coarse tile meets a fine one
                e = np.r_[k * 0 + np.arange(c), np.arange(1, c) * c + c - 1, (c - 1) * c + np.arange(c - 2, -1, -1), np.arange(c - 2, -1, -1) * c]
                w = g.reshape(-1, 3)
                V_.append(w[e] + (w[e] - w.mean(0)) * [.02, .02, 0] - [0, 0, .04])
                r = np.arange(len(e) - 1)
                F_.append(np.stack([n - c * c + e[:-1], n - c * c + e[1:], n + r + 1, n + r], -1))
                n += len(e)
    far = 9000.0
    W = np.concatenate(V_)
    a_, b_, c_, d_ = W[:, 0].min() + 9, W[:, 0].max() - 9, W[:, 1].min() + 9, W[:, 1].max() - 9                # flat water beyond the waves, open under them (a hold is dry)
    V_.append(np.array([(x, y, -.16) for x, y in ((-far, -far), (far, -far), (far, far), (-far, far), (a_, c_), (b_, c_), (b_, d_), (a_, d_))]))
    F_.append(n + np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))
    P, F_ = np.concatenate(V_).astype("f4"), np.concatenate(F_)
    n = len(P)
    near = np.exp(-(np.maximum(np.hypot(P[:, 0] / 2.1, P[:, 1]) - 6, 0) / 16) ** 2)
    P[:, 2] *= 1 - .35 * near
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
    ob.data = me
    # how far each point near her lies from the hull's own waterline
    from mathutils.bvhtree import BVHTree
    V, T = hull
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist())
    d = np.full(n, 99.0, "f4")
    lo, hi = V.min(0) - 3, V.max(0) + 3
    k = np.nonzero((P[:, 0] > lo[0] - 9) & (P[:, 0] < hi[0]) & (P[:, 1] > lo[1]) & (P[:, 1] < hi[1]))[0]
    for i in k:
        got = tree.find_nearest(P[i])
        if got[0] is not None:
            d[i] = got[3]
        side = tree.ray_cast((float(P[i, 0]), 99.0, -.4), (0, -1, 0))[0]
        if side is not None and abs(P[i, 1]) < side[1] - .6:                                  # inside her: no water in an open hold
            P[i, 2] = -60.0
    me.vertices.foreach_set("co", P.ravel())
    me.attributes.new("off", "FLOAT", "POINT").data.foreach_set("value", d)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    from fresing_render.blender.lamps import _N
    m = bpy.data.materials.new("sea")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)

    def noise(scale, detail=4.0, rough=.6, vec=None, out=0):
        nd = b.new("ShaderNodeTexNoise")
        b.put(nd.inputs["Vector"], vec if vec is not None else pos)
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
        return nd.outputs[out]
    pos = b.new("ShaderNodeNewGeometry").outputs["Position"]
    x, y, z = b.split(pos)
    off = b.attr("GEOMETRY", "off", "Fac")
    swirl = b.v("ADD", pos, b.v("SCALE", b.v("SUBTRACT", noise(.7, 3, .6, out=1), (.5, .5, .5)), scale=1.6))
    ridge = lambda v: b.m("SUBTRACT", 1.0, b.m("ABSOLUTE", b.m("SUBTRACT", b.m("MULTIPLY", v, 2.0), 1.0)))             # noqa: E731
    lace = b.m("MULTIPLY", b.step(ridge(noise(1.3, 4, .62, swirl)), .78, .97), b.step(noise(7.0, 4, .7), .36, .60))
    fade = b.m("SUBTRACT", 1.0, b.step(b.m("ADD", off, b.m("MULTIPLY", noise(.35, 3, .6), 2.2)), .9, 3.2))
    close = b.m("SUBTRACT", 1.0, b.step(b.m("ADD", off, b.m("MULTIPLY", noise(1.1, 5, .7), 1.1)), .42, 1.05))
    f = b.m("MULTIPLY", b.m("MAXIMUM", b.m("MULTIPLY", close, b.step(noise(8, 6, .75), .30, .50)), b.m("MULTIPLY", b.m("MULTIPLY", lace, fade), .60)), foam, clamp=True)
    crest = ridge(noise(1.0, 4, .60, b.v("ADD", b.v("MULTIPLY", pos, (2.6, 1.5, 1.0)), b.v("SCALE", noise(.9, 2, .5, out=1), scale=1.1))))      # short waves the wind makes: sharp tops
    rip = ridge(noise(1.0, 3, .62, b.v("MULTIPLY", pos, (9.0, 5.0, 1.0))))
    small = b.m("ADD", b.m("MULTIPLY", b.m("POWER", crest, 2.2), .062), b.m("ADD", b.m("MULTIPLY", b.m("POWER", rip, 1.8), .013), b.m("MULTIPLY", noise(26.0, 3, .6), .004)))
    bp = b.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 1.0, 1.0
    b.put(bp.inputs["Height"], b.m("ADD", small, b.m("MULTIPLY", b.m("MULTIPLY", f, noise(14, 5, .75)), .085)))
    p = b.new("ShaderNodeBsdfPrincipled")
    col = b.new("ShaderNodeMix", data_type="RGBA")
    b.put(col.inputs[0], f)
    b.put(col.inputs[6], (.016, .050, .050))
    b.put(col.inputs[7], (.70, .74, .74))
    b.put(p.inputs["Base Color"], col.outputs[2])
    away = b.step(b.m("SQRT", b.m("ADD", b.m("MULTIPLY", x, x), b.m("MULTIPLY", y, y))), 120.0, 900.0)              # far waves are too small to draw: a rougher, darker mirror stands for them
    b.put(p.inputs["Roughness"], b.m("ADD", b.m("ADD", .05, b.m("MULTIPLY", away, .40)), b.m("MULTIPLY", f, .75), clamp=True))
    p.inputs["IOR"].default_value = 1.333
    b.put(p.inputs["Normal"], bp.outputs[0])
    out = b.new("ShaderNodeOutputMaterial")
    nt.links.new(p.outputs[0], out.inputs[0])
    me.materials.clear()
    me.materials.append(m)
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), "i4"))
    return ob


def sky(scene, look, sun_turn):
    """The world by look; the sun stands over the camera's shoulder (``sun_turn`` = radians from +x)."""
    import bpy
    w = scene.world or bpy.data.worlds.new("sky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    s, bg, o = nt.nodes.new("ShaderNodeTexSky"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeOutputWorld")
    s.sky_type = "MULTIPLE_SCATTERING"
    s.sun_elevation = math.radians({"day": 33, "dusk": .6}.get(look, 42))
    s.sun_rotation = math.pi / 2 - sun_turn                                       # (0 = +y, clockwise)
    s.sun_size, s.air_density, s.aerosol_density = math.radians(2.2 if look != "dusk" else 1.0), 1.0, .7 if look != "dusk" else 2.0
    s.sun_intensity = .75 if look == "day" else .55 if look == "grey" else 1.0
    bg.inputs[1].default_value = {"day": .155, "dusk": .30, "dry": .15, "grey": .17}[look]
    last = s.outputs[0]
    if look in ("day", "dry"):                                                 # thin high cloud: a softer, paler sky
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        tc, sc, no, ra = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
        sc.inputs["Scale"].default_value = (1.0, 1.0, 3.6)
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Roughness"].default_value = 2.1, 12, .60
        ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value, ra.inputs["To Max"].default_value = .47, .66, .86
        nt.links.new(tc.outputs["Generated"], sc.inputs[0])
        nt.links.new(sc.outputs[0], no.inputs["Vector"])
        nt.links.new(no.outputs[0], ra.inputs[0])
        nt.links.new(ra.outputs[0], mix.inputs[0])
        nt.links.new(last, mix.inputs[6])
        mix.inputs[7].default_value = (6.0, 6.4, 7.0, 1)
        last = mix.outputs[2]
    if look == "grey":
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = .22
        nt.links.new(last, hs.inputs["Color"])
        last = hs.outputs[0]
    nt.links.new(last, bg.inputs[0])
    nt.links.new(bg.outputs[0], o.inputs[0])


def greyed(root, on):
    """Everything one matt grey (its glass stays glass): shapes and depth, no paint to hide behind."""
    import bpy
    g = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
    if not g.use_nodes or "done" not in g:
        g.use_nodes = True
        p = next(n for n in g.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.36, .37, .38, 1), .55
        g["done"] = 1
    for o in root.children_recursive:
        if "glow" in o.name or "beam" in o.name:
            o.hide_render = on
        elif o.type == "MESH":
            for s in o.material_slots:
                if s.material and "glass" not in s.material.name:
                    s.link = "OBJECT"
                    s.material = g if on else None
                    if not on:
                        s.link = "DATA"


def look_at(cam, at, aim, lens, roll=0.0):
    from mathutils import Matrix, Vector
    at, aim = Vector(at), Vector(aim)
    cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")
    cam.data.lens = lens


def render(a):
    import bpy
    import numpy as np
    from fresing_render.blender import boats as B
    from fresing_render.core import boats as C
    from fresing_render.core.boats import bake
    B.FOLDER[0] = ""                                                                   # drawn anew every time: the code may have changed since
    scene = bpy.context.scene
    os.makedirs(a.out, exist_ok=True)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.sensor_width, cam.data.clip_end = SENSOR, 3000
    scene.collection.objects.link(cam)
    scene.camera = cam
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising, c.transparent_max_bounces, c.max_bounces = "CYCLES", a.samples, True, 24, 8
    c.sample_clamp_indirect = 6
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.width, round(a.width * a.shape), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", a.quality
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    d = C.design(a.design)
    base = C.change(C.new(d.kind, design=a.design, **({"load": a.load} if a.load else {})), paint={"scheme": a.scheme or d.scheme}, dirt=a.dirt, **({"name": a.boat} if a.boat else {}))
    if getattr(d, "frame", None):                                                      # put together from parts (0890a): what does not fit is refused in a sentence
        base = C.change(base, **json.loads(a.set))
    else:
        base.update(json.loads(a.set))
    s = d.size(base)
    todo = shots(s, a.shape, a.design)
    if a.cam:
        q = json.loads(a.cam)
        todo["fit"] = (q["at"], q["aim"], q["lens"], a.look, {}, q.get("roll", 0))
    names = [n for n in todo if n != "fit"] if a.shots == "all" else a.shots.split(",")
    names.sort(key=lambda n: (json.dumps(todo[n][4]), todo[n][3]))
    water = floor = root = None
    was = None
    for n in names:
        t = time.time()
        at, aim, lens, look, more, *roll = todo[n]
        if a.look and n != "fit":
            look = a.look
        scene["fr_wx_sun_el"] = -4.0 if look == "dusk" else 40.0                      # (what the lamps go by)
        sp = {**(at_work(d, base) if more.get("lift") else base), "state": "UNDER_WAY" if look == "dusk" else base["state"]}
        if json.dumps([sp, look == "dusk"], sort_keys=True) != was:
            if root:
                B.remove(scene, root)
            root = B.add(scene, sp, (0, 0, 0), level=a.level, lights=look == "dusk")
            was = json.dumps([sp, look == "dusk"], sort_keys=True)
            m = bake.model(sp, "near")
            hull = (np.asarray(m.hull[0]), np.asarray(m.hull[1]))
            if look == "dusk":
                for (x, y, z, w) in indoors(d, sp):
                    q = bpy.data.objects.new("indoor", bpy.data.lights.new("indoor", "POINT"))
                    q.data.energy, q.data.color, q.data.shadow_soft_size = w, (1, .78, .52), .25
                    q.location = (x, y, z)
                    scene.collection.objects.link(q)
        greyed(root, look == "grey")
        if look in ("day", "dusk") and water is None:
            water = sea(scene, (hull[0] + [0, 0, a.stand], hull[1]))                   # (no foam where her hull is not in it)
            water.location.z -= a.stand
        if look in ("dry", "grey") and floor is None:
            me = bpy.data.meshes.new("floor")
            me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
            mt = bpy.data.materials.new("floor")
            mt.use_nodes = True
            next(q for q in mt.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"].default_value = (.40, .40, .39, 1)
            me.materials.append(mt)
            floor = bpy.data.objects.new("floor", me)
            floor.location.z = -s.deep - .02
            scene.collection.objects.link(floor)
        for o, on in ((water, look in ("day", "dusk")), (floor, look in ("dry", "grey"))):
            if o is not None:
                o.hide_render = not on
        turn = math.atan2(at[1] - aim[1], at[0] - aim[0])
        sky(scene, look, turn + (math.radians(a.sun) if look != "dusk" else math.radians(150)))
        scene.view_settings.exposure = {"day": -.38, "dusk": 1.0, "dry": -.35, "grey": -1.25}.get(look, 0.0) + a.exposure
        look_at(cam, at, aim, lens, *roll)
        r.filepath = os.path.join(a.out, f"{a.name or n}.jpg" if len(names) == 1 and a.name else f"{n}{a.suffix}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"{n}: {time.time() - t:.0f} s", flush=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--design", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--shots", default="bow,side,stern,above")
    p.add_argument("--level", default="close")
    p.add_argument("--load", default="", help="empty: what she usually carries")
    p.add_argument("--scheme", default="")
    p.add_argument("--boat", default="")
    p.add_argument("--dirt", type=float, default=.35)
    p.add_argument("--set", default="{}")
    p.add_argument("--cam", default="")
    p.add_argument("--look", default="")
    p.add_argument("--name", default="")
    p.add_argument("--suffix", default="")
    p.add_argument("--width", type=int, default=1400)
    p.add_argument("--shape", type=float, default=.625)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--quality", type=int, default=88)
    p.add_argument("--sun", type=float, default=-42, help="degrees the sun stands beside the camera")
    p.add_argument("--stand", type=float, default=0.0, help="metres she stands above the water on her legs")
    p.add_argument("--exposure", type=float, default=0.0)
    a = p.parse_args(argv)
    if a.cam and not a.look:
        a.look = "day"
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
