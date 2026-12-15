"""A small own DXF READER (task 0619; study 0571's prototype, owner's pick dxf=own) – next to the app's writer
``core/dxf.py``. No Blender, no library.

What a floor plan needs, from ASCII DXF R12 … R2018:

* LINE, LWPOLYLINE (with arcs: bulges), POLYLINE (2D, with its VERTEX / SEQEND and bulges), ARC, CIRCLE;
* INSERT of a block (scaled, turned, **mirrored** – a negative scale or an extrusion pointing down –, nested, an
  array of rows × columns); a block's entities on layer "0" take the insert's layer;
* the drawing's unit (``$INSUNITS``; none: millimetres, or inches when ``$MEASUREMENT`` says imperial – the user's
  two clicks correct it);
* the layers with how many things each holds, and which are switched off or frozen in the drawing.

Everything else – TEXT, MTEXT, HATCH, DIMENSION, SPLINE, ELLIPSE, SOLID, 3D faces and meshes, paper-space layouts … –
is **left out and counted by kind** (``Drawing.skipped``), so a later task can decide on a bigger library from real
numbers. A binary DXF and a DWG are refused with a plain sentence (``DxfError``); a broken file too – never a
traceback.

**The line format is fixed** (0618's ``core/workshop_trace.py`` reads exactly this): ``Drawing.segments`` is a list of
``(layer, x0, y0, x1, y1)`` in metres, arcs and circles cut into short straight pieces.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# $INSUNITS -> metres. 0 = no unit: taken as mm (``$MEASUREMENT`` 0 = imperial: inches)
UNITS = {1: 0.0254, 2: 0.3048, 3: 1609.344, 4: 0.001, 5: 0.01, 6: 1.0, 7: 1000.0, 8: 2.54e-8, 9: 2.54e-5,
         10: 0.9144, 11: 1e-10, 12: 1e-9, 13: 1e-6, 14: 0.1, 15: 10.0, 16: 100.0, 17: 1e9, 18: 1.495978707e11,
         19: 9.4607e15, 20: 3.0857e16, 21: 0.3048006096, 22: 0.0254000508, 23: 0.9144018288, 24: 1609.347219}
UNIT_WORDS = {1: "inches", 2: "feet", 3: "miles", 4: "millimetres", 5: "centimetres", 6: "metres", 7: "kilometres",
              10: "yards", 14: "decimetres", 21: "US survey feet", 22: "US survey inches"}
ARC_STEP = math.radians(7.5)          # at most this much of a turn per straight piece of an arc …
ARC_TOL = 0.005                       # … and at most 5 mm (in the plan) between the arc and its pieces
MOST_PIECES = 256                     # pieces of one arc at most
DEPTH = 12                            # blocks in blocks at most this deep (deeper: counted as left out)
MOST_ARRAY = 10_000                   # copies of one INSERT array at most
MOST_LINES = 2_000_000                # straight pieces in the whole drawing at most (task 0701: blocks in arrays in
#                                       arrays multiply – a 363-byte file made 39.7 M pieces in 25 s)
MOST_THINGS = 2_000_000               # entities read at most, inserts' copies counted (the same, without lines)
DRAWN = ("LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE", "INSERT")

BINARY = ("This is a binary DXF. Save it again from your CAD program as an ASCII DXF (any version), "
          "then load that.")
DWG = ("This is a DWG file, which the app does not read. Save it as DXF from your CAD program "
       "(Inventor: File > Save Copy As > DXF), then load that.")
NOT_DXF = "This file is not a DXF drawing the app can read"
TOO_MANY = ("This drawing holds more than {n} lines once its blocks are copied out (blocks repeated in arrays inside "
            "arrays). Save a simpler copy of the floor plan from your CAD program – only the walls, doors and columns "
            "– and load that.")


def too_many() -> str:
    """The sentence for a drawing over the cap (task 0701)."""
    return TOO_MANY.format(n=f"{MOST_LINES:,}")


class DxfError(ValueError):
    """A plain sentence for the user: why this file was not read."""


@dataclass
class Layer:
    name: str
    count: int = 0                    # things drawn on it (an insert's pieces count for its layer)
    length: float = 0.0               # metres of line on it
    off: bool = False                 # switched off in the drawing (negative colour)
    frozen: bool = False              # frozen in the drawing
    colour: int = 7                   # AutoCAD's colour number (ACI) from the layer table


@dataclass
class Drawing:
    segments: list = field(default_factory=list)      # (layer, x0, y0, x1, y1) in metres
    skipped: dict = field(default_factory=dict)       # kind -> how many were left out
    unit: int = 0                                     # $INSUNITS as found (0: none)
    unit_m: float = 0.001                             # metres per drawing unit, as used
    measurement: int = -1                             # $MEASUREMENT (0 imperial, 1 metric, -1 not given)
    version: str = ""                                 # $ACADVER (AC1009 = R12 …)
    layer_info: dict = field(default_factory=dict)    # name -> Layer
    entities: int = 0                                 # entities read (drawn + left out), inserts' pieces too

    @property
    def layers(self) -> set:
        return {n for n, ly in self.layer_info.items() if ly.count}

    def on(self, layer: str) -> list:
        return [s for s in self.segments if s[0] == layer]

    def only(self, layers) -> list:
        keep = set(layers)
        return [s for s in self.segments if s[0] in keep]

    def bounds(self, layers=None):
        """(x0, y0, x1, y1) in metres of the segments (of ``layers``), or None."""
        segs = self.segments if layers is None else self.only(layers)
        if not segs:
            return None
        xs = [v for s in segs for v in (s[1], s[3])]
        ys = [v for s in segs for v in (s[2], s[4])]
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def unit_text(self) -> str:
        if self.unit in UNIT_WORDS:
            return UNIT_WORDS[self.unit]
        if self.unit in UNITS:
            return f"unit {self.unit}"
        return "no unit given (taken as inches)" if self.measurement == 0 else "no unit given (taken as millimetres)"

    def skipped_text(self, most: int = 6) -> str:
        """'TEXT 120, HATCH 8, DIMENSION 30' – what was left out, the largest first."""
        rows = sorted(self.skipped.items(), key=lambda kv: (-kv[1], kv[0]))
        words = [f"{k} {n}" for k, n in rows[:most]]
        if len(rows) > most:
            words.append(f"{len(rows) - most} more kinds")
        return ", ".join(words)

    @property
    def length(self) -> float:
        return sum(ly.length for ly in self.layer_info.values())


def sniff(raw: bytes) -> str | None:
    """'binary', 'dwg' or None from a file's first bytes."""
    head = raw[:32]
    if head.startswith(b"AutoCAD Binary DXF"):
        return "binary"
    if head[:4] in (b"AC10", b"AC14", b"AC15", b"AC18", b"AC21", b"AC24", b"AC27", b"AC32") or head[:2] == b"AC" \
            and head[2:6].isdigit():
        return "dwg"
    return None


