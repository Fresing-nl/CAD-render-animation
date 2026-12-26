"""Task 0667 (slings review) – the app side of slings round a part, Blender as a Python module.

Run: cd /home/user/CAD-render-animation && ~/venv/bin/python -m pytest -q -p no:cacheprovider \
         tasks/0667/slings/proofs/test_slings_app.py -s

* a REAL model update (``fresing.import_step(update_root=…)``) with a sling put on round the pipe: the pipe moved,
  renamed, removed, made shorter (``make_wrap_variants.py``);
* the Put on button's sentence and the words in Imperial;
* what the words page costs per redraw with a round-part end selected (``ui_gear.draw_end`` → ``check_spots``).

``xfail(strict=True)`` = a finding (passes once fixed).
"""

from __future__ import annotations

import os
import subprocess
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import lifting_wrap as LWC  # noqa: E402
from fresing_render.core import units  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def steps(tmp_path_factory):
    out = tmp_path_factory.mktemp("wrapv")
    env = dict(os.environ, PYTHONPATH=ROOT)
    subprocess.run([sys.executable, os.path.join(HERE, "make_wrap_variants.py"), str(out)], check=True,
                   capture_output=True, env=env)
    return {k: str(out / f"{k}.step") for k in ("base", "moved", "placed", "renamed", "removed", "shorter")}


@pytest.fixture(scope="module", autouse=True)
def registered():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _m():
    from fresing_render.blender import build, gear_nodes, gear_window, lifting, lifting_wrap, logic
    return build, gear_nodes, gear_window, lifting, lifting_wrap, logic


def _scene(tmp_path, step):
    _b, _GN, _GW, BL, _LW, _l = _m()
    from fresing_render.blender import import_settings as IS, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    BL.forget()
    bpy.context.view_layer.update()
    return sc


def _pipe(sc, name="PIPE"):
    build, _GN, _GW, _BL, _LW, logic = _m()
    return next((o for r in build.model_roots(sc) for o in [r] + list(logic.descendants(r))
                 if o.get(build.PROP_NAME) == name), None)


def _load(tmp_path, step, xs=(2.5,), slings=1):
    build, GN, GW, BL, LW, logic = _m()
    from mathutils import Vector
    sc = _scene(tmp_path, step)
    g = LS.round_part_set(slings, "round_sling", wll=2.0, length=4.0)
    pipe = _pipe(sc)
    ld = BL.new_load(sc, [pipe], "Pipe")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 1.15, "ESTIMATE"
    ld[GN.KEY] = g.to_json()
    bpy.context.view_layer.update()
    bb = np.array([pipe.matrix_world @ Vector(c) for c in pipe.bound_box])
    y = float(bb[:, 1].mean())
    for nid, x in zip(LW.end_ids(g), xs):
        LW.pick_ray(sc, ld, nid, (x, y, float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    GW.set_load(ld)
    return sc, ld, pipe, LW.end_ids(g)


NOTES: list = []


def _update(sc, step):
    """A real model update, the way Import STEP… with "Update" does it; the slings' notes caught on the way."""
    build, _GN, _GW, _BL, LW, _l = _m()
    root = build.model_roots(sc)[0]
    orig = LW.after_model_update

    def spy(scene, by_uid):
        got = orig(scene, by_uid)
        NOTES.append(list(got))
        return got
    LW.after_model_update = spy
    try:
        NOTES.clear()
        r = bpy.ops.fresing.import_step(filepath=step, quality="draft", update_root=root.name)
    finally:
        LW.after_model_update = orig
    bpy.context.view_layer.update()
    return r


def _state(sc, ld):
    _b, _GN, _GW, _BL, LW, _l = _m()
    w = ld.wraps[0] if len(ld.wraps) else None
    drawn = LW.drawn(ld)
    ctr = None
    if drawn:
        ob = drawn[0]
        V = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
        ctr = V.mean(axis=0).round(3).tolist()
    return {"wrap part": None if w is None or w.obj is None else w.obj.name,
            "drawn": len(drawn), "drawn centre": ctr, "spots": LW.check_spots(ld), "notes": NOTES[-1] if NOTES else None,
            "load parts": [p.obj.name if p.obj else None for p in ld.parts]}


@pytest.mark.parametrize("variant", ["moved", "placed", "renamed", "removed", "shorter"])
def test_model_update_with_a_wrap_put_on(tmp_path, steps, variant):
    _b, _GN, _GW, _BL, LW, _l = _m()
    sc, ld, pipe, (a,) = _load(tmp_path, steps["base"])
    put = LW.put_on(sc, ld)
    assert put["objects"] and not put["blocked"], put["words"]
    before = _state(sc, ld)
    r = _update(sc, steps[variant])
    ld = sc.fresing.lifting.loads[0]
    after = _state(sc, ld)
    print(f"\nUPDATE {variant}: {r}\n  before {before}\n  after  {after}")
    if variant == "moved":                             # the geometry moved inside the part: its own coordinates changed
        assert after["wrap part"] is not None and after["drawn"] == 0 and after["spots"][0][0] == "amber"
    elif variant == "placed":                          # moved by the assembly: the spot rides with the part
        assert after["wrap part"] is not None and after["drawn"] == 1
        assert after["drawn centre"][1] == pytest.approx(before["drawn centre"][1] + 0.3, abs=0.02)
    elif variant == "renamed":
        assert after["wrap part"] is not None or after["spots"], after
    elif variant == "removed":
        assert after["wrap part"] is None and after["drawn"] == 0
        assert after["spots"] and after["spots"][0][0] == "red"
    else:                                              # the spot at x = 2.5 m is past the 1.5 m end now
        assert after["drawn"] == 0 and after["spots"] and after["spots"][0][0] == "amber", after


# ---------------------------------------------------------------------------------------------------------------------
# the Put on button's sentence, Imperial

def test_put_on_sentence_and_imperial_words(tmp_path, steps):
    build, GN, GW, BL, LW, _l = _m()
    sc, ld, pipe, ends = _load(tmp_path, steps["base"], xs=(-0.8, 0.8), slings=2)
    g = GN.graph(ld)
    for n in g.nodes:                                  # 5 m slings as the tour's example (3 m lean > 20°)
        if n.get("kind") == "round_sling":
            n["length"] = 5.0
    ld[GN.KEY] = g.to_json()
    units.set_current(units.IMPERIAL_CHOICE)
    try:
        assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}
        msg = GW.W["msg"]
        words = GW.put_words(ld)
        from fresing_render.blender import lifting_rig as RG
        rows = RG.wrap_rows(sc, ld)
        print("\nPUT ON (imperial):", msg, "| words:", words, "| rigging rows:", rows, "| summary:",
              GN.STATE.get("summary"))
    finally:
        units.set_current(units.METRIC_CHOICE)
    assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}
    print("PUT ON (metric):", GW.W["msg"], "| load", ld.mass_t, "t | summary:", GN.STATE.get("summary"))
    assert " t " in msg + " "                           # (documents the finding: see the xfail below)


