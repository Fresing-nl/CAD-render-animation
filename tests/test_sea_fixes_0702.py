"""Task 0702 (reviews 0666 and 0663): the sea's fixes – each test failed on the main of 14 Dec 2026.

- an ocean type change sets the water's numbers in place (the wake's drift nodes are always built, with or without a
  current: before, North Sea -> Baltic made the water material new, 6.4 s on the test hull);
- the kept waterline notices a part moved or hidden inside a model (before: the foam stayed where the hull was);
- the sea reaches the sky from a camera high up (before: a grey band above ~145 m);
- the waves stay round the vessel when the camera is far away (before: flat water at the hull from ~700 m);
- the hall's Floor Used / Clean is swapped in place (before: the hall built again, its model box read);
- the fine-sea job is free again after another project is opened (before: "running" until the app restarted), and a
  saved copy that uses the same fine sea keeps it when the other deletes it;
- a new project's sea is an ocean type (North Sea), not Custom.
"""

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
STEP = os.path.join(HERE, "data", "test_machine.step")

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import sea_detail, sea_settings, surroundings, world  # noqa: E402
from fresing_render.core import floor_wear as W  # noqa: E402
from fresing_render.core import sea as sea_core  # noqa: E402
from fresing_render.core import sea_types as T  # noqa: E402
from fresing_render.core import surroundings as S  # noqa: E402

import test_hull_foam_models as F  # noqa: E402
import test_sea_cutaway as C  # noqa: E402
import test_sea_horizon as H  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented vessel", None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    root["fr_kind"] = "assembly"
    ob = bpy.data.objects.new("Hull", C._hull())
    sc.collection.objects.link(ob)
    ob.parent = root
    ob["fr_kind"] = "part"
    ob["fr_uid"] = "hull"
    bpy.context.view_layer.update()
    sc.fresing.background = "SEA"
    sc.fresing.water_level = C.WATER
    return sc


def _water():
    sea = next(ob for ob in surroundings._objects(bpy.context.scene) if ob.get(surroundings.TAG) == "sea")
    return sea.data.materials[0]


# ---------------------------------------------------------------------------
# an ocean type change: in place, with and without a current
# ---------------------------------------------------------------------------


def _foam_terms(mat) -> int:
    """How many terms the water's foam field has (what ``_water_shader`` builds them from)."""
    import json
    rows = json.loads(mat["fr_waves"])[:int(mat["fr_n_own"])]
    field = sea_core.foam_field([tuple(r) for r in rows], float(mat["fr_bft"]), float(mat["fr_toward"]))
    return len(field.terms) if field is not None else 0


def test_every_ocean_type_change_sets_the_water_in_place():
    sc = _fresh()
    s = sc.fresing
    s.sea_foam = True
    s.sea_moving = True
    s.sea.type = "NORTH_SEA"
    bpy.context.view_layer.update()
    mat = _water()
    replayed = 0
    for tid in T.ORDER[1:] + ("NORTH_SEA",):
        before = dict(surroundings.STATS)
        terms = _foam_terms(mat)
        s.sea.type = tid
        bpy.context.view_layer.update()
        assert surroundings.STATS["rebuilt"] == before["rebuilt"], tid
        assert surroundings.STATS["in place"] == before["in place"] + 1, tid
        assert _water().as_pointer() == mat.as_pointer(), tid
        if _foam_terms(mat) == terms:
            # (a storm's foam streaks, Beaufort 7 and up, are terms the other seas do not have: older than 0403)
            assert mat.get("fr_replayed"), f"{tid}: the water's nodes were made new, not set in place"
            replayed += 1
    assert replayed >= 8
    # a current typed by hand on a type that has none, and back: in place too
    s.sea.type = "BALTIC"
    for cur in (0.8, 0.0):
        before = dict(surroundings.STATS)
        s.sea.current = cur
        bpy.context.view_layer.update()
        assert surroundings.STATS["rebuilt"] == before["rebuilt"], cur
        assert _water().as_pointer() == mat.as_pointer() and mat.get("fr_replayed"), cur


# ---------------------------------------------------------------------------
# the kept waterline: parts moved or hidden inside a model
# ---------------------------------------------------------------------------


def _foam_xmax(sc):
    return max(float(r[:, 0].max()) for r in F._rings(sc))


def test_the_waterline_follows_a_part_moved_inside_a_model():
    sc = _fresh()
    boat = F._model("Workboat", [F._box("Workboat hull", 150.0, 165.0, -2.5, 2.5, C.WATER - 1.5, C.WATER + 2.0)])
    s = F._sea(sc)
    x0 = _foam_xmax(sc)
    boat.children[0].location.x += 40.0          # the hull PART moved (a free move, a sub-assembly)
    bpy.context.view_layer.update()
    s.sea.hs = 2.0                               # the in-place path
    assert _foam_xmax(sc) == pytest.approx(x0 + 40.0, abs=1.0)
    world.apply(sc, s)
    bpy.context.view_layer.update()
    assert _foam_xmax(sc) == pytest.approx(x0 + 40.0, abs=1.0)


