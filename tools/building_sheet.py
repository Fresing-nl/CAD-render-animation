#!/usr/bin/env python3
"""A drawn sheet of buildings from the number generator (task 1018a), without Blender: a line drawing in flat colours, so one
sees at a glance whether a kind or a style is right.

    ~/venv/bin/python tools/building_sheet.py out.png                              every kind in every style, one number each
    ~/venv/bin/python tools/building_sheet.py out.png --kind row --style it_old_town --count 12
    ~/venv/bin/python tools/building_sheet.py out.png --kind church --count 6 --back      seen from behind

Flat colours with outlines and a true depth test: a hole in a roof or a wall is seen as a hole."""

from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fresing_render.core import building as B                       # noqa: E402
from fresing_render.core import building_gen as G                   # noqa: E402
from fresing_render.core import building_kinds as K                 # noqa: E402
from fresing_render.core import building_shape as S                 # noqa: E402
from fresing_render.core import building_styles as ST               # noqa: E402

NAMED = {"red": "#a4553f", "brown": "#7a5646", "dark": "#4b4644", "yellow": "#cdb27a", "white": "#eeeae0", "cream": "#e2d6b8",
         "grey": "#a3a29c", "black": "#2c2c2e", "oak": "#9a7348", "green": "#4c6b4a", "blue": "#4a6485", "orange": "#c4703f"}
FAMILY = {"sheet": "#9aa3a8", "glass": "#a9c4cf", "slate": "#59616a", "reed": "#a38f66", "gravel": "#b3aea2", "bitumen": "#55534f"}
GLASS, LINE = "#5d7684", (46, 42, 40)


def colour(look: str) -> tuple:
    head, *rest = (look or "render grey").split()
    for w in rest:
        if w.startswith("#"):
            return rgb(w)
        if w in NAMED:
            return rgb(NAMED[w])
    return rgb(FAMILY.get(head, "#b9b2a6"))


def rgb(x: str) -> tuple:
    return tuple(int(x[i:i + 2], 16) for i in (1, 3, 5))


