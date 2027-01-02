"""Task 0742: "Soft light baked, sun live" is the standard light of the 3D page (owner, 15 Dec 2026).

Everywhere: a new project's export window, and an export without ``light=`` (``web3d.Job`` / ``web3d.export`` from a
script or a job). A project that chose Live only keeps it. A bake estimated over ``LONG_BAKE_S`` (~2 min) turns the
estimate line orange and Export asks once; an export with no one to ask bakes anyway and says so in its report line.
"""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import lightbake, ui_web3d, web3d  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MILL = os.path.join(ROOT, "tests", "data", "test_mill.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=MILL, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def test_a_new_project_exports_soft_light():
    sc = fresh()
    assert web3d.settings(sc).light == "SOFT"
    prop = sc.fresing.web3d.bl_rna.properties["light"]
    assert prop.default == "SOFT"
    assert [i.identifier for i in prop.enum_items] == ["LIVE", "SOFT", "ALL"]      # ids and their numbers kept
    assert "(the standard)" in prop.description and "The standard" in prop.enum_items["SOFT"].description


def test_a_job_without_light_bakes_soft(tmp_path):
    sc = fresh()
    assert web3d.Job(sc, str(tmp_path / "a.glb")).light == "SOFT"
    assert web3d.Job(sc, str(tmp_path / "b.glb"), light="LIVE").light == "LIVE"
    assert web3d.Job(sc, str(tmp_path / "c.glb"), light="Live only").light == "LIVE"


def test_a_saved_live_only_stays_live(tmp_path):
    sc = fresh()
    web3d.settings(sc).light = "LIVE"
    path = str(tmp_path / "live é.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert web3d.settings(bpy.context.scene).light == "LIVE"


def test_the_long_bake_line_is_at_two_minutes():
    assert web3d.LONG_BAKE_S == 120.0
    assert not web3d.long_bake(119.0) and not web3d.long_bake(120.0)
    assert web3d.long_bake(121.0)
    assert not web3d.long_bake(0) and not web3d.long_bake(None)
    line = web3d.long_bake_line(200.0, gpu=False)
    assert "about 3 min" in line and "processor" in line and "baked anyway" in line


def _estimate(seconds):
    def est(objects, light, quality="NORMAL", texels_per_m=None, device="CPU", areas=None):
        return {"seconds": 0.0 if lightbake.choice_id(light) == "LIVE" else seconds, "bytes": 1000,
                "texels_per_m": 50.0, "gpu": False}
    return est


def _light_lines(monkeypatch, sc):
    seen, timers = [], []
    original = ui_web3d.wrap
    monkeypatch.setattr(bpy.app.timers, "register", lambda fn, **kw: timers.append(fn))

    def wrap(layout, context, text, icon="NONE", inset=0, alert=False):
        seen.append((text, alert))
        return original(layout, context, text, icon=icon, inset=inset, alert=alert)
    monkeypatch.setattr(ui_web3d, "wrap", wrap)

    class L:
        def __getattr__(self, name):
            return lambda *a, **k: self if name not in ("panel",) else (self, self)

    ui_web3d.draw_light(bpy.context, L(), web3d.settings(sc))
    assert any(t.startswith("Estimating bake") and not a for t, a in seen)
    timer, = timers
    timer()  # The first draw reserves space. Only the next one has an estimate.
    seen.clear()
    ui_web3d.draw_light(bpy.context, L(), web3d.settings(sc))
    return [(t, a) for t, a in seen if t.startswith("Bake ")]


@pytest.mark.parametrize("seconds, orange", [(119.0, False), (121.0, True)])
def test_the_estimate_line_turns_orange_above_two_minutes(monkeypatch, seconds, orange):
    sc = fresh()
    monkeypatch.setattr(web3d, "light_estimate", lambda scene: _estimate(seconds)([], "SOFT"))
    (line,) = _light_lines(monkeypatch, sc)
    assert line[1] is orange


class _FakeBake:
    def __init__(self, targets, light, **kw):
        self.text = "Baking"
        self.result = None

    def steps(self):
        yield 1.0


@pytest.mark.parametrize("seconds, note", [(119.0, False), (121.0, True)])
def test_an_export_no_one_is_asked_about_says_so(monkeypatch, tmp_path, seconds, note):
    sc = fresh()
    monkeypatch.setattr(lightbake, "quick_estimate", _estimate(seconds))
    monkeypatch.setattr(lightbake, "Bake", _FakeBake)
    job = web3d.Job(sc, str(tmp_path / "m.glb"))
    parts = [ob for ob in sc.objects if ob.type == "MESH"]
    assert list(job._bake_light(parts, [])) == [("light", 1.0)]
    assert bool(job.long_note) is note
    if note:
        assert "baked anyway" in job.long_note and "about 2 min" in job.long_note
    # the export window asked (or had nothing to ask): no line
    job = web3d.Job(sc, str(tmp_path / "w.glb"))
    job.attended = True
    list(job._bake_light(parts, []))
    assert job.long_note == ""


def test_the_export_ask_offers_live_only_for_this_export():
    rna = bpy.ops.fresing.web3d_export.get_rna_type().properties
    items = {i.identifier: i.name for i in rna["long_answer"].enum_items}
    assert items == {"BAKE": "Export with baked light", "LIVE": "Live only for this export"}
    assert rna["long_answer"].default == "BAKE"
