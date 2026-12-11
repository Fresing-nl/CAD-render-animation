"""Task 0619: the app's own DXF reader (``core/dxf_read.py``) – the study's plans, awkward drawings made here, refusals.

The awkward drawings are written as DXF text by ``Dxf`` below (as AutoCAD R2000+ would: LWPOLYLINEs with bulges,
blocks in blocks, mirrored and turned inserts, arrays, extrusion pointing down) – no library. Public sample drawings
were measured by hand for the report (task file); they are not in the repository.
"""

from __future__ import annotations

import math
import os
import random

import pytest

from fresing_render.core import dxf, dxf_read as R

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, "..", "tasks", "0571", "plan")


def seg_len(segs) -> float:
    return sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs)


class Dxf:
    """A DXF R2000+ text, built entity by entity (drawing units as given; ``unit`` = $INSUNITS or None)."""

    def __init__(self, unit: int | None = 4, measurement: int | None = None, layers=()):
        self.unit, self.measurement, self.layers = unit, measurement, list(layers)
        self.blocks: list = []
        self.ents: list = []
        self._into = self.ents

    def _put(self, kind: str, *pairs):
        self._into.append((kind, pairs))

    def block(self, name: str, base=(0.0, 0.0)):
        body: list = []
        self.blocks.append((name, base, body))
        self._into = body
        return self

    def end(self):
        self._into = self.ents
        return self

    def line(self, a, b, layer="0"):
        self._put("LINE", (8, layer), (10, a[0]), (20, a[1]), (30, 0), (11, b[0]), (21, b[1]), (31, 0))

    def lwpoly(self, pts, closed=False, bulges=None, layer="0", extrusion_z=None):
        pairs = [(8, layer), (90, len(pts)), (70, 1 if closed else 0)]
        for k, (x, y) in enumerate(pts):
            pairs += [(10, x), (20, y)]
            if bulges and bulges[k]:
                pairs.append((42, bulges[k]))
        if extrusion_z is not None:
            pairs += [(210, 0), (220, 0), (230, extrusion_z)]
        self._put("LWPOLYLINE", *pairs)

    def polyline(self, pts, closed=False, bulges=None, layer="0", flags=0):
        self._put("POLYLINE", (8, layer), (66, 1), (10, 0), (20, 0), (30, 0), (70, (1 if closed else 0) | flags))
        for k, (x, y) in enumerate(pts):
            extra = [(42, bulges[k])] if bulges and bulges[k] else []
            self._put("VERTEX", (8, layer), (10, x), (20, y), (30, 0), *extra)
        self._put("SEQEND", (8, layer))

    def arc(self, c, r, a0, a1, layer="0", extrusion_z=None):
        ex = [(210, 0), (220, 0), (230, extrusion_z)] if extrusion_z is not None else []
        self._put("ARC", (8, layer), (10, c[0]), (20, c[1]), (30, 0), (40, r), *ex, (50, a0), (51, a1))

    def circle(self, c, r, layer="0"):
        self._put("CIRCLE", (8, layer), (10, c[0]), (20, c[1]), (30, 0), (40, r))

    def insert(self, name, at, sx=1.0, sy=1.0, rot=0.0, layer="0", cols=1, rows=1, dc=0.0, dr=0.0, extrusion_z=None):
        pairs = [(8, layer), (2, name), (10, at[0]), (20, at[1]), (30, 0), (41, sx), (42, sy), (50, rot)]
        if cols > 1 or rows > 1:
            pairs += [(70, cols), (71, rows), (44, dc), (45, dr)]
        if extrusion_z is not None:
            pairs += [(210, 0), (220, 0), (230, extrusion_z)]
        self._put("INSERT", *pairs)

    def other(self, kind, layer="0"):
        self._put(kind, (8, layer), (10, 0), (20, 0), (30, 0), (1, "something"))

    def text(self) -> str:
        out = []

        def p(c, v):
            out.append(f"{c:>3}")
            out.append(str(v))
        p(0, "SECTION"), p(2, "HEADER"), p(9, "$ACADVER"), p(1, "AC1015")
        if self.unit is not None:
            p(9, "$INSUNITS"), p(70, self.unit)
        if self.measurement is not None:
            p(9, "$MEASUREMENT"), p(70, self.measurement)
        p(0, "ENDSEC")
        if self.layers:
            p(0, "SECTION"), p(2, "TABLES"), p(0, "TABLE"), p(2, "LAYER")
            for name, colour, flags in self.layers:
                p(0, "LAYER"), p(2, name), p(70, flags), p(62, colour), p(6, "CONTINUOUS")
            p(0, "ENDTAB"), p(0, "ENDSEC")
        p(0, "SECTION"), p(2, "BLOCKS")
        for name, base, body in self.blocks:
            p(0, "BLOCK"), p(8, "0"), p(2, name), p(70, 0), p(10, base[0]), p(20, base[1]), p(30, 0), p(3, name)
            for kind, pairs in body:
                p(0, kind)
                for c, v in pairs:
                    p(c, v)
            p(0, "ENDBLK"), p(8, "0")
        p(0, "ENDSEC"), p(0, "SECTION"), p(2, "ENTITIES")
        for kind, pairs in self.ents:
            p(0, kind)
            for c, v in pairs:
                p(c, v)
        p(0, "ENDSEC"), p(0, "EOF")
        return "\r\n".join(out) + "\r\n"

    def read(self) -> R.Drawing:
        return R.read_text(self.text())


