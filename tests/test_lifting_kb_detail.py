"""The knuckle-boom cranes made again (task 0807d, no Blender): the truck and the crane have their parts, no part lies in
another, "Make a crane" makes the smallest and the largest of them with one closed solid per part, near and light; a made
crane's centres of gravity stay the old maker's numbers; the STEP writer that writes each point once keeps every shape.
"""

from __future__ import annotations

import os
import sys

import pytest

pytest.importorskip("OCP")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import model_overlaps as MO  # noqa: E402

from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402
from fresing_render.lifting_model import common as K  # noqa: E402
from fresing_render.lifting_model import equipment as E  # noqa: E402
from fresing_render.lifting_model import knuckle as KN  # noqa: E402
from fresing_render.lifting_model import knuckle_mass as KM  # noqa: E402
from fresing_render.lifting_model import make as M  # noqa: E402
from fresing_render.lifting_model import params as P  # noqa: E402
from fresing_render.lifting_model import step_small as SS  # noqa: E402
from fresing_render.lifting_model import truck_gear as TG  # noqa: E402

NAMES = ["KB-20", "KB-50", "KB-100", "KB-200"]
# what the owner asked to see (tasks/0807), by the word in the part's name
WANTED = ("TRUCK CAB", "TRUCK CAB WINDOW", "TRUCK CHASSIS", "FUEL TANK", "CRANE OIL TANK", "MUDGUARD", "LOAD BED", "BED SIDE",
          "TYRE", "WHEEL RIM", "MIRROR", "CRANE COLUMN", "MAIN BOOM", "OUTER BOOM", "HYDRAULIC HOSE",
          "EXTENSION 1", "EXTENSION ROD", "TIP SHEAVE", "CONTROL STAND", "CONTROL LEVER",
          "TOOLBOX", "TOOLBOX DOOR", "MAT RACK", "SPREADER PLATE", "FIRE EXTINGUISHER", "WHEEL CHOCK", "STORAGE CHEST", "LIFTING CHAIN",
          "FORGED LEG END", "ROUND SLING 1 T", "WEB SLING 2 T", "SLING LABEL", "SHACKLE", "TIMBER", "TRAFFIC CONE", "RADIO CONTROL BOX", "LASHING WINCH", "LASHING RING", "REFLECTIVE TAPE", "FOLDING STEP", "REVERSING LAMP", "MUD FLAP")
# what a truck carries from a size on (truck_gear.level)
LARGER = (("OIL COOLER", 1), ("COOLER FAN", 1), ("WORK LAMP", 1), ("LADDER", 1), ("FLASH LAMP", 1), ("LOADING BEAM", 2))

# made cranes near the ends of what the form allows (the build was tried on ~230 of them in task 0807d)
MADE = {
    "small": ("KB-20", {"boom_w": 0.161}),
    "large": ("KB-200", {"boom_h": 1.5}),
    "narrow": ("KB-20", {"width": 2.2, "wheel_r": 400}),
    "wide": ("KB-200", {"width": 2.6, "wheel_r": 700}),
}


# the old maker's centres of gravity of the crane ``random.Random(5000)`` gives, in m
OLD_COGS = {"truck": [0.904, 0.009, 1.297], "column": [0.182, 0.0, 2.172], "main_boom": [2.158, 0.0, 4.06],
            "outer_boom": [5.11, 0.0, 4.319], "hook_block": [6.830, 0.0, 2.901]}      # (its hook hangs on a drawn sheave: task 0833e)


def parts(root) -> list:
    return [n for n, *_ in g.walk(root) if isinstance(n, g.Part)]


def made(start: str, own: dict):
    """A crane of own numbers (the masses suggested, as the window does)."""
    v = P.of_class(start)
    for k, x in own.items():
        v[k] = P.field("KB", k).from_ui(x)
    v.update(P.suggest_masses("KB", v, start))
    assert not P.validate("KB", v, charts=False)
    return P.to_class("KB", v, "X")


def one_solid_each(root) -> None:
    bad = sorted({p.name for p in parts(root) if g.solids(p.shape) != 1 or g.volume(p.shape) <= 0})
    assert not bad, bad


@pytest.mark.parametrize("name", NAMES)
def test_a_class_has_its_parts_and_none_in_another(name):
    root, _L = KN.build(C.CLASSES[name])
    names = {p.name for p in parts(root)}
    missing = [w for w in WANTED if not any(w in n for n in names)]
    assert not missing, (missing, sorted(names))
    n = TG.level(C.CLASSES[name].moment)
    assert n == NAMES.index(name) and {w for w, k in LARGER if w in names} == {w for w, k in LARGER if n >= k}
    one_solid_each(root)
    assert MO.overlaps(root, skip_pair=MO.moving_pair) == []


