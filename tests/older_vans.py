"""Task 0887d: what the tests of the two older vans share (test_vans_older*.py): made vans kept, one check per question. No Blender scene."""
import importlib.util
import os

import bpy  # noqa: F401 – brings mathutils
import numpy as np

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, kit, looks, slots as SL, van_frame as VF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MADE: dict = {}
USUAL = {"old": "", "large_old": "l3 high"}
PARTS = {"old": {"bumper": {"old_bumper_chrome", "old_bumper_black"}, "headlamps": {"old_lamps_square"}, "grille": {"old_grille_bars", "old_grille_painted"}},
         "large_old": {"bumper": {"lold_bumper_painted", "lold_bumper_step"}, "headlamps": {"lold_lamps_first", "lold_lamps_dark"}, "grille": {"lold_grille_blades", "lold_grille_chrome"}}}


def tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    return M


LEVELS = (("close", 145000, 200000), ("near", 50500, 60000), ("light", 9000, 12000), ("distant", 1000, 1500))
FAR = (("light", 15), ("distant", 60))
SHEET, OLDER = tool("van_sheet"), tool("van_measure_old")
from van_measure import outline_off  # noqa: E402  (its folder is on the path now)


def van(kind, size=None, level="light"):
    k = kind, USUAL[kind] if size is None else size, level
    if k not in MADE:
        MADE[k] = SHEET.made(*k)
    return MADE[k]


def body(m):
    return np.concatenate([p.V for p in m.parts if not p.name.startswith(("MIRROR", "AERIAL")) and not p.node.startswith("wheel")])


def as_large_as_the_real_one(kind):
    """Within 30 mm, and 2° for a slope (his brief): glass, door, wheel's opening, face, sides. And the pieces stand before and behind each other (0885)."""
    m, rows, _lines = OLDER.measure(kind, USUAL[kind])
    MADE[kind, USUAL[kind], "close"] = m
    assert sum(r[0].startswith(("Windscreen", "Upper", "Lower", "Bend", "Door", "Belt")) for r in rows) >= 18
    off = [r for r in rows if abs(r[3]) > (2 if r[4] == "°" else 30)]
    assert not off, off
    for what, want, got in OLDER.steps(kind, m):
        low, _, high = want.replace("≥", "").partition("–")
        assert got >= float(low) and (not high or got <= float(high)), (what, want, got)


def level_keeps_its_limit(kind, level, most, whole):
    m = van(kind, level=level)
    n = sum(len(p.T) for p in m.parts if not p.node.startswith("wheel"))
    assert .7 * most < n <= most and kit.triangles(m.parts) <= whole
    a, b = body(m), body(van(kind, level="near"))
    assert np.abs(a.max(0) - b.max(0)).max() < .04 and np.abs(a.min(0)[:2] - b.min(0)[:2]).max() < .04


def outline_stays_from_far(kind, level, most):
    """99 % of the outline's points (tasks/0885). The old van's mirrors hang on two thin tubes, which Traffic leaves out."""
    full, m = ([p for p in van(kind, level=n).parts if p.name != "MIRROR ARM"] for n in ("near", level))
    got = outline_off(kit.Model(full), kit.Model(m))
    assert max(got[s][1] for s in ("front", "front corner", "rear corner")) <= most, got
    assert max(q[2] for q in got.values()) < 60, got


SIZES = (("old", "l1", 2.500, 4.840, 2.170), ("old", "l2 high", None, None, 2.590),
         ("large_old", "l1 low", 3.250, 5.245, 2.385), ("large_old", "l2 high", 3.665, 5.910, 2.630), ("large_old", "l2 extra_high", 3.665, 5.910, 3.000), ("large_old", "l4 high", 4.325, 7.345, 2.630))


def size_is_made_from_numbers(kind, size, wheelbase, long, high):
    """Longer and higher in steps as sold; doors, screen and lamps stay the same pieces."""
    m, one = van(kind, size), van(kind)
    P = body(m)
    if wheelbase:
        assert abs(m.axles[0].x - m.axles[1].x - wheelbase) < 1e-6 and abs(np.ptp(P[:, 0]) - long) < .04
    assert abs(max(p.V[:, 2].max() for p in m.parts if p.name.startswith(("BODY", "ROOF"))) - high) < .03
    box = lambda v, n: np.concatenate([[p.V.min(0), p.V.max(0)] for p in v.parts if p.name == n])                # noqa: E731
    for n in ("WINDSCREEN", "DOOR GLASS", "HEAD LAMP REFLECTOR"):
        assert np.abs(box(m, n) - box(one, n)).max() < .02, n


BUILDS = (("old", "l1 crew"), ("old", "l2 half high"), ("old", "l2 high glazed"), ("old", "l1 chassis twin"), ("old", "l2 chassis_crew"), ("old", "l1 rear_doors=doors side_door=none four"),
          ("large_old", "l1 low half"), ("large_old", "l2 extra_high glazed"), ("large_old", "l3 high crew"), ("large_old", "l2 chassis"), ("large_old", "l3 chassis_crew twin"), ("large_old", "l4 high rear_doors=glass four"))


def build_is_made(kind, more):
    """Every form: in Traffic, within the limit, with every lamp the law asks for, and only materials there are."""
    sp = SHEET.spec_of(kind, more)
    assert V.problems(sp) == []
    m = bake.model(sp, "light")
    assert 3000 < kit.triangles(m.parts) <= 12000
    kinds = {a.kind for a in m.lamps}
    assert {"dipped", "main", "front_position", "indicator", "tail", "stop", "reversing", "rear_fog"} <= kinds and ("plate" in kinds or "chassis" in more)       # (a pick-up's plate hangs on its bed)
    assert "daytime" not in kinds                                                              # both are from before 2011
    ids = [a.name for a in m.lamps]
    assert len(ids) == len(set(ids)) and {p.mat for p in m.parts} <= set(looks.KEYS)


def parts_to_choose(kind):
    """Bumper, lamps and grille can be changed one by one and all at once, on every form; each is offered on its own van only."""
    got = {f.id: {o.id for o in f.options if o.id.startswith(("old_", "lold_"))} for f in V.fields(V.new("van", design="van_" + kind)) if f.id in SL.SLOTS}
    assert {k: v for k, v in got.items() if v} == PARTS[kind]
    for size in (USUAL[kind], "l2 chassis"):
        sp = SHEET.spec_of(kind, size)
        for slot, ids in PARTS[kind].items():
            for p in sorted(ids):
                assert V.why_not(sp, slot, p) == "", (size, slot, p)
        for k in range(2):
            picks = {slot: sorted(ids)[k % len(ids)] for slot, ids in PARTS[kind].items()}
            got, said = V.change_said(sp, **picks)
            assert not said and VF.FRAME.layout(got).clashes == [] and V.problems(got) == [] and all(got[s] == p for s, p in picks.items()), (size, picks, said)
            m = bake.model(got, "light")
            assert kit.triangles(m.parts) <= 12000 and {"dipped", "main", "front_position", "indicator"} <= {a.kind for a in m.lamps}