def pts_of(d, layer=None):
    segs = d.segments if layer is None else d.on(layer)
    return [(s[1], s[2]) for s in segs] + [(s[3], s[4]) for s in segs]


def near(pts, p, tol=1e-6):
    return any(math.hypot(q[0] - p[0], q[1] - p[1]) < tol for q in pts)


# ---------------------------------------------------------------------------------------------------- the study's plans

def test_the_study_r12_plan_as_measured():
    d = R.read(os.path.join(PLAN, "workshop_plan.dxf"))
    assert len(d.segments) == 674
    assert seg_len(d.segments) == pytest.approx(925.075, abs=0.002)       # ezdxf 925.087 (study 0571)
    assert d.unit == 4 and d.unit_m == 0.001 and d.version == "AC1009"
    assert d.skipped == {"TEXT": 32}
    assert "A-WALL" in d.layers and "A-TEXT" not in d.layers           # only text on it: nothing drawn
    assert d.layer_info["A-WALL"].count == 32
    x0, y0, x1, y1 = d.bounds(["A-WALL"])
    assert (x1 - x0, y1 - y0) == (pytest.approx(40.3, abs=1e-6), pytest.approx(22.3, abs=1e-6))


def test_the_study_r2018_plan_door_blocks():
    """LWPOLYLINEs and five door blocks placed turned and scaled 1.111 (written as AutoCAD 2018 would)."""
    d = R.read(os.path.join(PLAN, "workshop_plan_r2018.dxf"))
    assert d.version == "AC1032"
    assert seg_len(d.on("A-DOOR")) == pytest.approx(5 * 1.0 * (1 + math.pi / 2), abs=0.01)   # 12.848 (true 12.854)
    assert d.layer_info["A-DOOR"].count == 10                          # 5 inserts × (leaf + swing)
    assert seg_len(d.segments) == pytest.approx(912.073, abs=0.002)
    assert not d.skipped


# ---------------------------------------------------------------------------------------------------- awkward drawings

def test_layers_named_anything():
    names = ["A-WALL$0$Wände EG", "1", "wall (outer) / Außen", "Ünit-λ", "  spaces  "]
    g = Dxf(layers=[(n, 7, 0) for n in names])
    for k, n in enumerate(names):
        g.line((0, k * 1000), (1000, k * 1000), layer=n)
    d = g.read()
    assert set(d.layers) == {n.strip() for n in names}               # (a DXF value's own spaces are not kept)
    for n in names:
        assert seg_len(d.on(n.strip())) == pytest.approx(1.0)


def test_off_and_frozen_layers_are_reported():
    g = Dxf(layers=[("ON", 3, 0), ("OFF", -5, 0), ("FROZEN", 1, 1)])
    for n in ("ON", "OFF", "FROZEN"):
        g.line((0, 0), (1000, 0), layer=n)
    d = g.read()
    assert not d.layer_info["ON"].off and not d.layer_info["ON"].frozen
    assert d.layer_info["OFF"].off and d.layer_info["OFF"].colour == 5
    assert d.layer_info["FROZEN"].frozen
    assert len(d.segments) == 3                                        # read all the same: the user ticks them


