"""What two looks of the workshop maker need as real shapes (task 0820b): the **sheeting rails** behind a wall without a
lining (the look ``steel_rails``) and the **solar panels** on a roof (``roof_solar``). Pure Python, no Blender; an add-on of
``core/workshop.py`` (``ADDONS``): ``plan`` / ``changes`` / ``check``.

- ``"rails <wall id>"`` – on every room side of such a wall: a rail each ``PITCH`` up the wall, where the cladding's screws
  sit (``blender/maker_looks_walls.RAILS``), broken by doors and windows, in a gable as long as the roof leaves room for.
  One box of 5 faces each: a hall wall costs about 40–120 triangles.
- ``"solar <room id>"`` – the biggest field of whole modules that fits on each flat piece of the roof (so it keeps clear of
  the roof lights, the ridge and the edges, whatever the roof's shape), in blocks with a path between them; on a flat roof
  rows tilted to the sun. One thin box per block or row: the modules, their cells and frames are drawn by the look on the
  box's UVs (metres from the block's corner).

A workshop with neither look gets no part from here: it builds as before.
"""

from __future__ import annotations

import math

from . import workshop as W

ABSOLUTE = True                     # the parts lie at their building's level already
RAILS_LOOK, SOLAR_LOOK = "steel_rails", "roof_solar"

PITCH = 1.8                         # m between two rails up the wall; the first at half of it (the screws' rows)
RAIL = (0.06, 0.16)                 # a rail's depth from the wall and its height
RAIL_TOP = 0.12                     # a rail stays this far under the roof
CLEAR = 0.12                        # … and this far off an opening

MODULE = (1.134, 1.722)             # a solar module with its gap to the next: 1134 x 1722 mm, standing up the slope
EDGE = 0.3                          # the field stays this far off a sloping roof's edges and lights
EDGE_FLAT = 1.2                     # … off a flat roof's
FEET, THICK = 0.09, 0.035           # over the roof's face; a module's thickness
BLOCK, PATH = 16, 0.8               # modules side by side before a path of 0.8 m
TILT, ROW = 12.0, 1.75              # on a flat roof: the rows' tilt (degrees) and their distance
MOST = 400                          # the most boxes on one roof


def _wears(choice, look: str) -> bool:
    head = choice.split() if isinstance(choice, str) else []
    return bool(head) and head[0] == look


# ----------------------------------------------------------------------------------------------------------------------
# the rails
# ----------------------------------------------------------------------------------------------------------------------

def _rail_sides(T, w) -> list:
    """(piece, forward, room) of the wall's sides that look into a room with a roof."""
    out = []
    for j in T.of_wall.get(w.id, ()):
        for fwd in (True, False):
            sh = T.side.get((j, fwd))
            if sh is not None and sh.r.roof != "open":
                out.append((T.segs[j], fwd, sh))
    return out


def _spans(sh, at, a: float, b: float, z: float, holes: list) -> list:
    """Where along the face (a … b) a rail at height ``z`` runs: under the roof, clear of the openings."""
    fr = sh.frame
    v = lambda x: at(x)[0] * fr.vx + at(x)[1] * fr.vy                              # noqa: E731
    va, vb = v(a), v(b)
    cuts = [a, b]
    if abs(vb - va) > 1e-9:
        cuts += [a + (b - a) * (c - va) / (vb - va) for c in fr.breaks if min(va, vb) < c < max(va, vb)]
    cuts.sort()
    runs = []
    need = z + RAIL[1] / 2 + RAIL_TOP
    for x0, x1 in zip(cuts[:-1], cuts[1:]):
        e = min(1e-6, (x1 - x0) / 4)                 # just inside the piece: a saw-tooth jumps at its valleys
        h0, h1 = fr.under(v(x0 + e)), fr.under(v(x1 - e))
        if max(h0, h1) < need:
            continue
        if min(h0, h1) < need:
            c = x0 + (x1 - x0) * (need - h0) / (h1 - h0)
            x0, x1 = (c, x1) if h1 > h0 else (x0, c)
        if runs and x0 - runs[-1][1] < 1e-4:
            runs[-1] = (runs[-1][0], x1)
        else:
            runs.append((x0, x1))
    for s0, s1, z0, z1 in holes:
        if z + RAIL[1] / 2 < z0 - CLEAR or z - RAIL[1] / 2 > z1 + CLEAR:
            continue
        cut = []
        for x0, x1 in runs:
            cut += [(x0, min(x1, s0 - CLEAR)), (max(x0, s1 + CLEAR), x1)]
        runs = [(x0, x1) for x0, x1 in cut if x1 > x0]
    return [(x0, x1) for x0, x1 in runs if x1 - x0 > 0.25]


