"""Task 0807a: the crane makers' hooks, hook blocks and detail kit (``lifting_model/hooks.py``, ``details.py``) by their
shapes – OpenCascade, no Blender: one closed solid per part, none inside another, the hook's seat on the hook point the
app counts with, a sheave at every place the app reeves the rope round, the same from the smallest to the largest crane
"Make a crane…" takes, a light level of the same size, and the 12 classes' centres of gravity untouched."""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import pytest

pytest.importorskip("OCP")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import model_overlaps as MO  # noqa: E402
from fresing_render.core import lifting_reeve as RV  # noqa: E402
from fresing_render.core import part_types as PT  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402
from fresing_render.lifting_model import cogs  # noqa: E402
from fresing_render.lifting_model import details as D  # noqa: E402
from fresing_render.lifting_model import equipment as E  # noqa: E402
from fresing_render.lifting_model import hooks as H  # noqa: E402
from fresing_render.lifting_model import make as M  # noqa: E402
from fresing_render.lifting_model import params as P  # noqa: E402

DATA = os.path.join(ROOT, "fresing_render", "data", "lifting")


def mesh(shape, dev=1.0):
    """(points, number of triangles) of a shape."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    BRepMesh_IncrementalMesh(shape, dev, False, 0.35, False)
    ex, pts, n = TopExp_Explorer(shape, TopAbs_FACE), [], 0
    while ex.More():
        loc = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(TopoDS.Face(ex.Current()), loc)
        n += t.NbTriangles()
        for i in range(1, t.NbNodes() + 1):
            p = t.Node(i).Transformed(loc.Transformation())
            pts.append((p.X(), p.Y(), p.Z()))
        ex.Next()
    return np.array(pts), n


def centre(p, m):
    a = g.Asm("X")
    a.add(p, m)
    return g.mass_centre(a)[1]


def good(rows, what=""):
    from OCP.BRepCheck import BRepCheck_Analyzer
    for p, _m in rows:
        assert g.solids(p.shape) == 1, (what, p.name, "not one solid")
        assert g.volume(p.shape) > 0, (what, p.name, "inside out")
        assert BRepCheck_Analyzer(p.shape).IsValid(), (what, p.name, "broken shape")


def clean(rows):
    a = g.Asm("X")
    for p, m in rows:
        a.add(p, m)
    return MO.overlaps(a)


def steel_at(rows, x, y, z, r=0.5):
    """Is there steel round a point of the block's frame?"""
    probe = g.sphere(r, (x, y, z))
    return any(g.volume(g.common(g.xform(p.shape, m), probe)) > 0.02 for p, m in rows)


def with_numbers(kind, start, **kw):
    v = P.of_class(start)
    for k, x in kw.items():
        v[k] = P.field(kind, k).from_ui(x)
    return P.to_class(kind, v, "X")


def ball_class():
    """A loader crane whose rope runs in one fall (none of the 12 since task 0833e)."""
    return with_numbers("KB", "KB-20", hook_falls=1)


# --- the 12 classes -------------------------------------------------------------------------------------------------

def test_centres_of_gravity_are_the_fixed_numbers():
    """Rule 1 of task 0807: more detail never moves a chart. The files carry the numbers of ``cogs.FIXED``; a crane made
    from a class's own numbers too; any other made crane is measured."""
    for name in C.CLASSES:
        with open(os.path.join(DATA, name, f"{name}.json"), encoding="utf-8") as fh:
            assert json.load(fh)["cog"] == cogs.FIXED[name], name
    assert M.cogs_of(P.to_class("AT", P.of_class("AT-40"), "Mine"), None) == cogs.FIXED["AT-40"]
    got = cogs.of("AT-40")
    got["boom"][0] = 99.0
    assert cogs.FIXED["AT-40"]["boom"][0] != 99.0             # a copy
    c = with_numbers("KB", "KB-20", block_h=0.7)
    root, _L = M.builder("KB")(c)
    here = M.cogs_of(c, root)
    assert set(here) == set(cogs.FIXED["KB-20"]) and here["hook_block"] != cogs.FIXED["KB-20"]["hook_block"]