class View:
    """Looks at the model from front right (or back left) and above, without perspective."""

    def __init__(self, w: int, h: int, box, turn: float = 32.0, tilt: float = 24.0, over: int = 2):
        self.w, self.h = w * over, h * over
        self.over = over
        self.rgb = np.full((self.h, self.w, 3), 250, np.uint8)
        self.z = np.full((self.h, self.w), -1e9)
        a, b = math.radians(turn), math.radians(tilt)
        self.r = (math.cos(a), math.sin(a), 0.0)
        self.to = (-math.sin(a) * math.cos(b) * -1, -math.cos(a) * math.cos(b), math.sin(b))        # towards the eye
        self.r = (math.cos(a), math.sin(a), 0.0)
        self.to = (math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))
        self.up = (-math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(b))
        self.k, self.ox, self.oy = 1.0, 0.0, 0.0
        (x0, y0, z0), (x1, y1, z1) = box
        q = [self._at((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        us, vs = [p[0] for p in q], [p[1] for p in q]
        self.k = min(self.w * 0.94 / (max(us) - min(us)), self.h * 0.9 / (max(vs) - min(vs)))
        self.ox = self.w / 2 - self.k * (max(us) + min(us)) / 2
        self.oy = self.h / 2 - self.k * (max(vs) + min(vs)) / 2

    def _at(self, p) -> tuple:
        u = sum(a * b for a, b in zip(p, self.r))
        v = -sum(a * b for a, b in zip(p, self.up))
        return u * self.k + self.ox, v * self.k + self.oy, sum(a * b for a, b in zip(p, self.to))

    def face(self, points, col, line=True, holes=(), lift: float = 0.0, shade: bool = True) -> None:
        q = [self._at(p) for p in points]
        n = [0.0, 0.0, 0.0]
        for i, p in enumerate(points):                       # Newell's normal
            o = points[(i + 1) % len(points)]
            for a in range(3):
                c, d = (a + 1) % 3, (a + 2) % 3
                n[a] += (p[c] - o[c]) * (p[d] + o[d])
        m = math.sqrt(sum(v * v for v in n)) or 1.0
        n = [v / m for v in n]
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        x0, x1 = max(0, int(min(xs)) - 2), min(self.w, int(max(xs)) + 3)
        y0, y1 = max(0, int(min(ys)) - 2), min(self.h, int(max(ys)) + 3)
        if x1 <= x0 or y1 <= y0:
            return
        # depth over the picture: z = a*u + b*v + c, from the plane
        nu, nv, nt = sum(a * b for a, b in zip(n, self.r)), -sum(a * b for a, b in zip(n, self.up)), sum(a * b for a, b in zip(n, self.to))
        uu, vv = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        u0, v0, t0 = q[0]
        flat = abs(nt) < 1e-3
        depth = np.full(uu.shape, max(p[2] for p in q)) if flat else \
            t0 - (nu * (uu - u0) + nv * (vv - v0)) / self.k / nt
        depth = np.clip(depth, min(p[2] for p in q) - 0.05, max(p[2] for p in q) + 0.05) + lift
        box, zbox = self.rgb[y0:y1, x0:x1], self.z[y0:y1, x0:x1]
        if not flat:
            im = Image.new("1", (x1 - x0, y1 - y0))
            d = ImageDraw.Draw(im)
            d.polygon([(u - x0, v - y0) for u, v, _t in q], fill=1)
            for h in holes:
                d.polygon([(u - x0, v - y0) for u, v, _t in map(self._at, h)], fill=0)
            on = np.array(im) & (depth > zbox)
            light = 0.62 + 0.38 * max(0.0, abs(nt) * 0.3 + 0.75 * max(0.0, n[0] * 0.35 - n[1] * 0.45 + n[2] * 0.8)) if shade else 1.0
            box[on] = [min(255, int(c * min(1.12, light * 1.12))) for c in col]
            zbox[on] = depth[on]
        if line:
            im = Image.new("1", (x1 - x0, y1 - y0))
            d = ImageDraw.Draw(im)
            for r in (q, *[[self._at(p) for p in h] for h in holes]):
                pts = [(u - x0, v - y0) for u, v, _t in r]
                d.line([*pts, pts[0]], fill=1, width=1)
            on = np.array(im) & (depth + 0.03 > zbox)
            box[on] = LINE
            zbox[on] = np.maximum(zbox[on], depth[on])

    def image(self) -> Image.Image:
        return Image.fromarray(self.rgb).resize((self.w // self.over, self.h // self.over), Image.LANCZOS)


def _box(v: View, a, b, col) -> None:
    (x0, y0, z0), (x1, y1, z1) = a, b
    prism(v, S.rect(x0, y0, x1, y1), z0, z1, col)


def prism(v: View, ring, z0, z1, col, line=True) -> None:
    for (p, q) in S.edges(ring):
        v.face([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], col, line)
    v.face([(*p, z1) for p in ring], col, line)


def draw(v: View, b: B.Building, move=(0.0, 0.0)) -> None:
    """One building; ``at`` and ``turn`` count, ``move`` on top."""
    def w3(p):
        (x, y), = S.in_world([p[:2]], b.at, b.turn)
        return x + move[0], y + move[1], p[2] + b.level

    class In:                                                                  # draws in the building's own frame
        def face(self, points, *a, **k):
            k["holes"] = [[w3(p) for p in h] for h in k.get("holes", ())]
            v.face([w3(p) for p in points], *a, **k)
    me = In()
    det = ST.details(b)

    def look(p, slot):
        if slot == "roof" and p.roof.type == "flat":
            slot = "flat"
        return colour(p.looks.get(slot) or b.looks.get(slot) or b.looks.get("wall", ""))
    for p in b.parts:
        top = B.eaves(p)
        es = B.wall_edges(p)
        if p.body == "posts":
            for r in B.rings(p)[:1]:
                x0, y0, x1, y1 = S.bbox(r)
                for x in np.linspace(x0 + 0.8, x1 - 0.8, max(2, int((x1 - x0) / 7) + 1)):
                    prism(me, S.rect(x - 0.12, (y0 + y1) / 2 - 0.12, x + 0.12, (y0 + y1) / 2 + 0.12), p.base, top, (120, 124, 128))
        else:
            low, high = B.rings_at(p, p.base), B.rings_at(p, top)
            foot = min(det.get("plinth_h", 0.3), p.heights[0] * 0.5) if not p.on else 0.0
            i = 0
            for lo, hi in zip(low, high):
                for (a, c), (d, e) in zip(S.edges(lo), S.edges(hi)):
                    me.face([(*a, 0.0 if not p.on else p.base), (*c, 0.0 if not p.on else p.base), (*e, top), (*d, top)], look(p, "wall"))
                    if b.looks.get("ground") and p.taper == 1 and len(p.heights) > 1 and not p.on:
                        me.face([(*a, 0.0), (*c, 0.0), (*c, p.base + p.heights[0]), (*a, p.base + p.heights[0])], look(p, "ground"), lift=0.005)
                    if foot and p.taper == 1:
                        me.face([(*a, 0.0), (*c, 0.0), (*c, p.base + foot), (*a, p.base + foot)], look(p, "base"), lift=0.01)
                    i += 1
            for i, e in enumerate(es):
                _front(me, b, p, i, e, look, det)
        _roof(me, b, p, look, det)


def _front(v, b, p, i, e, look, det) -> None:
    n = S.length(e)
    if n < 0.05:
        return
    (dx, dy), (nx, ny) = S.direction(e), S.outward(e)
    size = S.length(e)

    def at(u, z, out=0.0):
        k = B.shrink(p, z)
        if k != 1.0:
            cx, cy = S.centre(p.outline)
            a = (cx + (e[0][0] - cx) * k, cy + (e[0][1] - cy) * k)
        else:
            a = e[0]
        return a[0] + dx * u + nx * out, a[1] + dy * u + ny * out, z

    def quad(u0, u1, z0, z1, col, out=0.02, **k):
        v.face([at(u0, z0, out), at(u1, z0, out), at(u1, z1, out), at(u0, z1, out)], col, lift=0.02, **k)

    def solid(u0, u1, z0, z1, d, col):
        a, c = at(u0, z0, 0), at(u1, z0, 0)
        c1, a1 = at(u1, z0, d), at(u0, z0, d)
        ring = [q[:2] for q in (a1, c1, c, a)]
        for r, s in S.edges(ring):
            v.face([(*r, z0), (*s, z0), (*s, z1), (*r, z1)], col)
        v.face([(*q, z1) for q in ring], col)
    if det.get("bands") in ("floor",):
        for z in B.floors(p)[1:-1]:
            quad(0, size, z - 0.09, z + 0.09, look(p, "trim"), 0.01)
    for o in B.openings(b, p, i):
        w = ST.piece(b, o.letter)
        u0, u1, z0, z1 = o.u0, o.u1, o.z0, o.z1
        out = 0.03
        if w.get("surround", "none") != "none":
            k = w.get("surround_w", 0.14)
            quad(u0 - k, u1 + k, z0 - (k if z0 > p.base + 0.3 else 0), z1 + k, look(p, "trim"), 0.015)
        box = w.get("box")
        if box and o.kind == "window":
            d, inset = box.get("d", 0.6), box.get("d", 0.6) * 0.6 if box.get("form") in ("slant", "cant") else 0.0
            ring = [at(u0, 0, 0)[:2], at(u0 + inset, 0, d)[:2], at(u1 - inset, 0, d)[:2], at(u1, 0, 0)[:2]]
            foot = 0.0 if o.storey == 0 else z0 - 0.4
            below = box.get("look") or ("ground" if o.storey == 0 and b.looks.get("ground") else "wall")
            for r, s in S.edges(ring)[:3]:
                r, s = s, r
                v.face([(*r, foot), (*s, foot), (*s, z0), (*r, z0)], look(p, below))
                if box.get("roof") == "goes on":
                    v.face([(*r, z1), (*s, z1), (*s, B.floors(p)[o.storey + 1] + 0.4), (*r, B.floors(p)[o.storey + 1] + 0.4)], look(p, "wall"))
                v.face([(*r, z0), (*s, z0), (*s, z1), (*r, z1)], look(p, "frame"))
                m = math.dist(r, s)
                if m > 0.4:
                    a, c = 0.07 / m, 1 - 0.07 / m
                    f = [(r[0] + (s[0] - r[0]) * t, r[1] + (s[1] - r[1]) * t) for t in (a, c)]
                    v.face([(*f[0], z0 + 0.07), (*f[1], z0 + 0.07), (*f[1], z1 - 0.07), (*f[0], z1 - 0.07)], rgb(GLASS), lift=0.03)
            v.face([(*q, z1 + 0.05) for q in ring], look(p, "frame"))
            continue
        if o.kind == "louvre" or o.kind == "blind":
            quad(u0, u1, z0, z1, (92, 86, 80), out)
        elif o.kind == "open":
            quad(u0, u1, z0, z1, (70, 70, 72), out)
        elif o.kind == "gate" or (o.kind == "door" and w.get("panel") not in ("glazed",)):
            quad(u0, u1, z0, z1, look(p, "door"), out)
            if w.get("panel") == "half_glazed":
                quad(u0 + 0.15, u1 - 0.15, z0 + (z1 - z0) * 0.5, z1 - 0.15, rgb(GLASS), out + 0.01)
        else:
            f = w.get("frame", 0.06)
            quad(u0, u1, z0, z1, look(p, "frame"), out)
            tops = w.get("top", 0.0) * (z1 - z0)
            many = max(1, int(w.get("leaves", 1)))
            step = (u1 - u0) / many
            for k in range(many):
                a, c = u0 + k * step + f * 0.8, u0 + (k + 1) * step - f * 0.8
                if c - a > 0.05:
                    quad(a, c, z0 + f, z1 - f - tops, rgb(GLASS), out + 0.01)
                    if tops > 0.1:
                        quad(a, c, z1 - tops, z1 - f, rgb("#8b9a86"), out + 0.01)
        if w.get("ledge", "none") != "none" and o.kind == "window":
            quad(u0 - 0.06, u1 + 0.06, z0 - 0.08, z0, look(p, "trim"), 0.05)
        if w.get("shutters") in ("louvred", "panel", "board"):
            k = (u1 - u0) / 2
            quad(u0 - k, u0 - 0.01, z0, z1, look(p, "shutter"), 0.05)
            quad(u1 + 0.01, u1 + k, z0, z1, look(p, "shutter"), 0.05)
        if w.get("over") in ("canopy", "awning", "porch", "hood"):
            solid(u0 - 0.25, u1 + 0.25, z1 + 0.05, z1 + 0.17, w.get("over_d", 0.8), look(p, "trim"))
        if o.kind == "balcony" and o.storey > 0:
            q = w.get("balcony", {})
            d, k = q.get("d", 1.2), q.get("over", 0.4)
            a, c = (0.0, size) if q.get("form") == "gallery" else (u0 - k, u1 + k)
            solid(a, c, z0 - 0.18, z0 - 0.02, d, look(p, "trim"))
            v_ = look(p, "rail")
            for s in ((at(a, 0, d), at(c, 0, d)), (at(a, 0, 0), at(a, 0, d)), (at(c, 0, 0), at(c, 0, d))):
                r, t = s[0][:2], s[1][:2]
                for z in (z0 + 0.45, z0 + 0.95):
                    v.face([(*r, z), (*t, z), (*t, z + 0.05), (*r, z + 0.05)], v_, line=False)
                m = max(1, int(math.dist(r, t) / 0.5))
                for g in range(m + 1):
                    x, y = r[0] + (t[0] - r[0]) * g / m, r[1] + (t[1] - r[1]) * g / m
                    ex, ey = (t[0] - r[0]) / (math.dist(r, t) or 1) * 0.02, (t[1] - r[1]) / (math.dist(r, t) or 1) * 0.02
                    v.face([(x - ex, y - ey, z0), (x + ex, y + ey, z0), (x + ex, y + ey, z0 + 1.0), (x - ex, y - ey, z0 + 1.0)], v_, line=False)


def _roof(v, b, p, look, det) -> None:
    r, top = p.roof, B.eaves(p)
    faces = B.roof_faces(p)
    if faces is None:
        return
    rs = B.rings_at(p, top)
    es = [e for x in rs for e in S.edges(x)]
    for f in faces:
        if f.kind == "gable":
            v.face(f.points, look(p, "gable") if b.looks.get("gable") else look(p, "wall"))
            continue
        z = r.parapet * 0.0 if r.type != "flat" else 0.0
        if r.type == "flat" and len(rs) > 1:
            v.face([(*q, top) for q in rs[0]], look(p, "roof"), holes=[[(*q, top) for q in h] for h in rs[1:]])
            break
        v.face([(x, y, z0 + z) for x, y, z0 in f.points], look(p, "roof"))
        if f.stage == 0 and f.kind == "slope" and r.overhang > 0:              # past the eaves: a strip
            a, c = es[f.edge]
            nx, ny = S.outward((a, c))
            k = [q for q in f.points if abs(q[2] - top) < 1e-6]
            slope = math.tan(math.radians(r.pitch)) if r.type != "barrel" else 1.2
            if len(k) >= 2:
                o = r.overhang
                v.face([(*a, top), (a[0] + nx * o, a[1] + ny * o, top - o * slope), (c[0] + nx * o, c[1] + ny * o, top - o * slope),
                        (*c, top)], look(p, "roof"))
    if r.type == "flat" and r.parapet > 0:
        for x in rs:
            for a, c in S.edges(x):
                nx, ny = S.outward((a, c))
                ring = [a, c, (c[0] - nx * 0.25, c[1] - ny * 0.25), (a[0] - nx * 0.25, a[1] - ny * 0.25)]
                prism(v, ring, top - 0.01, top + r.parapet, look(p, "wall"))
    for d in r.dormers:
        e = es[d["wall"]]
        (dx, dy), (nx, ny) = S.direction(e), S.outward(e)
        slope = math.tan(math.radians(r.pitch))
        t = 0.35 / slope
        def at(u, back, z):
            return e[0][0] + dx * u - nx * back, e[0][1] + dy * u - ny * back, z
        u0, u1, z0, z1 = d["at"] - d["w"] / 2, d["at"] + d["w"] / 2, top + 0.3, top + 0.35 + d["h"]
        deep = (z1 - top) / slope
        v.face([at(u0, t, z0), at(u1, t, z0), at(u1, t, z1), at(u0, t, z1)], look(p, "frame"))
        v.face([at(u0 + 0.1, t, z0 + 0.15), at(u1 - 0.1, t, z0 + 0.15), at(u1 - 0.1, t, z1 - 0.12), at(u0 + 0.1, t, z1 - 0.12)], rgb(GLASS), lift=0.03)
        for u in (u0, u1):
            v.face([at(u, t, z0), at(u, deep, z1), at(u, t, z1)], look(p, "roof"))
        if d["form"] == "gable":
            m = (u0 + u1) / 2
            h = (u1 - u0) * 0.4
            far = (z1 + h - top) / slope
            v.face([at(u0, t, z1), at(u1, t, z1), at(m, t, z1 + h)], look(p, "frame"))
            v.face([at(u0, t, z1), at(m, t, z1 + h), at(m, far, z1 + h), at(u0, deep, z1)], look(p, "roof"))
            v.face([at(u1, t, z1), at(m, t, z1 + h), at(m, far, z1 + h), at(u1, deep, z1)], look(p, "roof"))
        else:
            v.face([at(u0 - .1, t - 0.1, z1), at(u1 + .1, t - 0.1, z1), at(u1 + .1, deep, z1 + 0.02), at(u0 - .1, deep, z1 + 0.02)], look(p, "roof"))
    if r.chimneys:
        ridge = max(z for f in faces for _x, _y, z in f.points)
        for x, y, a, c, up in r.chimneys:
            prism(v, S.rect(x - a / 2, y - c / 2, x + a / 2, y + c / 2), top, ridge + up, look(p, "chimney"))


def bounds(bs) -> tuple:
    pts = [q for b in bs for p in b.parts for q in B.to_world(b, p.outline)]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return (min(xs) - 1, min(ys) - 1, 0.0), (max(xs) + 1, max(ys) + 1, max(b.level + B.top(b) for b in bs) + 1)


def picture(bs: list, w: int = 340, h: int = 270, back: bool = False, turn: float = 32.0, tilt: float = 24.0) -> Image.Image:
    v = View(w, h, bounds(bs), turn + (180 if back else 0), tilt)
    (x0, y0, _z), (x1, y1, _t) = bounds(bs)
    v.face([(x0, y0, -0.02), (x1, y0, -0.02), (x1, y1, -0.02), (x0, y1, -0.02)], (214, 214, 204), line=False, shade=False)
    for b in bs:
        draw(v, b)
    return v.image()


def sheet(rows: list, path: str, w: int = 340, h: int = 270, per: int = 6, **k) -> None:
    """``rows`` = [(words, [buildings])], one picture each."""
    font = ImageFont.load_default(13)
    n = len(rows)
    out = Image.new("RGB", (w * per, (h + 20) * math.ceil(n / per)), (250, 250, 250))
    d = ImageDraw.Draw(out)
    for i, (words, bs) in enumerate(rows):
        x, y = (i % per) * w, (i // per) * (h + 20)
        out.paste(picture(bs, w, h, **k), (x, y + 18))
        d.text((x + 6, y + 2), words, fill=(30, 30, 30), font=font)
    out.save(path)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("out")
    a.add_argument("--kind", action="append")
    a.add_argument("--style", action="append")
    a.add_argument("--count", type=int, default=1)
    a.add_argument("--first", type=int, default=1)
    a.add_argument("--per", type=int, default=6)
    a.add_argument("--back", action="store_true")
    q = a.parse_args()
    rows = []
    for k in q.kind or K.KINDS:
        for st in q.style or ST.ids():
            for n in range(q.first, q.first + q.count):
                b = G.make(k, n, st)
                rows.append((f"{k} · {st} · {n}", [b]))
    sheet(rows, q.out, per=q.per, back=q.back)
    print(q.out, len(rows))


if __name__ == "__main__":
    main()