def test_the_waterline_forgets_a_hidden_model():
    sc = _fresh()
    boat = F._model("Workboat", [F._box("Workboat hull", 150.0, 165.0, -2.5, 2.5, C.WATER - 1.5, C.WATER + 2.0)])
    s = F._sea(sc)
    n = len(F._rings(sc))
    for ob in [boat] + list(boat.children):
        ob.hide_render = True
        ob.hide_viewport = True
    bpy.context.view_layer.update()
    s.sea.hs = 2.0
    assert len(F._rings(sc)) == n - 1


def test_the_waterline_key_is_kept_when_nothing_moved():
    sc = _fresh()
    F._sea(sc)
    k = surroundings._parts_stamp(sc)
    assert surroundings._parts_stamp(sc) == k
    hull = bpy.data.objects["Hull"]
    hull.location.z += 0.5
    assert surroundings._parts_stamp(sc) != k
    hull.location.z -= 0.5
    assert surroundings._parts_stamp(sc) == k
    hull.hide_render = True
    assert surroundings._parts_stamp(sc) != k


# ---------------------------------------------------------------------------
# the horizon from a camera high up; the waves round a far vessel
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("height", [150.0, 240.0])
def test_the_sea_reaches_the_sky_from_a_high_camera(height):
    sc = _fresh()
    H._sea_scene(sc)
    sea = H._sea()
    at = (123.3, -40.7, sea.matrix_world.translation.z + height)
    H._camera(sc, at, (0.0, 0.0, sea.matrix_world.translation.z))
    H._horizon_only(sea)
    co, _made = H._drawn()
    o = sea.matrix_world.translation
    dist = np.hypot(co[:, 0] + o.x - at[0], co[:, 1] + o.y - at[1])
    far = dist > 1000.0
    edge = math.degrees(math.atan(((height - co[far, 2]) / dist[far]).min()))
    sky_end = math.degrees(math.asin(sea_core.SKY_BELOW))
    assert edge <= sky_end, f"a grey band of {edge - sky_end:.3f} deg"
    true = math.degrees(math.sqrt(2 * height / sea_core.EARTH_RADIUS))
    assert edge < true + 0.5                     # (the near sea is still the earth's own curve)


@pytest.mark.parametrize("dist", [700.0, 1500.0])
def test_the_waves_stay_round_the_vessel_from_a_far_camera(dist):
    sc = _fresh()
    s = sc.fresing
    s.env_detail = "DETAILED"
    s.sea_moving = True
    s.sea.type = "NORTH_SEA"
    C._apply(sc)
    sea = H._sea()
    o = sea.matrix_world.translation
    hull_c = np.array([30.0, 0.0])
    H._camera(sc, (hull_c[0] + dist, hull_c[1], o.z + 30.0), (hull_c[0], hull_c[1], o.z))
    co, _made = H._drawn()
    xy = co[:, :2] + np.array([o.x, o.y])
    near = np.hypot(xy[:, 0] - hull_c[0], xy[:, 1] - hull_c[1]) < 80.0
    assert near.sum() > 500
    assert co[near, 2].std() > 0.3               # waves (North Sea: 0.46–0.5 m with the camera close)


# ---------------------------------------------------------------------------
# the hall's floor: Used / Clean swapped in place
# ---------------------------------------------------------------------------