def _pairs(text: str) -> list:
    lines = text.splitlines()
    n = len(lines)
    out = []
    i = 0
    while i + 1 < n:
        code = lines[i].strip()
        if not code:                                   # a stray empty line between pairs (some writers): skip it
            if i + 2 < n and not lines[i + 1].strip().lstrip("-").isdigit():
                i += 1
                continue
        try:
            c = int(code)
        except ValueError:
            raise DxfError(f"{NOT_DXF}: line {i + 1} should hold a group code (a whole number) but holds "
                           f"\"{code[:30]}\". Is it an ASCII DXF?") from None
        out.append((c, lines[i + 1].strip()))
        i += 2
    return out


def _num(v, default: float = 0.0) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return x if math.isfinite(x) else default


def _entities(pairs, i):
    """Entities from pairs[i] until ENDSEC / ENDBLK / EOF: ([(type, [(code, value), …]), …], index after)."""
    out, cur = [], None
    n = len(pairs)
    while i < n:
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


def _arc_n(r: float, sweep: float, tol: float) -> int:
    """Straight pieces for an arc of radius r (drawing units) turning ``sweep`` radians, ``tol`` = allowed gap."""
    n = int(abs(sweep) / ARC_STEP) + 1
    if r > tol > 0:
        step = 2 * math.acos(max(-1.0, min(1.0, 1 - tol / r)))
        if step > 1e-9:
            n = max(n, int(abs(sweep) / step) + 1)
    return max(2, min(MOST_PIECES, n))


