"""PREP 0604 (prototype – branch ``prep/0604-slings-in-app``, never merged): slings round a part in the app.

The stored end (an ``FRLiftPoint`` with ``hole`` 0 – no new saved field), the click on any face of the load, the plane
preview, the wrap from 0602's core on the part's own mesh, the drawn band parented to the part (it rides with the
load), the model update (the spot kept by the part's uid; a changed part said in words), Over the balance point.
Blender as a Python module on the invented ``tools/make_test_wrap.py`` model."""

from __future__ import annotations

import os
import subprocess
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import lifting_wrap as LWC  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMES: dict = {}
REST: list = []


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    out = tmp_path_factory.mktemp("wrap") / "test_wrap.step"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_wrap.py"), str(out)], check=True,
                   capture_output=True)
    return str(out)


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
    from fresing_render.blender import build, gear_nodes, lifting, lifting_rig, lifting_wrap, logic
    return build, gear_nodes, lifting, lifting_rig, lifting_wrap, logic


def _scene(tmp_path, step):
    build, _GN, BL, _RG, LW, _l = _m()
    from fresing_render.blender import import_settings as IS, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    BL.forget()
    LW._MESH.clear()
    bpy.context.view_layer.update()
    return sc


def _named(sc, name):
    build, *_r, logic = _m()
    out = []
    for r in build.model_roots(sc):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def _load(sc, part_name, t, g):
    _b, GN, BL, _RG, _LW, _l = _m()
    part = _named(sc, part_name)[0]
    ld = BL.new_load(sc, [part], part_name.title())
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", t, "ESTIMATE"
    ld[GN.KEY] = LS.as_graph(g).to_json()               # the set's text (the window's canvas is not opened here)
    bpy.context.view_layer.update()
    return ld, part


def _click_top(sc, ld, nid, part, x):
    """A click from above onto the part at world x (on its middle line)."""
    _b, _GN, _BL, _RG, LW, _l = _m()
    bb = np.array([part.matrix_world @ __import__("mathutils").Vector(c) for c in part.bound_box])
    y = float(bb[:, 1].mean())
    return LW.pick_ray(sc, ld, nid, (x, y, float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))


