"""Study 0755 prototype: the inside drawn – floors, ceilings, the inner face of the outer walls, inner walls with door
holes, the stair, furniture made by code (boxes with a few parts) and the user's product.

Faces carry a surface kind and a material choice like the outside (0618's ``Part``); kinds the workshop has no look for
are this study's own: ``ceiling``, ``furniture`` (choice = what), ``product``. Floors are split per storey so a camera
can leave out what is above ("above:<floor>") or one outer wall ("outer:<side>:<floor>"): each face also gets a tag in
``part.tags`` (same order as the faces).
"""

from __future__ import annotations

import math

import geom as G
import mesh as MS
from fresing_render.core import workshop as W

SLAB = 0.25


class P2(MS.Builder):
    def __init__(self, d):
        super().__init__(d)
        self.p.name = d.get("name", "building") + " inside"


def _outer_inner_faces(B: P2, d, ins):
    """The inner face of every outer wall, per floor, cut round the openings, and the reveals to the full wall depth."""
    t = d["wall"]
    o = [tuple(p) for p in d["outline"]]
    for i, (a, b) in enumerate(G.edges(o)):
        L = G.length((a, b))
        ux, uy = G.direction((a, b))
        nx, ny = G.outward((a, b))
        side = MS.side_of(d, i)

        def P(u, z, depth):
            return (a[0] + ux * u - nx * depth, a[1] + uy * u - ny * depth, z)

        for st in range(d["storeys"]):
            fz = d["plinth"] + st * d["storey_h"]
            cz = fz + d["storey_h"] - SLAB
            B.tag = f"outer:{side}:{st}"
            ops = [op for op in MS._openings(d, i, L, st)]
            us = sorted({t, L - t} | {op[1] for op in ops} | {op[2] for op in ops})
            us = [u for u in us if t - 1e-6 <= u <= L - t + 1e-6]
            for k in range(len(us) - 1):
                u0, u1 = us[k], us[k + 1]
                here = [op for op in ops if op[1] < (u0 + u1) / 2 < op[2]]
                zs = sorted({fz, cz} | {min(max(op[3], fz), cz) for op in here} | {min(max(op[4], fz), cz) for op in here})
                for j in range(len(zs) - 1):
                    z0, z1 = zs[j], zs[j + 1]
                    if z1 - z0 < 1e-4 or any(op[3] <= (z0 + z1) / 2 <= op[4] for op in here):
                        continue
                    B.face([P(u1, z0, t), P(u0, z0, t), P(u0, z1, t), P(u1, z1, t)], "wall_in", "plaster")
            for ch, u0, u1, z0, z1 in ops:      # the reveals from the frame (0.10) to the inner face
                dep = 0.10 if ch in "WSB" else 0.08
                B.face([P(u0, z1, dep), P(u0, z0, dep), P(u0, z0, t), P(u0, z1, t)], "wall_in", "plaster")
                B.face([P(u1, z0, dep), P(u1, z1, dep), P(u1, z1, t), P(u1, z0, t)], "wall_in", "plaster")
                B.face([P(u1, z1, dep), P(u0, z1, dep), P(u0, z1, t), P(u1, z1, t)], "wall_in", "plaster")
                B.face([P(u0, z0, dep), P(u1, z0, dep), P(u1, z0, t), P(u0, z0, t)], "trim", "sill_inside")


def _slabs(B: P2, d, ins):
    x0, y0, x1, y1 = ins["inner"]
    st = ins.get("stair")
    for f in range(d["storeys"] + 1):
        z = d["plinth"] + f * d["storey_h"]
        top = f < d["storeys"]
        B.tag = f"floor:{f}" if top else f"above:{f - 1}"
        hole = None
        if st and 0 < f < d["storeys"]:
            hole = (st["x0"] - 0.05, st["y0"] - 0.05, st["x1"] + 0.05, st["y1"] + 0.05)
        rects = [(x0, y0, x1, y1)]
        if hole:
            hx0, hy0, hx1, hy1 = hole
            rects = [(x0, y0, x1, hy0), (x0, hy1, x1, y1), (x0, hy0, hx0, hy1), (hx1, hy0, x1, hy1)]
        for (a0, b0, a1, b1) in rects:
            if a1 - a0 < 1e-3 or b1 - b0 < 1e-3:
                continue
            if top:
                B.face([(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)], "floor", "oak_floor")
            if f > 0:
                tg = B.tag
                B.tag = f"above:{f - 1}"
                B.face([(a0, b1, z - SLAB), (a1, b1, z - SLAB), (a1, b0, z - SLAB), (a0, b0, z - SLAB)], "ceiling",
                       "plaster")
                B.tag = tg