def _bulge_pts(p0, p1, bulge, tol):
    if abs(bulge) < 1e-9:
        return [p0, p1]
    ang = 4 * math.atan(bulge)                         # the arc's sweep (signed: + = anticlockwise)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    chord = math.hypot(dx, dy)
    if chord < 1e-12:
        return [p0, p1]
    r = chord / (2 * abs(math.sin(ang / 2)))
    # centre: the chord's middle, moved square to the chord by the arc's height below the centre
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    nx, ny = -dy / chord, dx / chord                   # left of p0 -> p1
    h = chord / 2 / math.tan(ang / 2)                  # signed: an anticlockwise arc has its centre on the left
    cx, cy = mx + nx * h, my + ny * h
    a0 = math.atan2(p0[1] - cy, p0[0] - cx)
    n = _arc_n(r, ang, tol)
    pts = [(cx + r * math.cos(a0 + ang * k / n), cy + r * math.sin(a0 + ang * k / n)) for k in range(n + 1)]
    pts[0], pts[-1] = p0, p1                           # the ends exactly where the drawing has them
    return pts


def _arc_pts(cx, cy, r, a0, a1, tol, full=False):
    a0, a1 = math.radians(a0), math.radians(a1)
    if full:
        a1 = a0 + 2 * math.pi
    else:
        while a1 <= a0:
            a1 += 2 * math.pi
        while a1 - a0 > 2 * math.pi + 1e-12:
            a1 -= 2 * math.pi
    n = _arc_n(r, a1 - a0, tol)
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


# 2D affine (a, b, c, d, e, f): x' = a x + b y + e, y' = c x + d y + f
IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
MIRROR_X = (-1.0, 0.0, 0.0, 1.0, 0.0, 0.0)            # an entity whose extrusion points down (0, 0, -1): OCS x = -X


def _mul(m, k):
    """m after k (k applied first)."""
    return (m[0] * k[0] + m[1] * k[2], m[0] * k[1] + m[1] * k[3], m[2] * k[0] + m[3] * k[2], m[2] * k[1] + m[3] * k[3],
            m[0] * k[4] + m[1] * k[5] + m[4], m[2] * k[4] + m[3] * k[5] + m[5])


def _scale_of(m) -> float:
    return math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1.0


def read_text(text: str) -> Drawing:
    """A DXF's text -> ``Drawing``. Raises ``DxfError`` (a plain sentence) for anything it cannot read."""
    if text.startswith("AutoCAD Binary DXF"):
        raise DxfError(BINARY)
    if text[:2] == "AC" and text[2:6].isdigit():
        raise DxfError(DWG)
    try:
        return _read(text)
    except DxfError:
        raise
    except (ValueError, IndexError, KeyError, ZeroDivisionError, OverflowError, RecursionError, TypeError) as exc:
        raise DxfError(f"{NOT_DXF}: it looks damaged ({type(exc).__name__}). Save it again from your CAD program as "
                       "an ASCII DXF.") from None


def _header(pairs, i, d: Drawing) -> int:
    j = i
    n = len(pairs)
    while j < n and pairs[j] != (0, "ENDSEC"):
        c, v = pairs[j]
        if c == 9 and j + 1 < n:
            nxt = pairs[j + 1][1]
            if v == "$INSUNITS":
                try:
                    d.unit = int(float(nxt))
                except ValueError:
                    d.unit = 0
            elif v == "$MEASUREMENT":
                try:
                    d.measurement = int(float(nxt))
                except ValueError:
                    pass
            elif v == "$ACADVER":
                d.version = nxt
        j += 1
    return j


def _tables(pairs, i, d: Drawing) -> int:
    j = i
    n = len(pairs)
    while j < n and pairs[j] != (0, "ENDSEC"):
        if pairs[j] == (0, "LAYER"):
            g, k = {}, j + 1
            while k < n and pairs[k][0] != 0:
                g.setdefault(pairs[k][0], pairs[k][1])
                k += 1
            name = g.get(2, "")
            if name:
                col = int(_num(g.get(62, 7), 7))
                flags = int(_num(g.get(70, 0)))
                d.layer_info[name] = Layer(name, off=col < 0, frozen=bool(flags & 1), colour=abs(col) or 7)
            j = k
            continue
        j += 1
    return j