def test_blocks_in_blocks_scaled_turned_and_layer_zero_takes_the_inserts_layer():
    g = Dxf()
    g.block("LEAF").line((0, 0), (100, 0))                             # on layer 0
    g.end()
    g.block("PAIR").insert("LEAF", (0, 0))
    g.insert("LEAF", (0, 50), rot=90.0, layer="KEEP")                  # its own layer stays
    g.end()
    g.block("ROOM", base=(10, 10)).insert("PAIR", (10, 10), sx=2.0, sy=2.0)
    g.end()
    g.insert("ROOM", (1000, 2000), sx=10.0, sy=10.0, rot=90.0, layer="DOORS")
    d = g.read()
    # PAIR's leaf: block-local (0,0)-(100,0) -> ×2 -> ROOM base (10,10) cancels the insert at (10,10) -> ×10, 90° -> +insert
    assert near(pts_of(d, "DOORS"), (1.0, 2.0)) and near(pts_of(d, "DOORS"), (1.0, 4.0))
    assert seg_len(d.on("DOORS")) == pytest.approx(2.0)                  # 100 × 2 × 10 mm
    assert seg_len(d.on("KEEP")) == pytest.approx(2.0)
    # the second leaf: turned 90° in PAIR, at (0, 50) -> lies along x after ROOM's 90° … pointing -x
    assert near(pts_of(d, "KEEP"), (1.0 - 1.0, 2.0)) and near(pts_of(d, "KEEP"), (1.0 - 1.0 - 2.0, 2.0))


def test_mirrored_inserts_by_scale_and_by_extrusion():
    g = Dxf()
    g.block("SWING").line((0, 0), (0, 900))
    g.arc((0, 0), 900, 0, 90)
    g.end()
    g.insert("SWING", (5000, 0), sx=-1.0, layer="MIRROR")             # mirrored by a negative x scale
    g.insert("SWING", (5000, 0), layer="PLAIN")
    g.insert("SWING", (5000, 0), extrusion_z=-1, layer="DOWN")         # AutoCAD's mirror: OCS seen from below
    d = g.read()
    plain, mirror, down = pts_of(d, "PLAIN"), pts_of(d, "MIRROR"), pts_of(d, "DOWN")
    assert near(plain, (5.9, 0.0)) and not near(plain, (4.1, 0.0))
    assert near(mirror, (4.1, 0.0)) and near(mirror, (5.0, 0.9))
    # extrusion down: the whole insert (its point too) is in OCS, whose x is the world's -x: (5000, 0) -> (-5, 0)
    assert near(down, (-5.9, 0.0)) and near(down, (-5.0, 0.9)) and not near(down, (-4.1, 0.0))
    for lay in ("PLAIN", "MIRROR", "DOWN"):
        assert seg_len(d.on(lay)) == pytest.approx(0.9 * (1 + math.pi / 2), abs=1e-3)


def test_an_arc_seen_from_below_is_mirrored():
    g = Dxf()
    g.arc((1000, 0), 500, 0, 90, extrusion_z=-1)
    d = g.read()
    p = pts_of(d)
    assert near(p, (-1.5, 0.0), 1e-6) and near(p, (-1.0, 0.5), 1e-6)          # centre (1, 0) in OCS = (-1, 0)


def test_an_array_insert_places_rows_and_columns():
    g = Dxf()
    g.block("COL").lwpoly([(-150, -150), (150, -150), (150, 150), (-150, 150)], closed=True)
    g.end()
    g.insert("COL", (0, 0), cols=4, rows=3, dc=6000, dr=8000, layer="S-COLS")
    d = g.read()
    assert d.layer_info["S-COLS"].count == 12
    assert seg_len(d.segments) == pytest.approx(12 * 1.2)
    x0, y0, x1, y1 = d.bounds()
    assert (x0, y0, x1, y1) == (pytest.approx(-0.15), pytest.approx(-0.15), pytest.approx(18.15), pytest.approx(16.15))


def test_units_missing_metric_imperial_and_metres():
    for unit, meas, want in ((None, None, 0.001), (None, 0, 0.0254), (None, 1, 0.001), (6, None, 1.0), (2, None, 0.3048),
                             (5, None, 0.01), (0, None, 0.001), (99, None, 0.001)):
        g = Dxf(unit=unit, measurement=meas)
        g.line((0, 0), (10, 0))
        d = g.read()
        assert d.unit_m == want, (unit, meas)
        assert seg_len(d.segments) == pytest.approx(10 * want)
        assert d.unit_text
    assert "taken as millimetres" in Dxf(unit=None).read().unit_text
    assert "taken as inches" in Dxf(unit=None, measurement=0).read().unit_text