@pytest.mark.parametrize("name", list(C.CLASSES))
def test_a_class_s_hook_block(name):
    c = C.CLASSES[name]
    s = H.spec_of(c)
    falls = E.hook_blocks(c)[0]["falls"]
    rows = H.block(s)
    names = [p.name for p, _m in rows]
    good(rows, name)
    # the right hook for the load: one fall a ball, a heavy crane a double hook
    assert s.kind == ("ball" if falls == 1 else "double" if E.hook_blocks(c)[0]["wll"] >= H.DOUBLE_FROM else "single"), name
    assert "HOOK BLOCK HOOK" in names and "HOOK BLOCK" in names        # the names the app and older projects look for
    assert names.count("HOOK LATCH") == (2 if s.kind == "double" else 1)
    assert names.count("BLOCK SHEAVE") == (0 if falls == 1 else RV.sheaves_for(falls)[1])
    assert all(H.in_block(n) for n in names), names
    # the hook point is the seat: steel right under it, air right above
    assert steel_at(rows, 0, 0, -1.0) and not steel_at(rows, 0, 0, 1.0)
    # a real bowl, not a stub (until 0807a it ended a hand's breadth above the hook point): steel round the seat
    a = H.sizes(s).a if s.kind != "ball" else None
    if s.kind == "single":
        ring = [steel_at(rows, 0.62 * a * np.cos(t), 0, 0.5 * a + 0.62 * a * np.sin(t)) for t in np.radians([180, 225, 270, 315, 350])]
        assert all(ring), ring
    # the plate says the crane's own load
    if s.kind != "ball":
        assert H.load_words(s.rated) == f"{s.rated:g} t"


@pytest.mark.parametrize("name", ["AT-40", "CC-750"])
def test_a_sheave_at_every_place_the_app_reeves(name):
    """The app draws the rope round discs at the sheave places of the file (``lifting_rope``): each lies inside a sheave."""
    s = H.spec_of(C.CLASSES[name])
    at = []
    for p, m in H.block(s):
        if p.name == "BLOCK SHEAVE":
            lo, hi = MO._box(g.xform(p.shape, m))
            at.append(0.5 * (lo[1] + hi[1]))
            assert abs(0.5 * (lo[2] + hi[2]) - s.axle) < 0.5
            assert hi[2] - s.axle >= s.rope_r + 0.9 * s.rope_d           # the drawn disc
            assert hi[1] - lo[1] >= 2 * 0.42 * s.pitch
    want = [(k - (s.sheaves - 1) / 2) * s.pitch for k in range(s.sheaves)]
    assert np.allclose(sorted(at), want, atol=0.5)


# --- Make a crane, smallest to largest --------------------------------------------------------------------------------

EXTREMES = [
    ("AT", "AT-40", dict(rated=10, hook_falls=2, line_pull=5, block_h=0.4, hook_mass=0.05)),
    ("AT", "AT-500", dict(rated=1200, hook_falls=32, line_pull=30, block_h=4.0, hook_mass=20)),
    ("CC", "CC-100", dict(rated=20, hook_falls=2, line_pull=10, block_h=0.6)),
    ("CC", "CC-1600", dict(rated=3000, hook_falls=48, line_pull=50, block_h=6.0)),
    ("KB", "KB-20", dict(moment=5, max_cap=0.5, line_pull=0.5, block_h=0.2)),
    ("KB", "KB-200", dict(moment=400, max_cap=20, line_pull=20, block_h=2.0)),
]


@pytest.mark.parametrize("kind,start,numbers", EXTREMES, ids=[f"{k}-{n['block_h']}" for k, _s, n in EXTREMES])
def test_the_smallest_and_the_largest_block(kind, start, numbers):
    s = H.spec_of(with_numbers(kind, start, **numbers))
    for light in (False, True):
        rows = H.block(s, light)
        good(rows, (kind, light))
        assert steel_at(rows, 0, 0, -1.0, 0.4) and not steel_at(rows, 0, 0, 1.0, 0.4)
        low = min(float(mesh(g.xform(p.shape, m))[0][:, 2].min()) for p, m in rows)
        assert -0.25 * s.height < low < 0.0                              # the hook's steel under the hook point
    assert clean(H.block(s)) == []


@pytest.mark.parametrize("name", ["AT-40", "CC-300", "KB-50"])
def test_the_light_block_is_the_same_size_with_few_triangles(name):
    s = H.spec_of(C.CLASSES[name])
    out = []
    for light in (False, True):
        m = [mesh(g.xform(p.shape, W)) for p, W in H.block(s, light)]
        pts = np.concatenate([x[0] for x in m])
        out.append((pts.min(axis=0), pts.max(axis=0), sum(x[1] for x in m)))
    (lo, hi, n), (lo2, hi2, n2) = out
    assert np.all(np.abs(np.concatenate((lo - lo2, hi - hi2))) < 0.04 * s.height), (lo, lo2, hi, hi2)
    assert n2 < 0.4 * n, (n, n2)


