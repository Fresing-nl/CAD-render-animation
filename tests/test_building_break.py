"""Task 1018a, written by someone who did not write the code: buildings by chance over every kind, style, number and
outline, judged by checks of this file's own (``wrong``) and never by ``building_check`` alone; broken data for everything
that reads data; rows, streets and blocks. A test that fails here shows a fault of the code.

    BUILDING_BREAK_MANY=20000 ~/venv/bin/python -m pytest -q tests/test_building_break.py      the long run, by hand

Everything is made up; the outlines of the "maps" are those of the invented places of task 0863a. No Blender, no network."""

from __future__ import annotations

import copy
import json
import math
import os
import random
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

from fresing_render.core import building as B  # noqa: E402
from fresing_render.core import building_check as C  # noqa: E402
from fresing_render.core import building_gen as G  # noqa: E402
from fresing_render.core import building_kinds as K  # noqa: E402
from fresing_render.core import building_life as L  # noqa: E402
from fresing_render.core import building_rows as R  # noqa: E402
from fresing_render.core import building_styles as ST  # noqa: E402

MANY = int(os.environ.get("BUILDING_BREAK_MANY", "1500"))        # buildings in all; the parts below take their share
KINDS, STYLES = list(K.KINDS), ST.ids()


# ----------------------------------------------------------------------------------------------------------------------
# this file's own geometry – nothing of building_shape is used to judge
# ----------------------------------------------------------------------------------------------------------------------

def size(p) -> float:
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def within(q, p) -> bool:
    x, y, odd = q[0], q[1], False
    for i in range(len(p)):
        (ax, ay), (bx, by) = p[i - 1][:2], p[i][:2]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            odd = not odd
    return odd


def off(q, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy or 1e-12)))
    return math.hypot(q[0] - a[0] - t * dx, q[1] - a[1] - t * dy)


def rim(q, p) -> float:
    return min(off(q, p[i - 1], p[i]) for i in range(len(p)))


def box(p) -> tuple:
    return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)


def shared(p, q, deep: float = 0.05, holes=()) -> bool:
    """Do the two outlines share ground more than ``deep`` metres from both rims? Points on a raster and along the walls."""
    a, b = box(p), box(q)
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    if x1 - x0 <= deep or y1 - y0 <= deep:
        return False
    pts = [(x0 + (x1 - x0) * (i + 0.5) / 9, y0 + (y1 - y0) * (j + 0.5) / 9) for i in range(9) for j in range(9)]
    for r, s in ((p, q), (q, p)):
        turn = 1 if size(r) > 0 else -1
        for i in range(len(r)):
            (ax, ay), (bx, by) = r[i - 1], r[i]
            n = math.hypot(bx - ax, by - ay)
            if n < 0.1:
                continue
            nx, ny = -(by - ay) / n * turn, (bx - ax) / n * turn
            for k in range(1, 8):
                pts.append((ax + (bx - ax) * k / 8 + nx * deep * 1.2, ay + (by - ay) * k / 8 + ny * deep * 1.2))
    return any(within(c, p) and within(c, q) and rim(c, p) > deep and rim(c, q) > deep and not any(within(c, h) for h in holes)
               for c in pts)


def crossing(p) -> bool:
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    n = len(p)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            a, b, c, d = p[i], p[(i + 1) % n], p[j], p[(j + 1) % n]
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                return True
    return False


def walls(p) -> list:
    return [(r[i], r[(i + 1) % len(r)]) for r in (p.outline, *p.yards) for i in range(len(r))]


def plane(points) -> tuple:
    """(normal, a point) of a face, by Newell's sum."""
    x = y = z = 0.0
    a = points[-1]
    for b in points:
        x, y, z = x + (a[1] - b[1]) * (a[2] + b[2]), y + (a[2] - b[2]) * (a[0] + b[0]), z + (a[0] - b[0]) * (a[1] + b[1])
        a = b
    return x, y, z, points[0]


def roof_at(faces, q) -> list:
    """The heights of every roof face over a point."""
    out = []
    for x0, y0, x1, y1, f, (nx, ny, nz, a) in faces:
        if x0 <= q[0] <= x1 and y0 <= q[1] <= y1 and within(q, f.points):
            out.append(a[2] - (nx * (q[0] - a[0]) + ny * (q[1] - a[1])) / (nz or 1e-9))
    return out


def seen_faces(p) -> list | None:
    fs = B.roof_faces(p)
    if not fs:
        return None
    return [(*box(f.points), f, plane(f.points)) for f in fs if f.kind != "gable"]


def numbers(v, at=""):
    """Every number of data, with its place."""
    if isinstance(v, dict):
        for k, x in v.items():
            yield from numbers(x, f"{at}/{k}")
    elif isinstance(v, (list, tuple)):
        for k, x in enumerate(v):
            yield from numbers(x, f"{at}/{k}")
    elif isinstance(v, float):
        yield at, v


# ----------------------------------------------------------------------------------------------------------------------
# what is wrong with a building: [(code, sentence)]
# ----------------------------------------------------------------------------------------------------------------------

def curved_cut(p, i, angle, width):
    """Measure along the polygon from the bearing of a single, possibly folded hatch."""
    x0, y0, x1, y1 = box(p.outline)
    x, y = (x0+x1)/2, (y0+y1)/2
    co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    perimeter, middle = 0., None
    for j, (a, c) in enumerate(walls(p)):
        length = math.dist(a, c)
        if i == j:
            start, end = perimeter, perimeter+length
        u, v = [(s-x)*co+(t-y)*si for s, t in (a, c)]
        if u <= 0 < v:
            middle = perimeter - length*u/(v-u)
        perimeter += length
    assert middle is not None
    for mid in (middle, middle+perimeter, middle-perimeter):
        left, right = max(start, mid-width/2), min(end, mid+width/2)
        if right-left > .001:
            return left-start, right-start
    raise AssertionError((p.id, i, angle, width))


def bays(b, p, i) -> list:
    """(letter, kind, storey, u0, u1, z0, z1) of a wall, worked out here from the note's words, storeys and gable."""
    w, (a, c) = p.walls[i], walls(p)[i]
    n, z, out = math.dist(a, c), p.base, []
    layout = b.details.get("layout", {}).get(p.id, {})
    front = layout if b.details.get("layout_front", {}).get(p.id, 0) == i else {}
    for st, row in enumerate([*w.rows, *[""] * (len(p.heights) - len(w.rows)), w.gable]):
        gable = st == len(p.heights)
        for k, ch in enumerate(row):
            if ch == "-":
                continue
            o = b.openings[ch]
            weights = front.get("bays", [])
            if len(weights) != len(row) or gable:
                weights = [1] * len(row)
            unit = (n - 2*w.margin)/sum(weights)
            span = next((r for r in front.get("runs", ()) if r["kind"] in ("entrance", "shop")
                         and r["storey"] == st and r["first"] <= k <= r["last"]
                         and row[r["first"]:r["last"]+1].strip("-") == ch), None)
            first, last = (span["first"], span["last"]) if span else (k, k)
            bay = unit*sum(weights[first:last+1])
            wide = max(o.w, bay-front.get("pier", .24) if span else o.share*bay)
            mid = w.margin + unit*sum(weights[:first]) + bay/2
            lo, hi = mid-wide/2, mid+wide/2
            bottom = z + (p.knee if gable else 0) + o.sill
            if st == 0 and o.kind in ("gate", "door"):
                bottom = next((t["z"] for t in front.get("thresholds", ()) if t["bay"] == k), bottom)
            for request in layout.get("angles", ()):
                if request["storey"] == st and request["put"] == ch:
                    lo, hi = curved_cut(p, i, request["angle"], o.w)
            out.append((ch, o.kind, -1 if gable else st, lo, hi, bottom, bottom+o.h))
        if not gable:
            z += p.heights[st]
    return out


