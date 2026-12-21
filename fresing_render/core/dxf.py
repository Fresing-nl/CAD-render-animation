"""A small own DXF writer (task 0412, Lifting L7): AutoCAD R12 (AC1009) ASCII – the oldest DXF every CAD program reads
(Autodesk Inventor, AutoCAD / DWG TrueView, LibreCAD, FreeCAD …). No Blender, no library.

* Entities: LINE, POLYLINE (open or closed, with its VERTEX / SEQEND), CIRCLE, ARC, TEXT, SOLID (a filled triangle or
  quadrangle: arrow heads). Dimensions are written as lines + text (no DIMENSION entity: its block and style tables
  differ between programs, lines and text open the same everywhere).
* Layers with their own colour (AutoCAD's colour numbers, ACI) and line types CONTINUOUS, DASHED and CENTER; an
  entity may carry its own colour (``colour``) and line type (``ltype``).
* Units: whatever the caller writes; the header says millimetres (``$INSUNITS`` 4, ``$MEASUREMENT`` 1 – read by
  programs that know them, ignored by the others) unless the caller says another (task 0536k: ``insunits`` 1 inches,
  2 feet, 5 cm, 6 m; ``measurement`` 0 = imperial). No handles (``$HANDLING`` 0), as R12 allows.
* Text: plain ASCII (R12's own code page differs per program): "–" is written "-", "×" "x", "°" AutoCAD's "%%d",
  anything else outside ASCII "?".
"""

from __future__ import annotations

import math

ACI = {"red": 1, "yellow": 2, "green": 3, "cyan": 4, "blue": 5, "magenta": 6, "white": 7, "grey": 8, "orange": 30,
       "dark grey": 250}
LTYPES = {
    "CONTINUOUS": ("Solid line", ()),
    "DASHED": ("Dashed __ __ __", (12.0, -6.0)),
    "CENTER": ("Center ____ _ ____", (32.0, -6.0, 6.0, -6.0)),
}
_ASCII = {"–": "-", "—": "-", "×": "x", "°": "%%d", "·": "-", "²": "2", "³": "3", "µ": "u", "±": "%%p", "≤": "<=",
          "≥": ">=", "’": "'", "‘": "'", "“": '"', "”": '"', "…": "...", " ": " ", " ": " ",
          "′": "'", "″": '"', "−": "-"}                      # task 0705: feet + inches (5′ 3 5/16″), the minus sign
ALIGN = {"left": 0, "center": 1, "right": 2}


MOST_TEXT = 250                        # characters: R12 takes 255 at most in one TEXT


def ascii_text(s: str) -> str:
    """``s`` as plain ASCII for a TEXT: "%%" typed stays "%%" (AutoCAD's "%%%" each), at most ``MOST_TEXT`` long."""
    s = str(s)
    if "%%" in s:
        s = s.replace("%", "\x00")                     # each % typed -> "%%%" below (after "°" -> "%%d")
    out = []
    for ch in s:
        if ch == "\x00":
            out.append("%%%")
            continue
        if ch in _ASCII:
            out.append(_ASCII[ch])
        elif 32 <= ord(ch) < 127:
            out.append(ch)
        elif ch in "\r\n\t":
            out.append(" ")
        else:
            out.append("?")
    t = "".join(out)
    return t if len(t) <= MOST_TEXT else t[:MOST_TEXT - 3] + "..."


def _f(x: float) -> str:
    v = round(float(x), 6)
    if v == 0 or not math.isfinite(v):
        return "0.0"
    s = f"{v:.6f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


