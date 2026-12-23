"""Task 0860a: what a builder would say about a generated workshop, worked out from the workshop AS BUILT (the core's own
columns, doors, steel, mezzanines) – nothing of ``core/workshop_gen.py``'s arithmetic is used (its ``spot`` is only held against them), so the two can disagree.
``complaints(ws)`` -> [(code, sentence)]; used by ``test_workshop_gen.py`` and by ``tasks/0860/measure.py``.
"""

from __future__ import annotations

import math

from fresing_render.core import workshop as W
from fresing_render.core import workshop_doors as D
from fresing_render.core import workshop_gen as G
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_runway as R
from fresing_render.core import workshop_steel as ST

DOORS = ("door", "double", "roller", "sectional", "gate")


def _hit(a, b, gap=0.0) -> bool:
    return a[0] < b[1] + gap and b[0] < a[1] + gap and a[2] < b[3] + gap and b[2] < a[3] + gap


def _box(pts):
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


def complaints(ws: W.Workshop) -> list:
    out = []
    T = W._Topo(ws)
    frames = W._room_frames(T)
    cols = []                                             # (box, room)
    for rid, rf in frames.items():
        h, b = rf.section[0], rf.section[1]
        for x, y, _z in rf.columns:
            ex, ey = (b / 2, h / 2) if abs(rf.ux) > 0.5 else (h / 2, b / 2)
            cols.append((x - ex, x + ex, y - ey, y + ey))
    ways, sides = [], {}
    for o in ws.openings:
        spec = W.opening_spec(ws, o.id, T)
        w = ws.wall(o.wall)
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        ln = math.hypot(bx - ax, by - ay)
        if o.at - o.width / 2 < w.thickness / 2 + 0.1 or o.at + o.width / 2 > ln - w.thickness / 2 - 0.1:
            out.append(("corner", f"{o.kind} {o.id} runs over a corner of its wall"))
        (cx, cy), (ux, uy), (nx, ny) = spec["centre"], spec["along"], spec["inner"]
        for deep, shrink, what in ((1.0, 0.0, "in front of"),) if o.kind in DOORS else ((0.45, 0.05, "right behind"),):
            half = o.width / 2 - shrink
            box = _box([(cx + ux * s * half + nx * d, cy + uy * s * half + ny * d) for s in (-1, 1)
                        for d in ((-deep if o.kind in DOORS else 0.0), deep)])
            if any(_hit(box, c) for c in cols):
                out.append(("column", f"a column stands {what} {o.kind} {o.id}"))
        if o.kind in DOORS:
            ways.append((o, spec))
            for d in (0.6, -0.6):
                hit = [i.id for i in frames.values() if W._point_in(i.outline, cx + nx * d, cy + ny * d)]
                sides.setdefault(o.id, []).append(hit[0] if hit else "")
    # people reach every room from outdoors
    reached, grew = {""}, True
    while grew:
        grew = False
        for a, b in sides.values():
            for p, q in ((a, b), (b, a)):
                if p in reached and q not in reached:
                    reached.add(q)
                    grew = True
    for rid in frames:
        if rid not in reached:
            out.append(("reach", f"nobody can get into room {rid}"))
    outer = [o for o, _sp in ways if "" in sides[o.id] and ws.rooms[0].id in sides[o.id]]
    if not any(o.kind in ("door", "double") for o in outer):
        out.append(("people", "no people's door in the hall: they would open a big one"))
    gen = ws.more.get("generated", {})
    if gen.get("kind") not in ("warehouse", None) and "windows" not in gen.get("fixed", {}) and "doors" not in gen["fixed"] \
            and not any(o.kind == "window" for o in ws.openings):
        out.append(("daylight", "not one window"))
    # doors open and shut: under the steel, clear of mezzanines
    mezz = []
    for m in MZ._read(ws):
        P = MZ._Placed(T, m)
        posts = [P.p(a, b)[:2] for a, b in MZ.column_points(P)]
        stairs = [_box(MZ.stair_outline(P, st)) for st in m.stairs]
        mezz.append((m, _box(P.corners()), posts, stairs))
    for o, spec in ways:
        for what, corners, _z0, z1 in D.taken_in(spec, D.door_of(o)):
            x0, x1, y0, y1 = _box(corners)
            for rid, rf in frames.items():
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                if not W._point_in(rf.outline, cx, cy):
                    continue
                sh = T.shape_of[rid]
                if sh.r.steel == "none":
                    continue
                SR = ST._Room(T, sh)
                us = [x * rf.ux + y * rf.uy for x in (x0, x1) for y in (y0, y1)]
                vs = [x * rf.vx + y * rf.vy for x in (x0, x1) for y in (y0, y1)]
                if not any(min(us) - 0.1 < u < max(us) + 0.1 for u in SR.frames):
                    continue
                low = min(SR.ceiling(v) for v in (min(vs), max(vs)))
                if z1 > low + 0.02:
                    out.append(("steel", f"{o.kind} {o.id} ({what}) reaches {z1:.2f} m, the steel hangs at {low:.2f} m"))
            for m, box, posts, stairs in mezz:
                b = (x0, x1, y0, y1)
                if z1 > m.deck - 0.4 and _hit(b, box):
                    out.append(("deck", f"{o.kind} {o.id} opens into the deck of mezzanine {m.id}"))
                if any(b[0] - 0.05 < px < b[1] + 0.05 and b[2] - 0.05 < py < b[3] + 0.05 for px, py in posts):
                    out.append(("post", f"{o.kind} {o.id} opens onto a post of mezzanine {m.id}"))
                if any(_hit(b, s) for s in stairs):
                    out.append(("stair", f"{o.kind} {o.id} opens onto the stair of mezzanine {m.id}"))
    for m, box, posts, stairs in mezz:
        for c in cols:
            if _hit(c, box, -0.01) or any(_hit(c, s) for s in stairs):
                out.append(("mezz_column", f"a column runs through mezzanine {m.id}"))
                break
        for o in ws.openings:
            if o.kind != "window":
                continue
            spec = W.opening_spec(ws, o.id, T)
            cx, cy = spec["centre"]
            ux, uy = spec["along"]
            b = _box([(cx - ux * o.width / 2, cy - uy * o.width / 2), (cx + ux * o.width / 2, cy + uy * o.width / 2)])
            if o.sill < m.deck < o.sill + o.height and _hit(b, box, 0.4):
                out.append(("deck_window", f"the deck of mezzanine {m.id} crosses window {o.id}"))
    # the machine's floor: nothing on it, nothing over it
    s = G.spot(ws)
    if s:
        b = (s["x"] - s["length"] / 2, s["x"] + s["length"] / 2, s["y"] - s["width"] / 2, s["y"] + s["width"] / 2)
        for m, box, posts, stairs in mezz:
            if _hit(b, box) or any(_hit(b, q) for q in stairs):
                out.append(("spot_mezz", f"the machine's floor lies under mezzanine {m.id} or its stair"))
        if any(_hit(b, c) for c in cols):
            out.append(("spot_column", "a column stands on the machine's floor"))
        for p in R.plan(ws) if ws.cranes else ():
            low = min(lo[2] for what, lo, hi in R.crane_room(p.crane)
                      if what in ("bridge", "trolley", "beam"))
            if s["height"] > low - 0.01:
                out.append(("spot_high", f"the machine's floor says {s['height']} m, the crane hangs at {low:.2f} m"))
    # the loose things: in a room, on nothing else, in no door's way
    boxes = []
    for q in ws.more.get("things", []):
        a, d = (q["length"], q["depth"]) if q["turn"] % 180 == 0 else (q["depth"], q["length"])
        b = (q["x"] - a / 2, q["x"] + a / 2, q["y"] - d / 2, q["y"] + d / 2)
        room = [rf for rf in frames.values() if all(W._point_in(rf.outline, x, y) for x in b[:2] for y in b[2:])]
        if not room:
            out.append(("thing_room", f"{q['kind']} {q['id']} stands in no room"))
            continue
        if any(_hit(b, c) for c in cols):
            out.append(("thing_column", f"{q['kind']} {q['id']} stands on a column"))
        if any(_hit(b, c) for c in boxes):
            out.append(("thing_thing", f"{q['kind']} {q['id']} stands on another thing"))
        boxes.append(b)
        if s and _hit(b, (s["x"] - s["length"] / 2, s["x"] + s["length"] / 2, s["y"] - s["width"] / 2,
                          s["y"] + s["width"] / 2)):
            out.append(("thing_spot", f"{q['kind']} {q['id']} stands on the machine's floor"))
        low = W._ceiling(T, T.shape_of[room[0].id], room[0].uv(q["x"], q["y"])[1])
        top = low if low is not None else room[0].eaves
        if q["height"] > top - 0.2:
            out.append(("thing_high", f"{q['kind']} {q['id']} reaches the roof's steel"))
        for o, spec in ways:
            (cx, cy), (ux, uy), (nx, ny) = spec["centre"], spec["along"], spec["inner"]
            deep = max(1.2, min(o.width, 6.0))
            way = _box([(cx + ux * s * o.width / 2 + nx * e * deep, cy + uy * s * o.width / 2 + ny * e * deep)
                        for s in (-1, 1) for e in (-1, 1)])
            if _hit(b, way):
                out.append(("thing_door", f"{q['kind']} {q['id']} stands in the way of {o.kind} {o.id}"))
        for m, box, posts, stairs in mezz:
            if q["height"] > m.deck - 0.5 and _hit(b, box):
                out.append(("thing_mezz", f"{q['kind']} {q['id']} stands in mezzanine {m.id}"))
            if any(_hit(b, s) for s in stairs) or any(b[0] < px < b[1] and b[2] < py < b[3] for px, py in posts):
                out.append(("thing_stair", f"{q['kind']} {q['id']} stands on a stair or post of mezzanine {m.id}"))
    return out