@pytest.mark.xfail(strict=True, reason="FINDING K2: the Put on sentence says tonnes in Imperial ('rating 1.60 t')")
def test_put_on_sentence_follows_the_units(tmp_path, steps):
    _b, GN, GW, _BL, _LW, _l = _m()
    sc, ld, pipe, ends = _load(tmp_path, steps["base"], xs=(-0.8, 0.8), slings=2)
    units.set_current(units.IMPERIAL_CHOICE)
    try:
        bpy.ops.fresing.gear_put_on()
        msg = GW.W["msg"]
    finally:
        units.set_current(units.METRIC_CHOICE)
    assert " t " not in msg + " " and "lb" in msg


# ---------------------------------------------------------------------------------------------------------------------
# the words page per redraw

class _Layout:
    def __init__(self, log):
        object.__setattr__(self, "log", log)

    def __getattr__(self, name):
        def call(*_a, **k):
            if "text" in k:
                self.log.append(str(k["text"]))
            return _Layout(self.log)
        return call

    def __setattr__(self, name, value):
        pass


def test_words_page_redraw_reads_every_ends_part_mesh(tmp_path, steps):
    _b, GN, GW, _BL, LW, _l = _m()
    from fresing_render.blender import ui_gear
    sc, ld, pipe, ends = _load(tmp_path, steps["base"], xs=(-0.8, 0.8), slings=2)
    calls = []
    orig = LWC.spot_distance

    def spy(V, T, spot):
        calls.append(len(T))
        return orig(V, T, spot)
    LWC.spot_distance = spy
    try:
        g = GN.graph(ld)
        t = time.perf_counter()
        for _ in range(10):
            ui_gear.draw_end(_Layout([]), bpy.context, ld, g, ends[0])
        ms = (time.perf_counter() - t) * 100.0
    finally:
        LWC.spot_distance = orig
    print(f"\nWORDS PAGE: one draw of the selected end = {len(calls) // 10} full-mesh distance passes over "
          f"{calls[0] if calls else 0} triangles each, {ms:.1f} ms a draw (test pipe, draft)")
    assert len(calls) // 10 == len(ends)              # every end's part, at every redraw (not only the selected one)
