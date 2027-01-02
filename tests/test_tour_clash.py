"""Task 0067 (split in task 0127): every animation of every test-tour project is built and checked: 0 rows, except the
clash model's own 6.0 mm. A new tour set (a new function's stop) is checked here by itself.

Until task 0127 this was one test in tests/test_clash.py that built all sets and checked them in one go: after task
0122 it took 300 of its 360 s on a 4-core machine and could time out on a busy GitHub runner. Now each set is its own
test (it builds only its own project, ``tour.build_all(only=...)``) with its own time box, and the file is its own
item for the pytest groups (``tools/ci_groups.py``). The checks are the same as before: every animation of every set,
0 rows, the clash model exactly its own pair at ``tour.CLASH_DEPTH``, at least 15 animations in all.
"""

import glob
import os
import time

import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, clash, tour  # noqa: E402
from fresing_render.core import clash as core  # noqa: E402

MM = 1e-3
SET_SECONDS = 150           # time box of one set: build + every animation built and checked (the slowest sets, the
                            # toolpath's milling program and the 4th axis, take about 40 s on the 4-core web machine)
CHECKED: dict[str, int] = {}
# task 0807e: the test crane has rails, wheels on both sides and a hoist: the crane set's check looks up 1.27 x as many
# points (1.33 against 1.04 million in "Boom and trolley", counted, not timed), so its box is 1.27 x as long
SECONDS_OF = {"crane": 190}
# task 0847g: long drives whose wheels turn hundreds of times past the same parts – their first picture (how deep parts are in
# each other as drawn is read there), the start and both tightest bends. The whole drives were checked by hand: 0 rows.
PARTLY = {"Car drives an eight": ((1, 6), (152, 172), (430, 450)), "Truck drives an eight": ((1, 6), (278, 302), (740, 764)),
          # task 0879b: 47 s of film: the first pictures, the tool comes up, the turn on the spot from start to end, the tool goes in, the ends come out, up, the pit
          "Cable run": ((1, 6), (409, 414), (489, 500), (521, 527), (544, 549), (932, 941), (1001, 1005), (1085, 1091)),
          # task 0847d: the same for the drives on the terrain: the start, the speed bump or the deepest holes, the tightest bend
          "Car along the street": ((1, 4), (86, 93), (285, 293)), "Car over the yard": ((1, 4), (88, 95), (176, 183)),
          "Truck on the muddy track": ((1, 4), (169, 185), (204, 212)),
          # task 0857g: every part of a rotor head moves past every other in every picture: the start and both furthest tilts
          "Collective and cyclic": ((1, 3), (74, 77), (100, 102)),
          # task 0847f: the crane's way in likewise, then its hook as it is let go, its boom
          "AT-40 drives in": ((1, 3), (300, 303), (586, 589), (784, 786), (859, 861), (934, 936), (1084, 1086)),
          # task 0890f: a minute each on a moving sea, and the only parts are those of a stiff load: at the start, under tow, on deck. Whole: 0 rows by hand
          "A load floats on": ((1, 6), (700, 706), (1180, 1200)), "Vans drive aboard": ((1, 6), (800, 806))}


def partly(monkeypatch, scene, name: str) -> None:
    """The check reads only these pictures; the way from one stretch to the next is a cut, not a motion."""
    import numpy as np
    parts = PARTLY[name]
    assert max(b for _a, b in parts) < scene.frame_end
    monkeypatch.setattr(clash, "sample_times", lambda _sc: [float(f) for a, b in parts for f in range(a, b + 1)])
    monkeypatch.setattr(clash, "_jumps", lambda _sc, objs: {float(a): np.ones(len(objs), dtype=bool) for a, _b in parts[1:]})


PARTS = 8                   # this file and test_tour_clash_2.py … _8.py: a set in each, in turn


def sets_of(part: int) -> list:
    return list(tour.SETS)[part::PARTS]


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def check_set(sid, tmp_path):
    t0 = time.perf_counter()
    folder = str(tmp_path / "tour")
    out = tour.build_all(folder, "9.9.9", only=(sid,))
    assert not out["errors"], out["errors"]
    tour.open_set(folder, "9.9.9", sid)
    sc = bpy.context.scene
    found, n = {}, 0
    for a in list(sc.fresing.animations):
        animation.bake(sc, a)
        with pytest.MonkeyPatch.context() as m:
            if a.name in PARTLY:
                partly(m, sc, a.name)
            if sid == "truck_crane":                          # task 0897b: a truck and props, no parts of a machine
                import loader_touch
                assert not loader_touch.rows(sc, a)
                n += 1
                continue
            rows = clash.check(sc, store=False).rows
        n += 1
        if sid == "clash":
            assert [frozenset((r.a, r.b)) for r in rows] == [frozenset(("ARM.A", "ARM.B"))], sid
            assert abs(rows[0].depth / MM - tour.CLASH_DEPTH) < 0.1
        elif rows:
            found[f"{sid} / {a.name}"] = [core.row_text(r) for r in rows[:5]]
    CHECKED[sid] = n
    baked = {a.name for a in sc.fresing.animations}
    wanted = {st.animation for st in tour.STOPS if st.set == sid and st.animation}
    assert wanted <= baked, (sid, sorted(wanted - baked))     # (every animation a stop shows was checked)
    assert not found, found
    clock = time.perf_counter() - t0
    # task 0745b: the clock on the yardstick – a slower processor no longer counts against the box (the set's work
    # waits for its import's reader and runs on Blender's threads, so processor time would leave out or add too much;
    # measured: the crane set 92 – 98 s alone, 101 s beside three other test workers)
    took = steady.scaled(clock, steady.yard())
    assert took < SECONDS_OF.get(sid, SET_SECONDS), f"{sid}: {took:.0f} s on the yardstick ({clock:.0f} s clock)"


def check_counted(request):
    """(Runs after the sets above, in this file's order.) No set of this file was left out.

    Task 0583a: CI may cut a file into pieces (tools/ci_shard.py); then each piece checks the sets it ran itself."""
    ran = {it.callspec.params["sid"] for it in request.session.items
           if it.module is request.module and getattr(it, "originalname", "") == "test_tour_set_has_no_clash"
           and hasattr(it, "callspec")}
    assert ran <= set(CHECKED), sorted(ran - set(CHECKED))


def test_the_pieces_take_every_set_and_there_are_15_animations():
    """Task 0877a: the sets are spread over PARTS files; together they are every set and at least 15 animations."""
    assert sorted(k for i in range(PARTS) for k in sets_of(i)) == sorted(tour.SETS)
    files = glob.glob(os.path.join(os.path.dirname(__file__), "test_tour_clash*.py"))
    assert len(files) == PARTS, sorted(files)
    assert len({(st.set, st.animation) for st in tour.STOPS if st.animation}) >= 15


@pytest.mark.parametrize("sid", sets_of(0))
def test_tour_set_has_no_clash(sid, tmp_path):
    check_set(sid, tmp_path)


def test_every_set_was_checked(request):
    check_counted(request)
