"""Crawler cranes drawn in detail (task 0807c): the lattice sections, the pendants, the tracks' frames and the smaller STEP
file – OpenCascade only, no Blender. The four classes themselves are checked by ``test_lifting_cranes*.py`` (joints, poses,
charts), ``test_builtin_models_clean.py`` (no part inside another) and ``test_lifting_pose_clash_cc_*.py`` (in every pose).
"""

from __future__ import annotations

import math
import os
import re
import sys

import numpy as np
import pytest

pytest.importorskip("OCP")

from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.demo_model.geom import Part  # noqa: E402
from fresing_render.importer import packed  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402
from fresing_render.lifting_model import common as K  # noqa: E402
from fresing_render.lifting_model import crawler  # noqa: E402
from fresing_render.lifting_model import lattice as X  # noqa: E402
from fresing_render.lifting_model import params as P  # noqa: E402
from fresing_render.lifting_model import step_small  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def _valid(shape) -> bool:
    from OCP.BRepCheck import BRepCheck_Analyzer
    return BRepCheck_Analyzer(shape).IsValid()


def _parts(root) -> dict:
    """id -> part, each shape once."""
    return {id(n): n for n, *_ in g.walk(root) if isinstance(n, Part)}


def _names(root) -> list:
    return [n.name for n, *_ in g.walk(root) if isinstance(n, Part)]


def _box(root):
    import model_overlaps
    lo, hi = zip(*[(a, b) for _n, _s, a, b in model_overlaps.placed(root)])
    return np.min(lo, axis=0), np.max(hi, axis=0)


SMALL = {"boom_w": 840.0, "boom_cad": 20160.0, "gauge": 2408.0, "cw_x": 2576.0, "shoe_w": 448.0, "pitch": 120.0, "hook_falls": 2,
         "line_pull": 5.0, "rated": 20.0}


def small_values() -> dict:
    """CC-100 at a little over half its size, on one loop of rope: about the smallest crane the limits allow."""
    v = dict(P.of_class("CC-100"))
    v.update(SMALL)
    v["boom_lengths"] = tuple(0.56 * x for x in v["boom_lengths"])
    v["block_h"] = 0.56 * v["block_h"]
    return v


def test_a_section_is_one_solid_between_its_pins():
    W, L, rc, rl = 2100.0, 9000.0, 94.5, 42.0
    full = (W / 2, W / 2, W / 2)
    s = X.section(L, full, full, rc, rl)
    assert g.solids(s) == 1 and _valid(s)
    import model_overlaps
    lo, hi = model_overlaps._box(s)
    assert lo[0] == pytest.approx(X.END * rc, abs=1.0) and hi[0] == pytest.approx(L - X.END * rc, abs=1.0)
    assert hi[1] == pytest.approx(W / 2 + rc, abs=12.0) and hi[2] == pytest.approx(W / 2 + rc, abs=12.0)   # (OpenCascade's boxes are loose)
    light = X.section(L, full, full, rc, rl, light=True)
    assert g.solids(light) == 1
    # a lattice, not a box: far lighter than a tenth of the block round it
    assert g.volume(s) < 0.05 * L * W * W
    assert g.volume(light) == pytest.approx(g.volume(s), rel=0.45)


def test_sections_add_up_to_the_boom():
    for length, W in ((18000.0, 1500.0), (52000.0, 2100.0), (92600.0, 3600.0), (195000.0, 800.0), (9000.0, 5000.0)):
        base, ins, n, head = X.split(length, W)
        assert base + n * ins + head == pytest.approx(length)
        assert min(base, ins, head) > 0 and 1 <= n <= 14