def _read(text: str) -> Drawing:
    pairs = _pairs(text)
    if not any(c == 0 and v in ("SECTION", "EOF") for c, v in pairs[:4000]) and pairs:
        raise DxfError(f"{NOT_DXF}: it has no DXF sections. Is it an ASCII DXF?")
    if not pairs:
        raise DxfError(f"{NOT_DXF}: the file is empty")
    d = Drawing()
    blocks, ents = {}, []
    i, n = 0, len(pairs)
    while i < n:
        c, v = pairs[i]
        if c == 0 and v == "SECTION" and i + 1 < n:
            name = pairs[i + 1][1]
            if name == "HEADER":
                i = _header(pairs, i + 2, d)
            elif name == "TABLES":
                i = _tables(pairs, i + 2, d)
            elif name == "BLOCKS":
                j = i + 2
                while j < n and pairs[j] != (0, "ENDSEC"):
                    if pairs[j] == (0, "BLOCK"):
                        head, k = {}, j + 1
                        while k < n and pairs[k][0] != 0:
                            head.setdefault(pairs[k][0], pairs[k][1])
                            k += 1
                        es, k = _entities(pairs, k)
                        bname = head.get(2, "") or head.get(3, "")
                        blocks[bname] = (_num(head.get(10)), _num(head.get(20)), es, int(_num(head.get(70, 0))))
                        j = k
                    j += 1
                i = j
            elif name == "ENTITIES":
                ents, i = _entities(pairs, i + 2)
        i += 1
    if d.unit in UNITS:
        scale = UNITS[d.unit]
    else:
        scale = 0.0254 if d.measurement == 0 else 0.001
    d.unit_m = scale
    tol0 = ARC_TOL / scale                               # the allowed arc gap in drawing units (at insert scale 1)

    def skip(kind: str, k: int = 1) -> None:
        d.skipped[kind] = d.skipped.get(kind, 0) + k

    def layer(name: str) -> Layer:
        ly = d.layer_info.get(name)
        if ly is None:
            ly = d.layer_info[name] = Layer(name)
        return ly

    segs = d.segments

    def add(lay: str, pts, m) -> None:
        a, b, c_, d_, e, f = m
        ly = layer(lay)
        ly.count += 1
        total = 0.0
        prev = None
        for x, y in pts:
            p = ((a * x + b * y + e) * scale, (c_ * x + d_ * y + f) * scale)
            if prev is not None:
                L = math.hypot(p[0] - prev[0], p[1] - prev[1])
                if L > 1e-9:
                    segs.append((lay, prev[0], prev[1], p[0], p[1]))
                    total += L
            prev = p
        ly.length += total
        if len(segs) > MOST_LINES:
            raise DxfError(too_many())

    def poly(pts, bul, closed, tol):
        if closed and len(pts) > 1:
            pts = pts + [pts[0]]
            bul = bul + [0.0]
        out = []
        for k in range(len(pts) - 1):
            seg = _bulge_pts(pts[k], pts[k + 1], bul[k], tol)
            out.extend(seg if not out else seg[1:])
        return out

    copies = [0]                                         # insert copies walked (an array of empty blocks too)

    def walk(es, m, parent_layer, depth, stack):
        d.entities += len(es)
        if d.entities > MOST_THINGS:
            raise DxfError(too_many())
        tol = tol0 / _scale_of(m)
        vertices = None
        for typ, body in es:
            g: dict = {}
            multi = []
            for c, v in body:
                if typ == "LWPOLYLINE" and c in (10, 20, 42):
                    multi.append((c, v))
                else:
                    g.setdefault(c, v)
            if g.get(67) == "1":                         # paper space (a layout sheet): not the plan
                if typ != "SEQEND" and typ != "VERTEX":
                    skip("paper space")
                continue
            lay = g.get(8, "0") or "0"
            if lay == "0" and parent_layer:
                lay = parent_layer
            f = lambda c, dft=0.0: _num(g.get(c, dft), dft)  # noqa: E731
            em = _mul(m, MIRROR_X) if f(230, 1.0) < 0 else m   # extrusion down: x mirrored (OCS)
            if typ == "LINE":
                # LINE's points are world coordinates (not OCS): its extrusion is only a thickness direction
                add(lay, [(f(10), f(20)), (f(11), f(21))], m)
            elif typ == "LWPOLYLINE":
                pts, bul = [], []
                for c, v in multi:
                    if c == 10:
                        pts.append([_num(v), 0.0])
                        bul.append(0.0)
                    elif c == 20 and pts:
                        pts[-1][1] = _num(v)
                    elif c == 42 and bul:
                        bul[-1] = _num(v)
                if len(pts) < 2:
                    skip("LWPOLYLINE (one point)")
                    continue
                add(lay, poly([tuple(p) for p in pts], bul, int(f(70)) & 1, tol), em)
            elif typ == "POLYLINE":
                flags = int(f(70))
                if flags & (16 | 64):                    # a 3D mesh or a polyface mesh
                    skip("POLYLINE (mesh)")
                    vertices = ("skip", 0, [], [], em)
                elif flags & 8:                          # a 3D polyline: its points are world (x, y) as they are
                    vertices = (lay, flags & 1, [], [], m)
                else:
                    vertices = (lay, flags & 1, [], [], em)
            elif typ == "VERTEX":
                if vertices is None:
                    skip("VERTEX (alone)")
                    continue
                vflags = int(f(70))
                if vflags & 16:                          # a spline frame's control point: not on the line
                    continue
                vertices[2].append((f(10), f(20)))
                vertices[3].append(f(42))
            elif typ == "SEQEND":
                if vertices is not None:
                    vlay, closed, pts, bul, vm = vertices
                    if vlay != "skip":
                        if len(pts) >= 2:
                            add(vlay, poly(pts, bul, closed, tol), vm)
                        else:
                            skip("POLYLINE (one point)")
                vertices = None
            elif typ == "ARC":
                r = f(40)
                if r <= 0:
                    skip("ARC (no radius)")
                    continue
                add(lay, _arc_pts(f(10), f(20), r, f(50), f(51), tol), em)
            elif typ == "CIRCLE":
                r = f(40)
                if r <= 0:
                    skip("CIRCLE (no radius)")
                    continue
                add(lay, _arc_pts(f(10), f(20), r, 0.0, 360.0, tol, full=True), em)
            elif typ == "INSERT":
                name = g.get(2, "")
                if name not in blocks:
                    skip("INSERT (block not in the file)")
                    continue
                if depth >= DEPTH or name in stack:
                    skip("INSERT (block inside itself)" if name in stack else "INSERT (blocks nested too deep)")
                    continue
                bx, by, bes, bflags = blocks[name]
                if bflags & 4:                           # an external reference: the other file is not here
                    skip("INSERT (external reference)")
                    continue
                sx, sy, rot = f(41, 1.0), f(42, 1.0), math.radians(f(50))
                if sx == 0 or sy == 0:
                    skip("INSERT (scale 0)")
                    continue
                cols, rows = max(1, int(f(70, 1))), max(1, int(f(71, 1)))
                dc, dr = f(44), f(45)
                if cols * rows > MOST_ARRAY:
                    skip("INSERT (array too large)")
                    continue
                copies[0] += cols * rows
                if copies[0] > MOST_THINGS:
                    raise DxfError(too_many())
                cr, sr = math.cos(rot), math.sin(rot)
                a, b, c_, d_ = cr * sx, -sr * sy, sr * sx, cr * sy
                for col in range(cols):
                    for row in range(rows):
                        # the array's step is along the insert's own (turned) axes, unscaled
                        ox = f(10) + cr * col * dc - sr * row * dr
                        oy = f(20) + sr * col * dc + cr * row * dr
                        e = ox - (a * bx + b * by)
                        ff = oy - (c_ * bx + d_ * by)
                        walk(bes, _mul(em, (a, b, c_, d_, e, ff)), lay, depth + 1, stack | {name})
            else:
                skip(typ)

    walk(ents, IDENT, "", 0, frozenset())
    return d


def decode(raw: bytes) -> str:
    """A DXF file's bytes as text: UTF-8 (R2007 and newer), else the Windows code page."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def read_bytes(raw: bytes) -> Drawing:
    kind = sniff(raw)
    if kind == "binary":
        raise DxfError(BINARY)
    if kind == "dwg":
        raise DxfError(DWG)
    if b"\x00" in raw[:4096]:
        raise DxfError(f"{NOT_DXF}: it is not text. Save it as an ASCII DXF from your CAD program.")
    return read_text(decode(raw))


def read(path: str) -> Drawing:
    """A DXF file -> ``Drawing``. ``DxfError`` with a plain sentence for a DWG, a binary DXF, a file that is no DXF or
    cannot be opened."""
    if path.lower().endswith(".dwg"):
        raise DxfError(DWG)
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise DxfError(f"The file could not be opened: {exc.strerror or exc}") from None
    return read_bytes(raw)