def _build_rails(T, w) -> W.Part:
    part = W.Part(f"rails {w.id}", "frame")
    H = T.H[w.id]
    holes = W._wall_holes(T, w, H)
    d, h = RAIL
    for s, fwd, sh in _rail_sides(T, w):
        la, ra, lb, rb = W._ends(s)
        a, b, A, B = (la, lb, s.LA, s.LB) if fwd else (ra, rb, s.RA, s.RB)
        if b - a < 0.3:
            continue
        nx, ny = (-s.dy, s.dx) if fwd else (s.dy, -s.dx)          # into the room

        def at(x, a=a, b=b, A=A, B=B):
            t = (x - a) / (b - a)
            return A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t
        top = max([sh.frame.under_at(*at(x)) for x in (a, b)]
                  + [sh.frame.under(c) for c in sh.frame.breaks])
        z = PITCH / 2
        while z < top and z < 60.0:
            for x0, x1 in _spans(sh, at, a, b, z, holes):
                p, q = at(x0), at(x1)
                P, Q = (p[0] + nx * d, p[1] + ny * d), (q[0] + nx * d, q[1] + ny * d)
                z0, z1 = z - h / 2, z + h / 2
                # the face that looks into the room has the room on its right going p -> q
                f, g = (Q, P) if fwd else (P, Q)
                part.wallrect(f, g, z0, z1, x0, x1, "steel")
                for lvl, up in ((z1, True), (z0, False)):
                    quad = [p, q, Q, P]
                    if W._area(quad) < 0:
                        quad.reverse()
                    part.flat(quad, lvl, "steel", "", up, p, (s.dx, s.dy))
                for i, o in ((p, P), (Q, q)):                     # its two ends
                    e = (i, o) if not fwd else (o, i)
                    part.wallrect(e[0], e[1], z0, z1, 0.0, d, "steel")
            z += PITCH
    return part.lift(T.wall_level.get(w.id, 0.0))


# ----------------------------------------------------------------------------------------------------------------------
# the solar panels
# ----------------------------------------------------------------------------------------------------------------------

def _plane(V, UV):
    """A flat face's own map: (origin, the direction of u, of v) with point = origin + u * U + v * V – None when its
    corners lie on one line."""
    (u0, v0), p0 = UV[0], V[0]
    n = len(V)
    best = (0.0, None)
    for i in range(1, n):
        for k in range(i + 1, n):
            a, b = UV[i][0] - u0, UV[i][1] - v0
            c, d = UV[k][0] - u0, UV[k][1] - v0
            det = a * d - b * c
            if abs(det) > best[0]:
                best = (abs(det), (i, k, a, b, c, d, det))
    if best[1] is None or best[0] < 1e-6:
        return None
    i, k, a, b, c, d, det = best[1]
    e = [V[i][m] - p0[m] for m in range(3)]
    f = [V[k][m] - p0[m] for m in range(3)]
    U = [(e[m] * d - f[m] * b) / det for m in range(3)]
    Vv = [(f[m] * a - e[m] * c) / det for m in range(3)]
    o = [p0[m] - U[m] * u0 - Vv[m] * v0 for m in range(3)]
    return o, U, Vv


def _width(poly, v: float):
    """The convex polygon's stretch of u at height ``v``."""
    us = []
    for i in range(len(poly)):
        (u0, v0), (u1, v1) = poly[i], poly[(i + 1) % len(poly)]
        if abs(v1 - v0) < 1e-9:
            if abs(v - v0) < 1e-6:
                us += [u0, u1]
        elif min(v0, v1) - 1e-9 <= v <= max(v0, v1) + 1e-9:
            us.append(u0 + (u1 - u0) * (v - v0) / (v1 - v0))
    return (min(us), max(us)) if us else None


def field(poly, edge: float = EDGE, row: float = MODULE[1], tall: float | None = None):
    """The biggest field of whole modules in a convex polygon of (u, v): (u of its left side, v of its foot, modules side
    by side, rows), the paths of ``BLOCK`` counted; None when not two modules fit. ``row`` = from one row's foot to the
    next, ``tall`` = what the last row takes."""
    tall = row if tall is None else tall
    lo, hi = min(p[1] for p in poly) + edge, max(p[1] for p in poly) - edge
    best = None
    steps = max(1, min(int((hi - lo) / 0.5) + 1, 60))
    for k in range(steps):
        v0 = lo + k * 0.5
        n = 0
        while v0 + n * row + tall <= hi + 1e-9 and n < 200:
            n += 1
            a, b = _width(poly, v0 - edge * 0.5), _width(poly, v0 + (n - 1) * row + tall + edge * 0.5)
            if a is None or b is None:
                continue
            u0, u1 = max(a[0], b[0]) + edge, min(a[1], b[1]) - edge
            room = u1 - u0
            m = int(room / MODULE[0] + 1e-9)
            while m > 0 and m * MODULE[0] + (m - 1) // BLOCK * PATH > room + 1e-9:
                m -= 1
            if m * n >= 2 and (best is None or m * n > best[2] * best[3]):
                used = m * MODULE[0] + (m - 1) // BLOCK * PATH
                best = (u0 + (room - used) / 2, v0, m, n)
    return best