def wrong(b, neighbours=(), light=True) -> list:
    out = []

    def say(code, text):
        out.append((code, text))
    try:
        d = B.to_data(b)
    except ValueError as e:
        return [("nan", str(e))]
    for at, v in numbers(d):
        if not math.isfinite(v):
            say("nan", f"{at} is {v}")
            return out
    if not b.parts or not any(p.on == "" for p in b.parts):
        return [("parts", "nothing stands on the ground")]
    near = [(q[0], q[1]) if len(q) == 2 and isinstance(q[1], (int, float)) else (q, 0) for q in neighbours]
    faces = {}
    for p in b.parts:
        if size(p.outline) < 0.5 or crossing(p.outline) or any(size(y) >= 0 for y in p.yards):
            say("outline", f"{p.id}: the outline crosses itself, has no area or runs the wrong way")
            return out
        if len(p.walls) != len(walls(p)):
            say("walls", f"{p.id}: {len(p.walls)} fronts for {len(walls(p))} walls")
            return out
        faces[p.id] = seen_faces(p)
    by = {p.id: p for p in b.parts}
    if len(by) != len(b.parts):
        say("parts", "two parts with one name")
    ground = [p for p in b.parts if not p.on]
    # ---- parts beside and on each other
    for i, p in enumerate(b.parts):
        for q in b.parts[:i]:
            if p.on == q.on and shared(p.outline, q.outline, 0.05, (*p.yards, *q.yards)):
                say("overlap", f"{p.id} and {q.id} stand in each other")
        if p.on:
            q = by.get(p.on)
            if q is None:
                say("on", f"{p.id} stands on nothing")
            elif any(not within(c, q.outline) and rim(c, q.outline) > 0.02 or any(within(c, y) and rim(c, y) > 0.02 for y in q.yards)
                     for c in p.outline):
                say("on", f"{p.id} reaches past {q.id}")
        for r, h in near:
            if not p.on and shared(p.outline, r, 0.1, p.yards):
                say("neighbour", f"{p.id} stands in a neighbour")
    # ---- roofs
    for p in b.parts:
        fs, eaves = faces[p.id], p.base + sum(p.heights) + p.knee
        if fs is None:
            say("roof", f"{p.id}: there is no {p.roof.type} roof")
            continue
        ring, holes = (p.outline, p.yards) if p.taper == 1 else (B.rings_at(p, eaves)[0], B.rings_at(p, eaves)[1:])
        x0, y0, x1, y1 = box(ring)
        long = sum(math.dist(ring[i - 1], ring[i]) for i in range(len(ring)))
        pts = [(x0 + (x1 - x0) * (i + 0.37) / 7, y0 + (y1 - y0) * (j + 0.41) / 7) for i in range(7) for j in range(7)]
        for i in range(len(ring)):                           # just inside every corner and wall
            (ax, ay), (bx, by_) = ring[i - 1], ring[i]
            n = math.dist((ax, ay), (bx, by_))
            if n > 0.3:
                pts += [(ax + (bx - ax) * t - (by_ - ay) / n * 0.06, ay + (by_ - ay) * t + (bx - ax) / n * 0.06) for t in (0.12, 0.5, 0.9)]
        holes_n = 0
        for q in pts:
            if not within(q, ring) or any(within(q, h) for h in holes) or min(rim(q, r) for r in (ring, *holes)) < 0.03:
                continue
            hs = roof_at(fs, q)
            if len(hs) != 1:
                if any(rim(q, [c[:2] for c in f[4].points]) < 0.01 for f in fs):
                    continue                                 # on the seam of two faces
                holes_n += 1
                last = (q, len(hs))
            elif hs[0] < eaves - 1e-3:
                say("roof", f"{p.id}: the roof lies {eaves - hs[0]:.2f} m under the eaves at {q}")
                break
        if holes_n:
            say("hole", f"{p.id} ({p.roof.type}): {holes_n} places under no roof face or under two, such as {last}")
        for *_b, f, (nx, ny, nz, a) in fs:
            n = math.sqrt(nx * nx + ny * ny + nz * nz)
            if n > 1e-6 and max(abs(nx * (c[0] - a[0]) + ny * (c[1] - a[1]) + nz * (c[2] - a[2])) / n for c in f.points) > 0.02:
                say("flat", f"{p.id}: a roof face is not flat")
            if nz <= 0:
                say("roof", f"{p.id}: a roof face looks down")
        high = max(c[2] for f in fs for c in f[4].points) - eaves
        wide = 2 * size(ring) / long                          # half the width of a long house, at least
        if p.roof.type not in ("flat", "spire") and high > max(3.0, 4.5 * wide):
            say("absurd", f"{p.id}: a roof of {high:.1f} m on a house about {2 * wide:.1f} m wide")
        for k, c in enumerate(p.roof.chimneys):
            cs = [(c[0] + i * c[2] / 2, c[1] + j * c[3] / 2) for i in (-1, 1) for j in (-1, 1)]
            shared_flue = p.id == "main" and k == 0 and b.made.get("shared_stack") and any(
                w.role == "party" and off(c, a, end) < .001 for w, (a, end) in zip(p.walls, walls(p)))
            if not shared_flue and any((not within(q, ring) and rim(q, ring) > 0.05) or any(within(q, h) for h in holes) for q in cs):
                say("chimney", f"{p.id}: chimney {k} stands past the walls")
            for q in b.parts:
                if q.on == p.id and any(within(x, q.outline) for x in [c[:2], *cs]):
                    say("chimney", f"{p.id}: chimney {k} stands in the {q.id}")
        for k, d in enumerate(p.roof.dormers):
            if not 0 <= d["wall"] < len(p.outline):
                say("dormer", f"{p.id}: dormer {k} at no wall")
                continue
            a, c = ring[d["wall"]], ring[(d["wall"] + 1) % len(ring)]
            n = math.dist(a, c)
            dx, dy = (c[0] - a[0]) / n, (c[1] - a[1]) / n
            for u in (d["at"] - d["w"] / 2, d["at"] + d["w"] / 2):
                if not 0 < u < n:
                    say("dormer", f"{p.id}: dormer {k} past the wall")
            if p.roof.pitch > 1 and high < d["h"]:
                say("dormer", f"{p.id}: dormer {k} is higher than the roof")
            t = math.tan(math.radians(p.roof.pitch))
            front = (0.35 / t, (0.35 + d["h"]) / t)           # from its front to where its roof meets the slope
            for q in b.parts:
                if q is not p and (q.on == p.id or not q.on and q.base + sum(q.heights) > eaves + 0.5):
                    for u in (d["at"] - d["w"] / 2, d["at"], d["at"] + d["w"] / 2):
                        for v in (*front, -0.3):
                            if within((a[0] + dx * u - dy * v, a[1] + dy * u + dx * v), q.outline):
                                say("dormer", f"{p.id}: dormer {k} stands in or behind the {q.id}")
                                break
                        else:
                            continue
                        break
            for j, x in enumerate(p.roof.chimneys):
                u, v = (x[0] - a[0]) * dx + (x[1] - a[1]) * dy, -(x[0] - a[0]) * dy + (x[1] - a[1]) * dx
                if abs(u - d["at"]) < d["w"] / 2 and front[0] - 0.1 < v < front[1]:
                    say("dormer", f"{p.id}: chimney {j} stands in dormer {k}")
            for j, x in enumerate(p.roof.dormers[:k]):
                if x["wall"] == d["wall"] and abs(x["at"] - d["at"]) < (x["w"] + d["w"]) / 2 + 0.05:
                    say("dormer", f"{p.id}: dormers {j} and {k} in each other")
    # ---- every window and door
    ways = Counter()
    for p in b.parts:
        eaves = p.base + sum(p.heights) + p.knee
        lit = set()
        for i, w in enumerate(p.walls):
            if w.rows and len(w.rows) != len(p.heights):
                say("rows", f"{p.id}/{i}: {len(w.rows)} rows for {len(p.heights)} storeys")
            got = bays(b, p, i)
            theirs = B.openings(b, p, i)
            if p.taper == 1 and (len(got) != len(theirs) or any(abs(g[3] - t.u0) + abs(g[4] - t.u1) + abs(g[5] - t.z0) + abs(g[6] - t.z1) > 0.01
                                                                for g, t in zip(got, theirs))):
                say("openings", f"{p.id}/{i}: building.openings places them otherwise than the note says")
            if not got:
                continue
            if w.role in ("party", "joint"):
                say("covered", f"{p.id}/{i}: a window in a {w.role} wall")
            a, c = walls(p)[i]
            n = math.dist(a, c)
            dx, dy = (c[0] - a[0]) / n, (c[1] - a[1]) / n
            before = {}
            ups = None
            for ch, kind, st, u0, u1, z0, z1 in got:
                me = f"{p.id}/{i}/{st} {ch}"
                if kind in ("window", "shop", "balcony", "open") or ST.piece(b, ch).get("panel") in ("glazed", "half_glazed"):
                    lit.add(st)
                layout = b.details.get("layout", {}).get(p.id, {})
                folded = any(r["storey"] == st and r["put"] == ch for r in layout.get("angles", ()))
                width = b.openings[ch].w if folded else u1-u0
                if u0 < -1e-3 or u1 > n + 1e-3 or width < 0.2 or z1 - z0 < 0.2:
                    say("wide", f"{me}: from {u0:.2f} to {u1:.2f} in a wall of {n:.2f} m, {z1 - z0:.2f} high")
                if st in before and u0 < before[st] - 1e-3:
                    say("wide", f"{me}: over the one beside it")
                before[st] = u1
                if st >= 0:
                    floor = p.base + sum(p.heights[:st])
                    apron = st == 0 and kind in ("gate", "door") and any(
                        abs(z0-r["z"]) < 1e-6 for r in layout.get("thresholds", ()))
                    if z0 < (0 if apron else floor) - 1e-6 or z1 > floor + p.heights[st] - 0.05:
                        say("high", f"{me}: {z0:.2f} to {z1:.2f} in a storey from {floor:.2f} to {floor + p.heights[st]:.2f}")
                    if st > 0 and kind in ("door", "gate", "shop"):
                        say("air", f"{me}: a {kind} up in the air")
                else:
                    if ups is None:
                        ups = [[((x - a[0]) * dx + (y - a[1]) * dy, z) for x, y, z in f.points] for f in B.roof_faces(p) or ()
                               if f.edge == i and f.kind == "gable"]
                    if not any(all(within(q, f) for q in ((u0, z0 + 0.01), (u1, z0 + 0.01), (u0, z1), (u1, z1))) for f in ups):
                        say("gable", f"{me}: reaches out of the gable")
                # what stands right in front of it: a raster of nine places, 5 cm before the wall
                hit = None
                for u in (u0 + 0.03, (u0 + u1) / 2, u1 - 0.03):
                    q = (a[0] + dx * u + dy * 0.05, a[1] + dy * u - dx * 0.05)
                    for x in b.parts:
                        if x is p or not within(q, x.outline) or any(within(q, y) for y in x.yards):
                            continue
                        top = x.base + sum(x.heights) + x.knee
                        rise = roof_at(faces[x.id] or [], q)
                        top = max([top + (0 if p.on == x.id else x.roof.parapet), *rise])
                        low = (x.base if x.on else 0.0) if x.body != "posts" else x.base + sum(x.heights) - 0.3
                        if z0 < top - 0.05 and z1 > low + 0.05:
                            hit = f"{me}: the {x.id} stands before it (up to {top:.1f} m, the {kind} starts at {z0:.1f} m)"
                    for r, h in near:
                        if within(q, r) and rim(q, r) > 0.03 and (h <= 0 or z0 < h - 0.05):
                            hit = f"{me}: a {kind} in the neighbour's wall"
                if hit:
                    say("covered", hit)
                if near and kind != "blind":
                    for m in (0.6, 1.2, 1.8):
                        u = (u0 + u1) / 2
                        q = (a[0] + dx * u + dy * m, a[1] + dy * u - dx * m)
                        if any(within(q, r) and (h <= 0 or z0 < h - 0.05) for r, h in near) and not hit:
                            say("near", f"{me}: a {kind} looks at a neighbour {m:g} m away")
                            break
                if st == 0 and not p.on and kind in ("door", "gate", "shop", "open") and not hit:
                    o = b.openings[ch]
                    if o.sill <= 0.3 and width >= 0.5 and z1 - z0 >= 1.1:
                        u = (u0 + u1) / 2
                        q = (a[0] + dx * u + dy * 0.7, a[1] + dy * u - dx * 0.7)
                        full = [x for x in ground if x.body != "posts" and within(q, x.outline) and not any(within(q, y) for y in x.yards)]
                        if w.role == "yard":
                            ways["yard"] += 1
                        elif full or any(within(q, r) for r, _h in near):
                            ways["blocked"] += 1
                        else:
                            ways["free"] += 1
                            if p.base > 2:
                                say("door", f"{me}: a door {p.base:.1f} m above the ground")
        if light and K.spec(b.kind, *ST._style_of(b)).get("light") and p.body == "walls" and not p.on and p.id == "main":
            for st in range(len(p.heights)):
                if st not in lit:
                    say("dark", f"{p.id}: no window on storey {st}")
    tank = b.kind == "silo" and b.details.get("layout", {}).get("main", {}).get("sealed")
    if not ways["free"] and not tank:
        say("door", f"no door can be reached ({dict(ways)})")
    return out