@pytest.mark.parametrize("key", list(MADE))
def test_a_made_crane_of_other_sizes(key):
    c = made(*MADE[key])
    root, _L = KN.build(c)
    one_solid_each(root)
    assert MO.overlaps(root, skip_pair=MO.moving_pair) == []


@pytest.mark.parametrize("w, h", [(150, 200), (582.3, 680), (1200, 1500), (300, 1500), (1200, 300)])
def test_a_boom_section_stays_whole_however_slim(w, h):
    """The cut-off lower corners turned inside out in the eighth extension of a made crane: a section is smaller than the
    one round it, and its tube is what lies between its outside and its inside."""
    import numpy as np
    p, u, n = np.zeros(3), np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    sec, before, wall = KN.Section(w, h), None, max(6.0, 0.025 * w)
    for d in np.linspace(0.0, 0.45 * min(w, h), 25):
        if min(w, h) / 2 - d - wall < 8.0:
            break
        out, inner = g.volume(sec.solid(p, u, n, 0, 100, d)), g.volume(sec.solid(p, u, n, 0, 100, d + wall, 0.0))
        tube = sec.tube(p, u, n, 0, 100, d, wall)
        assert g.solids(tube) == 1 and g.volume(tube) == pytest.approx(out - inner, rel=1e-3), d
        assert before is None or out < before, d
        before = out


@pytest.mark.parametrize("name", ["KB-20", "KB-200"])
def test_the_light_one_is_the_same_crane_with_less(name):
    near, L0 = KN.build(C.CLASSES[name])
    light, L1 = KN.build(C.CLASSES[name], light=True)
    one_solid_each(light)
    assert len(parts(light)) < 0.7 * len(parts(near))
    assert {k: str(v) for k, v in L0.pts.items()} == {k: str(v) for k, v in L1.pts.items()}
    asms = lambda r: {n.name for n, *_ in g.walk(r) if isinstance(n, g.Asm)}                    # noqa: E731
    assert asms(near) - {"LIFTING CHAIN"} == asms(light)     # what joints and masses look up is in both (a stored chain is only drawn)


def test_a_made_crane_keeps_its_centres_of_gravity():
    """The numbers the old maker gave for this crane (measured on 0.2.628): the drawing got hollow frames and tanks, the
    charts of a crane made again from the same numbers must not move."""
    import random
    c = P.to_class("KB", P.random_values("KB", random.Random(5000)), "R0")
    root, _L = KN.build(c)
    got = M.cogs_of(c, root)
    for k, want in OLD_COGS.items():
        assert got[k] == pytest.approx(want, abs=0.002), k
    drawn = K.group_cogs(root, E.groups(c))
    assert abs(drawn["truck"][2] - got["truck"][2]) > 0.1          # … and measured from the drawing they would
    assert {p.name for p in parts(KM.build(c))} & {"TRUCK CHASSIS", "CRANE COLUMN"}


def test_the_lean_step_file_holds_the_same_shapes(tmp_path):
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    box = g.cut(g.box(0, 0, 0, 200, 100, 60), g.cyl(20, 100, (100, 50, -10), (0, 0, 1)))
    raw, lean = tmp_path / "raw.step", tmp_path / "lean.step"
    root = g.Asm("A")
    root.add(g.Part("PLATE", box, K.STEEL))
    root.add(g.Part("BAR", g.cyl(12, 400, (0, 0, 80), (1, 0, 0)), K.STEEL))
    g.write_step(root, str(raw))
    text = raw.read_text(encoding="utf-8")
    short = SS.smaller(text)
    lean.write_text(short, encoding="utf-8")
    assert len(short) < 0.8 * len(text)
    vols = []
    for f in (raw, lean):
        rd = STEPControl_Reader()
        rd.ReadFile(str(f))
        rd.TransferRoots()
        ex, v = TopExp_Explorer(rd.OneShape(), TopAbs_SOLID), []
        while ex.More():
            assert BRepCheck_Analyzer(ex.Current()).IsValid()
            v.append(g.volume(ex.Current()))
            ex.Next()
        vols.append(sorted(v))
    assert vols[1] == pytest.approx(vols[0], rel=1e-9) and len(vols[0]) == 2      # (points to 7 decimals of a mm)
    assert SS.smaller("not a STEP file") == "not a STEP file"
    assert SS.smaller(short) == short                       # nothing left to take out
