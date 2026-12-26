"""Study 0755 prototype: a building's settings drawn at three levels, as the workshop's own ``Part`` (task 0618).

Using 0618's ``Part`` (faces with a surface kind + a material choice, UVs in metres) means a generated house takes
0621's looks exactly as a workshop does – the same ``KINDS``, the same choice strings. Levels:

- ``block``: the outline pulled up to the eaves + the roof. No windows. ~20–80 triangles.
- ``light``: the block + every window / door as a flat dark pane just in front of the wall, chimneys. Seen from the
  next street.
- ``full``: walls with real holes, reveals, frames set back, glass, sills, door leaves, plinth, gutters, dormers, porch,
  annex, bay windows. Up close and for the inside.

Everything in the building's own frame (metres, z up, the ground at z = 0); ``place`` moves it to ``at`` / ``turn``.
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
from fresing_render.core import workshop as W  # noqa: E402  – 0618's Part (read from main, not copied)

import geom as G  # noqa: E402

LEVELS = ("block", "light", "full")


class Part(W.Part):
    """0618's Part (it has __slots__) with a per-face ``tags`` list beside it."""

    def __init__(self, name="", group=""):
        super().__init__(name, group)
        self.tags = []


def _uv(pts, nrm):
    nx, ny, nz = nrm
    if abs(nz) > 0.7:
        return [(p[0], p[1]) for p in pts]
    h = math.hypot(nx, ny) or 1.0
    tx, ty = -ny / h, nx / h
    return [(p[0] * tx + p[1] * ty, p[2]) for p in pts]


def _normal(pts):
    # Newell
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % n]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return (nx / L, ny / L, nz / L)