def judged(b, neighbours=(), told=True) -> list:
    """My faults of a building, and the grave ones of the app's own check. What ``left_out`` says openly is no silent fault."""
    out = wrong(b, neighbours)
    if told:
        said = " ".join(b.left_out)
        if "free for a door" in said:
            out = [f for f in out if f[0] != "door"]
        if "free for a window" in said:
            out = [f for f in out if f[0] != "dark"]
    own = [f for f in C.check(b, neighbours) if f.grave]
    out += [(f"check: {f.code}", f.text) for f in own
            if not (told and (f.code == "door" and "free for a door" in " ".join(b.left_out)
                              or f.code == "dark" and "free for a window" in " ".join(b.left_out)))]
    return out


def tell(faults: list, made: int, few: int = 12) -> str:
    """The faults of many buildings, by code, each with how to make it again."""
    c = Counter(code for code, *_ in faults)
    seen, rows = Counter(), []
    for code, text, how in faults:
        seen[code] += 1
        if seen[code] <= 2 and len(rows) < few:
            rows.append(f"  {code}: {text}\n      {how}")
    return f"{len(faults)} faults in {made} buildings: {dict(c)}\n" + "\n".join(rows)


# ----------------------------------------------------------------------------------------------------------------------
# buildings by chance: outlines, neighbours, wishes
# ----------------------------------------------------------------------------------------------------------------------

def turned(p, deg, at=(0.0, 0.0)):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in p]


