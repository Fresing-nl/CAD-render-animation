"""Car parks in the scene (task 0895c), Blender as a module: the example, bays that ride on a part, the ground, the lists, undo's text."""

import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]
bpy = pytest.importorskip("bpy")

STEP = os.path.join(HERE, "data", "test_deck.step")

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic, maker_car_park as M, workspaces  # noqa: E402
from fresing_render.core import car_parks as C  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _new(model=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    if model:
        assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    workspaces.switch(scene, "All functions")
    return scene


@pytest.fixture()
def deck():
    scene = _new()
    return scene, M.example(scene)


def _box(obs):
    bpy.context.view_layer.update()
    P = np.array([o.matrix_world @ v.co for o in obs for v in o.data.vertices])
    return P.min(0), P.max(0)


def _things(scene, pid):
    return M.objects(scene, pid)


def test_the_example(deck):
    scene, ids = deck
    assert "0 bays" not in M.check_example(scene) and len(M.parks(scene)) == 3
    lo, hi = _box([_things(scene, ids["deck"])[(ids["deck"], "park")]])
    assert lo[2] > 2.99 and lo[0] >= -30.01 and hi[0] <= 30.01 and lo[1] >= -8.51 and hi[1] <= 8.51          # on the deck
    p = M.plan(M.park(scene, ids["deck"]))
    house = np.array([(23.5, -4.5), (29.5, -4.5), (29.5, 4.5), (23.5, 4.5)])
    hatch = np.array([(3, 3.2), (12, 3.2), (12, 8.2), (3, 8.2)])
    m = M.matrix(scene, p.spec)
    for b in p.bays:
        q = np.array([(m @ [x, y, 0, 1])[:2] for x, y in b.corners])
        assert not C.overlap(q, house, 0.1) and not C.overlap(q, hatch, 0.1), b.slot.id


def test_bays_on_a_part_go_with_it(deck):
    scene, ids = deck
    pid = ids["deck"]
    ob = _things(scene, pid)[(pid, "park")]
    lo, _hi = _box([ob])
    was = M.site(scene, pid).slots[0].at
    root = next(o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS and o.parent is None)
    root.location.x += 7.0
    root.location.z += 1.0
    bpy.context.view_layer.update()
    lo2, _hi = _box([ob])
    assert np.allclose(lo2 - lo, (7, 0, 1), atol=2e-3)
    now = M.site(scene, pid).slots[0].at
    assert np.allclose(np.subtract(now[:3], was[:3]), (7, 0, 1), atol=2e-3)
    M.change(scene, pid, fill=0.2)                                                       # changed where it now is
    assert np.allclose(_box([_things(scene, pid)[(pid, "park")]])[0], lo2, atol=2e-3)


def test_the_page_s_fields(deck):
    scene, ids = deck
    mk = scene.fresing.maker
    mk.car_park_pick = ids["yard"]
    mk.car_park_angle, mk.car_park_fill, mk.car_park_length = "60", 25, 80.0
    s = M.picked(scene)
    assert (s["angle"], round(s["fill"], 3), s["length"]) == (60, 0.25, 80.0)
    n = round(0.25 * len(M.plan(s).bays))
    assert len(_things(scene, s["id"])[(s["id"], "vehicles")].data.vertices) == n
    x0 = _box([_things(scene, s["id"])[(s["id"], "park")]])[0][0]
    mk.car_park_x += 5.0
    assert _box([_things(scene, s["id"])[(s["id"], "park")]])[0][0] == pytest.approx(x0 + 5.0, abs=1e-3)
    mk.car_park_width = 8.0                                                              # refused: as it was, said in words
    assert M.picked(scene)["width"] == 35.0 and M.said(scene)[1] and "narrow" in M.said(scene)[0].lower()


def test_buttons(deck):
    scene, ids = deck
    n = len(M.parks(scene))
    assert bpy.ops.fresing.car_park_add(kind="trucks") == {"FINISHED"} and len(M.parks(scene)) == n + 1
    s = M.picked(scene)
    assert s["use"] == "truck"
    assert bpy.ops.fresing.car_park_shuffle() == {"FINISHED"} and M.picked(scene)["seed"] == s["seed"] + 1
    assert bpy.ops.fresing.car_park_remove() == {"FINISHED"} and len(M.parks(scene)) == n
    assert not _things(scene, s["id"])
    for q in list(M.parks(scene)):
        M.remove(scene, q["id"])
    assert not [o for o in bpy.data.objects if "fr_car_park" in o] and not M.parks(scene)


def test_the_way_in_moves(deck):
    scene, ids = deck
    pid = ids["yard"]
    m = M.matrix(scene, M.park(scene, pid))
    out = M.plan(M.park(scene, pid)).outline
    x1, y1 = max(p[0] for p in out), sum(p[1] for p in out) / len(out)
    M.way_in(scene, pid, (m @ [x1, y1, 0, 1])[:3])
    assert M.plan(M.park(scene, pid)).gate["at"][0] == pytest.approx(x1, abs=0.6)


def test_it_is_no_part_of_the_machine(deck):
    scene, ids = deck
    mine = {o.name for q in M.parks(scene) for o in _things(scene, q["id"]).values()}
    tree = logic.Tree(scene)
    assert mine and not [o for o in scene.objects if o.name in mine and build.PROP_KIND in o]
    assert not mine & {o.name for o in getattr(tree, "parts", [])}


def test_saved_and_opened(deck, tmp_path):
    scene, ids = deck
    f = str(tmp_path / "parks.blend")
    before = {k: tuple(round(float(v), 3) for v in _box([_things(scene, i)[(i, "park")]])[0]) for k, i in ids.items()}
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    scene = bpy.context.scene
    assert {k: tuple(round(float(v), 3) for v in _box([_things(scene, i)[(i, "park")]])[0]) for k, i in ids.items()} == before
    assert "0 bays" not in M.check_example(scene)


def _newer(path, *leave_out):
    """The test deck as the next revision, without some parts."""
    pytest.importorskip("OCP")
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
    import make_test_deck as D
    root = D.model()
    root.children = [c for c in root.children if c.node.name not in leave_out]
    D.G.write_step(root, path)
    return path


@pytest.mark.parametrize("gone", [False, True])
def test_a_model_update_keeps_the_bays(deck, tmp_path, gone):
    from fresing_render.blender import reimport
    from fresing_render.importer import step_reader
    scene, ids = deck
    pid = ids["deck"]
    lo = _box([_things(scene, pid)[(pid, "park")]])[0]
    step = _newer(str(tmp_path / "test_deck.step"), *(["PONTOON"] if gone else ["RAMP"]))
    cache = str(tmp_path / "cache")
    step_reader.read_step(step, cache, "draft", workers=0)
    root = next(o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS and o.parent is None)
    out = reimport.update_model(bpy.context, root, cache)
    assert np.allclose(_box([_things(scene, pid)[(pid, "park")]])[0], lo, atol=1e-3)
    assert any("stay where they were" in str(n) for n in out["notes"]) == gone
    assert any("no longer" in t for t in M.problems(scene)) == gone
    if not gone:
        root = next(o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS and o.parent is None)
        root.location.y += 3.0
        assert _box([_things(scene, pid)[(pid, "park")]])[0][1] == pytest.approx(lo[1] + 3.0, abs=2e-3)


def test_on_the_ground():
    """On a terrain the ground under it is level and comes back when it goes."""
    from fresing_render.blender import maker_terrain
    scene = _new(model=False)
    bpy.ops.fresing.terrain_make()
    t = maker_terrain.current(scene)
    assert t is not None
    was = float(t.height(-20.0, 30.0))
    pid = M.add(scene, x=-20.0, y=30.0)
    t = maker_terrain.current(scene)
    s = M.park(scene, pid)
    got = [float(t.height(-20.0 + dx, 30.0 + dy)) for dx in (-25, 0, 25) for dy in (-12, 0, 12)]
    assert np.ptp(got) < 0.02 and abs(got[0] - M.matrix(scene, s)[2, 3]) < 0.05
    M.remove(scene, pid)
    assert float(maker_terrain.current(scene).height(-20.0, 30.0)) == pytest.approx(was, abs=1e-4)
