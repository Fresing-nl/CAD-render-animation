"""Task 0807b: the mobile cranes' shapes (``lifting_model/mobile*.py``) – OpenCascade, no Blender: one closed solid per
part that stays valid through the STEP file, none inside another, everything there from the smallest to the largest crane
"Make a crane…" takes, room for what the app draws itself (the reeved rope, its drum and sheaves), the four classes
different as real ones are, a light level of the same size, and the STEP file written shorter with the same crane in it."""

from __future__ import annotations

import collections
import os
import random
import sys

import numpy as np
import pytest

pytest.importorskip("OCP")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import model_overlaps as MO  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402
from fresing_render.lifting_model import common as K  # noqa: E402
from fresing_render.lifting_model import hooks as H  # noqa: E402
from fresing_render.lifting_model import mobile, mobile_carrier, mobile_upper  # noqa: E402
from fresing_render.lifting_model import params as P  # noqa: E402
from fresing_render.lifting_model import step_small as SS  # noqa: E402

NAMES = [n for n, c in C.CLASSES.items() if c.kind == "AT"]
# what no mobile crane may lose, whatever its numbers (OpenCascade gives an empty shape without an error when two
# shapes share a face: the bumper was gone that way)
ALWAYS = ("CHASSIS FRAME", "CARRIER DECK", "CARRIER CAB", "CARRIER CAB WINDOW", "FRONT BUMPER", "RADIATOR GRILLE", "TYRE", "WHEEL RIM",
          "STEERED AXLE", "MUDGUARD", "SLEWING RING", "TURNTABLE", "UPPER FRAME", "BOOM PIVOT LUG", "LUFF PIN", "CRANE CAB",
          "HYDRAULIC TANK", "HOIST WINCH DRUM", "COUNTERWEIGHT", "BOOM BASE SECTION", "BOOM HEAD", "HEAD SHEAVE",
          "LUFF CYLINDER BARREL", "LUFF CYLINDER ROD", "HOIST ROPE")


def parts_of(root) -> dict:
    """Part -> its places, for every different part of a crane."""
    out = {}
    for node, _u, W, *_ in g.walk(root):
        if isinstance(node, g.Part):
            out.setdefault(id(node), (node, []))[1].append(W)
    return {n.name + f" #{i}": (n, w) for i, (n, w) in enumerate(out.values())}


def names(root):
    return collections.Counter(n.name for n, *_ in g.walk(root) if isinstance(n, g.Part))


def size(root):
    """The crane's box without its hook and rope (in the CAD pose a long hook block hangs lower than the ground)."""
    from test_lifting_hooks import mesh
    lo, hi = np.full(3, 1e12), np.full(3, -1e12)
    for part, places in parts_of(root).values():
        if part.name == "HOIST ROPE" or H.in_block(part.name):
            continue
        pts, _n = mesh(part.shape, 5.0)
        for W in places:
            q = pts @ W[:3, :3].T + W[:3, 3]
            lo, hi = np.minimum(lo, q.min(axis=0)), np.maximum(hi, q.max(axis=0))
    return lo, hi


def pushed(start: str, up: dict) -> dict:
    """A class's numbers with some pushed as far as "Make a crane…" takes them (+1 up, -1 down), one after the other."""
    v = dict(P.of_class(start))
    for key, way in up.items():
        f = P.field("AT", key)
        end = (f.hi if way > 0 else f.lo) * f.scale
        for share in (1.0, 0.8, 0.6, 0.4, 0.2, 0.1):
            x = v[key] + (end - v[key]) * share
            x = (2 * round(x / 2) if key == "hook_falls" else round(x)) if f.integer else round(x, f.digits)
            if x != v[key] and not P.validate("AT", dict(v, **{key: x})):
                v[key] = x
                break
    return v


SIZE = ("rated", "sections", "L0", "Lmax", "boom_w", "boom_h", "axles", "wheel_r", "width", "spread_full", "span_x", "pad",
        "cw_3", "cw_x", "hook_falls", "line_pull", "block_h")