def test_a_double_hook_the_shape_library_cannot_join_at_once():
    """Found by the independent tester: at this exact size OpenCascade's join gives loose pieces; the hook is then made
    a hair (under a mm) beside it – same seat, same shank."""
    c = P.to_class("CC", dict(P.of_class("CC-300"), rated=2928.4, hook_falls=30, line_pull=22.577, block_h=3255.0, boom_w=3012.7), "X")
    s = H.spec_of(c)
    rows = H.block(s)
    good(rows)
    assert steel_at(rows, 0, 0, -1.0) and not steel_at(rows, 0, 0, 1.0)


def test_the_plate_never_says_more_than_the_crane_lifts():
    assert [H.load_words(x) for x in (0.55, 0.96, 6.45, 1.25, 16.0, 40.0, 1200.0, 0.5, 12.3456)] == [
        "0.55 t", "0.96 t", "6.45 t", "1.25 t", "16 t", "40 t", "1200 t", "0.5 t", "12.345 t"]
    assert g.solids(D.stencil(H.load_words(102.345), 300, 160, 2)) == 1


def test_the_parts_of_a_block_hang_upright():
    """The web 3D model keeps turns in 16 bits: hook-block parts at different turns came apart by 0.6 mm on the page of
    an AT-40 (0.5 mm is allowed there), so a crane's block only moves its parts, and the shapes stay where they were."""
    from fresing_render.lifting_model import common as K, details as D
    for name in ("AT-40", "CC-300", "KB-50"):
        s = H.spec_of(C.CLASSES[name])
        was = H.block(s)
        now = D.upright(was)
        assert all(np.allclose(m[:3, :3], np.eye(3)) for _p, m in now)
        assert [p.name for p, _m in now] == [p.name for p, _m in was]
        for (p, m), (q, n) in zip(was, now):
            a, b = g.volume(p.shape), g.volume(q.shape)
            assert b == pytest.approx(a, rel=1e-6) and np.allclose(centre(p, m), centre(q, n), atol=1e-3), p.name
    rows, _f, _r, _h = K.hook_block((1000.0, 0.0, 9000.0), 200.0, 2000.0, 900.0, 8.0, H.spec_of(C.CLASSES["AT-40"]))
    assert all(np.allclose(m[:3, :3], np.eye(3)) for _p, m in rows)


# --- the rope's fixed end ---------------------------------------------------------------------------------------------

def test_the_fixed_end_sits_where_the_rope_ends():
    """Ready for the new boom heads (0807b – d): a wedge socket on a link at the place the app ends the rope."""
    s = H.spec_of(C.CLASSES["AT-100"])
    rows = H.fixed_point(s)
    good(rows)
    assert clean(rows) == []
    names = [p.name for p, _m in rows]
    assert "ROPE WEDGE SOCKET" in names and "WIRE ROPE END" in names
    lo, hi = zip(*[MO._box(g.xform(p.shape, m)) for p, m in rows if p.name == "ROPE WEDGE SOCKET"])
    assert lo[0][0] - 1 <= -s.head_r <= hi[0][0] + 1
    y = (s.heads + 1) / 2 * s.head_pitch
    assert lo[0][1] - 1 <= y <= hi[0][1] + 1
    assert H.fixed_point(H.spec_of(ball_class())) == []                  # one fall: the rope ends at the ball


# --- the detail kit ---------------------------------------------------------------------------------------------------

KIT = {
    "cab": lambda k, l: D.cab(1700 * k, 1000 * k, 1750 * k, light=l),
    "ladder": lambda k, l: D.ladder(2200 * k, light=l),
    "steps": lambda k, l: D.steps(3, 600 * k, light=l),
    "handrail": lambda k, l: D.handrail([(0, 0, 0), (2400 * k, 0, 0), (2400 * k, 1000 * k, 0)], light=l),
    "work_lamp": lambda k, l: D.work_lamp(120 * k, light=l),
    "beacon": lambda k, l: D.beacon(140 * k, light=l),
    "mirror": lambda k, l: D.mirror(200 * k, 380 * k, 450 * k, light=l),
    "hydraulic_hose": lambda k, l: D.hydraulic_hose([(0, 0, 0), (300 * k, 60 * k, 120 * k), (700 * k, 0, 0)], 30 * k, light=l),
    "pin": lambda k, l: D.pin(100 * k, 400 * k, light=l),
    "winch": lambda k, l: D.winch(250 * k, 700 * k, 20 * k, layers=3, light=l),
    "tyre": lambda k, l: D.tyre(675 * k, 450 * k, light=l),
    "wheel_rim": lambda k, l: D.wheel_rim(390 * k, 450 * k, light=l),
    "load_plate": lambda k, l: D.load_plate("SWL 16 t", 500 * k, 120 * k, light=l),
}
WALL = {"ladder": 0.2, "steps": 0.05, "tyre": 0.03, "winch": 0.12, "mirror": 0.05, "work_lamp": 0.18, "beacon": 0.08,
        "cab": 0.03}


