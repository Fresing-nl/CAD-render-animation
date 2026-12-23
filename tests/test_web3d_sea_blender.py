"""The app's sea on the web 3D page (task 0407), with Blender: the page's water against the app's own evaluated sea
mesh, the vessel's motion on the page against the app's rig, the panel's choice, the export's tick for the short waves,
and a Custom sea that exports as before."""

import os

import numpy as np
import pytest

from fresing_render.core import web3d_env as env
from fresing_render.core import web3d_sea as W

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import vessel_motion, web3d, web3d_env, world  # noqa: E402

CRANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def at_sea(kind="NORTH_SEA"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    s.background, s.env_detail = "SEA", "DETAILED"
    if kind == "CUSTOM":
        s.sea_state = "ROUGH"
    else:
        s.sea.type = kind
    s.vessel.enabled = True
    world.apply(sc, s)
    sc.frame_set(1)
    s.web3d.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    return sc


def blocks(sc, **kw):
    ch = dict(web3d_env.choice(sc), **kw)
    mn, mx = (np.array(v) for v in web3d.build.world_bounds(web3d.objects(sc)[0]))
    sea = web3d_env.sea_block(sc, ch, mn, mx)
    return ch, sea, web3d_env.vessel_block(sc, ch, sea)


@pytest.mark.parametrize("kind", ["NORTH_SEA", "STORM", "HARBOUR"])
def test_the_pages_water_is_the_apps_mesh(kind):
    """About 1,000 of the app's own sea points over five frames (crest push and fades included): the page's surface at
    the same rest place, and the page's height at the place each point is drawn, within 1 cm."""
    sc = at_sea(kind)
    ch, block, _v = blocks(sc)
    assert ch["sea_state"] == "TYPE" and len(block["rows"]) == 64
    sea = vessel_motion._sea_object()
    fps = sc.render.fps / sc.render.fps_base
    sc.camera = None             # (task 0405: the app draws its sea round the scene camera, the page round the model)
    rest = np.empty(len(sea.data.vertices) * 3)
    sea.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(-1, 3)
    at = np.array(sea.matrix_world.translation)
    r = np.hypot(rest[:, 0], rest[:, 1])
    pick = np.nonzero((r > 0.3) & (r < 1.5 * block["near"]))[0]
    pick = pick[:: max(1, len(pick) // 200)][:200]
    seen = 0
    for frame in (1, 37, 140, 700, 2000):
        sc.frame_set(frame)
        ev = sea.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        got = co.reshape(-1, 3)[pick] + at - np.array([*block["origin"], block["level"]])
        x, y, z = W.surface(block, rest[pick, 0] + at[0] - block["origin"][0],
                            rest[pick, 1] + at[1] - block["origin"][1], frame / fps)
        assert max(np.abs(got[:, 0] - x).max(), np.abs(got[:, 1] - y).max(), np.abs(got[:, 2] - z).max()) < 0.01, frame
        assert np.abs(env.sea_height(block, got[:, 0], got[:, 1], frame / fps) - got[:, 2]).max() < 0.01, frame
        seen += len(pick)
    assert seen >= 1000


def test_the_pages_vessel_is_the_apps_rig():
    sc = at_sea("STORM")
    _ch, sea, v = blocks(sc)
    rig = vessel_motion.rig("pivot")
    fps = sc.render.fps / sc.render.fps_base
    for frame in (1, 50, 233):
        sc.frame_set(frame)
        app, page = np.array(rig.matrix_world), env.vessel_matrix(v, frame / fps)
        assert np.abs(app[:3, :3] - page[:3, :3]).max() < 1e-5 and np.abs(app[:3, 3] - page[:3, 3]).max() < 1e-4
    # the visitor of a page set to Calm sees the old calm sea and the motion of that sea
    ch, calm, vc = blocks(sc, sea_state="CALM")
    assert calm["state"] == "CALM" and "rows" not in calm and calm["waves"]
    t = np.arange(0, 120, 0.1)
    assert np.abs(env.channel(vc["roll"], t)).max() < 0.5 * np.abs(env.channel(v["roll"], t)).max()


def export(sc, path, **kw):
    out = web3d.export(sc, str(path), size=128, surroundings=dict(web3d_env.choice(sc), **kw), light="LIVE")
    with open(out["html"], encoding="utf-8") as fh:
        return fh.read(), out


def test_the_export_and_the_tick_for_the_short_waves(tmp_path):
    sc = at_sea("NORTH_SEA")
    assert sc.fresing.web3d.env_sea_detail and web3d_env.own_type(sc)
    page, out = export(sc, tmp_path / "with.glb")
    st = env.page_settings(page)
    assert st["v"] == 2 and st["sea"]["title"] == "North Sea" and st["sea"]["detail"]["frames"] == W.DETAIL_FRAMES
    assert "sea (North Sea)" in out["env_items"] and 'id="fr-pic-sea" data-type="image/jpeg"' in page
    sc.fresing.web3d.env_sea_detail = False
    bare, _out = export(sc, tmp_path / "without.glb")
    assert "detail" not in env.page_settings(bare)["sea"] and 'id="fr-pic-sea"' not in bare
    assert 300_000 < len(page) - len(bare) < 2_000_000
    web3d_env.fill_from_project(sc)
    assert sc.fresing.web3d.env_sea_detail is False                    # Take from the project leaves the tick alone


def test_a_custom_sea_exports_as_before(tmp_path):
    sc = at_sea("CUSTOM")
    assert not web3d_env.own_type(sc) and web3d_env.choice(sc)["sea_state"] == "ROUGH"
    page, _out = export(sc, tmp_path / "c.glb")
    st = env.page_settings(page)
    assert st["v"] == 1 and st["sea"]["state"] == "ROUGH" and st["sea"]["waves"] and "rows" not in st["sea"]
    assert "FRSea" not in page and 'id="fr-pic-sea"' not in page
    sc.fresing.web3d.env_sea_state = "TYPE"                             # (picked while the project had a type)
    assert web3d_env.choice(sc)["sea_state"] == "ROUGH"