CORNERS = {
    "smallest": lambda: pushed("AT-40", {k: -1 for k in SIZE[::-1]}),
    "largest": lambda: pushed("AT-500", {k: 1 for k in SIZE[::-1]}),
    "fat boom": lambda: pushed("AT-250", {"boom_w": 1, "boom_h": 1, "wall": 1, "gap": 1, "wheel_r": 1, "width": -1}),
    "slim boom": lambda: pushed("AT-250", {"boom_w": -1, "boom_h": -1, "wheel_r": -1, "sections": 1, "axles": 1, "width": 1}),
    "short": lambda: pushed("AT-100", {"L0": -1, "axles": 1, "cw_x": 1, "cw_3": 1, "span_x": -1, "pad": 1}),
    "random": lambda: P.random_values("AT", random.Random(807), spread=0.45),
}


def whole(root, where) -> None:
    """Every part one closed solid with a volume, its shape valid, triangles on each of its faces."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from test_lifting_hooks import mesh
    for name, (part, _w) in parts_of(root).items():
        assert g.solids(part.shape) == 1, (where, name)
        assert g.volume(part.shape) > 0.0, (where, name)
        assert BRepCheck_Analyzer(part.shape).IsValid(), (where, name)
        assert mesh(part.shape, 5.0)[1] >= 12, (where, name)           # (a face without triangles stops it)


@pytest.mark.parametrize("key", CORNERS)
def test_every_crane_the_user_can_make_is_complete(key):
    v = CORNERS[key]()
    root, _L = mobile.build(P.to_class("AT", v, "MADE"))
    whole(root, (key, v))
    have = names(root)
    assert [n for n in ALWAYS if not have[n]] == [], (key, v)
    lo, _hi = size(root)
    assert lo[2] == pytest.approx(0.0, abs=5.0), (key, lo)                          # it stands on the ground


@pytest.mark.parametrize("key", CORNERS)
def test_no_part_inside_another_in_a_made_crane(key):
    root, _L = mobile.build(P.to_class("AT", CORNERS[key](), "MADE"))
    assert MO.overlaps(root, skip_pair=MO.moving_pair) == [], key


# what must be held by something you can see (the independent tester found them loose, 9 to 100 mm from all else)
HELD = (("FRONT BUMPER", "CHASSIS FRAME"), ("MUDGUARD", "CHASSIS FRAME"), ("STEERED AXLE", "CHASSIS FRAME"),
        ("DASHBOARD", "CARRIER CAB"), ("WORK LAMP", "CRANE CAB"), ("FOLDING JIB HEAD", "FOLDING JIB FRAME"),
        ("BOOM HEAD", "BOOM SECTION"), ("BOOM REST", "CARRIER DECK"))


@pytest.mark.parametrize("name", NAMES)
def test_nothing_hangs_in_the_air(name):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    root, _L = mobile.build(C.CLASSES[name])
    rows = [(n.name, g.xform(n.shape, W)) for n, _u, W, *_ in g.walk(root) if isinstance(n, g.Part)]
    loose = []
    for what, on in HELD:
        to = [s for n, s in rows if n.startswith(on)]
        for s in (s for n, s in rows if n == what):
            d = min(BRepExtrema_DistShapeShape(s, t).Value() for t in to)
            if d > 0.5:
                loose.append((what, on, round(d, 1)))
    assert loose == []


@pytest.mark.parametrize("name", NAMES)
def test_the_ropes_go_free_through_the_boom_head(name):
    """The falls on the boom's side of the head sheaves, plumb at any luff. (The lead rope comes over a guide roller since task
    0833e: ``test_lifting_rope_way.py`` follows its whole way.)"""
    c = C.CLASSES[name]
    root, L = mobile.build(c)
    spec = mobile_upper.Boom(c, L, mobile_carrier.look(c)).spec
    head = next(g.xform(n.shape, W) for n, _u, W, *_ in g.walk(root) if isinstance(n, g.Part) and n.name == "BOOM HEAD")
    x, _y, z = L.pts["sheave"]
    r, hit = spec.head_r, []
    for k in range(spec.heads):
        y = (k - (spec.heads - 1) / 2) * spec.head_pitch
        ropes = []
        for deg in (3, 10, 25, 45, 60, 82):
            a = np.radians(deg)
            ropes.append(((x - r * np.cos(a), y, z + r * np.sin(a)), (-np.sin(a), 0.0, -np.cos(a)), deg))
        for at, way, what in ropes:
            v = g.volume(g.common(head, g.cyl(spec.rope_d / 2, 1500.0, tuple(map(float, at)), tuple(map(float, way)))))
            if v > 1.0:
                hit.append((k, what, round(v)))
    assert hit == []


@pytest.mark.parametrize("start, up", [("AT-40", {"rated": 171}), ("AT-40", {"L0": 10200, "wheel_r": 450, "cw_x": 2270})])
def test_the_boom_rest_finds_its_place(start, up):
    root, _L = mobile.build(P.to_class("AT", dict(P.of_class(start), **up), "MADE"))
    assert names(root)["BOOM REST"] == 1


@pytest.mark.parametrize("name", NAMES)
def test_the_light_crane_is_as_big_with_few_triangles(name):
    from test_lifting_hooks import mesh
    got = []
    for light in (False, True):
        root, _L = mobile.build(C.CLASSES[name], light)
        tri = sum(mesh(p.shape)[1] * len(w) for p, w in parts_of(root).values())
        got.append((size(root), tri, names(root), root))
    (a, b), (c, d) = got[0][0], got[1][0]
    assert np.abs(a - c).max() < 150.0 and np.abs(b - d).max() < 150.0, (name, a, c, b, d)
    assert got[1][1] < 0.30 * got[0][1], (name, got[0][1], got[1][1])
    assert [n for n in ALWAYS if not got[1][2][n]] == [], name
    whole(got[1][3], (name, "light"))

    # the light one has every sub-assembly a joint moves
    def asms(root):
        return {n.node.name for _p, _u, _w, _l, path in g.walk(root) for n in path if n.node.name.endswith(".ASM")}
    near = {n for n in asms(got[0][3]) if not n.startswith("FOLDING JIB")}
    assert near <= asms(got[1][3]), name


def test_the_four_sizes_differ():
    looks = {n: mobile_carrier.look(C.CLASSES[n]) for n in NAMES}
    assert len(set(looks.values())) == 4
    have = {n: names(mobile.build(C.CLASSES[n], light=True)[0]) for n in NAMES}
    slabs = [have[n]["COUNTERWEIGHT"] for n in NAMES]
    assert slabs == sorted(slabs) and len(set(slabs)) == 4, slabs
    assert have["AT-500"]["BOOM GUY MAST"] == 2 and not have["AT-100"]["BOOM GUY MAST"]
    assert have["AT-100"]["FOLDING JIB"] and not have["AT-500"]["FOLDING JIB"] and not have["AT-40"]["FOLDING JIB"]


@pytest.mark.parametrize("name", NAMES)
def test_room_for_the_rope_the_app_draws(name):
    """The app draws the reeved rope's sheaves over the CAD's, and the fixed end hangs beside them: nothing of the boom
    head in the sheaves' own room, no part of the crane in the drum's flanges."""
    c = C.CLASSES[name]
    root, L = mobile.build(c)
    s = H.spec_of(c)
    x, _y, z = L.pts["sheave"]
    sheaves = g.cyl(s.head_r + 0.9 * s.rope_d, s.heads * s.head_pitch, (x, -0.5 * s.heads * s.head_pitch, z), (0, 1, 0))
    wx, wz, wr = L.pts["winch"]
    rd = 1.35 * wr
    flanges = [g.tube(rd, wr + 1.0, 40.0, (wx, y, wz), (0, 1, 0)) for y in (-c.boom_w / 2 - 40.0, c.boom_w / 2)]
    seen = 0
    for part, places in parts_of(root).values():
        for W in places:
            sh = g.xform(part.shape, W)
            if part.name in ("BOOM HEAD", f"BOOM SECTION {c.sections}", f"BOOM SECTION {c.sections - 1}", "BOOM SLIDE BLOCK"):
                assert g.volume(g.common(sh, sheaves)) < 1.0, (name, part.name)
                seen += 1
            if part.name in ("UPPER FRAME", "WINCH STAND", "BOOM PIVOT LUG", "HOIST WINCH DRIVE", "ENGINE BONNET", "HYDRAULIC TANK"):
                for f in flanges:
                    assert g.volume(g.common(sh, f)) < 1.0, (name, part.name)
                seen += 1
    assert seen >= 9
    assert names(root)["ROPE WEDGE SOCKET"] == names(root)["ROPE ANCHOR PLATE"] == s.ropes       # each rope's fixed end


def test_the_corner_trim_never_loses_a_part():
    a = g.box(0, 0, 0, 100, 60, 40)
    t = mobile_carrier.trim(a, mobile_carrier.around(0, 100, 0, 60, 0, 40, 15.0))
    assert g.solids(t) == 1 and 0.97 * g.volume(a) < g.volume(t) < g.volume(a)
    assert mobile_carrier.trim(a, g.box(500, 0, 0, 10, 10, 10)) is a


# ---------------------------------------------------------------------------------------------------------------------
# the shorter STEP file

def _solids(path):
    """(area, volume, centre, valid) of every solid of a STEP file, in its order."""
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    r = STEPControl_Reader()
    r.ReadFile(path)
    r.TransferRoots()
    e, out = TopExp_Explorer(r.OneShape(), TopAbs_SOLID), []
    while e.More():
        a, v = GProp_GProps(), GProp_GProps()
        BRepGProp.SurfaceProperties_s(e.Current(), a)
        BRepGProp.VolumeProperties_s(e.Current(), v)
        c = v.CentreOfMass()
        out.append((a.Mass(), v.Mass(), c.X(), c.Y(), c.Z(), BRepCheck_Analyzer(e.Current()).IsValid()))
        e.Next()
    return out


def test_the_shorter_file_holds_the_same_crane(tmp_path, monkeypatch):
    root, _L = mobile.build(C.CLASSES["AT-40"])
    raw, short = str(tmp_path / "raw.step"), str(tmp_path / "short.step")
    with monkeypatch.context() as m:
        m.setattr(SS, "shrink", lambda p: None)
        K.write_step(root, raw)
    with open(raw, encoding="latin-1", newline="") as fh:
        text = fh.read()
    with open(short, "w", encoding="latin-1", newline="") as fh:
        fh.write(text)
    SS.shrink(short)
    assert os.path.getsize(short) < 0.75 * os.path.getsize(raw)
    a, b = _solids(raw), _solids(short)
    assert len(a) == len(b) == sum(names(root).values())
    assert all(x[5] for x in b)
    a, b = np.array(a, float), np.array(b, float)
    assert np.abs(a[:, :2] / b[:, :2] - 1.0).max() < 1e-7
    assert np.abs(a[:, 2:5] - b[:, 2:5]).max() < 1e-5                              # mm


def test_the_writer_keeps_names_and_leaves_a_strange_file_alone(tmp_path):
    head, tail = "ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\n", "ENDSEC;\nEND-ISO-10303-21;\n"
    body = ("#1 = CARTESIAN_POINT('',(1.00000000000012,-0.,2.5E-17));\n#2 = CARTESIAN_POINT('',(1.,0.,0.));\n"
            "#3 = PRODUCT('O''NEIL; #2 = X (1.500)','a\n b',\n  (#1,#2));\n#4 = VECTOR('',#5,1.);\n#5 = DIRECTION('',(0.,0.,1.));\n")
    got = SS.smaller(head + body + tail)
    assert "#1=CARTESIAN_POINT('',(1.,0.,0.));" in got and got.count("CARTESIAN_POINT") == 1
    assert "'O''NEIL; #2 = X (1.500)'" in got and "(#1,#1)" in got and "VECTOR('',#4,1.)" in got
    odd = tmp_path / "odd.step"
    odd.write_text("DATA;\nnot an entity;\nENDSEC;\n", encoding="latin-1")
    SS.shrink(str(odd))
    assert odd.read_text(encoding="latin-1") == "DATA;\nnot an entity;\nENDSEC;\n"


def test_two_parts_at_the_same_place_keep_a_place_each():
    """0848: OpenCascade reads a placement two parts of the tree share as one: the second part went missing its place."""
    text = ("DATA;\n#1=AXIS2_PLACEMENT_3D('',#5,#6,#6);\n#2=AXIS2_PLACEMENT_3D('',#5,#6,#6);\n#3=ITEM_DEFINED_TRANSFORMATION('','',#1,#2);\n"
            "#4=ITEM_DEFINED_TRANSFORMATION('','',#2,#1);\n#5=CARTESIAN_POINT('',(0.,0.,0.));\n#6=DIRECTION('',(0.,0.,1.));\n"
            "#7=AXIS2_PLACEMENT_3D('',#5,#6,#6);\n#8=AXIS2_PLACEMENT_3D('',#5,#6,#6);\n#9=PLANE('',#7);\n#10=CIRCLE('',#8,2.);\nENDSEC;\n")
    got = SS.smaller(text)
    assert got.count("AXIS2_PLACEMENT_3D") == 3, got      # two of the tree, one shared by the plane and the circle


def test_a_wire_sling_hangs_within_its_room():
    """Rope, eyes and ferrules at every size: one solid each, few triangles, no wider than its bight, none through another
    (a rope surface through uneven sections once ran wild: 629 mm wide instead of 212, and a cut with it took minutes)."""
    from fresing_render.demo_model import geom as g
    from fresing_render.lifting_model import stowed as S
    from test_lifting_hooks import mesh
    seen = 0
    for rated in (40, 60, 100, 160, 250, 350, 500):
        d = S.duty(rated).wire
        rows = [r for r in S.sling_frame(1180, 670, 920, False, S.duty(rated)) if r[0].name.startswith("WIRE")][:5]
        if not rows:
            continue
        seen += 1
        assert [p.name for p, _m in rows] == ["WIRE SLING"] + 2 * ["WIRE SLING EYE", "WIRE SLING FERRULE"]
        for p, _m in rows[:3]:
            pts, n = mesh(p.shape)
            pts = np.array(pts)
            assert g.solids(p.shape) == 1 and n < 5000, (rated, p.name, n)
            assert np.ptp(pts[:, 1]) < S.wire_sling_room(d), (rated, p.name)
            assert np.ptp(pts[:, 0]) < 0.42 * 1180, (rated, p.name)
        at = [g.xform(p.shape, m) for p, m in rows]
        assert all(g.volume(g.common(a, b)) < 1.0 for i, a in enumerate(at) for b in at[i + 1:]), rated
    assert seen >= 6


def test_the_gear_is_as_heavy_as_the_crane():
    """The owner, 22 Dec 2026: lifting equipment for a large crane is typically not light duty."""
    from fresing_render.lifting_model import stowed as S
    small, big = S.duty(40.0), S.duty(500.0)
    assert not small.heavy and big.heavy
    assert [q.wll for q in small.slings] == [3.0, 4.0, 5.0] and min(q.wll for q in big.slings) >= 30.0
    assert all(q.colour == S.STRAP for q in big.slings), "10 t and above is orange (EN 1492)"
    last = S.duty(5.0)
    for t in (10.0, 40.0, 100.0, 250.0, 500.0, 1200.0):
        q = S.duty(t)
        assert q.wire >= last.wire and q.shackles[0] >= last.shackles[0] and q.slings[2].t >= last.slings[2].t
        last = q


@pytest.mark.parametrize("name, heavy", (("AT-40", False), ("AT-500", True)))
def test_a_crane_carries_gear_of_its_size(name, heavy):
    root, _L = mobile.build(C.CLASSES[name])
    size = {}
    for p, *_ in g.walk(root):
        if isinstance(p, g.Part) and p.name in ("BOW SHACKLE", "WIRE SLING", "WEBBING LOOP", "WOODEN MAT", "STORAGE CHEST", "OUTRIGGER MAT"):
            size.setdefault(p.name, []).append(MO._box(p.shape))
    need = {"BOW SHACKLE", "WIRE SLING", "WEBBING LOOP", "WOODEN MAT", "OUTRIGGER MAT"} | ({"STORAGE CHEST"} if heavy else set())
    assert need <= set(size)                                       # (a small crane has no room for the chest on its deck)
    high = max(b[1][2] - b[0][2] for b in size["BOW SHACKLE"])
    assert (high > 250.0) if heavy else (60.0 < high < 150.0), high
