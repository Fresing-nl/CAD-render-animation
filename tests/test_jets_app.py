"""Sprays water in the app (task 0898c): the example on test_jets.step. Blender as a module; the right-click menu, the dot in the
view and Ctrl+Z in a window: tools/ui_test_jets.py."""

SECS = 83      # until a run has recorded it (task 1022)

import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, jets as F, jets_example as X, jets_view, tour, workspaces  # noqa: E402,F401
from fresing_render.blender.tour_sets import jets as T  # noqa: E402

STEP = os.path.join(os.path.dirname(__file__), "data", "test_jets.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    workspaces.switch(scene, "All functions")
    return scene


def shown(scene) -> dict:
    out = {}
    for ob in F._drawn(scene):
        n = len(ob.data.vertices)
        for a in ("position", "fr_tone", "fr_puff", "fr_wet"):
            if n and a in ob.data.attributes:
                v = np.empty(3 * n, np.float32)
                ob.data.attributes[a].data.foreach_get("vector", v)
                out[ob.name, a] = v.tobytes()
    return out


@pytest.fixture(scope="module")
def example():
    scene = _new()
    return scene, X.set_up(scene)


def test_before_any_build(example):
    scene, o = example
    T._check_jets(scene)
    bar = X.seen(scene, o["nozzles"]["bar"])
    assert bar["lumps"] > 100 and bar["wet"] > 0.1


def test_the_film(example):
    scene, o = example
    r = animation.bake(scene, o["animation"])
    assert not r["warnings"]
    T._check_film(scene)
    for f in range(136, 141):
        scene.frame_set(f)
    played = shown(scene)
    for f in (300, 3, 140):
        scene.frame_set(f)
    assert shown(scene) == played, "a jump gave another picture than playing"


def test_saved_and_opened_in_a_new_app(example, tmp_path):
    """The same picture after a save, in another program, first of all at a frame in the middle."""
    import hashlib
    scene, _o = example
    if not F.built(scene):
        animation.bake(scene, _o["animation"])
    path = str(tmp_path / "jets.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    scene.frame_set(1)
    scene.frame_set(150)
    want = {str(k): hashlib.md5(v).hexdigest() for k, v in shown(scene).items()}
    code = f"""
import sys, hashlib
sys.path[:0] = [{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))!r}, {os.path.dirname(os.path.abspath(__file__))!r}]
import bpy, addon_utils, fresing_render
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath={path!r})
import test_jets_app as t
sc = bpy.context.scene
sc.frame_set(150)
for k, v in t.shown(sc).items():
    print("GOT", k, hashlib.md5(v).hexdigest(), sep="|")
"""
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=110)
    got = dict(q.split("|")[1:] for q in p.stdout.splitlines() if q.startswith("GOT|"))
    assert got == want, p.stderr[-2000:]


def test_stop_and_changes_after_build(example):
    scene, o = example
    if not F.built(scene):
        animation.bake(scene, o["animation"])
    it = F.get(scene, o["nozzles"]["monitor"])
    flow = it.flow
    assert not F.stale(scene)
    it.flow = flow + 500
    assert F.stale(scene)
    it.flow = flow
    assert not F.stale(scene)
    animation.clear_keys(scene)
    assert not F.built(scene) and not any(k.startswith(F.ARRAYS) for it in F.items(scene) for k in it.nozzle.keys())
    assert X.seen(scene, o["nozzles"]["bar"])["lumps"] > 100


def test_the_dot_in_the_view(example):
    """Dragged over the ground, the water comes down where the mouse is."""
    scene, o = example
    if F.built(scene):
        animation.clear_keys(scene)
    it = F.get(scene, o["nozzles"]["hand"])
    it.kind = "HOSE"
    F.refresh(scene)
    ln = jets_view.make_line(scene, it, it.turn, it.rise)
    assert ln.comes and ln.dots[0].label.endswith("m")
    w = jets_view.JetWork(scene, it, ln)
    want = (18.0, -2.0, 0.0)
    dot = w.move(ln.dots[0], want)
    assert np.hypot(dot.at[0] - want[0], dot.at[1] - want[1]) < 0.6
    w.keep(bpy.context)
    F.refresh(scene)
    far, at, _sea = F.lands(scene, F.get(scene, o["nozzles"]["hand"]))
    assert np.hypot(at[0] - want[0], at[1] - want[1]) < 0.8, (far, at)
    w.turn(dot, 1, False)
    F.get(scene, o["nozzles"]["hand"]).kind = "CONE"


def test_buttons_marks_and_removal():
    from fresing_render.core import jets as J
    scene = _new()
    before = {o.name for o in bpy.data.objects}
    bar = X.named(scene, "SPRAY BAR")
    bar[J.MARK] = J.mark("BAR", (-5.15, 0, 0.32), (0, 0, -1), across=(0, 1, 0), name="Rear bar", width=2.2)
    bpy.ops.object.select_all(action="DESELECT")
    truck = X.named(scene, "WATER TRUCK.ASM")
    names = F.from_marks(scene, truck)
    assert names == ["Rear bar"] and not F.items(scene)[0].on and F.from_marks(scene, truck) == []
    assert bpy.ops.fresing.jet_add("EXEC_DEFAULT", kind="HOSE", part=X.named(scene, "HAND NOZZLE").name) == {"FINISHED"}
    assert [it.name for it in F.items(scene)] == ["Rear bar", "Hand hose"]
    assert "comes down" in F.words(scene, F.items(scene)[1])
    assert not [o for o in F._drawn(scene) if not o.hide_select]
    while len(F.items(scene)):
        assert bpy.ops.fresing.jet_remove() == {"FINISHED"}
    assert {o.name for o in bpy.data.objects} == before
    del bar[J.MARK]


def test_a_model_update_keeps_the_nozzles():
    from fresing_render.blender import reimport
    scene = _new()
    it = F.add(scene, X.named(scene, "HAND NOZZLE"), "HOSE")
    it.rise = 33.0
    at = np.array(it.nozzle.matrix_world.translation)
    root = build.model_roots(scene)[0]
    reimport.update_model(bpy.context, root, root["fr_cache"])
    it = F.items(scene)[0]
    assert it.part == X.named(scene, "HAND NOZZLE") and abs(it.rise - 33.0) < 1e-4
    bpy.context.view_layer.update()
    assert np.allclose(at, it.nozzle.matrix_world.translation, atol=1e-4)


def test_sweep_past_the_near_corner_and_over_the_roof():
    scene = _new()
    o = X.set_up(scene)
    animation.bake(scene, o["animation"])
    run = F.runs(scene)[o["nozzles"]["monitor"]]
    splash = 0
    for f in range(145, 181):
        pic = run.picture((f - 1) / 25)
        for points in (pic.P, pic.puffs[0]):
            # Well inside the metal, allowing for the recessed ribs and doors.
            assert not ((points > [42.83, 3.01, .01]) & (points < [45.17, 8.99, 2.58])).all(1).any(), f
        near = (pic.tone[:, 0] == 2) & (abs(pic.P[:, 0] - 42.78) < .7) & (pic.P[:, 2] > .5)
        splash += int((near & (pic.V[:, 0] < -1) & (np.abs(pic.V[:, 1]) > 1)).sum())
    assert splash > 10


def test_mist_alone_at_the_lip_and_in_the_wind_after_shutoff():
    drift = []
    for shot, wind in (("calm", 0.), ("wind", 2.4)):
        scene = _new()
        a, key = X.review(scene, shot)
        assert not animation.bake(scene, a)["warnings"]
        run, = F.runs(scene).values()
        assert run.spec.kind == "MIST" and F.get(scene, key).name == "Mist"
        assert np.allclose(run.way.wind, [0., wind, 0.])
        assert not len(run.picture(0.).P)
        lip = run.way.p[0]
        cloud = run.picture(1.65).puffs[0]
        assert np.linalg.norm(cloud - lip, axis=1).min() < .05
        cloud, cards = run.picture(3.7).puffs
        assert np.linalg.norm(cloud - lip, axis=1).min() > .5
        drift.append(np.average(cloud[:, 1], weights=cards[:, 1]))
    assert drift[1] > drift[0] + 1