def test_pendant_bars_slide_between_their_ropes():
    """The bars' end stays between the ropes over the whole stroke: never into the yoke, never out of the spreader."""
    import model_overlaps
    for name in ("CC-300", "CC-1600"):
        for cy in C.layout(C.CLASSES[name]).cylinders:
            fit = cy["fit"]
            b, r = np.array(cy["barrel_pin"]["point"], float), np.array(cy["rod_pin"]["point"], float)
            d = (r - b) / np.linalg.norm(r - b)
            bar, rod = crawler.pendant_parts(("BAR", "ROD"), b, r, fit)
            for p in (bar, rod):
                assert g.solids(p.shape) == 1 and _valid(p.shape), (name, cy["name"], p.name)
            for short in (fit["dmin"], fit["dmin"] + fit["stroke"]):
                moved = g.xform(rod.shape, g.T(*((short - fit["cad"]) * d)))
                assert g.volume(g.common(bar.shape, moved)) < model_overlaps.MIN_VOLUME, (name, cy["name"], short)
                # still in the spreader: the pair together reaches from pin to pin without a gap
                M = np.linalg.inv(g.Frame(b, d, np.cross(d, (0.0, 1.0, 0.0))))
                end = model_overlaps._box(g.xform(bar.shape, M))[1][0]
                start = model_overlaps._box(g.xform(moved, M))[0][0]
                assert start < end - 2.0 * fit["rod_r"], (name, cy["name"], short, start, end)


@pytest.fixture(scope="module")
def cranes():
    made = {}

    def get(name, light=False):
        if (name, light) not in made:
            made[name, light] = crawler.build(C.CLASSES[name], light)[0]
        return made[name, light]
    return get


@pytest.mark.parametrize("name", ["CC-100", "CC-750"])
def test_every_part_is_one_sound_solid(cranes, name):
    for light in (False, True):
        bad = [(p.name, g.solids(p.shape)) for p in _parts(cranes(name, light)).values() if g.solids(p.shape) != 1 or not _valid(p.shape)]
        assert bad == []


def test_what_a_crawler_crane_has(cranes):
    names = _names(cranes("CC-750"))
    for want in ("BOOM BASE SECTION", "BOOM SECTION", "BOOM HEAD SECTION", "BOOM HEAD", "JIB BASE SECTION", "JIB SECTION", "JIB HEAD SECTION",
                 "JIB HEAD", "JIB STRUT", "GANTRY", "MACHINERY HOUSE", "WALKWAY", "HANDRAIL", "CRANE CAB", "CAB GLASS", "SLEWING RING",
                 "TRACK FRAME", "TRACK ROLLER", "TOP ROLLER", "TRAVEL DRIVE", "AUXILIARY WINCH DRUM", "WINCH STAND"):
        assert want in names, want
    for side in "LR":                                    # what the app's rig and tracks look up
        assert sum(n == f"TRACK LINK {side}" for n in names) == sum(n == f"TRACK SHOE {side}" for n in names) >= 40
        assert f"DRIVE SPROCKET {side}" in names and f"IDLER {side}" in names
        for w in ("BOOM", "JIB"):
            assert f"{w} PENDANT BAR {side}" in names and f"{w} PENDANT ROD {side}" in names
    # sheaves for every loop of the rope at the jib's head, and none of the hoist drum: the app draws that
    assert sum(n == "JIB HEAD SHEAVE" for n in names) == 26         # 52 falls on two ropes (task 0833e)
    assert not [n for n in names if "HOIST WINCH" in n]


def test_the_hooks_swings_hold_three_things_at_most(cranes):
    """Set up a crane (``setup_crane.hook_wrappers``) takes a sub-assembly for a hook swing only then."""
    swings = [n for n, *_ in g.walk(cranes("CC-750")) if n.name.startswith("HOOK SWING")]
    assert [n.name for n in swings] == ["HOOK SWING.ASM", "HOOK SWING 2.ASM"]
    assert all(len(n.children) <= 3 for n in swings)


def test_the_light_crane_is_the_same_size(cranes):
    for name in ("CC-100", "CC-750"):
        (a0, a1), (b0, b1) = _box(cranes(name)), _box(cranes(name, True))
        size = float(np.linalg.norm(a1 - a0))
        assert np.max(np.abs(a0 - b0)) < 0.01 * size and np.max(np.abs(a1 - b1)) < 0.01 * size, name
        assert len(_parts(cranes(name, True))) < len(_parts(cranes(name)))