class Writer:
    """Collects entities, then ``text_file()`` gives the whole file."""

    def __init__(self, layers: dict | None = None, ltscale: float = 1.0, insunits: int = 4, measurement: int = 1):
        self.insunits, self.measurement = int(insunits), int(measurement)
        self.layers: dict = {}             # name -> (colour, line type)
        self.rows: list = []               # (code, value) of the ENTITIES section
        self.lo = [math.inf, math.inf]
        self.hi = [-math.inf, -math.inf]
        self.ltscale = float(ltscale)
        for name, spec in (layers or {}).items():
            self.layer(name, *(spec if isinstance(spec, tuple) else (spec,)))

    # -- tables -----------------------------------------------------------------------------------------------------
    def layer(self, name: str, colour: int = 7, ltype: str = "CONTINUOUS") -> None:
        self.layers[self._name(name)] = (int(colour), ltype if ltype in LTYPES else "CONTINUOUS")

    @staticmethod
    def _name(name: str) -> str:
        n = "".join(c if (c.isascii() and (c.isalnum() or c in "_-$")) else "_" for c in str(name).upper())
        return n[:31] or "0"

    def _seen(self, x: float, y: float) -> None:
        self.lo = [min(self.lo[0], x), min(self.lo[1], y)]
        self.hi = [max(self.hi[0], x), max(self.hi[1], y)]

    def _common(self, kind: str, layer: str, colour: int | None, ltype: str | None) -> None:
        name = self._name(layer)
        if name not in self.layers:
            self.layer(name)
        self.rows += [(0, kind), (8, name)]
        if ltype and ltype in LTYPES and ltype != self.layers[name][1]:
            self.rows.append((6, ltype))
        if colour is not None:
            self.rows.append((62, int(colour)))

    # -- entities ---------------------------------------------------------------------------------------------------
    def line(self, a, b, layer: str = "0", colour: int | None = None, ltype: str | None = None) -> None:
        self._common("LINE", layer, colour, ltype)
        self.rows += [(10, _f(a[0])), (20, _f(a[1])), (30, "0.0"), (11, _f(b[0])), (21, _f(b[1])), (31, "0.0")]
        self._seen(*a[:2])
        self._seen(*b[:2])

    def polyline(self, pts, closed: bool = False, layer: str = "0", colour: int | None = None,
                 ltype: str | None = None) -> None:
        pts = [(float(p[0]), float(p[1])) for p in pts]
        if len(pts) < 2:
            return
        self._common("POLYLINE", layer, colour, ltype)
        self.rows += [(66, "1"), (10, "0.0"), (20, "0.0"), (30, "0.0"), (70, "1" if closed else "0")]
        name = self._name(layer)
        for x, y in pts:
            self.rows += [(0, "VERTEX"), (8, name), (10, _f(x)), (20, _f(y)), (30, "0.0")]
            self._seen(x, y)
        self.rows += [(0, "SEQEND"), (8, name)]

    def circle(self, c, r: float, layer: str = "0", colour: int | None = None, ltype: str | None = None) -> None:
        self._common("CIRCLE", layer, colour, ltype)
        self.rows += [(10, _f(c[0])), (20, _f(c[1])), (30, "0.0"), (40, _f(r))]
        self._seen(c[0] - r, c[1] - r)
        self._seen(c[0] + r, c[1] + r)

    def arc(self, c, r: float, a0: float, a1: float, layer: str = "0", colour: int | None = None,
            ltype: str | None = None) -> None:
        """Counter-clockwise from ``a0`` to ``a1`` degrees."""
        self._common("ARC", layer, colour, ltype)
        self.rows += [(10, _f(c[0])), (20, _f(c[1])), (30, "0.0"), (40, _f(r)), (50, _f(a0 % 360.0)),
                      (51, _f(a1 % 360.0))]
        self._seen(c[0] - r, c[1] - r)
        self._seen(c[0] + r, c[1] + r)

    def text(self, p, s: str, h: float, layer: str = "0", align: str = "left", angle: float = 0.0,
             colour: int | None = None) -> None:
        """``s`` with its baseline at ``p``, ``h`` high, aligned left / center / right on ``p``."""
        s = ascii_text(s)
        if not s.strip():
            return
        self._common("TEXT", layer, colour, None)
        self.rows += [(10, _f(p[0])), (20, _f(p[1])), (30, "0.0"), (40, _f(h)), (1, s)]
        if angle:
            self.rows.append((50, _f(angle % 360.0)))
        a = ALIGN.get(align, 0)
        if a:
            self.rows += [(72, str(a)), (11, _f(p[0])), (21, _f(p[1])), (31, "0.0")]
        self._seen(p[0], p[1])

    def solid(self, pts, layer: str = "0", colour: int | None = None) -> None:
        """A filled triangle or quadrangle (its corners in order round it)."""
        pts = [(float(p[0]), float(p[1])) for p in pts]
        if len(pts) == 3:
            pts = pts + [pts[2]]
        if len(pts) != 4:
            raise ValueError("a SOLID has 3 or 4 corners")
        a, b, c, d = pts                    # DXF's SOLID takes its 3rd and 4th corner the other way round
        self._common("SOLID", layer, colour, None)
        for k, (x, y) in enumerate((a, b, d, c)):
            self.rows += [(10 + k, _f(x)), (20 + k, _f(y)), (30 + k, "0.0")]
            self._seen(x, y)

    # -- the file ---------------------------------------------------------------------------------------------------
    def text_file(self) -> str:
        lo = self.lo if math.isfinite(self.lo[0]) else [0.0, 0.0]
        hi = self.hi if math.isfinite(self.hi[0]) else [1.0, 1.0]
        out: list = []

        def add(*pairs):
            for code, val in pairs:
                out.append(f"{code:>3}")
                out.append(str(val))

        add((0, "SECTION"), (2, "HEADER"),
            (9, "$ACADVER"), (1, "AC1009"),
            (9, "$INSBASE"), (10, "0.0"), (20, "0.0"), (30, "0.0"),
            (9, "$EXTMIN"), (10, _f(lo[0])), (20, _f(lo[1])), (30, "0.0"),
            (9, "$EXTMAX"), (10, _f(hi[0])), (20, _f(hi[1])), (30, "0.0"),
            (9, "$LIMMIN"), (10, _f(lo[0])), (20, _f(lo[1])),
            (9, "$LIMMAX"), (10, _f(hi[0])), (20, _f(hi[1])),
            (9, "$LTSCALE"), (40, _f(self.ltscale)),
            (9, "$LUNITS"), (70, "2"),
            (9, "$LUPREC"), (70, "1" if self.insunits == 4 else "3"),
            (9, "$HANDLING"), (70, "0"),
            (9, "$INSUNITS"), (70, str(self.insunits)),
            (9, "$MEASUREMENT"), (70, str(self.measurement)),
            (0, "ENDSEC"))
        add((0, "SECTION"), (2, "TABLES"))
        add((0, "TABLE"), (2, "LTYPE"), (70, str(len(LTYPES))))
        for name, (desc, pattern) in LTYPES.items():
            add((0, "LTYPE"), (2, name), (70, "0"), (3, desc), (72, "65"), (73, str(len(pattern))),
                (40, _f(sum(abs(x) for x in pattern))))
            for x in pattern:
                add((49, _f(x)))
        add((0, "ENDTAB"))
        layers = dict(self.layers)
        layers.setdefault("0", (7, "CONTINUOUS"))
        add((0, "TABLE"), (2, "LAYER"), (70, str(len(layers))))
        for name, (colour, lt) in layers.items():
            add((0, "LAYER"), (2, name), (70, "0"), (62, str(colour)), (6, lt))
        add((0, "ENDTAB"))
        add((0, "TABLE"), (2, "STYLE"), (70, "1"),
            (0, "STYLE"), (2, "STANDARD"), (70, "0"), (40, "0.0"), (41, "1.0"), (50, "0.0"), (71, "0"), (42, "2.5"),
            (3, "txt"), (4, ""),
            (0, "ENDTAB"))
        add((0, "ENDSEC"))
        add((0, "SECTION"), (2, "BLOCKS"), (0, "ENDSEC"))
        add((0, "SECTION"), (2, "ENTITIES"))
        add(*self.rows)
        add((0, "ENDSEC"), (0, "EOF"))
        return "\n".join(out) + "\n"

    def write(self, path: str) -> str:
        import os
        tmp = path + ".part"
        with open(tmp, "w", encoding="ascii", newline="\r\n") as fh:
            fh.write(self.text_file())
        os.replace(tmp, path)
        return path