def test_a_click_stores_the_end_in_the_loads_wraps_not_its_points(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, BL, _RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    nid = LW.end_ids(g)[0]
    p = _click_top(sc, ld, nid, pipe, 0.0)
    assert p.obj == pipe and p.node == nid and len(ld.wraps) == 1 and len(ld.points) == 0
    assert abs(np.linalg.norm(np.asarray(p.axis)) - 1.0) < 1e-6       # the pipe's CAD round face gave its axis
    assert abs(abs(np.asarray(p.axis) @ np.array([1.0, 0, 0])) - 1.0) < 1e-3   # (the pipe's own x; it lies along x)
    # the saddles are not the load: refused in words
    saddle = _named(sc, "SADDLE")[0]
    with pytest.raises(ValueError, match="Not the load"):
        LW.pick(ld, nid, saddle, 0, (0, 0, 0), (0, 0, 1))
    # the filled copy carries the part and the spot; the load's own set does not
    f = LW.filled(LW._graph(ld), ld)
    assert f.node(nid)["part"] and len(f.node(nid)["spot"]) == 3
    assert "spot" not in LW._graph(ld).node(nid)


def test_the_plane_preview_is_the_pipe_section_only(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, _BL, _RG, LW, _l = _m()
    pipe = _named(sc, "PIPE")[0]
    t = time.perf_counter()
    loop, n = LW.preview(pipe, (0.5, 0.0, 0.455 + 0.305))
    TIMES["preview_first_ms"] = (time.perf_counter() - t) * 1000
    t = time.perf_counter()
    for x in np.linspace(-2.5, 2.5, 20):
        LW.preview(pipe, (x, 0.0, 0.455 + 0.305))
    TIMES["preview_ms"] = (time.perf_counter() - t) * 1000 / 20
    r = np.linalg.norm(loop[:, 1:] - np.array([0.0, 0.455]), axis=1)
    assert abs(abs(n[0]) - 1.0) < 1e-3                       # square to the pipe's axis (x)
    assert np.all(np.abs(r - 0.305) < 0.003)                  # the pipe's outside, never the saddles below it
    assert TIMES["preview_ms"] < 60                            # fast enough for a mouse move (throttled)


def test_a_choke_round_the_pipe_put_on_the_load(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    nid = LW.end_ids(g)[0]
    _click_top(sc, ld, nid, pipe, 0.0)
    put = LW.put_on(sc, ld)
    TIMES["put_on_ms"] = put["ms"]
    res = put["result"]
    path = res.paths[0]
    assert path.hitch == "choke" and path.strands == 2
    assert abs(path.choke["angle"] - 120.0) < 3.0             # the natural choke
    assert path.choke["passes"] == "bight_through_bight"
    assert path.rating.factor == pytest.approx(0.8, abs=0.01)
    ob = put["objects"][0]
    assert ob.parent == pipe and ob.get(RG.TAG) == ld.name and len(ld.rig_objects) == 1
    # every point on the part lies on the pipe's outside + half the sling's thickness (rest frame = world here)
    P = np.asarray(path.points)[np.asarray(path.on_part)]
    r = np.linalg.norm(P[:, 1:] - np.array([0.0, 0.455]), axis=1)
    assert np.all(np.abs(r - (0.305 + 0.5 * path.thickness)) < 0.004)
    # the words: a single choke round a pipe – nothing red
    assert not any(s == "bad" for _w, s in put["words"])


def test_the_wrap_rides_with_the_part(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    _click_top(sc, ld, LW.end_ids(g)[0], pipe, 0.0)
    ob = LW.put_on(sc, ld)["objects"][0]
    bpy.context.view_layer.update()
    before = np.array(ob.matrix_world @ ob.data.vertices[0].co)
    REST[:] = [(np.linalg.inv(np.array(pipe.matrix_world)) @ np.r_[before, 1.0])[:3]]
    up = pipe.parent if pipe.parent is not None else pipe
    up.location.z += 2.0
    up.rotation_euler.x += 0.3
    bpy.context.view_layer.update()
    after = np.array(ob.matrix_world @ ob.data.vertices[0].co)
    assert np.linalg.norm(after - before) > 1.0
    # in the part's own frame the band has not moved: nothing is worked out per frame, it is the part's child
    M = np.array(pipe.matrix_world)
    rel = np.linalg.inv(M) @ np.r_[after, 1.0]
    assert np.linalg.norm(rel[:3] - REST[0]) < 1e-5


def test_a_web_sling_choked_round_the_box_beam_needs_pads_and_pads_turn_it_green(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(2, "web_sling", wll=2.0, length=4.0)
    ld, beam = _load(sc, "BOX BEAM", 0.85, g)
    a, b = LW.end_ids(g)
    _click_top(sc, ld, a, beam, -1.5)
    _click_top(sc, ld, b, beam, 1.5)
    put = LW.put_on(sc, ld)
    TIMES["put_on_two_web_slings_beam_ms"] = put["ms"]
    amber = [w for w, s in put["words"] if s == "warn" and "Edge protection" in w]
    assert amber, put["words"]
    g2 = LW._graph(ld)
    for nid in (a, b):
        g2.node(nid)["pads"] = True
    ld[GN.KEY] = g2.to_json()
    put = LW.put_on(sc, ld)
    assert not [w for w, s in put["words"] if s == "warn" and "Edge protection" in w], put["words"]
    assert [w for w, s in put["words"] if s == "ok" and "Edge protection on" in w], put["words"]


def test_over_the_balance_point_levels_two_chokes(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, BL, _RG, LW, _l = _m()
    g = LS.round_part_set(2, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    a, b = LW.end_ids(g)
    _click_top(sc, ld, a, pipe, -1.5)
    _click_top(sc, ld, b, pipe, 1.2)                          # 0.3 m off the balance line: the pipe hangs tilted
    a_ = np.array([1.0, 0.0, 0.0])
    R0 = np.asarray(LW.solve(sc, ld).hang.poses[0])[:3, :3]
    t0 = abs(np.degrees(np.arcsin((R0 @ a_)[2])))
    t = time.perf_counter()
    left = LW.balance(sc, ld, b)
    TIMES["balance_ms"] = (time.perf_counter() - t) * 1000
    assert t0 > 1.0 and left < 0.1, (t0, left)
    R1 = np.asarray(LW.solve(sc, ld).hang.poses[0])[:3, :3]
    assert abs(np.degrees(np.arcsin((R1 @ a_)[2]))) < 0.1
    TIMES["balance_tilt_before_deg"], TIMES["balance_tilt_after_deg"] = t0, left


def test_after_a_model_update_the_spot_stays_or_is_said(tmp_path, model):
    sc = _scene(tmp_path, model)
    build, _GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    nid = LW.end_ids(g)[0]
    p = _click_top(sc, ld, nid, pipe, 0.0)
    assert LW.check_spots(ld) == []
    # the same part as a new object (a model update): lifting_rig moves the point by the uid
    new = pipe.copy()
    new.data = pipe.data.copy()
    sc.collection.objects.link(new)
    LW.after_model_update(sc, {pipe[build.PROP_UID]: new})
    assert p.obj == new and LW.check_spots(ld) == []
    # the part changed under the spot (a smaller pipe): amber, in words
    import mathutils
    c = sum((v.co for v in new.data.vertices), mathutils.Vector()) / len(new.data.vertices)
    for v in new.data.vertices:
        v.co = c + (v.co - c) * 0.9
    LW._MESH.clear()
    got = LW.check_spots(ld)
    assert got and got[0][0] == "amber" and "pick the spot again" in got[0][1]
    # the part gone: red
    bpy.data.objects.remove(new)
    got = LW.check_spots(ld)
    assert got and got[0][0] == "red"


def test_zz_times():
    print("\nPREP 0604 times (ms):", {k: round(v, 1) for k, v in TIMES.items()})


def test_hung_on_a_hook_the_legs_end_at_the_hook(tmp_path, model):
    """Hang on the hook's way (lifting_rig: an empty in the hang's pose, a Child Of on the load's parts): the drawn
    wrap rides with the part and its leg's top lands on the hook – the wrap is worked out once, nothing per frame."""
    from mathutils import Matrix
    sc = _scene(tmp_path, model)
    _b, _GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    _click_top(sc, ld, LW.end_ids(g)[0], pipe, 0.3)            # 0.3 m off the middle: the pipe hangs tilted
    hook = np.array([1.0, 0.5, 6.0])
    res = LW.solve(sc, ld, hook=hook)
    ob = LW.draw(sc, ld, res)[0]
    emp = bpy.data.objects.new("FR hang test", None)
    sc.collection.objects.link(emp)
    emp.matrix_world = Matrix(np.asarray(res.hang.poses[0]).tolist())
    ld.hang = emp
    RG._attach(ld)
    bpy.context.view_layer.update()
    path = res.paths[0]
    top_rest = np.asarray(path.points[path.tops[0]["index"]])
    band = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    top_world = band[-4:].mean(axis=0)                         # the band's last ring = the leg's top
    assert np.linalg.norm(top_world - hook) < 0.02, (top_world, hook, top_rest)
    tilt = float(res.hang.tilts[0])
    assert tilt > 1.0                                           # it does hang tilted (the leg pulls off the CoG)
    # the hook moves (a lift path step): everything follows by parenting
    emp.location += __import__("mathutils").Vector((3.0, 0.0, 2.0))
    bpy.context.view_layer.update()
    band2 = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    assert np.linalg.norm(band2[-4:].mean(axis=0) - (hook + np.array([3.0, 0.0, 2.0]))) < 0.02


def test_the_end_is_kept_through_a_save_and_the_wrap_made_again(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, BL, _RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    _click_top(sc, ld, LW.end_ids(g)[0], pipe, 0.0)
    a = LW.solve(sc, ld).paths[0]
    f = str(tmp_path / "wrap.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    LW._MESH.clear()
    sc = bpy.context.scene
    ld = sc.fresing.lifting.loads[0]
    assert len(ld.wraps) == 1 and ld.wraps[0].obj is not None
    b = LW.solve(sc, ld).paths[0]
    assert np.allclose(np.asarray(a.points), np.asarray(b.points), atol=1e-6)   # derived: the same wrap again