def _box(part, o, U, Vv, u0, v0, wide, deep, lift0=0.0, lift1=0.0) -> None:
    """A field of modules as one thin box over a roof's face: its foot at (u0, v0), ``wide`` along u, ``deep`` up v;
    ``lift0`` / ``lift1`` = how much its foot and its head stand higher than on a sloping roof."""
    nx = U[1] * Vv[2] - U[2] * Vv[1], U[2] * Vv[0] - U[0] * Vv[2], U[0] * Vv[1] - U[1] * Vv[0]
    L = math.sqrt(sum(c * c for c in nx)) or 1.0
    N = [c / L * (1.0 if nx[2] >= 0 else -1.0) for c in nx]
    turned = nx[2] < 0                               # u x v looks down (a slope whose v runs the other way)

    def at(u, v, h):
        return tuple(o[m] + U[m] * u + Vv[m] * v + N[m] * h for m in range(3))
    c = [(u0, v0, lift0), (u0 + wide, v0, lift0), (u0 + wide, v0 + deep, lift1), (u0, v0 + deep, lift1)]
    low = [at(u, v, FEET + e) for u, v, e in c]
    top = [at(u, v, FEET + THICK + e) for u, v, e in c]
    slant = math.hypot(deep, lift1 - lift0)
    uv = [(0.0, 0.0), (wide, 0.0), (wide, slant), (0.0, slant)]
    under = low[::-1]
    if turned:
        top, uv, low = top[::-1], uv[::-1], low[::-1]
        under = low[::-1]
    part.poly(top, uv, "roof_out", SOLAR_LOOK)
    part.auto(under, "hardware")
    for i in range(4):
        k = (i + 1) % 4
        part.auto((low[i], low[k], top[k], top[i]), "hardware")


def _solar(T, sh) -> W.Part:
    rid = sh.r.id
    part = W.Part(f"solar {rid}", "roof")
    roof = W._build_roof(T, sh, False)[0]
    flat = sh.r.roof == "flat"
    boxes = 0
    for V, UV, kind, _m in roof.faces():
        if kind != "roof_out" or len(V) < 3:
            continue
        got = _plane(V, UV)
        if got is None:
            continue
        o, U, Vv = got
        if flat:                                     # rows tilted to the south (-y), whatever way the roof's v runs
            deep = MODULE[1] * math.cos(math.radians(TILT))
            f = field(UV, EDGE_FLAT, max(ROW, deep + 0.3), deep)
            rise = MODULE[1] * math.sin(math.radians(TILT))
            up = (0.0, rise) if Vv[1] >= 0 else (rise, 0.0)
        else:
            f = field(UV)
        if f is None:
            continue
        u0, v0, m, n = f
        at = u0
        while m > 0 and boxes < MOST:
            k = min(m, BLOCK)
            if flat:
                for i in range(n):
                    _box(part, o, U, Vv, at, v0 + i * max(ROW, deep + 0.3), k * MODULE[0], deep, *up)
                    boxes += 1
            else:
                _box(part, o, U, Vv, at, v0, k * MODULE[0], n * MODULE[1])
                boxes += 1
            at += k * MODULE[0] + PATH
            m -= k
    return part.lift(T.room_level.get(rid, 0.0))


# ----------------------------------------------------------------------------------------------------------------------
# the add-on
# ----------------------------------------------------------------------------------------------------------------------

def plan(T, detail: str) -> dict:
    if detail != "full":
        return {}
    out = {}
    for wid, w in T.walls.items():
        if _wears(w.lining, RAILS_LOOK) and wid in T.of_wall and _rail_sides(T, w):
            out[f"rails {wid}"] = lambda w=w: _build_rails(T, w)
    for sh in T.shapes:
        if _wears(sh.r.roof_material, SOLAR_LOOK) and sh.r.roof != "open":
            part = _solar(T, sh)
            if part.N:                               # a roof too small for two modules: none
                out[f"solar {sh.r.id}"] = lambda part=part: part
    return out


def changes(T, rooms: set, **_items) -> set:
    out = {f"solar {rid}" for rid in rooms}
    for sh in T.shapes:
        if sh.r.id in rooms:
            out |= {f"rails {wid}" for wid in T.loop_walls(sh)}
            out |= {f"rails {T.segs[j].wall.id}" for j, _f in sh.spurs}
    return out


def check(ws, T) -> list:
    out = []
    for sh in T.shapes:
        if _wears(sh.r.roof_material, SOLAR_LOOK) and sh.r.roof != "open" and not _solar(T, sh).N:
            name = f"\"{W._q(sh.r.name)}\"" if sh.r.name else "A room"
            out.append(W.Problem("solar_small", f"{name}: between the roof's edges and its roof lights there is no room "
                                                f"for two solar panels – it shows the roof without them.", ("room", sh.r.id), {}, False))
    return out