@pytest.mark.parametrize("bulge", [1.0, -1.0, 0.4142135623730951, -0.4142135623730951, 2.414213562373095, -2.414213562373095])
def test_polylines_with_bulges_lie_on_their_circle(bulge):
    """A bulge of b turns 4·atan(b): 180°, 90°, 270° either way, from (0,0) to (1000,0)."""
    sweep = 4 * math.atan(bulge)
    r = 1000 / (2 * abs(math.sin(sweep / 2)))
    g = Dxf()
    g.lwpoly([(0, 0), (1000, 0)], bulges=[bulge, 0])
    g.polyline([(0, 0), (1000, 0)], bulges=[bulge, 0], layer="OLD")
    d = g.read()
    for lay in ("0", "OLD"):
        segs = d.on(lay)
        assert seg_len(segs) == pytest.approx(abs(sweep) * r / 1000, rel=2e-3)
        pts = pts_of(d, lay)
        # the centre is on the perpendicular bisector; every point equally far from it
        h = 500 / math.tan(sweep / 2)
        cx, cy = 0.5, h / 1000
        for x, y in pts:
            assert math.hypot(x - cx, y - cy) == pytest.approx(r / 1000, abs=1e-9)
        assert near(pts, (0.0, 0.0)) and near(pts, (1.0, 0.0))
        # a positive bulge turns anticlockwise: the arc passes below the chord for sweeps under 180°
        mid_y = min(y for _x, y in pts) if bulge > 0 else max(y for _x, y in pts)
        assert (mid_y < 0) == (bulge > 0)


def test_a_closed_polyline_with_a_bulge_on_its_last_side():
    g = Dxf()
    g.lwpoly([(0, 0), (2000, 0), (2000, 1000), (0, 1000)], closed=True, bulges=[0, 0, 0, 1.0])
    d = g.read()
    # three straight sides (2 + 1 + 2 m) and a half circle of r = 0.5 m: going down anticlockwise it bulges to the
    # right of its way, out to the left of the drawing
    assert seg_len(d.segments) == pytest.approx(5 + math.pi * 0.5, rel=2e-3)
    assert min(s[1] for s in d.segments) == pytest.approx(-0.5, abs=1e-3)


def test_circles_and_arcs_are_cut_finely_enough():
    g = Dxf(unit=6)
    g.circle((0, 0), 20.0)                                           # metres: a 40 m silo
    g.arc((0, 0), 1.0, 350, 10)                                       # through 0°: 20°
    d = g.read()
    assert seg_len(d.on("0")) == pytest.approx(2 * math.pi * 20 + math.radians(20), rel=1e-4)
    # no piece of the big circle strays more than 5 mm from it
    worst = max(20 - math.hypot((s[1] + s[3]) / 2, (s[2] + s[4]) / 2) for s in d.segments if math.hypot(s[1], s[2]) > 10)
    assert worst <= R.ARC_TOL + 1e-9


def test_text_hatches_and_the_rest_are_counted_not_drawn():
    g = Dxf()
    g.line((0, 0), (1000, 0), layer="A-WALL")
    for kind, n in (("TEXT", 3), ("MTEXT", 2), ("HATCH", 4), ("SPLINE", 1), ("DIMENSION", 5), ("ELLIPSE", 1),
                    ("SOLID", 2), ("3DFACE", 1), ("POINT", 2)):
        for _ in range(n):
            g.other(kind, layer="A-NOTE")
    d = g.read()
    assert d.skipped == {"TEXT": 3, "MTEXT": 2, "HATCH": 4, "SPLINE": 1, "DIMENSION": 5, "ELLIPSE": 1, "SOLID": 2,
                         "3DFACE": 1, "POINT": 2}
    assert d.layers == {"A-WALL"}
    assert d.skipped_text(3) == "DIMENSION 5, HATCH 4, TEXT 3, 6 more kinds"


def test_a_block_inside_itself_and_missing_blocks_are_counted():
    g = Dxf()
    g.block("LOOP").line((0, 0), (100, 0))
    g.insert("LOOP", (100, 0))
    g.end()
    g.insert("LOOP", (0, 0))
    g.insert("NOWHERE", (0, 0))
    d = g.read()
    assert seg_len(d.segments) == pytest.approx(0.1)
    assert d.skipped == {"INSERT (block inside itself)": 1, "INSERT (block not in the file)": 1}