def _partitions(B: P2, d, ins):
    """Each room draws its own 0.05 m half of every wall it has that is not an outer wall – two neighbours make one
    0.10 m wall – with a hole where its doors are."""
    X0, Y0, X1, Y1 = ins["inner"]
    for rm in ins["rooms"]:
        fz = d["plinth"] + rm.floor * d["storey_h"]
        cz = fz + d["storey_h"] - SLAB
        x0, y0, x1, y1 = rm.rect
        B.tag = f"inner:{rm.floor}"
        sides = [((x0, y0), (x1, y0), (0, 1)), ((x1, y0), (x1, y1), (-1, 0)), ((x1, y1), (x0, y1), (0, -1)),
                 ((x0, y1), (x0, y0), (1, 0))]
        for a, b, n in sides:
            outer = (abs(a[1] - Y0) < 0.02 and abs(b[1] - Y0) < 0.02) or (abs(a[1] - Y1) < 0.02 and abs(b[1] - Y1) < 0.02) \
                or (abs(a[0] - X0) < 0.02 and abs(b[0] - X0) < 0.02) or (abs(a[0] - X1) < 0.02 and abs(b[0] - X1) < 0.02)
            if outer:
                continue
            if rm.kind in ("hall", "landing") and False:
                continue
            L = G.length((a, b))
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            h = 0.05

            def P(u, z, off=h):
                return (a[0] + ux * u + n[0] * off, a[1] + uy * u + n[1] * off, z)

            holes = []
            for dx, dy, axis, _other in rm.doors:
                on = abs((dx - a[0]) * n[0] + (dy - a[1]) * n[1]) < 0.03
                if on:
                    u = (dx - a[0]) * ux + (dy - a[1]) * uy
                    holes.append((u - 0.42, u + 0.42))
            # an open hall/landing edge over the stair: leave it (the stair's own side)
            us = sorted({0.0, L} | {q for hh in holes for q in hh})
            for k in range(len(us) - 1):
                u0, u1 = us[k], us[k + 1]
                hole = any(h0 - 1e-6 <= (u0 + u1) / 2 <= h1 + 1e-6 for h0, h1 in holes)
                z0 = fz + 2.11 if hole else fz
                if cz - z0 > 1e-3 and u1 - u0 > 1e-3:
                    B.face([P(u0, z0), P(u1, z0), P(u1, cz), P(u0, cz)], "wall_in", "plaster")
                # the cap (seen in the doll's house) and the jamb
                B.face([P(u0, cz, 0), P(u1, cz, 0), P(u1, cz), P(u0, cz)][::-1], "wall_top", "plaster")
                if hole:
                    B.face([P(u0, z0, 0), P(u1, z0, 0), P(u1, z0), P(u0, z0)], "wall_in", "plaster")
            for h0, h1 in holes:
                for u in (h0, h1):
                    s = 1 if u == h0 else -1
                    B.face([P(u, fz, 0), P(u, fz), P(u, fz + 2.11), P(u, fz + 2.11, 0)][::s], "frame", "door_frame")


def _stair(B: P2, d, ins):
    st = ins.get("stair")
    if not st:
        return
    for f in range(d["storeys"] - 1):
        fz = d["plinth"] + f * d["storey_h"]
        B.tag = f"stair:{f}"
        for k in range(st["risers"] - 1):
            ya = st["y0"] + k * st["going"]
            z1 = fz + (k + 1) * st["rise"]
            B.box(st["x0"], ya, z1 - 0.04, st["x1"], ya + st["going"] + 0.02, z1, "tread", "oak_floor")
            B.box(st["x0"], ya, fz + k * st["rise"], st["x1"], ya + 0.02, z1 - 0.04, "furniture", "white")
        # a string on the open side
        B.box(st["x1"], st["y0"], fz, st["x1"] + 0.04, st["y1"], fz + 0.3, "furniture", "white")