@pytest.mark.parametrize("name", ["CC-100", "CC-750"])
def test_a_made_cranes_weight_sits_where_the_classes_do(cranes, name):
    """A crane one number away from a class is weighed from its shapes: its charts must not jump."""
    from dataclasses import replace

    from fresing_render.lifting_model import cogs
    from fresing_render.lifting_model import make as M
    c = C.CLASSES[name]
    got = M.cogs_of(replace(c, rated=c.rated + 1.0), cranes(name))
    long = (c.boom_cad + c.jib_cad) / 1000.0
    for k, want in cogs.of(name).items():
        off = np.abs(np.array(got[k]) - want)
        assert off[1] < 0.1 and off[0] < (0.025 * long if k in ("boom", "jib") else 0.3), (name, k, got[k], want)


def _made(name, **change):
    v = dict(P.of_class(name))
    v.update(change)
    v.update({k: x for k, x in P.suggest_masses("CC", v, name).items() if k not in change})
    assert P.validate("CC", v) == [], change
    return P.to_class("CC", v, "Made")


@pytest.mark.parametrize("name,change", [("CC-750", {"boom_w": 1200.0}), ("CC-300", {"hook_falls": 48}),
                                         ("CC-1600", {"hook_falls": 48, "line_pull": 50.0})])
def test_many_sheaves_on_a_narrow_head(name, change):
    """The cheek plates wider apart than the boom: the head was in pieces and "Make a crane" stopped."""
    root, _L = crawler.build(_made(name, **change), light=True)
    assert [p.name for p in _parts(root).values() if g.solids(p.shape) != 1] == []


def test_a_short_tail_and_wide_shoes():
    """The house has no room behind the drum: it stands beside the deck, not over the rope; wide shoes on a short pitch
    kept no solid."""
    import model_overlaps
    c = _made("CC-100", cw_x=2500.0, shoe_w=2140.0)
    root, L = crawler.build(c)
    assert [(p.name, g.solids(p.shape)) for p in _parts(root).values() if g.solids(p.shape) != 1] == []
    house = next(lo for n, _s, lo, _hi in model_overlaps.placed(root) if n == "MACHINERY HOUSE")
    hi = next(hi for n, _s, _lo, hi in model_overlaps.placed(root) if n == "MACHINERY HOUSE")
    assert hi[1] < -c.boom_w / 2 and house[0] < hi[0]
    root.add(_drum(c, L))
    assert model_overlaps.overlaps(root, skip_pair=model_overlaps.moving_pair) == []


def _drum(c, L):
    """The drum the app draws, full of rope, as a part."""
    x, z, r, y = crawler.drum_size(c, L)
    return Part("APP DRUM", g.cyl(r, 2 * y, (x, -y, z), (0, 1, 0)), K.STEEL)


@pytest.mark.parametrize("name", ["CC-100", "CC-750"])
def test_the_apps_drum_has_its_place(cranes, name):
    """The hoist drum is drawn by the app: it turns in the deck's well, between its stands, clear of the house."""
    import model_overlaps
    from fresing_render.core import lifting_reeve as RV
    from fresing_render.lifting_model import equipment as E
    c = C.CLASSES[name]
    drum = _drum(c, C.layout(c))
    lo, hi = model_overlaps._box(drum.shape)
    hit = [n for n, s, a, b in model_overlaps.placed(cranes(name)) if np.all(np.minimum(b, hi) > np.maximum(a, lo))
           and g.volume(g.common(s, drum.shape)) > model_overlaps.MIN_VOLUME]
    assert hit == []
    d = E.reeving(c)                                     # and the app reads that size from the crane's file
    rv = RV.from_data(d, c.hook_falls)
    wide = 0.9 * c.boom_w if rv.ropes == 1 else (0.9 * c.boom_w - 100.0) / 2      # two winches on one shaft (task 0833e)
    assert (rv.drum_r * 1000.0, rv.drum_w * 1000.0) == pytest.approx((0.22 * c.boom_w, wide), abs=0.2)


