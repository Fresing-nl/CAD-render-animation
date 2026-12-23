"""Task 0834f (review 0829b findings 6 and 18): an older project keeps its background – the app putting a look back,
a bake, a proposal or a sales picture is not the user's click; "Floor lower by" leaves no step round a terrain."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import asset_use, house_bake, house_import, lock, maker_terrain  # noqa: E402
from fresing_render.blender import props, sales, shot_proposals, surroundings, weather, workspaces  # noqa: E402
from fresing_render.core import shot_rules  # noqa: E402

MACHINE = os.path.join(os.path.dirname(__file__), "data", "test_machine.step")
FIELDS = ("background", "background_color", "lighting", "sky_weather", "hdri_path", "light_hdri_path",
          "light_rotation", "light_strength", "sun_elevation", "exposure", "floor", "floor_offset",
          "floor_use_own_color", "floor_color", "env_look", "env_detail", "env_floor", "env_things", "photo_ground",
          "photo_height")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def older(tmp_path):
    """A project saved before task 0638: a background under Sky, no Look stored."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MACHINE, quality="draft") == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    with props.keep_look():
        sc.fresing.background = "SKY"
    assert not sc.fresing.is_property_set("env_look")
    yield sc, tmp_path
    workspaces.switch(bpy.context.scene, "All functions")


def state(sc):
    s = sc.fresing
    out = {k: (tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v)
           for k, v in ((k, getattr(s, k)) for k in FIELDS)}
    out["env_look stored"] = s.is_property_set("env_look")
    out["ground"] = sorted(o.name for o in surroundings._objects(sc))
    return out


@pytest.mark.parametrize("look", ["PRODUCT", "SUN", None])
def test_a_visit_to_the_client_view_changes_no_background_field(older, look):
    sc, _tmp = older
    before = state(sc)
    workspaces.switch(sc, "Client view")
    if look:
        assert bpy.ops.fresing.light_look(look=look) == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    assert not lock.ON[0]
    assert state(sc) == before


def test_a_background_picked_in_the_client_view_is_not_kept(older):
    sc, _tmp = older
    before = state(sc)
    workspaces.switch(sc, "Client view")
    sc.fresing.background = "QUAY"                # the user's click: real there, gone with the Client view
    assert sc.fresing.env_look == "REAL"
    workspaces.switch(sc, "All functions")
    assert state(sc) == before


def test_a_save_in_the_client_view_keeps_the_older_look(older):
    sc, tmp = older
    before = state(sc)
    workspaces.switch(sc, "Client view")
    bpy.ops.fresing.light_look(look="PRODUCT")
    path = str(tmp / "o.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert sc.fresing.background == "COLOR"       # the view still shows what was tried
    bpy.ops.wm.open_mainfile(filepath=path)
    assert state(bpy.context.scene) == before


def test_a_light_look_that_keeps_the_sky_changes_no_look(older):
    sc, _tmp = older
    bpy.ops.fresing.light_look(look="SUN")
    assert not sc.fresing.is_property_set("env_look")


def test_the_users_click_still_gives_the_real_look(older):
    sc, _tmp = older
    sc.fresing.background = "SKY"
    assert sc.fresing.env_look == "REAL" and sc.fresing.is_property_set("env_look")


def test_a_house_bake_and_a_moment_leave_the_look(older):
    sc, _tmp = older
    fake = type("B", (), {"scene": sc, "_temp": []})()
    house_bake.HouseBake._save(fake)
    house_import.set_weather(sc, weather.state(sc))
    house_bake.HouseBake._restore(fake)
    assert not sc.fresing.is_property_set("env_look")


def test_a_brochure_leaves_the_look(older):
    sc, _tmp = older
    bid = next(k for k, b in sales.core.BROCHURES.items() if not b.look)
    sales.apply_brochure(sc, bid, camera=False)
    assert sc.fresing.background == "SKY" and not sc.fresing.is_property_set("env_look")


def test_a_proposed_shots_light_leaves_the_look(older, monkeypatch):
    sc, _tmp = older
    shot = type("S", (), {"place": "SKY", "light": "SUN", "key_el": 35.0, "key_az": 40.0, "background": ""})()
    monkeypatch.setattr(shot_proposals, "shot_of", lambda _cam: (shot,))
    monkeypatch.setattr(shot_rules, "light_words", lambda _shot: "")
    assert bpy.ops.fresing.shot_light() == {"FINISHED"}
    assert not sc.fresing.is_property_set("env_look")


def test_a_downloaded_environment_leaves_the_look(older):
    sc, _tmp = older
    with props.keep_look():
        sc.fresing.background = "QUAY"
    coll = bpy.data.collections.new("env")
    coll[asset_use.KEY] = "k"
    item = type("I", (), {"builtin": False, "key": "k", "name": "Yard", "sha256": "", "source": "file",
                          "file": "", "sidecar": "", "kind": "environment"})()
    asset_use.use_environment(bpy.context, item)
    assert sc.fresing.background == "SKY" and not sc.fresing.is_property_set("env_look")


@pytest.mark.parametrize("gap", [0.5, -0.3])
def test_floor_lower_by_leaves_no_step_round_the_terrain(older, gap):
    sc, _tmp = older
    s = sc.fresing
    s.background = "SKY"
    maker_terrain.make(sc, 64, 64, 0.5)
    t = maker_terrain.current(sc)

    def step():
        floor = [o for o in surroundings._objects(sc) if o[surroundings.TAG] == "floor" and any(
            m and m.get("fr_env") == "open_ground" for m in o.data.materials)][0]
        bpy.context.view_layer.update()
        v = np.empty(len(floor.data.vertices) * 3)
        floor.data.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) + np.array(floor.matrix_world.translation)
        x0, y0, _x1, y1 = t.rect
        on = (np.abs(v[:, 0] - x0) < 1e-3) & (v[:, 1] >= y0) & (v[:, 1] <= y1)
        assert on.sum() > 5
        return float(np.abs(v[on, 2] - t.height(v[on, 0], v[on, 1])).max())

    assert step() < 1e-3
    s.floor_offset = gap
    assert step() < 1e-3
    s.floor_offset = 0.0
    assert step() < 1e-3