def read(text: str) -> list[dict]:
    """The ENTITIES of a DXF as plain dicts ({"type", "layer", codes …}) – POLYLINEs with their "points" – for the
    tests and the PC check (a reader of what ``Writer`` writes, not of every DXF)."""
    lines = [ln.strip() for ln in text.replace("\r\n", "\n").split("\n")]
    pairs = [(int(lines[i]), lines[i + 1]) for i in range(0, len(lines) - 1, 2)]
    out: list = []
    i = 0
    while i < len(pairs) and pairs[i] != (2, "ENTITIES"):
        i += 1
    cur = None
    poly = None
    for code, val in pairs[i + 1:]:
        if code == 0:
            if cur is not None and cur["type"] == "VERTEX" and poly is not None:
                poly["points"].append((float(cur.get(10, 0)), float(cur.get(20, 0))))
            elif cur is not None and cur["type"] not in ("SEQEND", "VERTEX"):
                out.append(cur)
            if val == "SEQEND":
                poly = None
            if val in ("ENDSEC", "EOF"):
                break
            cur = {"type": val}
            if val == "POLYLINE":
                cur["points"] = []
                poly = cur
            continue
        if code == 8:
            cur["layer"] = val
        elif code in (1, 2, 3, 6):
            cur[code] = val
        else:
            try:
                cur[code] = float(val)
            except ValueError:
                cur[code] = val
    return out