def _item(B: P2, fid, x0, y0, x1, y1, h, turn, fz):
    """Furniture made by code: a few boxes per item, turned so its front faces the room."""
    w, dp = (x1 - x0, y1 - y0) if turn in (0, 180) else (y1 - y0, x1 - x0)
    # local (along, out from the wall) -> world
    if turn == 0:
        org, ua, ub = (x0, y0), (1, 0), (0, 1)
    elif turn == 180:
        org, ua, ub = (x1, y1), (-1, 0), (0, -1)
    elif turn == 270:
        org, ua, ub = (x0, y1), (0, -1), (1, 0)
    else:
        org, ua, ub = (x1, y0), (0, 1), (-1, 0)

    def bx(a0, b0, z0, a1, b1, z1, m):
        o = (org[0] + ua[0] * a0 + ub[0] * b0, org[1] + ua[1] * a0 + ub[1] * b0)
        B.obox(o, ua, ub, a1 - a0, b1 - b0, fz + z0, fz + z1, "furniture", m)

    if fid.startswith("sofa") or fid == "armchair":
        bx(0, 0, 0.1, w, dp, 0.42, "fabric_grey")
        bx(0, 0, 0.42, w, 0.22, h, "fabric_grey")
        bx(0, 0, 0.42, 0.18, dp, 0.62, "fabric_grey")
        bx(w - 0.18, 0, 0.42, w, dp, 0.62, "fabric_grey")
        bx(0.2, 0.22, 0.42, w - 0.2, dp - 0.05, 0.52, "fabric_light")
    elif fid.startswith("bed"):
        bx(0, 0, 0.0, w, dp, 0.3, "oak")
        bx(0.03, 0.03, 0.3, w - 0.03, dp - 0.03, h, "linen")
        bx(0, 0, 0.0, w, 0.06, 1.0, "oak")
        bx(0.1, 0.1, h, w - 0.1, 0.55, h + 0.12, "white")
    elif "table" in fid or fid == "desk":
        bx(0, 0, h - 0.04, w, dp, h, "oak")
        for a, b in ((0.04, 0.04), (w - 0.09, 0.04), (0.04, dp - 0.09), (w - 0.09, dp - 0.09)):
            bx(a, b, 0, a + 0.05, b + 0.05, h - 0.04, "black")
    elif fid == "kitchen_units":
        bx(0, 0, 0.1, w, dp - 0.02, 0.88, "white")
        bx(0, 0, 0.88, w, dp, 0.92, "worktop")
        bx(0, 0, 1.45, w, 0.35, 2.15, "white")
    elif fid in ("wardrobe", "bookcase", "fridge", "tv_unit", "bedside", "coat_hooks"):
        bx(0, 0, 0, w, dp, h, {"bookcase": "oak", "tv_unit": "black", "fridge": "white"}.get(fid, "white"))
        if fid == "tv_unit":
            bx(w * 0.15, 0.1, h, w * 0.85, 0.15, h + 0.65, "screen")
    elif fid == "plant":
        bx(0.1, 0.1, 0, w - 0.1, dp - 0.1, 0.35, "pot")
        bx(0, 0, 0.35, w, dp, h, "leaves")
    else:   # wc, basin, bath
        bx(0, 0, 0, w, dp, h, "ceramic")


def _product(B: P2, d, ins):
    pr = ins.get("product")
    if not pr:
        return
    rm = next(r for r in ins["rooms"] if r.id == pr["room"])
    fz = d["plinth"] + rm.floor * d["storey_h"]
    x0, y0, x1, y1 = pr["box"]
    h = pr["h"]
    B.tag = "product"
    # an invented air purifier: a body, a darker top grille, a light band, a foot
    B.box(x0 + 0.02, y0 + 0.02, fz, x1 - 0.02, y1 - 0.02, fz + 0.04, "product", "foot")
    B.box(x0, y0, fz + 0.04, x1, y1, fz + h - 0.08, "product", "body")
    B.box(x0 + 0.01, y0 + 0.01, fz + h - 0.08, x1 - 0.01, y1 - 0.01, fz + h, "product", "grille")
    B.box(x0 - 0.002, y0 - 0.002, fz + h - 0.2, x1 + 0.002, y1 + 0.002, fz + h - 0.185, "product", "light")


def build(d: dict, ins: dict):
    B = P2(d)
    _outer_inner_faces(B, d, ins)
    _slabs(B, d, ins)
    _partitions(B, d, ins)
    _stair(B, d, ins)
    X0, Y0, X1, Y1 = ins["inner"]
    for rm in ins["rooms"]:
        fz = d["plinth"] + rm.floor * d["storey_h"]
        for fid, x0, y0, x1, y1, h, turn in rm.items:
            # an item against an outer wall goes with that wall in a cut-away (else its back faces the camera)
            side = "front" if y0 - Y0 < 0.15 else "back" if Y1 - y1 < 0.15 else "left" if x0 - X0 < 0.15 else \
                "right" if X1 - x1 < 0.15 else ""
            B.tag = f"outer:{side}:{rm.floor}:item" if side else f"furniture:{rm.floor}"
            _item(B, fid, x0, y0, x1, y1, h, turn, fz)
    _product(B, d, ins)
    return B.p
