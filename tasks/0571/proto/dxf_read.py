"""Study 0571 prototype of a small own DXF READER (would go beside the app's writer ``core/dxf.py``): what a floor plan
needs – lines, polylines (old POLYLINE / VERTEX and R2000+ LWPOLYLINE, with bulges), arcs, circles, blocks placed by
INSERT (scaled, turned, nested), layers, the drawing's unit ($INSUNITS). ASCII DXF R12 … R2018. Text, hatches,
dimensions, splines, ellipses and 3D solids are skipped and counted (the overlay is a picture of the plan anyway; the
reader is only for snapping and for "walls from a layer"). Binary DXF and DWG: refused with a plain sentence.

``read(path)`` -> ``Drawing``: ``segments`` (layer, x0, y0, x1, y1 in metres), ``skipped`` {type: count}, ``unit``.
No Blender, no library.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# $INSUNITS -> metres (0 = unitless: a plan is taken as mm, the user's two clicks correct it)
UNITS = {0: 0.001, 1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0, 14: 0.1}
UNIT_WORDS = {0: "no unit (taken as mm)", 1: "inches", 2: "feet", 4: "mm", 5: "cm", 6: "m", 14: "dm"}
ARC_STEP = math.radians(7.5)


class DxfError(ValueError):
    pass


@dataclass
class Drawing:
    segments: list = field(default_factory=list)
    skipped: dict = field(default_factory=dict)
    unit: int = 0
    layers: set = field(default_factory=set)

    def on(self, layer: str) -> list:
        return [s for s in self.segments if s[0] == layer]


def _pairs(text: str):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    for i in range(0, len(lines) - 1, 2):
        try:
            out.append((int(lines[i].strip()), lines[i + 1].strip()))
        except ValueError:
            raise DxfError(f"line {i + 1} is not a DXF group code – is this an ASCII DXF?") from None
    return out


def _entities(pairs, i):
    """Entities from pairs[i] (after the SECTION name / BLOCK header) until ENDSEC / ENDBLK: list of (type, [pairs])."""
    out, cur = [], None
    while i < len(pairs):
        c, v = pairs[i]
        if c == 0:
            if cur is not None:
                out.append(cur)
            if v in ("ENDSEC", "ENDBLK", "EOF"):
                return out, i
            cur = (v, [])
        elif cur is not None:
            cur[1].append((c, v))
        i += 1
    if cur is not None:
        out.append(cur)
    return out, i


def _bulge_pts(p0, p1, bulge):
    if abs(bulge) < 1e-9:
        return [p0, p1]
    ang = 4 * math.atan(bulge)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    chord = math.hypot(dx, dy)
    if chord < 1e-12:
        return [p0, p1]
    r = chord / (2 * math.sin(abs(ang) / 2))
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    h = math.sqrt(max(r * r - chord * chord / 4, 0.0))
    s = 1 if bulge > 0 else -1
    nx, ny = -dy / chord, dx / chord
    if abs(ang) > math.pi:
        h = -h
    cx, cy = mx + s * nx * h, my + s * ny * h
    a0 = math.atan2(p0[1] - cy, p0[0] - cx)
    n = max(2, int(abs(ang) / ARC_STEP) + 1)
    return [(cx + r * math.cos(a0 + ang * k / n), cy + r * math.sin(a0 + ang * k / n)) for k in range(n + 1)]


def _arc_pts(cx, cy, r, a0, a1):
    a0, a1 = math.radians(a0), math.radians(a1)
    while a1 <= a0:
        a1 += 2 * math.pi
    n = max(2, int((a1 - a0) / ARC_STEP) + 1)
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def read_text(text: str) -> Drawing:
    if text.startswith("AutoCAD Binary DXF"):
        raise DxfError("This is a binary DXF: save it again as ASCII DXF (any version) in your CAD program.")
    if text[:6] in ("AC1015", "AC1018", "AC1021", "AC1024", "AC1027", "AC1032") or text.startswith("AC10"):
        raise DxfError("This is a DWG file: save it as DXF in your CAD program (or the free DWG TrueView).")
    pairs = _pairs(text)
    d = Drawing()
    blocks, ents = {}, []
    i = 0
    while i < len(pairs):
        c, v = pairs[i]
        if c == 0 and v == "SECTION" and i + 1 < len(pairs):
            name = pairs[i + 1][1]
            if name == "HEADER":
                j = i + 2
                while j < len(pairs) and pairs[j] != (0, "ENDSEC"):
                    if pairs[j] == (9, "$INSUNITS"):
                        d.unit = int(pairs[j + 1][1])
                    j += 1
                i = j
            elif name == "BLOCKS":
                j = i + 2
                while j < len(pairs) and pairs[j] != (0, "ENDSEC"):
                    if pairs[j] == (0, "BLOCK"):
                        head, k = {}, j + 1
                        while pairs[k][0] != 0:
                            head.setdefault(pairs[k][0], pairs[k][1])
                            k += 1
                        es, k = _entities(pairs, k)
                        blocks[head.get(2, "")] = (float(head.get(10, 0)), float(head.get(20, 0)), es)
                        j = k
                    j += 1
                i = j
            elif name == "ENTITIES":
                ents, i = _entities(pairs, i + 2)
        i += 1
    scale = UNITS.get(d.unit, 0.001)
    ident = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)       # 2D affine a b c d e f: x' = a x + b y + e, y' = c x + d y + f

    def tf(m, x, y):
        return m[0] * x + m[1] * y + m[4], m[2] * x + m[3] * y + m[5]

    def add(layer, pts, m):
        for p, q in zip(pts[:-1], pts[1:]):
            x0, y0 = tf(m, *p)
            x1, y1 = tf(m, *q)
            d.segments.append((layer, x0 * scale, y0 * scale, x1 * scale, y1 * scale))
        d.layers.add(layer)

    def walk(es, m, parent_layer, depth):
        vertices = None
        for typ, body in es:
            g = {}
            multi = []
            for c, v in body:
                if typ == "LWPOLYLINE" and c in (10, 20, 42):
                    multi.append((c, v))
                else:
                    g.setdefault(c, v)
            layer = g.get(8, "0")
            if layer == "0" and parent_layer:
                layer = parent_layer
            f = lambda c, dft=0.0: float(g.get(c, dft))  # noqa: E731
            if typ == "LINE":
                add(layer, [(f(10), f(20)), (f(11), f(21))], m)
            elif typ == "LWPOLYLINE":
                pts, bul = [], []
                for c, v in multi:
                    if c == 10:
                        pts.append([float(v), 0.0])
                        bul.append(0.0)
                    elif c == 20:
                        pts[-1][1] = float(v)
                    elif c == 42:
                        bul[-1] = float(v)
                closed = int(g.get(70, 0)) & 1
                if closed and pts:
                    pts.append(pts[0])
                out = []
                for k in range(len(pts) - 1):
                    seg = _bulge_pts(tuple(pts[k]), tuple(pts[k + 1]), bul[k])
                    out.extend(seg if not out else seg[1:])
                add(layer, out, m)
            elif typ == "POLYLINE":
                vertices = (layer, int(g.get(70, 0)) & 1, [], [])
            elif typ == "VERTEX" and vertices is not None:
                vertices[2].append((f(10), f(20)))
                vertices[3].append(f(42))
            elif typ == "SEQEND" and vertices is not None:
                lay, closed, pts, bul = vertices
                if closed and pts:
                    pts = pts + [pts[0]]
                    bul = bul + [0.0]
                out = []
                for k in range(len(pts) - 1):
                    seg = _bulge_pts(pts[k], pts[k + 1], bul[k])
                    out.extend(seg if not out else seg[1:])
                add(lay, out, m)
                vertices = None
            elif typ == "ARC":
                add(layer, _arc_pts(f(10), f(20), f(40), f(50), f(51)), m)
            elif typ == "CIRCLE":
                add(layer, _arc_pts(f(10), f(20), f(40), 0.0, 360.0), m)
            elif typ == "INSERT":
                name = g.get(2, "")
                if name not in blocks or depth > 6:
                    d.skipped["INSERT (unknown block)"] = d.skipped.get("INSERT (unknown block)", 0) + 1
                    continue
                bx, by, bes = blocks[name]
                sx, sy, rot = f(41, 1.0), f(42, 1.0), math.radians(f(50))
                cr, sr = math.cos(rot), math.sin(rot)
                # block -> insert: translate(-base), scale, rotate, translate(insert point), then the parent's m
                a, b, c_, d_ = cr * sx, -sr * sy, sr * sx, cr * sy
                e = f(10) - (a * bx + b * by)
                ff = f(20) - (c_ * bx + d_ * by)
                mm = (m[0] * a + m[1] * c_, m[0] * b + m[1] * d_, m[2] * a + m[3] * c_, m[2] * b + m[3] * d_,
                      m[0] * e + m[1] * ff + m[4], m[2] * e + m[3] * ff + m[5])
                walk(bes, mm, layer, depth + 1)
            else:
                d.skipped[typ] = d.skipped.get(typ, 0) + 1

    walk(ents, ident, "", 0)
    return d


def read(path: str) -> Drawing:
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"AutoCAD Binary DXF"):
        raise DxfError("This is a binary DXF: save it again as ASCII DXF (any version) in your CAD program.")
    if raw[:4] == b"AC10":
        raise DxfError("This is a DWG file: save it as DXF in your CAD program (or the free DWG TrueView).")
    for enc in ("utf-8", "cp1252"):
        try:
            return read_text(raw.decode(enc))
        except UnicodeDecodeError:
            continue
    return read_text(raw.decode("latin-1"))