class Builder:
    def __init__(self, d):
        self.d = d
        self.p = Part(d.get("name", "building"), "walls")
        self.p.tags = []         # per face: what a camera may leave out ("outer:<side>", "roof", ...)
        self.tag = ""

    def face(self, pts, kind, m=""):
        pts = [tuple(float(c) for c in p) for p in pts]
        self.p.poly(pts, _uv(pts, _normal(pts)), kind, m)
        self.p.tags.append(self.tag)

    def box(self, x0, y0, z0, x1, y1, z1, kind, m="", bottom=False):
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if bottom:
            f.append((3, 2, 1, 0))
        for q in f:
            self.face([c[i] for i in q], kind, m)

    def obox(self, origin, ux, uy, sx, sy, z0, z1, kind, m="", on_wall=False):
        """A box on the floor turned along unit vector ux (uy its left)."""
        ox, oy = origin
        P = lambda a, b, z: (ox + ux[0] * a + uy[0] * b, oy + ux[1] * a + uy[1] * b, z)  # noqa: E731
        c = [P(0, 0, z0), P(sx, 0, z0), P(sx, sy, z0), P(0, sy, z0), P(0, 0, z1), P(sx, 0, z1), P(sx, sy, z1),
             P(0, sy, z1)]
        left = ux[0] * uy[1] - ux[1] * uy[0] < 0      # uy to the right of ux: the faces would point inwards
        for q in [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            if on_wall and q == (0, 1, 5, 4):
                continue          # the side against a wall is not drawn (it would face into the house)
            pts = [c[i] for i in q]
            self.face(pts[::-1] if left else pts, kind, m)


# ------------------------------------------------------------------------------------------------------------- roofs

def roof_top(d) -> float:
    """The highest point of the roof above the ground."""
    r = d["roof"]
    h = d["eaves"]
    if r["type"] == "flat" or not r["parts"]:
        return h + 0.3
    t = math.tan(math.radians(r["pitch"]))
    best = h
    for p in r["parts"]:
        x0, y0, x1, y1 = p["rect"]
        span = (y1 - y0) if p["ridge"] == "x" else (x1 - x0)
        best = max(best, h + (span if r["type"] == "mono" else span / 2) * t)
    return best


def _on_party(d, axis, v, tol=0.02):
    """Is there a party wall on the line ``axis`` = v (x = v or y = v) of the building's frame?"""
    o = d["outline"]
    k = 0 if axis == "x" else 1
    for i, e in enumerate(d["edges"]):
        if e["role"] != "party":
            continue
        a, b = o[i], o[(i + 1) % len(o)]
        if abs(a[k] - v) < tol and abs(b[k] - v) < tol:
            return True
    return False


def _roof(B: Builder, d, level):
    r = d["roof"]
    h = d["eaves"]
    m = d["roof_mat"]
    o = r["overhang"] if level != "block" else 0.0
    outline = [tuple(p) for p in d["outline"]]
    holes = [[tuple(p) for p in hh] for hh in d.get("holes", [])]
    if r["type"] == "flat" or not r["parts"]:
        par = 0.0 if level == "block" else 0.3
        pts, tris = G.triangulate(outline, holes)
        for a, b, c in tris:
            B.face([(*pts[a], h), (*pts[b], h), (*pts[c], h)], "roof_out", m)
        if par:
            for poly in [outline] + holes:
                for (ax, ay), (bx, by) in G.edges(poly):
                    B.face([(ax, ay, h), (bx, by, h), (bx, by, h + par), (ax, ay, h + par)], "wall_out", d["walls"])
                    # inner face of the parapet (seen from above) and its coping
                    nx, ny = G.outward(((ax, ay), (bx, by)))
                    ix, iy = -nx * 0.25, -ny * 0.25
                    B.face([(bx + ix, by + iy, h), (ax + ix, ay + iy, h), (ax + ix, ay + iy, h + par),
                            (bx + ix, by + iy, h + par)], "wall_out", d["walls"])
                    B.face([(ax, ay, h + par), (bx, by, h + par), (bx + ix, by + iy, h + par),
                            (ax + ix, ay + iy, h + par)], "trim", "")
        return
    t = math.tan(math.radians(r["pitch"]))
    for p in r["parts"]:
        x0, y0, x1, y1 = p["rect"]
        along_x = p["ridge"] == "x"
        if not along_x:      # draw in a frame where the ridge runs along x: swap x and y
            x0, y0, x1, y1 = y0, x0, y1, x1

        def P(x, y, z, sw=not along_x):
            return (y, x, z) if sw else (x, y, z)

        L, S = x1 - x0, y1 - y0
        ym = (y0 + y1) / 2
        # no overhang over a neighbour's roof: a gable end on a party wall stops at the wall (breaker 10)
        ax = "x" if along_x else "y"
        oa = 0.0 if _on_party(d, ax, x0) else o
        ob = 0.0 if _on_party(d, ax, x1) else o
        if r["type"] == "mono":
            top = h + S * t
            zlo, zhi = h - o * t, top + o * t
            q = [P(x0 - o, y0 - o, zlo), P(x1 + o, y0 - o, zlo), P(x1 + o, y1 + o, zhi), P(x0 - o, y1 + o, zhi)]
            B.face(q if along_x else q[::-1], "roof_out", m)
            for xx, flip in ((x0, True), (x1, False)):
                tri = [P(xx, y0, h), P(xx, y1, h), P(xx, y1, top)]
                B.face(tri[::-1] if flip == along_x else tri, "wall_out", d["walls"])
            back = [P(x1, y1, h), P(x0, y1, h), P(x0, y1, top), P(x1, y1, top)]
            B.face(back if along_x else back[::-1], "wall_out", d["walls"])
            continue
        rise = S / 2 * t
        zr = h + rise
        ze = h - o * t
        if r["type"] == "hip":
            inset = min(S / 2, L / 2)
            rx0, rx1 = x0 + inset, x1 - inset
            s1 = [P(x0 - oa, y0 - o, ze), P(x1 + ob, y0 - o, ze), P(rx1, ym, zr), P(rx0, ym, zr)]
            s2 = [P(x1 + ob, y1 + o, ze), P(x0 - oa, y1 + o, ze), P(rx0, ym, zr), P(rx1, ym, zr)]
            e1 = [P(x0 - oa, y1 + o, ze), P(x0 - oa, y0 - o, ze), P(rx0, ym, zr)]
            e2 = [P(x1 + ob, y0 - o, ze), P(x1 + ob, y1 + o, ze), P(rx1, ym, zr)]
            for f in (s1, s2, e1, e2):
                B.face(f if along_x else f[::-1], "roof_out", m)
        else:
            s1 = [P(x0 - oa, y0 - o, ze), P(x1 + ob, y0 - o, ze), P(x1 + ob, ym, zr), P(x0 - oa, ym, zr)]
            s2 = [P(x1 + ob, y1 + o, ze), P(x0 - oa, y1 + o, ze), P(x0 - oa, ym, zr), P(x1 + ob, ym, zr)]
            for f in (s1, s2):
                B.face(f if along_x else f[::-1], "roof_out", m)
            g1 = [P(x0, y1, h), P(x0, y0, h), P(x0, ym, zr)]
            g2 = [P(x1, y0, h), P(x1, y1, h), P(x1, ym, zr)]
            for f in (g1, g2):
                B.face(f if along_x else f[::-1], "wall_out", d["walls"])
            if level == "full" and o:
                # the roof's edge: a board under the verge and a gutter along each eave
                for yy, sgn in ((y0 - o, -1), (y1 + o, 1)):
                    gx0, gx1 = x0 - oa, x1 + ob
                    a, b = (gx0, yy), (gx1, yy)
                    zz = ze
                    gw = 0.12
                    q = [P(gx0, yy, zz - 0.12), P(gx1, yy, zz - 0.12), P(gx1, yy + sgn * gw, zz - 0.12),
                         P(gx0, yy + sgn * gw, zz - 0.12)]
                    B.face(q if (sgn < 0) == along_x else q[::-1], "gutter", "")
                    q = [P(gx0, yy + sgn * gw, zz - 0.12), P(gx1, yy + sgn * gw, zz - 0.12),
                         P(gx1, yy + sgn * gw, zz), P(gx0, yy + sgn * gw, zz)]
                    B.face(q if (sgn > 0) == along_x else q[::-1], "gutter", "")


# ------------------------------------------------------------------------------------------------------------- walls

def _openings(d, i, L, storey):
    """(letter, u0, u1, z0, z1) of every opening of wall i on that storey; u along the wall from its first corner."""
    e = d["edges"][i]
    out = []
    if not e["bays"]:
        return out
    bw = L / e["bays"]
    win = d["win"]
    base = d["plinth"] + storey * d["storey_h"] if storey != "a" else d["eaves"] + 0.2
    line = e["lines"][storey] if storey != "a" else ""
    for b, ch in enumerate(line):
        mid = (b + 0.5) * bw
        if ch == "W":
            w = min(win["w"], bw - 0.4)
            z0 = base + win["sill"]
            z1 = min(z0 + win["h"], base + d["storey_h"] - 0.25)
        elif ch == "B":
            w, z0, z1 = min(1.0, bw - 0.4), base, base + 2.3
        elif ch == "D":
            w, z0, z1 = min(d.get("door_w", 0.95), bw - 0.3), base, base + 2.3
            if storey == 0:
                z0 = 0.0 if d["plinth"] < 0.05 else base
        elif ch == "S":
            w, z0, z1 = bw - 0.5, base + 0.35, base + d["storey_h"] - 0.5
        elif ch == "R":
            w, z0, z1 = min(4.0, bw - 0.6), 0.0, min(4.2, d["eaves"] - 0.6)
        else:
            continue
        if w <= 0.3:
            continue
        out.append((ch, mid - w / 2, mid + w / 2, z0, z1))
    return out


def _wall(B: Builder, d, a, b, i, level, hole_wall=False):
    L = G.length((a, b))
    if L < 1e-6:
        return
    ux, uy = G.direction((a, b))
    nx, ny = G.outward((a, b))
    if hole_wall:        # an inner yard's wall: its outside faces into the yard (the hole is cw already)
        pass
    h = d["eaves"]
    mwall = d["walls"]
    B.tag = "yard" if i is None else f"outer:{side_of(d, i)}"

    def P(u, z, depth=0.0):
        return (a[0] + ux * u - nx * depth, a[1] + uy * u - ny * depth, z)

    def quad(u0, u1, z0, z1, kind=("wall_out"), depth=0.0):
        if u1 - u0 > 1e-6 and z1 - z0 > 1e-6:
            B.face([P(u0, z0, depth), P(u1, z0, depth), P(u1, z1, depth), P(u0, z1, depth)], kind, mwall)

    if level == "block" or hole_wall and level == "block":
        quad(0, L, 0, h)
        return
    ops = []
    if i is not None:
        for st in range(d["storeys"]):
            ops += _openings(d, i, L, st)
        if d["attic"] and d["edges"][i]["attic"]:
            # one or two windows in the gable, above the eaves
            w = min(1.0, L / 4)
            ops.append(("A", L / 2 - w / 2, L / 2 + w / 2, h + 0.4, h + 1.4))
    if level == "light":
        quad(0, L, 0, h)
        if d["plinth"] > 0 or True:
            pass
        for ch, u0, u1, z0, z1 in ops:
            kind = "leaf" if ch in "DR" else "glass"
            m = d["door_colour"] if ch == "D" else ""
            B.face([(*P(u0, z0, -0.02)[:2], z0), (*P(u1, z0, -0.02)[:2], z0), (*P(u1, z1, -0.02)[:2], z1),
                    (*P(u0, z1, -0.02)[:2], z1)], kind, m)
        return
    # full: the wall cut round every opening (columns between openings, strips above / below each)
    ops_wall = [o for o in ops if o[3] < h - 0.05]
    us = sorted({0.0, L} | {o[1] for o in ops_wall} | {o[2] for o in ops_wall})
    pl = min(0.5, d["plinth"] + 0.3)
    for k in range(len(us) - 1):
        u0, u1 = us[k], us[k + 1]
        here = [o for o in ops_wall if o[1] < (u0 + u1) / 2 < o[2]]
        zs = sorted({0.0, h} | {o[3] for o in here} | {o[4] for o in here})
        for j in range(len(zs) - 1):
            z0, z1 = zs[j], zs[j + 1]
            if any(o[3] <= (z0 + z1) / 2 <= o[4] for o in here):
                continue
            # the plinth band at the foot
            if z0 < pl:
                quad(u0, u1, z0, min(z1, pl), "plinth")
                if z1 > pl:
                    quad(u0, u1, pl, z1)
            else:
                quad(u0, u1, z0, z1)
    for ch, u0, u1, z0, z1 in ops:
        if ch == "A":      # gable window: a pane on the gable (drawn by the roof as one triangle)
            B.face([(*P(u0, z0, -0.03)[:2], z0), (*P(u1, z0, -0.03)[:2], z0), (*P(u1, z1, -0.03)[:2], z1),
                    (*P(u0, z1, -0.03)[:2], z1)], "frame", d["frames"])
            B.face([(*P(u0 + 0.06, z0 + 0.06, -0.035)[:2], z0 + 0.06), (*P(u1 - 0.06, z0 + 0.06, -0.035)[:2], z0 + 0.06),
                    (*P(u1 - 0.06, z1 - 0.06, -0.035)[:2], z1 - 0.06), (*P(u0 + 0.06, z1 - 0.06, -0.035)[:2], z1 - 0.06)],
                   "glass", "")
            continue
        dep = 0.10 if ch in "WSB" else 0.08
        # reveals
        B.face([P(u0, z0, 0), P(u0, z1, 0), P(u0, z1, dep), P(u0, z0, dep)], "reveal", mwall)
        B.face([P(u1, z1, 0), P(u1, z0, 0), P(u1, z0, dep), P(u1, z1, dep)], "reveal", mwall)
        B.face([P(u0, z1, 0), P(u1, z1, 0), P(u1, z1, dep), P(u0, z1, dep)], "reveal", mwall)
        B.face([P(u1, z0, 0), P(u0, z0, 0), P(u0, z0, dep), P(u1, z0, dep)], "reveal", mwall)
        f = 0.07
        # the frame: a ring at the reveal's back
        for (a0, a1, b0, b1) in ((u0, u1, z0, z0 + f), (u0, u1, z1 - f, z1), (u0, u0 + f, z0 + f, z1 - f),
                                 (u1 - f, u1, z0 + f, z1 - f)):
            quad(a0, a1, b0, b1, "frame", dep)
            B.p.M[-1] = d["frames"]
        if ch in "DR":
            quad(u0 + f, u1 - f, z0 + f * (0 if ch == "R" else 0), z1 - f, "leaf", dep + 0.02)
            B.p.M[-1] = d["door_colour"] if ch == "D" else ""
        else:
            quad(u0 + f, u1 - f, z0 + f, z1 - f, "glass", dep + 0.01)
            # a dark "room" 0.6 m behind the glass, so a window does not show the back of the other walls (left out
            # when the inside is drawn: tag "fake")
            tg = B.tag
            B.tag = "fake"
            quad(u0, u1, z0, z1, "furniture", dep + 0.6)
            B.p.M[-1] = "room_dark"
            B.tag = tg
            if ch == "W" and u1 - u0 > 1.1:          # a middle post
                um = (u0 + u1) / 2
                quad(um - 0.03, um + 0.03, z0 + f, z1 - f, "frame", dep - 0.005)
                B.p.M[-1] = d["frames"]
        if ch in "W":
            # a sill sticking out 4 cm
            s0, s1 = u0 - 0.05, u1 + 0.05
            B.face([P(s0, z0, -0.05), P(s1, z0, -0.05), P(s1, z0, dep), P(s0, z0, dep)], "trim", "")
            B.face([P(s0, z0 - 0.06, -0.05), P(s1, z0 - 0.06, -0.05), P(s1, z0, -0.05), P(s0, z0, -0.05)], "trim", "")


def _party_x(d, x):
    """A party wall of the house runs along x = const here."""
    o = [tuple(p) for p in d["outline"]]
    return any(e["role"] == "party" and abs(o[i][0] - x) < 1e-3 and abs(o[(i + 1) % len(o)][0] - x) < 1e-3
               for i, e in enumerate(d["edges"][:len(o)]))


def _extras(B: Builder, d, level):
    x = d["extras"]
    top = roof_top(d)
    for cx, cy in x["chimneys"]:
        B.box(cx - 0.3, cy - 0.25, d["eaves"], cx + 0.3, cy + 0.25, top + 0.8, "wall_out", d["walls"])
    if level != "full":
        return
    o = [tuple(p) for p in d["outline"]]
    for an in x["annex"]:
        x0, y0, x1, y1 = an["rect"]
        hh = d["plinth"] + 2.9
        sub = {"walls": d["walls"], "eaves": hh}
        c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for (ax, ay), (bx, by) in ((c[1], c[2]), (c[2], c[3]), (c[3], c[0])):   # not the side on the house (breaker 5)
            B.face([(ax, ay, 0), (bx, by, 0), (bx, by, hh), (ax, ay, hh)], "wall_out", d["walls"])
        B.face([(x0, y0, hh), (x1, y0, hh), (x1, y1, hh), (x0, y1, hh)], "roof_out", "bitumen")
        # the coping round the extension's roof – no face against the house's wall
        # no overhang over a party line (breaker round 2: it poked 5 cm into the neighbour's coping)
        pl = 0.0 if _party_x(d, x0) else 0.05
        pr = 0.0 if _party_x(d, x1) else 0.05
        c2 = [(x0 - pl, y0), (x1 + pr, y0), (x1 + pr, y1 + 0.05), (x0 - pl, y1 + 0.05)]
        for (ax, ay), (bx, by) in ((c2[1], c2[2]), (c2[2], c2[3]), (c2[3], c2[0])):
            B.face([(ax, ay, hh), (bx, by, hh), (bx, by, hh + 0.25), (ax, ay, hh + 0.25)], "trim", "")
        B.face([(x0 - pl, y0, hh + 0.25), (x1 + pr, y0, hh + 0.25), (x1 + pr, y1 + 0.05, hh + 0.25),
                (x0 - pl, y1 + 0.05, hh + 0.25)], "trim", "")
        # a glass door in the back of the annex
        w = min(2.4, (x1 - x0) - 1)
        xm = (x0 + x1) / 2
        B.face([(xm - w / 2, y1 + 0.01, d["plinth"]), (xm + w / 2, y1 + 0.01, d["plinth"]),
                (xm + w / 2, y1 + 0.01, d["plinth"] + 2.3), (xm - w / 2, y1 + 0.01, d["plinth"] + 2.3)][::-1],
               "glass", "")
    for dm in x["dormers"]:
        i = dm["edge"]
        a, b = o[i], o[(i + 1) % len(o)]
        ux, uy = G.direction((a, b))
        nx, ny = G.outward((a, b))
        u0 = dm["at"] - dm["w"] / 2
        r = d["roof"]
        t = math.tan(math.radians(r["pitch"]))
        back = 1.4 / t + 0.6
        org = (a[0] + ux * u0 - nx * 0.8, a[1] + uy * u0 - ny * 0.8)
        z0 = d["eaves"] + 0.8 * t
        B.obox(org, (ux, uy), (-nx, -ny), dm["w"], back, z0 - 0.3, z0 + 1.5, "wall_out", "render white")
        B.obox((org[0] + nx * 0.1 - ux * 0.1, org[1] + ny * 0.1 - uy * 0.1), (ux, uy), (-nx, -ny), dm["w"] + 0.2,
               back + 0.1, z0 + 1.5, z0 + 1.65, "trim", "")
        # its window: a dark pane (the room behind) and the glass in front
        B.face([(org[0] + ux * 0.15 + nx * 0.005, org[1] + uy * 0.15 + ny * 0.005, z0 + 0.1),
                (org[0] + ux * (dm["w"] - 0.15) + nx * 0.005, org[1] + uy * (dm["w"] - 0.15) + ny * 0.005, z0 + 0.1),
                (org[0] + ux * (dm["w"] - 0.15) + nx * 0.005, org[1] + uy * (dm["w"] - 0.15) + ny * 0.005, z0 + 1.3),
                (org[0] + ux * 0.15 + nx * 0.005, org[1] + uy * 0.15 + ny * 0.005, z0 + 1.3)], "furniture", "room_dark")
        B.face([(org[0] + ux * 0.15 + nx * 0.01, org[1] + uy * 0.15 + ny * 0.01, z0 + 0.1),
                (org[0] + ux * (dm["w"] - 0.15) + nx * 0.01, org[1] + uy * (dm["w"] - 0.15) + ny * 0.01, z0 + 0.1),
                (org[0] + ux * (dm["w"] - 0.15) + nx * 0.01, org[1] + uy * (dm["w"] - 0.15) + ny * 0.01, z0 + 1.3),
                (org[0] + ux * 0.15 + nx * 0.01, org[1] + uy * 0.15 + ny * 0.01, z0 + 1.3)], "glass", "")
    if x["porch"] is not None:
        i = x["porch"]
        a, b = o[i], o[(i + 1) % len(o)]
        L = G.length((a, b))
        for ch, u0, u1, z0, z1 in _openings(d, i, L, 0):
            if ch == "D":
                ux, uy = G.direction((a, b))
                nx, ny = G.outward((a, b))
                org = (a[0] + ux * (u0 - 0.3), a[1] + uy * (u0 - 0.3))
                B.obox(org, (ux, uy), (nx, ny), (u1 - u0) + 0.6, 1.0, z1 + 0.15, z1 + 0.3, "trim", "", on_wall=True)
                B.obox((org[0] + nx * 0.0, org[1] + ny * 0.0), (ux, uy), (nx, ny), (u1 - u0) + 0.6, 0.9, 0, d["plinth"]
                       if d["plinth"] > 0.03 else 0.02, "plinth", d["walls"], on_wall=True)
                break
    for bw in x["bay_windows"]:
        i = bw["edge"]
        a, b = o[i], o[(i + 1) % len(o)]
        L = G.length((a, b))
        e = d["edges"][i]
        bwid = L / e["bays"]
        ux, uy = G.direction((a, b))
        nx, ny = G.outward((a, b))
        u0 = bwid * bw["bay"] + 0.15
        org = (a[0] + ux * u0, a[1] + uy * u0)
        B.obox(org, (ux, uy), (nx, ny), bwid - 0.3, 0.7, 0, d["plinth"] + 0.8, "wall_out", d["walls"], on_wall=True)
        B.obox(org, (ux, uy), (nx, ny), bwid - 0.3, 0.7, d["plinth"] + 0.8, d["plinth"] + 2.3, "glass", "",
               on_wall=True)
        B.obox((org[0] - ux * 0.05, org[1] - uy * 0.05), (ux, uy), (nx, ny), bwid - 0.2, 0.75, d["plinth"] + 2.3,
               d["plinth"] + 2.5, "roof_out", d["roof_mat"])


def build(d: dict, level: str = "full") -> W.Part:
    if level not in LEVELS:
        raise ValueError(level)
    B = Builder(d)
    o = [tuple(p) for p in d["outline"]]
    for i, (a, b) in enumerate(G.edges(o)):
        _wall(B, d, a, b, i, level)
    for h in d.get("holes", []):
        h = [tuple(p) for p in h]
        for a, b in G.edges(h):
            _wall(B, d, a, b, None, level, hole_wall=True)
    B.tag = "roof"
    _roof(B, d, level)
    B.tag = "extra"
    _extras(B, d, level)
    return B.p


def side_of(d, i):
    """front / back / left / right of outline edge i, by its outward normal in the building's frame."""
    o = d["outline"]
    nx, ny = G.outward((tuple(o[i]), tuple(o[(i + 1) % len(o)])))
    if abs(ny) >= abs(nx):
        return "front" if ny < 0 else "back"
    return "left" if nx < 0 else "right"


def clip(part: W.Part, zmax: float = None, drop=()) -> W.Part:
    """A copy of the part without the faces whose tag starts with one in ``drop``, every face cut at z = zmax (the
    doll's house: everything above the floor's ceiling left out)."""
    q = Part(part.name, part.group)
    q.tags = []
    k = 0
    for f, n in enumerate(part.N):
        pts, uvs = part.V[k:k + n], part.UV[k:k + n]
        k += n
        tag = part.tags[f] if getattr(part, "tags", None) else ""
        if any(tag.startswith(t) for t in drop):
            continue
        if zmax is not None:
            out, ouv = [], []
            for j in range(n):
                a, b = pts[j], pts[(j + 1) % n]
                ua, ub = uvs[j], uvs[(j + 1) % n]
                ina, inb = a[2] <= zmax + 1e-9, b[2] <= zmax + 1e-9
                if ina:
                    out.append(a)
                    ouv.append(ua)
                if ina != inb:
                    t = (zmax - a[2]) / (b[2] - a[2])
                    out.append(tuple(a[c] + (b[c] - a[c]) * t for c in range(3)))
                    ouv.append(tuple(ua[c] + (ub[c] - ua[c]) * t for c in range(2)))
            if len(out) < 3:
                continue
            pts, uvs = out, ouv
        q.poly(pts, uvs, part.K[f], part.M[f])
        q.tags.append(tag)
    return q


def triangles(part: W.Part) -> int:
    return sum(n - 2 for n in part.N)


def place(part: W.Part, d: dict) -> W.Part:
    """The part moved into the scene: turned by ``turn`` about the frame's origin, then moved to ``at``."""
    a = math.radians(d["turn"])
    c, s = math.cos(a), math.sin(a)
    ox, oy = d["at"]
    q = Part(part.name, part.group)
    q.V = [(x * c - y * s + ox, x * s + y * c + oy, z) for x, y, z in part.V]
    q.UV, q.N, q.K, q.M = part.UV, part.N, part.K, part.M
    q.tags = getattr(part, "tags", [])
    return q