@pytest.mark.parametrize("name", list(KIT))
def test_a_kit_part_at_every_size_and_level(name):
    for k in (0.6, 1.0, 1.8):
        size = []
        for light in (False, True):
            parts = KIT[name](k, light)
            rows = [(p, np.eye(4)) for p in parts]
            good(rows, (name, k, light))
            if not light:
                assert clean(rows) == [], (name, k)
            m = [mesh(p.shape) for p in parts]
            pts = np.concatenate([x[0] for x in m])
            size.append((pts.max(axis=0) - pts.min(axis=0), sum(x[1] for x in m)))
        (a, n), (b, n2) = size
        if name not in ("hydraulic_hose", "pin", "ladder"):   # (their light form leaves the fittings, keeper, brackets out)
            assert np.all(np.abs(a - b) <= WALL.get(name, 0.06) * a.max()), (name, k, a, b)
        assert n2 <= max(0.6 * n, 60), (name, k, n, n2)


def test_cylinder_ends_fuse_with_a_rod():
    for k in (0.5, 1.0, 2.5):
        for light in (False, True):
            eye = D.cylinder_eye(100 * k, 120 * k, 140 * k, 260 * k, light)
            rod = g.fuse(eye, g.cyl(70 * k, 900 * k, (250 * k, 0, 0), (1, 0, 0)))
            barrel = g.fuse(g.cyl(130 * k, 800 * k, (-800 * k, 0, 0), (1, 0, 0)), D.cylinder_gland(260 * k, 180 * k, light=light))
            good([(D.Part("A", rod, D.K.STEEL), None), (D.Part("B", barrel, D.K.STEEL), None)], (k, light))
            assert g.volume(g.common(eye, g.cyl(49 * k, 400 * k, (0, -200 * k, 0), (0, 1, 0)))) < 1.0      # room for the pin


def test_stripes_and_signs():
    for w, h in ((800, 140), (300, 300), (90, 1200)):
        s = D.stripe_box(w, h, 2)
        good([(D.Part("S", s, D.BLACK), None)])
        assert 0.35 < g.volume(s) / (w * h * 2) < 0.75
    good([(p, None) for p in D.warning_sign(300)])
    for text in ("0123456789", "SWL 1.5 t", "3000 t"):
        plate = D.stencil(text, 600, 100, 2)
        assert g.solids(plate) == 1, text                              # no loose middles: a stencil


def test_the_kit_s_names_keep_their_look():
    """Part names decide the look: paint stays the CAD's paint, glass is glass, rubber is rubber, ropes are steel – and
    a cab is not taken for its operator (the name "OPERATOR CAB" gets the dummy's look)."""
    def look(p, asm):
        colour = "#%02X%02X%02X" % tuple(int(round(x * 255)) for x in p.color[:3])
        group = PT.classify(p.name, f"CRANE/{asm}", asm, "", colour)
        return (PT.look_for_group(group) or ("", colour)), colour             # no group: the CAD colour as it is

    parts = {p.name: (p, "SUPERSTRUCTURE.ASM") for f in KIT.values() for p in f(1.0, False)}
    parts.update({p.name: (p, "HOOK BLOCK.ASM") for s in ("AT-40", "CC-300", "KB-50")
                  for p, _m in H.block(H.spec_of(C.CLASSES[s]))})
    parts.update({p.name: (p, "HOOK BLOCK.ASM") for p, _m in H.block(H.spec_of(ball_class()))})
    got = {n: look(*x) for n, x in parts.items()}
    for n in ("BLOCK SHEAVE CHEEKS", "WINCH LINE WEIGHT", "HOIST WINCH STAND", "HANDRAIL", "BLOCK WARNING LABEL", "LADDER",
              "CRANE CAB", "MIRROR", "WORK LAMP", "BEACON", "BLOCK NAMEPLATE", "BLOCK NAMEPLATE TEXT"):
        (_mat, paint), cad = got[n]
        assert paint == cad, (n, got[n])
    want = {"CAB GLASS": "glass_clear", "WIPER": "rubber_black", "TYRE": "plastic_matte", "HOOK BLOCK HOOK": "galvanized",
            "WIRE ROPE END": "galvanized", "HYDRAULIC HOSE": "plastic_matte"}
    assert {n: got[n][0][0] for n in want} == want
    assert "mannequin_matte" not in {x[0][0] for x in got.values()}