@pytest.mark.parametrize("name", list(C.CLASSES))
def test_the_shipped_files_read_back_sound(name, tmp_path):
    """Every shape where it is drawn: placed 100 m up the check's own rounding finds a face of the hook wanting."""
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    e = TopExp_Explorer(_read(packed.plain(os.path.join(ROOT, "fresing_render", "data", "lifting", name, f"{name}.step"), str(tmp_path))), TopAbs_SOLID)
    seen = []
    while e.More():
        s = e.Current().Located(TopLoc_Location())
        e.Next()
        if not any(s.IsPartner(o) for o in seen):
            seen.append(s)
            assert _valid(s)
    assert len(seen) > 90


def test_the_smallest_crane():
    import model_overlaps
    v = small_values()
    assert P.validate("CC", v) == []
    root, _L = crawler.build(P.to_class("CC", v, "Small"))
    assert [p.name for p in _parts(root).values() if g.solids(p.shape) != 1 or not _valid(p.shape)] == []
    assert model_overlaps.overlaps(root, skip_pair=model_overlaps.moving_pair) == []


# ---------------------------------------------------------------------------------------------------------------------
# the smaller STEP file

def _read(path):
    from OCP.STEPControl import STEPControl_Reader
    r = STEPControl_Reader()
    r.ReadFile(str(path))
    r.TransferRoots()
    return r.OneShape()


def test_a_smaller_step_file_is_the_same_model(tmp_path, monkeypatch):
    root = g.Asm("TOP")
    K.put(root, Part("IT'S #12 = 3.50000001 ; A NAME", crawler._track_frame(800.0, 500.0, 2000.0, 1300.0, 60.0, 380.0, -100.0, 150.0, False).shape, K.STEEL))
    pin = Part("PIN", g.cyl(20.0, 300.0, (1.0 / 3.0, 0, 0), (0, 1, 0)), K.STEEL)
    for k in range(5):
        K.put(root, pin, g.T(100.0 * k, math.pi, 900.0))
    small, big = tmp_path / "small.step", tmp_path / "big.step"
    K.write_step(root, str(small))
    monkeypatch.setattr(step_small, "shrink", lambda path: None)
    K.write_step(root, str(big))
    a, b = _read(big), _read(small)
    assert small.stat().st_size < 0.75 * big.stat().st_size
    assert g.solids(b) == g.solids(a) == 6 and _valid(b)
    assert g.volume(b) == pytest.approx(g.volume(a), rel=1e-9)
    text = small.read_text(encoding="latin-1")
    assert "IT''S #12 = 3.50000001 ; A NAME" in text      # a name is never touched
    ids = [int(i) for i in re.findall(r"^#(\d+)=", text, re.M)]
    assert ids == list(range(1, len(ids) + 1))
    used = {int(i) for i in re.findall(r"#(\d+)", re.sub(r"'(?:[^']|'')*'", "", text))}
    assert max(used) <= len(ids)


def test_a_file_it_cannot_read_stays_as_it_is():
    for text in ("", "no step file", "DATA;\n#1=POINT(1.);\nwhat is this\nENDSEC;", "DATA;\n#1=A(1.);\n#1=B(2.);\nENDSEC;"):
        assert step_small.smaller(text) == text


def test_numbers_are_shortened_not_changed():
    text = "DATA;\n#1=CARTESIAN_POINT('',(1.0000000000001,-0.,2.5E-13));\n#2=DIRECTION('',(1.E-07,0.3333333333333333,-1.));\nENDSEC;"
    out = step_small.smaller(text)
    assert "(1.,0.,0.)" in out                            # far nearer than any tolerance: the same point
    assert "(1.E-7,0.3333333333333,-1.)" in out