def _hall(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    sc.fresing.background = kind
    return sc


def _looks(sc):
    return sorted((ob.name, tuple(m.name for m in ob.data.materials)) for ob in surroundings._objects(sc)
                  if ob.type == "MESH")


@pytest.mark.parametrize("kind", ["FACTORY", "WAREHOUSE"])
def test_the_floor_choice_is_swapped_in_place(kind, monkeypatch):
    sc = _hall(kind)
    s = sc.fresing
    assert s.env_floor == "USED"
    objs = {ob.name: ob.as_pointer() for ob in surroundings._objects(sc)}

    def no_box(*_a, **_k):
        raise AssertionError("the model's box was read again")

    monkeypatch.setattr(surroundings, "_model_box", no_box)
    monkeypatch.setattr(surroundings, "_build", no_box)
    s.env_floor = "CLEAN"
    assert {ob.name: ob.as_pointer() for ob in surroundings._objects(sc)} == objs
    swapped = _looks(sc)
    names = {n for _o, ms in swapped for n in ms}
    clean = S.HALL_FLOORS[kind]
    assert f"FR_env {clean}" in names and "FR_env line_yellow" in names
    assert not {n for n in names if n.removeprefix("FR_env ") in W.CLEAN}
    surroundings.ensure(sc, s)                   # the key is kept: nothing more to do
    monkeypatch.undo()
    surroundings.ensure(sc, s, replace=True)     # a fresh build with Clean has the same looks
    assert _looks(sc) == swapped
    monkeypatch.setattr(surroundings, "_build", no_box)
    s.env_floor = "USED"
    names = {n for _o, ms in _looks(sc) for n in ms}
    assert f"FR_env {W.USED[clean]}" in names and "FR_env line_yellow_worn" in names


# ---------------------------------------------------------------------------
# the fine sea: the job after a project is opened; a copy keeps its fine sea
# ---------------------------------------------------------------------------


def test_opening_a_project_frees_the_fine_sea_job():
    sea_detail._STATE.update(running=True, cancel=False, progress=0.4, scene="Scene", key="k")
    try:
        sea_detail._before_load(None)
        assert not sea_detail.running() and sea_detail.progress() == 0.0
    finally:
        sea_detail.reset()


def test_the_modal_job_cancel_frees_it():
    from fresing_render.blender import ops_sea
    cls = next(c for c in ops_sea.CLASSES if getattr(c, "bl_idname", "") == "fresing.sea_fine_make")
    closed = []

    class Gen:
        def close(self):
            closed.append(1)

    me = type("Me", (), {"_stop": cls._stop})()
    me._gen, me._timer = Gen(), None
    sea_detail._STATE.update(running=True)
    cls.cancel(me, bpy.context)
    assert closed == [1] and not sea_detail.running()


def _saved(tmp_path, name):
    path = str(tmp_path / name)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def test_a_saved_copy_keeps_the_fine_sea(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    monkeypatch.setattr(sea_detail, "_CACHE_IN", [str(cache)])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    pid = sea_detail.project_id(sc, make=True)
    a = _saved(tmp_path, "a.blend")
    folder = os.path.join(sea_detail.cache_dir(), pid)
    os.makedirs(os.path.join(folder, "plan"), exist_ok=True)
    open(os.path.join(folder, "plan", "tile.bin"), "wb").write(b"x" * 1000)
    sea_detail.on_save(a)
    b = _saved(tmp_path, "b.blend")              # Save As: the copy uses the same fine sea
    assert sorted(sea_detail.users(pid)) == sorted(sea_detail._norm(p) for p in (a, b))
    assert sea_detail.other_users(sc) == [sea_detail._norm(a)]
    assert sea_detail.remove(sc) == 0            # b lets go of it, a keeps it
    assert os.path.isdir(folder) and sc.fresing.sea.bake_project == ""
    bpy.ops.wm.open_mainfile(filepath=a)
    sc = bpy.context.scene
    assert sea_detail.other_users(sc) == []      # b no longer uses it
    assert sea_detail.remove(sc) > 0 and not os.path.isdir(folder)


# ---------------------------------------------------------------------------
# a new project's sea
# ---------------------------------------------------------------------------


def test_a_new_project_starts_on_north_sea(tmp_path, monkeypatch):
    monkeypatch.setattr(sea_settings, "_in_background", lambda: False)
    bpy.ops.wm.read_factory_settings(use_empty=True)             # load_post: a new project
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    assert sc.fresing.sea.type == "NORTH_SEA" and sea_settings.title(sc) == "North Sea"
    assert sc.fresing.sea.hs == pytest.approx(T.type_values("NORTH_SEA")["hs"], abs=0.01)
    assert sea_settings.new_project() == 0                       # (already set)
    old = bpy.data.scenes.new("Saved before")
    old["fr_format"] = 1
    new = bpy.data.scenes.new("Made now")
    assert old.fresing.sea.type == new.fresing.sea.type == T.CUSTOM   # (the property's own standard stays Custom)
    assert sea_settings.new_project() == 1
    assert old.fresing.sea.type == T.CUSTOM and new.fresing.sea.type == "NORTH_SEA"   # a saved scene keeps its sea
    sc.fresing.sea.type = T.CUSTOM                               # picked by hand: kept
    _saved(tmp_path, "custom.blend")
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "custom.blend"))
    assert sea_settings.new_project() == 0 and bpy.context.scene.fresing.sea.type == T.CUSTOM
    monkeypatch.setattr(sea_settings, "_in_background", lambda: True)
    bpy.ops.wm.read_factory_settings(use_empty=True)             # the app's own background projects keep theirs
    assert sea_settings.new_project() == 0 and bpy.context.scene.fresing.sea.type == T.CUSTOM