def shape(r) -> tuple:
    """(what, outline, yards) – as people draw plots and as maps have them."""
    w, d = r.uniform(5, 40), r.uniform(5, 30)
    a, c = r.uniform(3, w - 1), r.uniform(3, d - 1)
    what = r.choice(["box", "L", "T", "U", "yard", "skew", "ring", "comb", "star", "wedge", "step", "bent", "round", "plus", "Z", "blob"])
    yards = []
    if what == "L":
        p = [(0, 0), (w, 0), (w, c), (a, c), (a, d), (0, d)]
    elif what == "T":
        e = r.uniform(0.5, w - a - 0.2) if w - a > 1 else 0.3
        p = [(0, 0), (w, 0), (w, c), (e + a, c), (e + a, d + 5), (e, d + 5), (e, c), (0, c)]
    elif what == "U":
        t = min(w, d) * r.uniform(0.2, 0.45)
        p = [(0, 0), (w, 0), (w, d), (w - t, d), (w - t, t), (t, t), (t, d), (0, d)]
    elif what in ("yard", "ring"):
        w, d = w + 12, d + 12
        t, u = r.uniform(4, 8), r.uniform(4, 8)
        p = [(0, 0), (w, r.uniform(0, 3) if what == "ring" else 0), (w, d), (0, d)]
        yards = [[(t, u), (t, d - u), (w - t, d - u), (w - t, u)]]
        if r.random() < 0.3:
            m = w / 2
            yards = [[(t, u), (t, d - u), (m - 2, d - u), (m - 2, u)], [(m + 2, u), (m + 2, d - u), (w - t, d - u), (w - t, u)]]
    elif what == "skew":
        p = [(0, 0), (w, r.uniform(-4, 4)), (w + r.uniform(-4, 4), d), (r.uniform(-4, 4), d + r.uniform(-3, 3))]
    elif what == "comb":
        n, t = r.randint(2, 4), r.uniform(4, 8)
        p = [(0, 0), (n * 2 * t - t, 0)]
        for k in reversed(range(n)):
            p += [(2 * k * t + t, d + t), (2 * k * t, d + t)] + ([(2 * k * t, t), (2 * k * t - t, t)] if k else [])
    elif what == "star":
        n = r.randint(4, 8)
        p = [((8 + 8 * (k % 2)) * math.cos(math.pi * k / n), (8 + 8 * (k % 2)) * math.sin(math.pi * k / n)) for k in range(2 * n)]
    elif what == "wedge":
        p = [(0, 0), (w, 0), (r.uniform(0, w), d)]
    elif what == "step":
        s = r.uniform(0.1, 1.5)
        p = [(0, 0), (w, 0), (w, d), (w * 0.6, d), (w * 0.6, d + s), (w * 0.3, d + s), (w * 0.3, d), (0, d)]
    elif what == "bent":
        n, q = r.randint(2, 6), r.uniform(12, 40)
        t = math.radians(r.uniform(40, 170)) / n
        p = [(q * math.sin(k * t), -q * math.cos(k * t)) for k in range(n + 1)] + \
            [((q - 8) * math.sin(k * t), -(q - 8) * math.cos(k * t)) for k in reversed(range(n + 1))]
    elif what == "round":
        n = r.randint(5, 40)
        p = [(w / 2 * math.cos(2 * math.pi * k / n), d / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    elif what == "plus":
        t = r.uniform(3.6, 9)
        q = r.uniform(3, 9)
        p = [(q, 0), (q + t, 0), (q + t, q), (2 * q + t, q), (2 * q + t, q + t), (q + t, q + t), (q + t, 2 * q + t), (q, 2 * q + t),
             (q, q + t), (0, q + t), (0, q), (q, q)]
    elif what == "Z":
        p = [(0, 0), (a, 0), (a, c), (w, c), (w, c + d), (a - 2.9, c + d), (a - 2.9, c + 2), (0, c + 2)]
    elif what == "blob":
        n = r.randint(5, 14)
        p = [(q * math.cos(2 * math.pi * k / n), q * math.sin(2 * math.pi * k / n)) for k in range(n) for q in (r.uniform(6, 18),)]
    else:
        p = [(0, 0), (w, 0), (w, d), (0, d)]
    if r.random() < 0.2:                                      # as a map has it: nothing quite straight
        p = [(x + r.uniform(-0.15, 0.15), y + r.uniform(-0.15, 0.15)) for x, y in p]
    if r.random() < 0.5:
        deg, at = r.uniform(0, 360), (r.uniform(-500, 500), r.uniform(-500, 500))
        p, yards = turned(p, deg, at), [turned(y, deg, at) for y in yards]
    if r.random() < 0.3:
        p = p[::-1]
    return what, p, yards


def pushed(r, p) -> list:
    """Neighbours at some walls: touching, near, over part of the wall, lower or higher."""
    out = []
    turn = 1 if size(p) > 0 else -1
    for i in r.sample(range(len(p)), min(len(p), r.choice([0, 0, 1, 1, 2, 3]))):
        a, c = p[i], p[(i + 1) % len(p)]
        n = math.dist(a, c)
        if n < 2:
            continue
        dx, dy = (c[0] - a[0]) / n, (c[1] - a[1]) / n
        gap, u0, u1, deep = r.choice([0, 0, 0.1, 0.5, 1.5, 3]), 0, n, r.uniform(3, 12)
        if r.random() < 0.5:
            u0 = r.uniform(0, n * 0.6)
            u1 = r.uniform(u0 + 0.3 * n, n)
        q = [(a[0] + dx * u + dy * v * turn, a[1] + dy * u - dx * v * turn) for u, v in ((u0, gap), (u0, gap + deep), (u1, gap + deep), (u1, gap))]
        if shared(p, q, 0.05) or any(shared(q, x[0] if isinstance(x[1], float) else x, 0.05) for x in out):
            continue
        out.append(q if r.random() < 0.4 else (q, round(r.uniform(3, 14), 1)))
    return out


def wishes(r, given=False) -> dict:
    out = {}
    for w in r.sample(list(G.WISHES), r.choice([1, 1, 2, 3, 5])):
        a = G.WISHES[w][1:]
        if given and w in ("w", "d", "plan"):
            continue
        if isinstance(a[0], tuple):
            out[w] = r.choice(a[0])
        elif w == "storeys":
            out[w] = r.choice([1, 2, 3, 5, 8, r.randint(1, 40)])
        elif w in ("w", "d"):
            out[w] = round(r.choice([r.uniform(2, 6), r.uniform(4, 30), r.uniform(2, 300)]), r.choice([0, 1, 3]))
        elif isinstance(a[0], int):
            out[w] = r.randint(a[0], a[1])
        else:
            out[w] = round(r.uniform(a[0], a[1]), 2)
    return out


def short(p) -> list:
    return [(round(x, 3), round(y, 3)) for x, y in p]


# ----------------------------------------------------------------------------------------------------------------------
# many buildings together
# ----------------------------------------------------------------------------------------------------------------------

def out_there(b, p) -> list:
    c, s = math.cos(math.radians(b.turn)), math.sin(math.radians(b.turn))
    return [(b.at[0] + x * c - y * s, b.at[1] + x * s + y * c) for x, y in p]


def as_seen_by(b, p) -> list:
    """World points in the frame of ``b``."""
    c, s = math.cos(math.radians(b.turn)), math.sin(math.radians(b.turn))
    return [((x - b.at[0]) * c + (y - b.at[1]) * s, -(x - b.at[0]) * s + (y - b.at[1]) * c) for x, y in p]


def solids(b) -> list:
    """[(outline in the world, height)] of what stands on the ground with walls; and of what has a roof only."""
    return [(out_there(b, p.outline), p.base + sum(p.heights) + p.knee) for p in b.parts if not p.on and p.body != "posts"]


def front_of(b) -> tuple:
    """How the street sees it: storeys, letters and sizes of the main front, the roof, dormers – its design."""
    p = b.parts[0]
    w = max((x for x in p.walls if x.role == "front"), key=lambda x: sum(map(len, x.rows)), default=p.walls[0])
    return (b.kind, b.style, tuple(w.rows), tuple(p.heights), p.roof.type, p.roof.pitch, len(p.roof.dormers), b.looks["wall"], b.looks["roof"])


def together(bs, alike=True) -> list:
    """What is wrong with buildings that stand beside each other: each with all others as its neighbours."""
    out = []
    all_ = [solids(b) for b in bs]
    boxes = [[box(o) for o, _h in s] for s in all_]
    for i, b in enumerate(bs):
        near = []
        for j, s in enumerate(all_):
            if j == i:
                continue
            for (o, h), c in zip(s, boxes[j]):
                if any(c[0] < e[2] + 3 and c[2] > e[0] - 3 and c[1] < e[3] + 3 and c[3] > e[1] - 3 for e in boxes[i]):
                    near.append((as_seen_by(b, o), h))
        out += [(code, f"building {i}: {text}") for code, text in wrong(b, near)
                if not (code == "door" and any("free for a door" in x for x in b.left_out))
                and not (code == "dark" and any("free for a window" in x for x in b.left_out))]
        out += [(f"check: {f.code}", f"building {i}: {f.text}") for f in C.check(b) if f.grave
                and not (f.code == "dark" and any("free for a window" in x for x in b.left_out))]
        for p in b.parts:                                  # a roof on posts: over nobody's house
            if p.body == "posts" and any(shared(p.outline, o, 0.2) for o, _h in near):
                out.append(("neighbour", f"building {i}: the {p.id} reaches into a neighbour"))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# broken data
# ----------------------------------------------------------------------------------------------------------------------

DEEP: list = []
for _ in range(3000):
    DEEP = [DEEP]
JUNK = [None, True, False, 0, -1, 1, 2, 7, 1.5, -0.0, 1e-9, 1e9, -1e9, 1e308, 10 ** 400, math.nan, math.inf, -math.inf, "", "x", "x3", "W", "main",
        "🏚️\u202e", "\ud800", "a\x00b", "9" * 5000, [], [[]], [None], [0, 0], [math.nan, 1], ["x5"], ["W", "x999"], {}, {"": 0}, {"a": 1}, {1: 2}, {"w": math.nan},
        [{}], ["-", "-"], "-", "flat", "brick red", (), b"x", object]


def places(d, at=()) -> list:
    """Every place in data, as a path of keys."""
    out = [at]
    for k, x in (d.items() if isinstance(d, dict) else enumerate(d) if isinstance(d, list) else ()):
        out += places(x, (*at, k))
    return out


def spoilt(r, d):
    """A copy of data with one to three things wrong in it."""
    d = copy.deepcopy(d)
    for _ in range(r.choice((1, 1, 2, 3))):
        ps = [p for p in places(d) if p]
        if not ps:
            break
        p = r.choice(ps)
        at = d
        for k in p[:-1]:
            at = at[k]
        how = r.random()
        if how < 0.12:
            del at[p[-1]]
        elif how < 0.2 and isinstance(at, list):
            at += at[: r.randint(1, 3)]
        elif how < 0.35 and isinstance(at[p[-1]], (int, float)) and not isinstance(at[p[-1]], bool):
            at[p[-1]] = r.choice((-at[p[-1]], at[p[-1]] * 1000, at[p[-1]] / 1000, at[p[-1]] + 0.5, str(at[p[-1]])))
        elif how < 0.4 and isinstance(at, dict):
            at[r.choice(("extra", "", "é", "id", "w", "roof"))] = r.choice(JUNK)
        else:
            at[p[-1]] = copy.deepcopy(r.choice(JUNK))
    return d


def map_outlines(which: str) -> list:
    """[(outline, [yards])] in metres of every building on one of task 0863a's invented maps, as the map has them."""
    import make_test_places as made
    if which in made.NAMES:
        m = made.build(which)
    elif which.startswith("big"):
        m = made.big(which[4:], 500)
    else:
        import test_nasty_maps as nasty
        m = made._new(1)
        nasty.MAPS[which][0](m)
    at = {n: k for k, n in m.nodes.items()}
    ring = {i + 1: [at[n] for n in w[0]] for i, w in enumerate(m.ways)}
    out = [([*ring[i + 1]], []) for i, w in enumerate(m.ways) if "building" in w[1] or w[1].get("man_made") == "storage_tank"]
    for members, tags in m.rels:
        if "building" in tags:
            outer = [ring[w] for w, role in members if role == "outer"]
            out += [(o, [ring[w] for w, role in members if role == "inner"]) for o in outer]
    return out


MAPS = ("village", "port", "industrial", "river", "coast", "farmland", "big town", "big country", "tiny_pieces", "knot", "decks", "lakes",
        "rivers", "shore", "houses", "slope")


# ----------------------------------------------------------------------------------------------------------------------
# one building at a time
# ----------------------------------------------------------------------------------------------------------------------

def share(part: float) -> int:
    return max(20, int(MANY * part))


def refused(call, *a, **k):
    """The building, or None when it was refused in a plain sentence. Any other exception goes on: a fault."""
    try:
        return call(*a, **k)
    except B.BuildingError as e:
        text = str(e)
        assert " " in text and "Traceback" not in text and "object at 0x" not in text, f"no plain sentence: {text!r}"
        return None


def test_drawn_buildings_of_every_kind_and_style():
    r, faults, n = random.Random(1), [], share(0.35)
    for k in range(n):
        kind, style, num = KINDS[k % len(KINDS)], STYLES[k // len(KINDS) % len(STYLES)], r.randrange(10 ** 9)
        b = G.make(kind, num, style)
        faults += [(c, t, f"make({kind!r}, {num}, {style!r})") for c, t in judged(b)]
    assert not faults, tell(faults, n)


def test_wishes_by_chance():
    """What cannot be is refused or told in ``left_out``; the number of storeys that was asked for is there."""
    r, faults, n = random.Random(2), [], share(0.2)
    for _ in range(n):
        kind, style, num, fx = r.choice(KINDS), r.choice(STYLES), r.randrange(10 ** 9), wishes(r)
        how = f"make({kind!r}, {num}, {style!r}, fixed={fx})"
        b = refused(G.make, kind, num, style, fixed=fx)
        if b is None:
            continue
        faults += [(c, t, how) for c, t in judged(b)]
        if "storeys" in fx and len(b.parts[0].heights) != fx["storeys"] and not b.left_out:
            faults.append(("wish", f"{len(b.parts[0].heights)} storeys, without a word", how))
    assert not faults, tell(faults, n)


@pytest.mark.parametrize("kind,wish", [
    ("detached", {"plan": "ring"}), ("shop", {"plan": "U", "w": 6.0}), ("silo", {"d": 50}), ("church", {"storeys": 40}), ("silo", {"storeys": 20}),
    ("detached", {"roof": "spire", "pitch": 80, "w": 30, "d": 30})])
def test_a_wish_that_gives_way_or_is_absurd_is_told(kind, wish):
    """A ring that became a box, a silo that did not get its depth, a church of 351 m, a spire of 85 m on a house: a word in
    ``left_out`` or a finding of the check, not silence."""
    for num in range(1, 13):
        b = refused(G.make, kind, num, "nl_thirties", fixed=wish)
        if b is None or b.left_out or C.check(b):
            continue
        p = b.parts[0]
        x0, y0, x1, y1 = box(p.outline)
        kept = (("plan" not in wish or (p.yards if wish["plan"] == "ring" else len(p.outline) > 4))
                and ("d" not in wish or abs(y1 - y0 - wish["d"]) < 0.02))
        assert kept and B.top(b) < 70, (f"make({kind!r}, {num}, 'nl_thirties', fixed={wish}): {len(p.outline)} corners, {x1 - x0:.1f} × {y1 - y0:.1f} m, "
                                        f"{B.top(b):.0f} m high – and not a word")


# ----------------------------------------------------------------------------------------------------------------------
# given outlines and neighbours
# ----------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def on_plots():
    """Many buildings on given outlines with neighbours: (how many, [(code, text, how)]), judged once for the tests below."""
    r, faults, n = random.Random(21), [], share(0.35)
    for _ in range(n):
        kind, style, num = r.choice(KINDS), r.choice(STYLES), r.randrange(10 ** 9)
        what, p, ys = shape(r)
        nb = pushed(r, p)
        fr = sorted(r.sample(range(len(p)), r.randint(1, min(3, len(p))))) if r.random() < 0.5 else None
        fx = wishes(r, True) if r.random() < 0.2 else {}
        nn = [short(q) if len(q) != 2 else (short(q[0]), q[1]) for q in nb]
        how = f"make({kind!r}, {num}, {style!r}, outline={short(p)}, yards={[short(y) for y in ys]}, fronts={fr}, neighbours={nn}, fixed={fx})  # {what}"
        try:
            b = refused(G.make, kind, num, style, outline=p, yards=ys, fronts=fr, neighbours=nb, fixed=fx)
        except Exception as e:  # noqa: BLE001
            faults.append(("exception", repr(e)[:80], how))
            continue
        if b is not None:
            faults += [(c, t, how) for c, t in judged(b, nb)]
    return n, faults


def _gable(f) -> bool:
    return "/-1 " in f[1] or f[0] == "check: neighbour"


def test_given_outlines_stand(on_plots):
    n, faults = on_plots
    faults = [f for f in faults if f[0] not in ("covered", "near", "check: neighbour", "door", "dark")]
    assert not faults, tell(faults, n)


def test_given_outlines_no_window_into_a_neighbour(on_plots):
    n, faults = on_plots
    faults = [f for f in faults if f[0] in ("covered", "near") and not _gable(f)]
    assert not faults, tell(faults, n)


def test_given_outlines_no_gable_window_into_a_neighbour(on_plots):
    n, faults = on_plots
    faults = [f for f in faults if f[0] in ("covered", "near", "check: neighbour") and _gable(f)]
    assert not faults, tell(faults, n)


def test_given_outlines_have_a_door_and_light(on_plots):
    n, faults = on_plots
    faults = [f for f in faults if f[0] in ("door", "dark")]
    assert not faults, tell(faults, n)


def test_a_gable_window_beside_a_higher_neighbour():
    """The windows of a gable look at the neighbour as the rows below them do: none in a shared wall, none under 2 m."""
    faults, sq = [], [(0, 0), (9, 0), (9, 8), (0, 8)]
    for num in range(60):
        for nb in ([([(9, 0), (18, 0), (18, 3.5), (9, 3.5)], 14.0)], [([(10, 0), (18, 0), (18, 8), (10, 8)], 14.0)]):
            b = G.make("detached", num, "nl_thirties", outline=sq, neighbours=nb)
            faults += [(c, t, f"make('detached', {num}, 'nl_thirties', outline={sq}, neighbours={nb})") for c, t in judged(b, nb)]
    assert not faults, tell(faults, 120)


@pytest.mark.parametrize("half", [0.4, 0.7, 1.2, 3.0])
def test_a_narrow_neighbour_on_a_long_wall(half):
    """A stair tower, a chimney or a shed against a wall of 100 m: narrower than the steps in which the wall is felt."""
    o, faults = [(0, 0), (100, 0), (100, 12), (0, 12)], []
    for mid in (17.3, 40.0, 50.0, 61.7):
        nb = [[(mid - half, -9), (mid + half, -9), (mid + half, 0), (mid - half, 0)]]
        b = G.make("flats", 3, "nl_thirties", outline=o, neighbours=nb)
        faults += [(c, t, f"make('flats', 3, 'nl_thirties', outline={o}, neighbours={nb})") for c, t in judged(b, nb)]
    assert not faults, tell(faults, 4)


def test_the_only_door_is_not_behind_a_neighbour():
    nb = [([(-83.497, -424.921), (-86.42, -421.937), (-90.585, -426.018), (-87.662, -429.002)], 7.7),
          ([(-69.791, -421.48), (-62.881, -428.533), (-60.597, -426.296), (-67.507, -419.242)], 6.5)]
    plus = [(-83.861, -413.794), (-88.599, -418.436), (-82.509, -424.653), (-88.725, -430.743), (-84.083, -435.482), (-77.866, -429.392),
            (-71.776, -435.608), (-67.037, -430.965), (-73.128, -424.749), (-66.911, -418.658), (-71.554, -413.92), (-77.77, -420.01)]
    star = [(-430.27, 117.867), (-439.817, 110.95), (-428.843, 106.643), (-421.927, 97.096), (-417.62, 108.07), (-408.072, 114.986),
            (-419.046, 119.293), (-425.962, 128.841)]
    by = [[(-415.357, 109.709), (-411.031, 103.739), (-406.395, 107.097), (-410.72, 113.068)]]
    a = G.make("flats", 717379224, "it_old_town", outline=plus, neighbours=nb, fixed={"plinth": 0.61, "ground_h": 2.53})
    b = G.make("church", 611291517, "nl_thirties", outline=star, neighbours=by)
    assert not judged(a, nb) + judged(b, by)


def test_the_roof_ends_at_a_higher_neighbour():
    """The eaves do not reach into a wall that goes on above them – also of one that stands 0.1 m off or along half the wall."""
    sq, faults = [(0, 0), (9, 0), (9, 8), (0, 8)], []
    for gap, y1 in ((0.0, 8), (0.0, 3.5), (0.1, 8), (0.25, 5)):
        for num in range(25):
            nb = [([(9 + gap, 0), (18, 0), (18, y1), (9 + gap, y1)], 15.0)]
            b = G.make("detached", num, "nl_thirties", outline=sq, neighbours=nb)
            p = b.parts[0]
            i = next(i for i, (a, c) in enumerate(walls(p)) if a[0] == c[0] == 9)
            reach = 0.0 if p.roof.type == "flat" or p.walls[i].role in ("party", "joint") else p.roof.verge if i in p.roof.ends else p.roof.overhang
            if reach > gap + 0.03:
                faults.append(("eaves", f"{reach:.2f} m of roof, the higher wall {gap} m away", f"make('detached', {num}, 'nl_thirties', outline={sq}, neighbours={nb})"))
    assert not faults, tell(faults, 100, 4)


@pytest.mark.parametrize("corners", [16, 24, 36])
def test_a_round_house_has_windows_and_a_door(corners):
    """Maps draw a round building of 16 m with 16 to 36 corners: every piece of its wall is narrow, the wall as a whole is not."""
    o = [(round(8 * math.cos(2 * math.pi * k / corners), 3), round(8 * math.sin(2 * math.pi * k / corners), 3)) for k in range(corners)]
    for kind in ("detached", "office", "flats", "school"):
        b = refused(G.make, kind, 1, "nl_thirties", outline=o)
        if b is not None:
            n = Counter(x[1] for i in range(len(b.parts[0].outline)) for x in bays(b, b.parts[0], i))
            assert n["window"] and (n["door"] or n["gate"]), f"make({kind!r}, 1, 'nl_thirties', outline=<{corners} corners, radius 8>): {dict(n)}, left out: {b.left_out}"


def test_a_house_inside_another_is_told():
    """The neighbour is the outline itself, or stands in it (maps draw buildings twice): refused or told, not silence."""
    sq = [(0, 0), (9, 0), (9, 8), (0, 8)]
    for q in (sq, [(3, 2), (6, 2), (6, 5), (3, 5)]):
        b = refused(G.make, "detached", 1, "nl_thirties", outline=sq, neighbours=[q])
        assert b is None or b.left_out, f"made without a word on {sq} with the neighbour {q}"


@pytest.mark.parametrize("which", MAPS)
def test_outlines_of_the_nasty_maps(which):
    """The invented maps of task 0863a: every building with all others around it as its neighbours."""
    houses, r, faults, made = map_outlines(which), random.Random(which), [], 0
    r.shuffle(houses)
    houses_box = [box(o) for o, _y in houses]
    for i, (o, ys) in enumerate(houses[:max(12, MANY // 100)]):
        c = houses_box[i]
        nb = [(q, round(r.uniform(3, 15), 1)) for (q, _y), e in zip(houses, houses_box)
              if e is not c and len(q) >= 3 and e[0] < c[2] + 3 and e[2] > c[0] - 3 and e[1] < c[3] + 3 and e[3] > c[1] - 3 and not shared(o, q, 0.01)]
        kind, style, num = r.choice(["detached", "semi", "row", "shop", "farm", "barn", "industry", "flats", r.choice(KINDS)]), r.choice(STYLES), r.randrange(10 ** 6)
        b = refused(G.make, kind, num, style, outline=o, yards=ys, neighbours=nb)
        if b is not None:
            made += 1
            faults += [(code, t, f"make({kind!r}, {num}, {style!r}, outline={short(o)}, yards={[short(y) for y in ys]}, neighbours={nb})")
                       for code, t in judged(b, nb)]
    assert not faults, tell(faults, made)


def test_what_broke_the_prototype():
    """tasks/0755/BREAK.md, tried again: turned rectangles, a neighbour along 40 % of a wall and 0.7 m away, a step of 0.4 m, a light
    well, a strip, narrow wings, no storeys, outlines nobody can build on."""
    faults = []
    for deg in range(0, 360, 7):
        o = turned([(0, 0), (9, 0), (9, 7), (0, 7)], deg + 0.2, (8123.5, 45321.7))
        b = G.make("detached", deg, STYLES[deg % len(STYLES)], outline=o)
        faults += [(c, t, f"9 x 7 m turned {deg}.2") for c, t in judged(b)]
        if len(b.parts[0].outline) != 4:
            faults.append(("corners", str(len(b.parts[0].outline)), f"turned {deg}.2"))
    ten = [(0, 0), (10, 0), (10, 10), (0, 10)]
    for num in range(12):
        for nb in ([[(10, 0), (16, 0), (16, 4), (10, 4)]], [[(10.7, 0), (16, 0), (16, 10), (10.7, 10)]]):
            faults += [(c, t, f"{num} {nb}") for c, t in judged(G.make("detached", num, "plain", outline=ten, neighbours=nb), nb)
                       if not _gable((c, t))]                  # the gable has a test of its own
        step = [(0, 0), (10, 0), (10, 10), (5, 10), (5, 10.4), (0, 10.4)]
        faults += [(c, t, f"step {num}") for c, t in judged(G.make("detached", num, "nl_thirties", outline=step))]
        big, well = [(0, 0), (30, 0), (30, 30), (0, 30)], [(14, 14), (15, 14), (15, 15), (14, 15)]
        faults += [(c, t, f"light well {num}") for c, t in judged(G.make("block", num, "it_old_town", outline=big, yards=[well]))]
    assert not faults, tell(faults, 120)
    for bad in ([(0, 0), (9, 9), (9, 0), (0, 9)], [(0, 0), (1, 0), (1, 1)], [(0, 0), (5, 5)], [(0, 0), (5, 0), (9, 0)],
                [(0, 0), (8, 0), (8, 8), (4, 8), (4, 20), (3.1, 20), (3.1, 8), (0, 8)], [(0, 0), (40, 0), (40, 1.5), (0, 1.5)], [(0, 0), (math.inf, 0), (0, 9)]):
        assert refused(G.make, "detached", 1, outline=bad) is None, f"made on {bad}"
    for n in (0, -1, 2.5, "two", 50, True):
        assert refused(G.make, "row", 0, "nl_thirties", fixed={"storeys": n}) is None, f"storeys {n!r}"


# ----------------------------------------------------------------------------------------------------------------------
# the same number, changes by hand, again, files
# ----------------------------------------------------------------------------------------------------------------------

def data(b) -> str:
    return json.dumps(B.to_data(b), sort_keys=True)


def there(b, path):
    """What stands at a path of ``change``, read without the app's own reader."""
    p = path.split("/")
    if len(p) == 1:
        return getattr(b, p[0])
    if p[0] in ("looks", "plot", "details"):
        return getattr(b, p[0]).get(p[1])
    if p[0] == "things":
        return b.things.get("/".join(p[1:]))
    if p[0] == "openings":
        o = b.openings[p[1]]
        return getattr(o, p[2], o.words.get(p[2]))
    q = next((x for x in b.parts if x.id == p[0]), None)
    if q is None:
        return None
    if p[1] == "roof":
        return getattr(q.roof, p[2])
    try:
        return q.walls[int(p[1])].rows[int(p[2])][int(p[3])]
    except IndexError:
        return None


def test_hand_changes_again_and_files():
    """Chains of changes: the old building stays as it was, a file gives the same back, Again loses no change without naming it."""
    r, faults, n = random.Random(5), [], share(0.15)
    for _ in range(n):
        kind, style, num = r.choice(KINDS), r.choice(STYLES), r.randrange(10 ** 9)
        how, nb = f"make({kind!r}, {num}, {style!r})", []
        if r.random() < 0.5:
            _w, p, ys = shape(r)
            nb = pushed(r, p)
            how = f"make({kind!r}, {num}, {style!r}, outline={short(p)}, yards={ys}, neighbours={nb})"
            b = refused(G.make, kind, num, style, outline=p, yards=ys, neighbours=nb)
        else:
            b = G.make(kind, num, style)
            assert data(b) == data(G.make(kind, num, style)), how
        if b is None:
            continue
        for _ in range(r.randint(0, 4)):
            q = r.choice(b.parts)
            i = r.randrange(len(q.walls))
            rows = q.walls[i].rows
            can = [("looks/wall", "brick yellow"), ("plot/fence", "hedge"), ("details/eaves", "cornice"), ("openings/W/w", 1.1), (f"{q.id}/roof/overhang", 0.4),
                   ("name", "Ours"), ("wall", 0.4), (f"things/{q.id}/{i}", "climber"), ("storeys", r.randint(1, 4)), ("care", "old"), ("style", r.choice(STYLES))]
            if rows and rows[0]:
                k = r.randrange(len(rows))
                if rows[k]:
                    can += [(f"{q.id}/{i}/{k}/{r.randrange(len(rows[k]))}", r.choice("WD-N"))] * 8
            path, v = r.choice(can)
            before, was = b, data(b)
            new = refused(G.change, b, path, v)
            if data(before) != was:
                faults.append(("altered", f"{path} changed the building it was given", how))
            if new is None:
                continue
            b, how = new, f"change({how}, {path!r}, {v!r})"
            if path not in ("storeys", "care", "style") and there(b, path) != v:
                faults.append(("not set", f"{path} is {there(b, path)!r}, not {v!r}", how))
        back = B.from_data(json.loads(json.dumps(B.to_data(b))))
        if data(back) != data(b):
            faults.append(("file", "another building came back", how))
        if b.made.get("given") or not nb:
            a = G.again(b)
            if data(a) != data(G.again(back)):
                faults.append(("again", "another one after a file", how))
            lost = (set(b.edits) | set(b.dropped)) ^ (set(a.edits) | set(a.dropped))
            faults += [("lost", x, how) for x in lost]
            faults += [("named, not there", f"{x}: {there(a, x)!r}, not {v!r}", how) for x, v in a.edits.items() if there(a, x) != v]
            if nb and not b.edits:
                faults += [("again " + c, t, f"again({how})") for c, t in judged(a, nb) if c not in ("covered", "near", "check: neighbour", "door", "dark")]
    assert not faults, tell(faults, n)


def test_again_beside_a_neighbour():
    """A building with neighbours and no given outline: the next number has another outline, the stored neighbours are by wall."""
    faults, n = [], 0
    for kind in KINDS:
        for style in STYLES:
            for num in range(max(3, MANY // 300)):
                x0, y0, x1, y1 = box(G.make(kind, num, style).parts[0].outline)
                nb = [([(-6, y1 - 5), (0, y1 - 5), (0, y1), (-6, y1)], 12.0)]
                how = f"again(make({kind!r}, {num}, {style!r}, neighbours={nb}))"
                n += 1
                try:
                    a = refused(G.again, G.make(kind, num, style, neighbours=nb))
                except Exception as e:  # noqa: BLE001
                    faults.append((type(e).__name__, str(e), how))
                    continue
                faults += [(c, t, how) for c, t in judged(a, nb) if not _gable((c, t))] if a else []
    assert not faults, tell(faults, n)


def test_again_for_the_houses_of_a_street():
    """What the user does: a street, then "another one" on one of its houses."""
    faults, n = [], 0
    for num in range(max(6, MANY // 200)):
        kinds = {"row": 2, "semi": 2, "detached": 1, "farm": 1, "office": 1}
        for i, b in enumerate(R.street([(0, 0), (120, 0), (160, 80)], num, kinds=kinds).buildings):
            n += 1
            how = f"again(street([(0, 0), (120, 0), (160, 80)], {num}, kinds={kinds}).buildings[{i}])  # {b.kind} {b.style}"
            try:
                refused(G.again, b)
            except Exception as e:  # noqa: BLE001
                faults.append((where(e), "", how))
    assert not faults, tell(faults, n)


def test_again_in_a_row_stays_on_its_ground():
    """"The next number on the same ground": in a joined row it must not become wider than its plot and stand in the next house."""
    faults, n = [], 0
    for kind in ("row", "shop", "semi"):
        for style in STYLES:
            for num in range(max(2, MANY // 500)):
                bs = R.row(num, kind, style)
                i = min(1, len(bs) - 1)
                n += 1
                new = bs[:i] + [G.again(bs[i])] + bs[i + 1:]
                faults += [(c, t, f"bs = row({num}, {kind!r}, {style!r}); bs[{i}] = again(bs[{i}])") for c, t in together(new)]
    assert not faults, tell(faults, n)


def test_beside_is_the_same_as_made_beside():
    r, faults, n = random.Random(8), [], share(0.05)
    for _ in range(n):
        kind, style, num = r.choice(KINDS), r.choice(STYLES), r.randrange(10 ** 6)
        _w, p, ys = shape(r)
        nb = pushed(r, p)
        b = refused(G.make, kind, num, style, outline=p, yards=ys)
        if b is not None and data(G.beside(b, nb)) != data(G.make(kind, num, style, outline=p, yards=ys, neighbours=nb)):
            faults.append(("beside", "another building", f"{kind} {num} {style} {short(p)} {nb}"))
    assert not faults, tell(faults, n)


# ----------------------------------------------------------------------------------------------------------------------
# rows, streets, blocks
# ----------------------------------------------------------------------------------------------------------------------

def test_rows():
    r, faults, made = random.Random(4), [], 0
    while made < share(0.15):
        kind, style, num = r.choice(["row", "semi", "shop", r.choice(KINDS)]), r.choice(STYLES), r.randrange(10 ** 6)
        fx = r.choice([{}, {}, {"storeys": r.randint(1, 6)}, {"roof": r.choice(ST.ROOF_WORDS)}, {"ridge": "across"}])
        how = f"row({num}, {kind!r}, {style!r}, fixed={fx})"
        bs = refused(R.row, num, kind, style, fixed=fx)
        if bs is None:
            made += 1
            continue
        made += len(bs)
        faults += [(c, t, how) for c, t in together(bs)]
        alike = K.spec(kind, style)["alike"]
        for a, b in zip(bs, bs[1:]):
            wide = max(q[0] for p in a.parts for q in p.outline)
            if abs(math.dist(a.at, b.at) - wide) > 0.01:
                faults.append(("gap", f"{math.dist(a.at, b.at):.2f} m apart, {wide:.2f} m wide", how))
            if not alike and front_of(a) == front_of(b):
                faults.append(("twins", kind, how))
            if alike and a.parts[0].heights != b.parts[0].heights:
                faults.append(("not alike", kind, how))
    assert not faults, tell(faults, made)


def _path(r) -> tuple:
    what = r.choice(["straight", "corner", "bend", "zigzag", "s", "hairpin", "closed"])
    a, y = r.uniform(-2.6, 2.6), r.uniform(12, 30)
    q, w, z = r.uniform(40, 80), r.uniform(0.2, 0.35), r.uniform(5, 25)
    return what, short({"straight": [(0, 0), (r.uniform(40, 250), r.uniform(-50, 50))],
                        "corner": [(0, 0), (80, 0), (80 + 60 * math.cos(a), 60 * math.sin(a))],
                        "bend": [(q * math.sin(w * k), q - q * math.cos(w * k)) for k in range(8)],
                        "zigzag": [(25 * k, z * (k % 2)) for k in range(7)],
                        "s": [(x, 20 * math.sin(x / 20)) for x in range(0, 160, 15)],
                        "hairpin": [(0, 0), (80, 0), (90, 10), (80, y), (0, 30)],
                        "closed": [(0, 0), (80, 0), (80, 60), (0, 60), (0, 0)]}[what])


def _on_the_road(b, path, width) -> float | None:
    """How near a building comes to the middle of the road, when that is nearer than the road's edge."""
    d = 1e9
    for p in b.parts:
        if p.on:
            continue
        o = out_there(b, p.outline)
        pts = [(a[0] + (c[0] - a[0]) * t / 12, a[1] + (c[1] - a[1]) * t / 12) for a, c in zip(o, o[1:] + o[:1]) for t in range(12)]
        d = min(d, min(off(q, u, v) for q in pts for u, v in zip(path, path[1:])))
        for u, v in zip(path, path[1:]):
            n = max(2, int(math.dist(u, v)))
            if any(within((u[0] + (v[0] - u[0]) * t / n, u[1] + (v[1] - u[1]) * t / n), o) for t in range(n + 1)):
                d = 0.0
    return d if d < width / 2 - 0.1 else None


def test_streets():
    """With bends: no house in another, none on any piece of the road, all face it, no twins side by side."""
    r, faults, made = random.Random(7), [], 0
    for _ in range(max(10, MANY // 40)):
        what, path = _path(r)
        kinds = r.choice([None, {"row": 1}, {"shop": 1}, {"semi": 1, "detached": 1}, {k: r.randint(1, 4) for k in r.sample(KINDS, 2)}])
        styles, num, width = r.choice([None, {r.choice(STYLES): 3, "plain": 1}]), r.randrange(10 ** 6), r.choice([6, 9, 14])
        how = f"street({path}, {num}, kinds={kinds}, styles={styles}, width={width})  # {what}"
        bs = R.street(path, num, kinds=kinds, styles=styles, width=width).buildings
        made += len(bs)
        faults += [(c, t, how) for c, t in together(bs)]
        deep = {k: max(b.plot["front"] for b in bs if b.kind == k) for k in {b.kind for b in bs}}
        for i, b in enumerate(bs):
            d = _on_the_road(b, path, width)
            if d is not None:
                faults.append(("on the road", f"building {i} ({b.kind}) comes to {d:.1f} m from the middle of a road {width} m wide", how))
            o = b.parts[0].outline
            far = min(off(q, u, v) for x, _h in solids(b) for q in x for u, v in zip(path, path[1:]))
            if not any(p.body == "posts" for p in b.parts) and far > width / 2 + deep[b.kind] + 2.5:
                faults.append(("not at the road", f"building {i} ({b.kind}): it begins {far:.1f} m from the middle of the road", how))
            if i and not K.spec(b.kind, b.style)["alike"] and front_of(b) == front_of(bs[i - 1]):
                near = min(math.dist(x, y) for x in out_there(b, o) for y in out_there(bs[i - 1], bs[i - 1].parts[0].outline))
                if near < 12:
                    faults.append(("twins", f"buildings {i - 1} and {i} ({b.kind})", how))
    assert not faults, tell(faults, made)


def test_no_house_reaches_onto_the_next_piece_of_the_road():
    """A deep building beside a corner of less than 90 degrees."""
    path = [(0, 0), (80, 0), (69.886, 59.141)]
    s = R.street(path, 90963, kinds={"block": 2, "station": 4}, styles={"it_old_town": 1}, width=14)
    bad = [(i, b.kind, round(_on_the_road(b, path, 14), 2)) for i, b in enumerate(s.buildings) if _on_the_road(b, path, 14) is not None]
    assert not bad, f"{bad}: metres from the middle of a road 14 m wide"


@pytest.mark.parametrize("kind", ["row", "detached", "shop", "flats"])
def test_a_street_drawn_in_short_pieces_has_houses(kind):
    """Maps draw a bend with a point every 3 to 7 m, and points in straight lines too: the same road, so about as many houses."""
    few = len(R.street([(0, 0), (200, 0)], 5, kinds={kind: 1}, styles={"nl_thirties": 1}).buildings)
    many = len(R.street([(5 * k, 0.03 * (k % 2)) for k in range(41)], 5, kinds={kind: 1}, styles={"nl_thirties": 1}).buildings)
    arc = [(80 * math.cos(math.radians(a)), 80 * math.sin(math.radians(a))) for a in range(0, 181, 5)]
    bend = len(R.street(arc, 5, kinds={kind: 1}, styles={"nl_thirties": 1}).buildings)
    assert many >= few / 2 and bend >= few / 3, f"200 m with 2 points: {few}, with a point every 5 m: {many}; a bend of 250 m in pieces of 7 m: {bend}"


def test_the_front_garden_is_as_deep_as_the_plot_says():
    """``plot["front"]`` = how far the house stands back: the fence and the garden are made from it."""
    faults, n = [], 0
    for num in range(6):
        for i, b in enumerate(R.street([(0, 0), (200, 0)], num, kinds={"semi": 1, "detached": 1, "row": 1}, width=9).buildings):
            n += 1
            back = min(abs(q[1]) for q in out_there(b, walls(b.parts[0])[0])) - 4.5
            if abs(back - b.plot["front"]) > 0.05:
                faults.append(("front", f"stands {back:.2f} m back, plot['front'] = {b.plot['front']}",
                               f"street([(0, 0), (200, 0)], {num}, kinds={{'semi': 1, 'detached': 1, 'row': 1}}, width=9).buildings[{i}]  # {b.kind}"))
    assert not faults, tell(faults, n)


def _block(r) -> tuple:
    w, d, n = r.uniform(35, 120), r.uniform(35, 90), r.randint(5, 12)
    what = r.choice(["box", "skew", "three", "L", "many", "sharp", "wide"])
    o = {"box": [(0, 0), (w, 0), (w, d), (0, d)], "three": [(0, 0), (w + 30, 0), (r.uniform(10, w), d + 20)],
         "skew": [(0, 0), (w, r.uniform(-15, 15)), (w + r.uniform(-20, 20), d), (r.uniform(-20, 20), d + r.uniform(-15, 15))],
         "L": [(0, 0), (w + 50, 0), (w + 50, 40), (45, 40), (45, d + 50), (0, d + 50)],
         "many": [(q * math.cos(2 * math.pi * k / n), q * math.sin(2 * math.pi * k / n)) for k in range(n) for q in (r.uniform(45, 70),)],
         "sharp": [(0, 0), (w, 0), (w * 0.9, d), (r.uniform(20, 60), d)], "wide": [(0, 0), (w, 0), (w + 20, d / 2), (w, d), (0, d), (-20, d / 2)]}[what]
    return what, short(turned(o[::-1] if r.random() < 0.3 else o, r.uniform(0, 360)))


def test_blocks():
    """With odd corners: closed along every street, nothing past the block's edge, nobody in another house, no twins."""
    r, faults, made = random.Random(6), [], 0
    for _ in range(max(12, MANY // 40)):
        what, o = _block(r)
        kinds, num = r.choice([None, {"row": 1}, {"shop": 3, "row": 1, "office": 1}]), r.randrange(10 ** 6)
        kw = {"style": r.choice(STYLES), "corner": r.choice(["shop", "shop", "flats", "hotel"]), "depth": r.choice([0, 0, 9, 14]),
              "storeys": r.choice([None, None, 1, 3, 6]), "chamfer": r.choice([0, 0, 3])}
        how = f"block({o}, {num}, {kinds}, **{kw})  # {what}"
        bs = refused(R.block, o, num, kinds, **kw)
        if bs is None:
            continue
        made += len(bs)
        faults += [(c, t, how) for c, t in together(bs)]
        o = o if size(o) > 0 else o[::-1]
        fronts = [out_there(b, w) for b in bs for x, w in zip(b.parts[0].walls, walls(b.parts[0])) if x.role == "front"]
        for a, c in zip(o, o[1:] + o[:1]):
            n = max(4, int(math.dist(a, c) / 3))
            pts = [(a[0] + (c[0] - a[0]) * (t + 0.5) / n, a[1] + (c[1] - a[1]) * (t + 0.5) / n) for t in range(n)]
            if not kw["chamfer"] and not all(any(off(q, x, y) < 0.05 for x, y in fronts) for q in pts):
                faults.append(("open", f"a gap in the street from {a} to {c}", how))
        for i, b in enumerate(bs):
            if any(not within(q, o) and rim(q, o) > 0.03 for p in b.parts for q in out_there(b, p.outline)):
                faults.append(("past the block", f"building {i}", how))
            if len(bs) > 2 and not K.spec(b.kind, b.style)["alike"] and front_of(b) == front_of(bs[i - 1]):
                faults.append(("twins", f"buildings {i - 1} and {i}", how))
    assert not faults, tell(faults, made)


@pytest.mark.parametrize("corner", KINDS)
def test_a_block_with_any_corner(corner):
    for num in range(3):
        bs = refused(R.block, [(0, 0), (90, 0), (84, 70), (0, 62)], num, corner=corner, style="nl_thirties")
        faults = together(bs) if bs else []
        assert not faults, faults[:4]


# ----------------------------------------------------------------------------------------------------------------------
# broken data, broken arguments
# ----------------------------------------------------------------------------------------------------------------------

def where(e) -> str:
    t = e.__traceback__
    while t.tb_next:
        t = t.tb_next
    return f"{type(e).__name__} in {Path(t.tb_frame.f_code.co_filename).name}:{t.tb_lineno}: {str(e)[:90]}"


def only_building_errors(calls) -> None:
    """``calls`` = [(how, function)]: every one works or raises BuildingError with a sentence."""
    bad = Counter()
    first: dict = {}
    for how, f in calls:
        try:
            refused(f)
        except Exception as e:  # noqa: BLE001
            bad[where(e)] += 1
            first.setdefault(where(e), how)
    assert not bad, "\n".join(f"{n} × {k}\n      {first[k][:230]}" for k, n in bad.most_common(20))


def test_spoilt_data_is_read_or_refused_and_check_never_raises():
    r = random.Random(3)
    good = [B.to_data(G.make(r.choice(KINDS), i, r.choice(STYLES))) for i in range(20)]
    good.append(B.to_data(G.change(G.make("row", 3, "nl_thirties"), "things/main/0", "climber")))
    calls = []
    for j in [*JUNK, DEEP]:
        calls += [("from_data(junk)", lambda j=j: B.from_data(j)), ("check(junk)", lambda j=j: C.check(j)), ("check(parts junk)", lambda j=j: C.check({"parts": j})),
                  ("check with a junk neighbour", lambda j=j: C.check(good[0], [j]))]
    for _ in range(share(0.4)):
        d = spoilt(r, r.choice(good))
        calls += [("from_data", lambda d=d: B.from_data(d)), ("check of data", lambda d=d: C.check(d)), ("check of what was read", lambda d=d: C.check(B.from_data(d)))]
    only_building_errors(calls)


def test_again_and_change_after_spoilt_data():
    """What ``from_data`` takes and ``check`` finds nothing in can be changed and made again, or is refused in a sentence."""
    r, calls = random.Random(9), []
    good = [B.to_data(G.make(k, i, STYLES[i % len(STYLES)])) for i, k in enumerate(KINDS)]
    good.append(B.to_data(G.make("row", 3, "nl_thirties", outline=[(0, 0), (8, 0), (8, 9), (0, 9)], neighbours=[[(8, 0), (16, 0), (16, 9), (8, 9)]])))
    for d in good:
        for key in d["made"]:
            for v in ("gone", None, "x", [1], {"a": 1}, -3, 2.5):
                e = copy.deepcopy(d)
                e["made"][key] = v
                if v == "gone":
                    del e["made"][key]
                calls += [(f"d = to_data(make({d['kind']!r}, …)); d['made'][{key!r}] = {v!r}; again(from_data(d))", lambda e=e: G.again(B.from_data(e))),
                          (f"… d['made'][{key!r}] = {v!r}; change(from_data(d), 'storeys', 2)", lambda e=e: G.change(B.from_data(e), "storeys", 2))]
    only_building_errors(r.sample(calls, min(len(calls), share(0.5))))


def test_change_with_junk():
    """Every path with every wrong value: refused, or taken – and then a file can hold it and gives it back."""
    paths = ["kind", "style", "storeys", "roof", "name", "wall", "made", "edits", "parts", "", "/", "main", "main//", "main/0/0/0", "main/9/0/0", "main/0/g/0",
             "things/", "things/main", "things/main/0", "things/main/0/0/0", "things/zz", "looks/wall", "looks/x", "openings/W/w", "openings/W/box", "openings/zz/w",
             "details/eaves", "details/band_h", "plot/front", "plot/fence", "main/roof/type", "main/roof/pitch", "main/roof/ends", "main/roof/dormers",
             "main/roof/chimneys", "main/heights/0", "main/heights/99", "main/base", "main/walls", "level", *G.WISHES]
    calls = []

    def one(b, path, v):
        x = G.change(b, path, copy.deepcopy(v))
        d = json.dumps(B.to_data(x))
        try:
            B.from_data(json.loads(d))
        except B.BuildingError as e:
            raise ValueError(f"change took what cannot be read back: {e}") from None
        C.check(x)
    b = G.make("row", 3, "nl_thirties")
    for path in paths:
        calls += [(f"change(make('row', 3, 'nl_thirties'), {path!r}, {str(v)[:40]!r})", lambda path=path, v=v: one(b, path, v)) for v in JUNK]
    calls += [(f"change(b, {str(j)[:40]!r}, 1)", lambda j=j: G.change(b, j, 1)) for j in JUNK]
    only_building_errors(calls)


def _style(name="nl_thirties") -> dict:
    return json.loads((ROOT / "fresing_render/core/building_styles" / f"{name}.json").read_text())


def test_problems_never_raises():
    r, bad = random.Random(6), {}
    files = [_style(s) for s in STYLES] + [_style("plain")]
    assert not any(ST.problems(f) for f in files)
    tries = [*JUNK, DEEP] + [spoilt(r, r.choice(files)) for _ in range(share(0.5))]
    for f in files[:1]:
        tries += [{**f, key: j} for key in f for j in JUNK]
    for d in tries:
        try:
            out = ST.problems(d)
            assert isinstance(out, list) and all(isinstance(x, str) for x in out)
        except Exception as e:  # noqa: BLE001
            bad[where(e)] = bad.get(where(e), 0) + 1
    assert not bad, "\n".join(f"{n} × {k}" for k, n in bad.items())


@pytest.mark.parametrize("path,value", [
    (("all", "chimneys"), 7), (("all", "chimneys"), {"chanse": 1}), (("all", "dormers"), {"form": "gabel"}), (("all", "dormers"), {"w": "brick red"}),
    (("details",), 7), (("uses", "home", "h"), 0), (("kinds", "row", "details"), 5), (("kinds", "row", "parts"), 5), (("kinds", "row", "d"), 0),
    (("kinds", "row", "group"), 0)], ids=str)
def test_problems_finds_a_style_nobody_can_use(path, value):
    """A slip in a style's file is named there, not found later as a TypeError or a window of -0.8 m."""
    d = _style()
    at = d
    for k in path[:-1]:
        at = at[k]
    at[path[-1]] = value
    assert ST.problems(d), f"{'/'.join(path)} = {value!r}: no problem named"


def test_junk_arguments():
    """A map, a file or a script gives anything: ``make``, ``row``, ``street`` and ``block`` refuse it in a sentence."""
    sq, line = [(0, 0), (10, 0), (10, 9), (0, 9)], [(0, 0), (90, 0)]
    big = [(0, 0), (80, 0), (80, 60), (0, 60)]
    calls = []
    for j in (None, 5, -1, math.nan, math.inf, "a", "", [], [5], ["a"], [[]], {}, {"x": 1}, [1, 2, 3], [(0, 0)], 10 ** 400):
        s = str(j)[:30]
        for name in ("outline", "yards", "fronts", "neighbours", "fixed", "design", "avoid", "walls_near", "rules", "style_version"):
            if (name, j) != ("outline", None):
                k = {"outline": sq, name: j}
                calls.append((f"make('row', 1, 'nl_thirties', outline=…, {name}={s})", lambda k=k: G.make("row", 1, "nl_thirties", **k)))
        calls += [(f"make({s}, 1)", lambda j=j: G.make(j, 1)), (f"make('row', {s})", lambda j=j: G.make("row", j)), (f"make('row', 1, {s})", lambda j=j: G.make("row", 1, j)),
                  (f"row({s})", lambda j=j: R.row(j)), (f"row(1, {s})", lambda j=j: R.row(1, j)), (f"row(1, 'row', {s})", lambda j=j: R.row(1, "row", j)),
                  (f"street({s}, 1)", lambda j=j: R.street(j, 1)), (f"block({s}, 1)", lambda j=j: R.block(j, 1))]
        calls += [(f"row(1, 'row', {n}={s})", lambda n=n, j=j: R.row(1, "row", **{n: j})) for n in ("fixed", "at", "turn", "level", "width")]
        calls += [(f"street(line, 1, {n}={s})", lambda n=n, j=j: R.street(line, 1, **{n: j})) for n in ("kinds", "styles", "width", "sides", "clear", "fixed")]
        calls += [(f"block(o, 1, {n}={s})", lambda n=n, j=j: R.block(big, 1, **{n: j})) for n in ("kinds", "style", "corner", "depth", "storeys", "chamfer")]
    only_building_errors(calls)


def test_a_refusal_is_a_sentence_not_a_book():
    """A value of 5,000 characters in a file is not written out in the message the user reads."""
    long = []
    d = B.to_data(G.make("row", 3, "nl_thirties"))
    for spoil in (lambda e: e["parts"][0]["walls"].__setitem__(1, "9" * 5000), lambda e: e.__setitem__("details", 10 ** 400)):
        e = copy.deepcopy(d)
        spoil(e)
        with pytest.raises(B.BuildingError) as x:
            B.from_data(e)
        long.append(len(str(x.value)))
    with pytest.raises(B.BuildingError) as x:
        G.change(G.make("row", 3, "nl_thirties"), "main/0/0/0", "9" * 5000)
    assert max(*long, len(str(x.value))) < 400, f"messages of {long} and {len(str(x.value))} characters"


@pytest.mark.parametrize("make", [
    lambda: [G.make("row", 1, outline=[(0, 0), (6, 0), (6, 9), (0, 9)], neighbours=[([(6, 0), (12, 0), (12, 9), (6, 9)], math.nan)])],
    lambda: R.row(1, "row", at=(math.nan, 0)), lambda: R.street([(0, 0), (90, 0)], 1, width=math.nan).buildings,
    lambda: R.street([(0, 0), (90, 0)], 1, levels=lambda x, y: math.nan).buildings], ids=["neighbour's height", "row's place", "street's width", "ground's level"])
def test_no_nan_comes_out(make):
    bs = refused(make) or []
    for b in bs:
        try:
            d = B.to_data(b)
        except ValueError as e:
            pytest.fail(f"a building with NaN in it came out; to_data: {e}")
        bad = [p for p, v in numbers(d) if not math.isfinite(v)]
        assert not bad, f"NaN at {bad[:3]}"


# ----------------------------------------------------------------------------------------------------------------------
# the judges
# ----------------------------------------------------------------------------------------------------------------------

def _window(b):
    p = b.parts[0]
    i = next(i for i, w in enumerate(p.walls) if any("W" in x for x in w.rows))
    return p, p.walls[i]


def _spoil(b, what) -> None:
    p, w = _window(b)
    x0, y0, x1, y1 = box(p.outline)
    if what == "a window wider than its bay":
        b.openings["W"].w = 9.0
    elif what == "a window through the ceiling":
        b.openings["W"].sill = 2.5
    elif what == "no door":
        for x in p.walls:
            x.rows = [["-" if b.openings[c].kind in ("door", "gate") else c for c in row] if isinstance(row, list)
                      else "".join("-" if c != "-" and b.openings[c].kind in ("door", "gate") else c for c in row) for row in x.rows]
    elif what == "a chimney beside the house":
        p.roof.chimneys = [[x1 + 2, y1 + 2, 0.6, 0.6, 0.8]]
    elif what == "the house 4 m up":
        p.base = 4.0
    elif what == "a corner moved":
        p.outline[0] = (p.outline[0][0] + 30, p.outline[0][1] + 30)
    elif what == "NaN":
        p.heights[0] = math.nan


@pytest.mark.parametrize("what", ["a window wider than its bay", "a window through the ceiling", "no door", "a chimney beside the house", "the house 4 m up",
                                  "a corner moved", "NaN"])
def test_both_judges_find_a_planted_fault(what):
    """This file's own judge is no use if it is blind – and the app's check is what the user sees."""
    for num in range(6):
        b = B.from_data(json.loads(json.dumps(B.to_data(G.make("detached", num, "nl_thirties", outline=[(0, 0), (10, 0), (10, 9), (0, 9)])))))
        assert not judged(b)
        _spoil(b, what)
        assert wrong(b), f"my own check is blind: {what}, number {num}"
        assert C.check(b), f"building_check says nothing: {what}, number {num}"