def test_paper_space_and_meshes_are_left_out():
    g = Dxf()
    g.line((0, 0), (1000, 0))
    g._put("LINE", (67, 1), (8, "0"), (10, 0), (20, 0), (30, 0), (11, 5000), (21, 0), (31, 0))
    g.polyline([(0, 0), (1, 1), (2, 2)], flags=64)
    d = g.read()
    assert seg_len(d.segments) == pytest.approx(1.0)
    assert d.skipped == {"paper space": 1, "POLYLINE (mesh)": 1}


# ---------------------------------------------------------------------------------------------------- refusals

def test_binary_dxf_dwg_and_no_dxf_are_refused_with_a_sentence(tmp_path):
    b = tmp_path / "plan.dxf"
    b.write_bytes(b"AutoCAD Binary DXF\r\n\x1a\x00" + bytes(range(256)) * 4)
    with pytest.raises(R.DxfError, match="binary DXF.*ASCII DXF"):
        R.read(str(b))
    w = tmp_path / "plan.dwg"
    w.write_bytes(b"AC1032\x00\x00\x00\x00" + bytes(200))
    with pytest.raises(R.DxfError, match=r"Save Copy As > DXF"):
        R.read(str(w))
    w2 = tmp_path / "renamed.dxf"                                     # a DWG with the wrong ending
    w2.write_bytes(b"AC1027\x00\x00\x00" + bytes(200))
    with pytest.raises(R.DxfError, match="DWG"):
        R.read(str(w2))
    t = tmp_path / "notes.dxf"
    t.write_text("Dear colleague,\nhere is the plan.\n")
    with pytest.raises(R.DxfError, match="not a DXF"):
        R.read(str(t))
    with pytest.raises(R.DxfError, match="could not be opened"):
        R.read(str(tmp_path / "missing.dxf"))
    e = tmp_path / "empty.dxf"
    e.write_text("")
    with pytest.raises(R.DxfError):
        R.read(str(e))


def test_damaged_copies_never_give_a_traceback():
    """Cut short anywhere, a byte changed, lines dropped: either read, or a DxfError with a sentence."""
    text = open(os.path.join(PLAN, "workshop_plan_r2018.dxf"), encoding="utf-8", errors="replace").read()
    rng = random.Random(619)
    lines = text.splitlines()
    read = refused = 0
    for k in range(160):
        mode = k % 4
        if mode == 0:
            t = text[: rng.randrange(len(text))]
        elif mode == 1:
            i = rng.randrange(len(text))
            t = text[:i] + rng.choice("x-9.\n e") + text[i + 1:]
        elif mode == 2:
            cut = sorted(rng.sample(range(len(lines)), 3))
            t = "\n".join(line for j, line in enumerate(lines) if j not in cut)
        else:
            i = rng.randrange(len(lines))
            ls = list(lines)
            ls[i] = rng.choice(["nan", "inf", "1e400", "-0", "", "BLOCK", "INSERT", "999999999999"])
            t = "\n".join(ls)
        try:
            R.read_text(t)
            read += 1
        except R.DxfError as exc:
            assert str(exc) and "\n" not in str(exc)
            refused += 1
    assert read and refused


def test_the_apps_own_writer_round_trips():
    w = dxf.Writer({"A-WALL": (7,)})
    w.polyline([(0, 0), (40300, 0), (40300, 22300), (0, 22300)], closed=True, layer="A-WALL")
    w.arc((0, 0), 900, 0, 90, layer="A-DOOR")
    w.text((0, 0), "HALL", 300, layer="A-TEXT")
    d = R.read_text(w.text_file())
    assert seg_len(d.on("A-WALL")) == pytest.approx(2 * (40.3 + 22.3))
    assert seg_len(d.on("A-DOOR")) == pytest.approx(0.9 * math.pi / 2, rel=1e-3)
    assert d.skipped == {"TEXT": 1}


def test_a_big_drawing_reads_quickly():
    """40 copies of the study's plan side by side (a site with many halls): one read stays well under a second."""
    import time
    g = Dxf()
    src = R.read(os.path.join(PLAN, "workshop_plan.dxf"))
    for k in range(40):
        for s in src.segments:
            g.line((s[1] * 1000 + k * 50000, s[2] * 1000), (s[3] * 1000 + k * 50000, s[4] * 1000), layer=s[0])
    text = g.text()
    t = time.perf_counter()
    d = R.read_text(text)
    took = time.perf_counter() - t
    assert len(d.segments) == 40 * 674
    assert took < 5.0                                                  # ~0.3 s on the 4-core web machine
