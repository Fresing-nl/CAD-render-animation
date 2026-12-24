"""A ship floats (task 0851c): the open sea picked for a hull sets Water level to a third of the hull's height.

The reading without Blender on made-up shapes and on real parts' triangles; in Blender: the sea picked on the test
workboat and the test crane, a typed level kept, a second pick, a project that has its sea already."""

import os

import numpy as np
import pytest

from fresing_render.core import draught as D

DATA = os.path.join(os.path.dirname(__file__), "data")


def box(x0, y0, z0, x1, y1, z1):
    """The 12 triangles of a box."""
    p = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], dtype=float)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([p[[a, b, c]] for a, b, c, d in quads] + [p[[a, c, d]] for a, b, c, d in quads])


def ship():
    """A barge 30 x 8 x 3 with a house and a tall mast, and a thruster hanging 1 m under it."""
    return np.concatenate([box(0, -4, 0, 30, 4, 3), box(2, -2, 3, 8, 2, 6), box(10, -0.2, 3, 10.4, 0.2, 20),
                           box(1, -0.3, -1, 2, 0.3, 0)])


def table():
    """A long frame on four legs: a top plate and nothing under it."""
    legs = [box(x, y, 0, x + 0.2, y + 0.2, 1.8) for x in (0, 11.8) for y in (0, 3.8)]
    return np.concatenate([box(0, 0, 1.8, 12, 4, 2.0)] + legs)


def test_the_height_is_the_hulls_not_the_ships():
    h = D.hull_of(ship())
    assert h is not None
    assert h.deck == pytest.approx(3.0, abs=0.05) and h.keel == pytest.approx(0.0, abs=0.1)
    assert h.length == pytest.approx(30.0, abs=1.0) and h.beam == pytest.approx(8.0, abs=0.5)


def test_a_third_of_it_and_what_hangs_under_the_keel():
    level, below = D.suggest([ship()], -1.0)
    assert below == pytest.approx(1.0, abs=0.1) and level == pytest.approx(2.0, abs=0.11)
    assert D.suggest([ship()], -1.0, floor_gap=0.5)[0] == pytest.approx(2.5, abs=0.11)


def test_a_model_of_its_own_beside_the_hull_does_not_matter():
    winch = box(5, -1, 3, 7, 1, 4.5)
    assert D.suggest([winch, ship()], -1.0) == D.suggest([ship()], -1.0)


def test_the_hull_turned_in_the_plan_reads_the_same():
    a = np.radians(33.0)
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    h = D.hull_of(ship() @ R.T + 100.0)
    assert h is not None and h.depth == pytest.approx(3.0, abs=0.1)


@pytest.mark.parametrize("what, tris", [
    ("a frame on legs", table()),
    ("a flat plate", box(0, 0, 0, 20, 6, 0.2)),
    ("a square housing", box(0, 0, 0, 10, 8, 4)),
    ("a 40 ft container", box(0, 0, 0, 12.2, 2.44, 2.6)),
    ("a pile", box(0, 0, 0, 2, 2, 30)),
    ("a small box of a hull's shape", box(0, 0, 0, 3, 1, 0.4)),
    ("nothing", np.zeros((0, 3, 3))),
])
def test_what_is_no_hull_gets_no_suggestion(what, tris):
    assert D.suggest([tris], 0.0) is None, what


def test_the_line_stays_when_another_level_is_typed():
    show = "{:.1f} m".format
    assert D.line(2.1, 0.0, 2.1, show) == "Suggested: 2.1 m, a third of the hull. Type the real draught."
    assert D.line(2.1, 0.0, 3.0, show) == "Suggestion was 2.1 m, a third of the hull."
    assert "under the keel" in D.line(4.3, 2.7, 4.3, show)


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


import addon_utils  # noqa: E402

import fresing_render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def project(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    return bpy.context.scene


def test_the_sea_picked_for_the_workboat():
    from fresing_render.blender import draught, surroundings
    scene = project("test_lay_lesson.step")
    s = scene.fresing
    s.background = "SEA"
    assert s.water_level == pytest.approx(1.5) and s.water_suggested == pytest.approx(1.5)
    assert draught.words(s).startswith("Suggested: 1.5")
    assert surroundings.root_object().get("fr_kind") == "SEA"
    s.water_level = 2.0                                   # the real draught typed
    assert draught.words(s).startswith("Suggestion was 1.5")
    s.background = "COLOR"
    s.background = "SEA"
    assert s.water_level == pytest.approx(2.0)


@pytest.mark.parametrize("name, first", [("test_crane_a.step", "SEA"), ("test_lay_lesson.step", "DECK")])
def test_no_hull_and_no_open_sea_stay_at_zero(name, first):
    scene = project(name)
    s = scene.fresing
    s.background = first
    assert s.water_level == 0.0 and s.water_suggested == 0.0


def test_the_sea_is_made_once_when_it_is_picked(monkeypatch):
    from fresing_render.blender import world
    scene = project("test_lay_lesson.step")
    made, real = [], world.apply
    monkeypatch.setattr(world, "apply", lambda *a, **k: (made.append(1), real(*a, **k))[1])
    scene.fresing.background = "SEA"
    assert len(made) == 1 and scene.fresing.water_level == pytest.approx(1.5, abs=0.11)


def test_a_typed_level_and_a_project_with_its_sea_are_left_alone():
    scene = project("test_lay_lesson.step")
    s = scene.fresing
    s.water_level = 0.0                                   # typed before any sea: it stands on the water
    s.background = "SEA"
    assert s.water_level == 0.0 and s.water_suggested == 0.0

    scene = project("test_lay_lesson.step")
    s = scene.fresing
    s.live_update = False                                 # a project saved before: the sea, its level never stored
    s.background = "SEA"
    s.property_unset("water_level")
    s.water_suggested = 0.0
    from fresing_render.blender import world
    s.live_update = True
    world.apply(scene, s)
    s.background = "COLOR"
    s.background = "SEA"
    assert s.water_level == 0.0 and s.water_suggested == 0.0
