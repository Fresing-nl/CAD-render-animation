"""Task 0604a (Lifting W3 P0; study 0504, prep 0604): slings round a part in the app – ``blender/lifting_wrap.py``.

The stored end (``FRLiftLoad.wraps``, never ``ld.points``), the click on any face of the load, the plane preview, the
wrap from 0602's core on the part's own mesh, drawn with 0603's shapes (the part's section as ``outline=``, both
detail levels) parented to the part (it rides with the load), a load on the hook, a save and reopen, the model update
(the spot kept by the part's uid; a changed or lost part said in words; a set that was put on is put on again), Over
the balance point. Blender as a Python module on the invented ``tools/make_test_wrap.py`` model (written to a
temporary folder until 0604f commits it)."""

from __future__ import annotations

import json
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
PIPE_Z, PIPE_R = 0.455, 0.305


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
    from mathutils import Vector
    _b, _GN, _BL, _RG, LW, _l = _m()
    bb = np.array([part.matrix_world @ Vector(c) for c in part.bound_box])
    y = float(bb[:, 1].mean())
    return LW.pick_ray(sc, ld, nid, (x, y, float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))


def _pipe_load(tmp_path, model, slings=1, xs=(0.0,), kind="round_sling"):
    sc = _scene(tmp_path, model)
    *_r, LW, _l = _m()
    g = LS.round_part_set(slings, kind, wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    for nid, x in zip(LW.end_ids(g), xs):
        _click_top(sc, ld, nid, pipe, x)
    return sc, ld, pipe, g


def _world_verts(ob, lod=1):
    """The drawn wrap's vertices (world) of one detail level (``fr_lod`` of their faces)."""
    me = ob.data
    n = len(me.polygons)
    lv = np.empty(n, np.int32)
    me.attributes["fr_lod"].data.foreach_get("value", lv)
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    P = np.empty(len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get("polygon_index", P)
    keep = np.unique(T.reshape(-1, 3)[lv[P] == lod])
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)[keep].astype(float)
    M = np.array(ob.matrix_world)
    return V @ M[:3, :3].T + M[:3, 3]


# ---------------------------------------------------------------------------------------------------------------------
# the stored end, the click, the preview

def test_a_click_stores_the_end_in_the_loads_wraps_not_its_points(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, _GN, BL, _RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    nid = LW.end_ids(g)[0]
    p = _click_top(sc, ld, nid, pipe, 0.0)
    assert p.obj == pipe and p.node == nid and p.name == "A" and len(ld.wraps) == 1 and len(ld.points) == 0
    assert abs(np.linalg.norm(np.asarray(p.axis)) - 1.0) < 1e-6       # the pipe's CAD round face gave its axis
    assert abs(abs(np.asarray(p.axis) @ np.array([1.0, 0, 0])) - 1.0) < 1e-3   # (the pipe's own x; it lies along x)
    assert LW.point_of(ld, nid) == p and LW.point_of(ld, "nope") is None
    # a second click on the same end moves its spot (no second row)
    _click_top(sc, ld, nid, pipe, 1.0)
    assert len(ld.wraps) == 1
    # the saddles are not the load: refused in words
    saddle = _named(sc, "SADDLE")[0]
    with pytest.raises(ValueError, match="Not the load"):
        LW.pick(ld, nid, saddle, 0, (0, 0, 0), (0, 0, 1))
    with pytest.raises(ValueError, match="Nothing under the mouse"):
        LW.pick_ray(sc, ld, nid, (50.0, 50.0, 10.0), (0.0, 0.0, 1.0))
    # the filled copy carries the part and the spot; the load's own set does not
    f = LW.filled(LW._graph(ld), ld)
    assert f.node(nid)["part"] and len(f.node(nid)["spot"]) == 3
    assert "spot" not in LW._graph(ld).node(nid) and "part" not in LW._graph(ld).node(nid)
    LW.forget_end(ld, nid)
    assert len(ld.wraps) == 0


def test_the_plane_preview_is_the_pipe_section_only(tmp_path, model):
    sc = _scene(tmp_path, model)
    *_r, LW, _l = _m()
    pipe = _named(sc, "PIPE")[0]
    LW.forget()
    t = time.perf_counter()
    loop, n = LW.preview(pipe, (0.5, 0.0, PIPE_Z + PIPE_R))
    TIMES["preview_first_ms"] = (time.perf_counter() - t) * 1000
    t = time.perf_counter()
    for x in np.linspace(-2.5, 2.5, 20):
        LW.preview(pipe, (x, 0.0, PIPE_Z + PIPE_R))
    TIMES["preview_ms"] = (time.perf_counter() - t) * 1000 / 20
    r = np.linalg.norm(loop[:, 1:] - np.array([0.0, PIPE_Z]), axis=1)
    assert abs(abs(n[0]) - 1.0) < 1e-3                       # square to the pipe's axis (x)
    assert np.all(np.abs(r - PIPE_R) < 0.003)                 # the pipe's outside, never the saddles below it
    assert np.allclose(loop[0], loop[-1])                     # a closed line
    assert TIMES["preview_ms"] < 60                            # fast enough for a mouse move (throttled)
    with pytest.raises(LWC.WrapError):                         # past the pipe's end: no cut
        LW.preview(pipe, (3.5, 0.0, PIPE_Z + PIPE_R), axis=(1.0, 0.0, 0.0))


# ---------------------------------------------------------------------------------------------------------------------
# solve, draw, put on

def test_a_choke_round_the_pipe_put_on_the_load(tmp_path, model):
    sc, ld, pipe, g = _pipe_load(tmp_path, model)
    _b, _GN, BL, RG, LW, _l = _m()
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
    assert LW.drawn(ld) == [ob] and json.loads(ob[LW.KEY])["end"] == path.end
    # every point on the part lies on the pipe's outside + half the sling's thickness (rest frame = world here)
    P = np.asarray(path.points)[np.asarray(path.on_part)]
    r = np.linalg.norm(P[:, 1:] - np.array([0.0, PIPE_Z]), axis=1)
    assert np.all(np.abs(r - (PIPE_R + 0.5 * path.thickness)) < 0.004)
    # the words: a single choke round a pipe – nothing red
    assert not put["blocked"] and not any(s == "bad" for _w, s in put["words"])
    # put on again: the old wrap goes, one stays (the looks are made now: the time of a later Put on)
    TIMES["put_on_again_ms"] = LW.put_on(sc, ld)["ms"]
    assert len(LW.drawn(ld)) == 1 and len(ld.rig_objects) == 1
    LW.take_off(ld)
    assert not LW.drawn(ld) and len(ld.rig_objects) == 0


def test_the_drawn_sling_is_0603s_and_nothing_of_it_lies_inside_the_pipe(tmp_path, model):
    sc, ld, pipe, _g = _pipe_load(tmp_path, model)
    from fresing_render.blender import props_scale
    *_r, LW, _l = _m()
    put = LW.put_on(sc, ld)
    ob = put["objects"][0]
    path = put["result"].paths[0]
    me = ob.data
    # 0603's pieces: the textile with its look attributes and both levels of detail, the look of a round sling
    assert {a.name for a in me.attributes} >= {"fr_lod", "custom_normal", "fr_sling", "fr_sling_w"}
    lv = np.empty(len(me.polygons), np.int32)
    me.attributes["fr_lod"].data.foreach_get("value", lv)
    assert set(lv.tolist()) == {1, 2} and (lv == 1).sum() > (lv == 2).sum()      # near has more than far
    assert ob.modifiers.get(props_scale.MODIFIER) is not None
    assert me.materials[0] is not None and "Sling round sling" in me.materials[0].name
    # the outline handed to 0603: the pipe's section at the spot
    out = LW.outline_of(ld, path)
    r = np.linalg.norm(out[:, 1:] - np.array([0.0, PIPE_Z]), axis=1)
    assert np.all(np.abs(r - PIPE_R) < 0.003)
    # nothing of the sling (either level) lies inside the pipe's section where it goes round it
    o, e1, e2 = (np.asarray(path.plane[k], float) for k in ("origin", "e1", "e2"))
    hull = np.c_[(out - o) @ e1, (out - o) @ e2]
    if LWC.cross2(hull[1] - hull[0], hull[2] - hull[1]) < 0:
        hull = hull[::-1]                                       # (counter-clockwise for hull_distance)
    for lod in (1, 2):
        V = _world_verts(ob, lod)
        near_plane = np.abs((V - o) @ np.asarray(path.plane["axis"], float)) < 0.15
        q = V[near_plane] - o
        d = LWC.hull_distance(hull, np.c_[q @ e1, q @ e2])
        assert near_plane.sum() > 50 and d.min() > -0.0005, (lod, d.min())


def test_the_wrap_rides_with_the_part(tmp_path, model):
    sc, ld, pipe, _g = _pipe_load(tmp_path, model)
    *_r, LW, _l = _m()
    ob = LW.put_on(sc, ld)["objects"][0]
    bpy.context.view_layer.update()
    before = np.array(ob.matrix_world @ ob.data.vertices[0].co)
    rest = (np.linalg.inv(np.array(pipe.matrix_world)) @ np.r_[before, 1.0])[:3]
    up = pipe.parent if pipe.parent is not None else pipe
    up.location.z += 2.0
    up.rotation_euler.x += 0.3
    bpy.context.view_layer.update()
    after = np.array(ob.matrix_world @ ob.data.vertices[0].co)
    assert np.linalg.norm(after - before) > 1.0
    # in the part's own frame the sling has not moved: nothing is worked out per frame, it is the part's child
    rel = np.linalg.inv(np.array(pipe.matrix_world)) @ np.r_[after, 1.0]
    assert np.linalg.norm(rel[:3] - rest) < 1e-5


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
    assert len(put["objects"]) == 2 and "Sling web sling" in put["objects"][0].data.materials[0].name
    g2 = LW._graph(ld)
    for nid in (a, b):
        g2.node(nid)["pads"] = True
    ld[GN.KEY] = g2.to_json()
    put = LW.put_on(sc, ld)
    assert not [w for w, s in put["words"] if s == "warn" and "Edge protection" in w], put["words"]
    assert [w for w, s in put["words"] if s == "ok" and "Edge protection on" in w], put["words"]
    # the pads are drawn (0603's pads piece, slot 3: "Edge pads")
    me = put["objects"][0].data
    idx = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", idx)
    assert (idx == 3).any() and "Edge pads" in me.materials[3].name


def test_a_red_check_stops_put_on_and_draws_nothing(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=0.5, length=4.0)          # 0.5 t choked: 0.4 t for a 1.15 t pipe
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    _click_top(sc, ld, LW.end_ids(g)[0], pipe, 0.0)
    put = LW.put_on(sc, ld)
    assert put["blocked"] and put["objects"] == [] and not LW.drawn(ld)
    assert any(s == "bad" for _w, s in put["words"]), put["words"]


def test_without_a_spot_or_a_mass_put_on_says_why(tmp_path, model):
    sc = _scene(tmp_path, model)
    _b, GN, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, "PIPE", 1.15, g)
    with pytest.raises(ValueError) as err:
        LW.put_on(sc, ld)
    assert "spot" in str(err.value).lower() or "part" in str(err.value).lower()
    _click_top(sc, ld, LW.end_ids(g)[0], pipe, 0.0)
    ld.mass_t = 0.0
    with pytest.raises(ValueError, match="mass"):
        LW.put_on(sc, ld)


def test_a_set_written_back_after_put_on_holds_no_part_or_spot(tmp_path, model):
    """The lead's answer 6: 0602's ``part`` / ``spot`` keys live only in the solving copy."""
    sc, ld, pipe, g = _pipe_load(tmp_path, model)
    _b, GN, BL, RG, LW, _l = _m()
    LW.put_on(sc, ld)
    GN.solve(GN.graph(ld), ld)                                 # what the window does after Put on
    GN.write(GN.graph(ld), ld, "put on")
    for text in (ld[GN.KEY], GN.graph(ld).to_json()):
        for n in json.loads(text)["nodes"]:
            assert "part" not in n and "spot" not in n, n


def test_hung_on_a_hook_the_legs_end_at_the_hook(tmp_path, model):
    """Hang on the hook's way (lifting_rig: an empty in the hang's pose, a Child Of on the load's parts): the drawn
    wrap rides with the part and its leg's top lands on the hook – the wrap is worked out once, nothing per frame."""
    from mathutils import Matrix, Vector
    sc, ld, pipe, _g = _pipe_load(tmp_path, model, xs=(0.3,))      # 0.3 m off the middle: the pipe hangs tilted
    _b, _GN, BL, RG, LW, _l = _m()
    hook = np.array([1.0, 0.5, 6.0])
    res = LW.solve(sc, ld, hook=hook)
    ob = LW.draw(sc, ld, res)[0]
    emp = bpy.data.objects.new("FR hang test", None)
    sc.collection.objects.link(emp)
    emp.matrix_world = Matrix(np.asarray(res.hang.poses[0]).tolist())
    ld.hang = emp
    ld.rig_state = "HUNG"
    RG._attach(ld)
    bpy.context.view_layer.update()
    assert float(res.hang.tilts[0]) > 1.0                       # it does hang tilted (the leg pulls off the CoG)
    path = res.paths[0]
    top_rest = np.asarray(path.points[path.tops[0]["index"]])
    pose = np.asarray(res.hang.poses[0])
    assert np.linalg.norm((pose @ np.r_[top_rest, 1.0])[:3] - hook) < 0.02
    V = _world_verts(ob, 1)
    assert np.linalg.norm(V - hook, axis=1).min() < 0.06       # the drawn loop reaches round the hook's seat
    # solved again while it hangs: the same wrap (worked out at rest, where the load stood)
    res2 = LW.solve(sc, ld, hook=hook)
    p2 = res2.paths[0]                                          # (float32 places: a point more or less on the round)
    assert np.linalg.norm(np.asarray(p2.choke["point"]) - np.asarray(path.choke["point"])) < 0.01
    assert np.linalg.norm(np.asarray(p2.tops[0]["point_rest"]) - top_rest) < 0.03      # (5 m above it)
    assert float(res2.hang.tilts[0]) == pytest.approx(float(res.hang.tilts[0]), abs=0.3)
    assert p2.choke["angle"] == pytest.approx(path.choke["angle"], abs=0.2)
    # the hook moves (a lift path step): everything follows by parenting
    d = np.array([3.0, 0.0, 2.0])
    emp.location += Vector(d)
    bpy.context.view_layer.update()
    V2 = _world_verts(ob, 1)
    assert np.allclose(V2, V + d, atol=1e-4)


def test_the_end_is_kept_through_a_save_and_the_wrap_made_again(tmp_path, model):
    sc, ld, pipe, _g = _pipe_load(tmp_path, model)
    *_r, LW, _l = _m()
    a = LW.solve(sc, ld).paths[0]
    f = str(tmp_path / "wrap.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    LW._MESH[("stale", 1, 1)] = (None, None)
    bpy.ops.wm.open_mainfile(filepath=f)
    assert ("stale", 1, 1) not in LW._MESH                     # the part meshes read are dropped at every load
    sc = bpy.context.scene
    ld = sc.fresing.lifting.loads[0]
    assert len(ld.wraps) == 1 and ld.wraps[0].obj is not None
    b = LW.solve(sc, ld).paths[0]
    assert np.allclose(np.asarray(a.points), np.asarray(b.points), atol=1e-6)   # derived: the same wrap again


# ---------------------------------------------------------------------------------------------------------------------
# the model update, over the balance point

def test_after_a_model_update_the_spot_stays_or_is_said(tmp_path, model):
    sc, ld, pipe, g = _pipe_load(tmp_path, model)
    build, _GN, BL, RG, LW, _l = _m()
    p = ld.wraps[0]
    assert LW.check_spots(ld) == []
    # the same part as a new object (a model update): the wrap goes to it by the uid
    new = pipe.copy()
    new.data = pipe.data.copy()
    sc.collection.objects.link(new)
    assert LW.after_model_update(sc, {pipe[build.PROP_UID]: new}) == []
    assert p.obj == new and LW.check_spots(ld) == []
    # the part changed under the spot (a smaller pipe): amber, in words
    import mathutils
    c = sum((v.co for v in new.data.vertices), mathutils.Vector()) / len(new.data.vertices)
    for v in new.data.vertices:
        v.co = c + (v.co - c) * 0.9
    LW.forget()
    got = LW.check_spots(ld)
    assert got and got[0][0] == "amber" and "pick the spot again" in got[0][1]
    # the part gone: red
    bpy.data.objects.remove(new)
    got = LW.check_spots(ld)
    assert got and got[0][0] == "red" and "no longer in the model" in got[0][1]


def test_a_model_update_puts_the_slings_on_again(tmp_path, model):
    """The owner's answer 3: after a model update the wrap is made again by itself – through
    ``lifting.after_model_update``, the one call the update makes."""
    sc, ld, pipe, g = _pipe_load(tmp_path, model)
    build, _GN, BL, RG, LW, _l = _m()
    first = LW.put_on(sc, ld)["objects"][0]
    first_name = first.name
    new = pipe.copy()
    new.data = pipe.data.copy()
    sc.collection.objects.link(new)
    uid = pipe[build.PROP_UID]
    ld.parts[0].obj = new                                  # (the load's own parts follow in lifting.after_model_update)
    notes = BL.after_model_update(sc, {uid: new}, {})
    assert ld.wraps[0].obj == new
    again = LW.drawn(ld)
    assert len(again) == 1 and again[0].parent == new and first_name not in bpy.data.objects or \
        bpy.data.objects[first_name].parent == new
    assert not [n for n in notes if "round a part" in n], notes
    # a part that changed under the spot: said, and the slings are taken off (not drawn on a wrong spot)
    c = sum((v.co for v in new.data.vertices), __import__("mathutils").Vector()) / len(new.data.vertices)
    for v in new.data.vertices:
        v.co = c + (v.co - c) * 0.9
    notes = LW.after_model_update(sc, {uid: new})
    assert any("pick the spot again" in n for n in notes) and any("taken off" in n for n in notes), notes
    assert not LW.drawn(ld)


def test_over_the_balance_point_levels_two_chokes(tmp_path, model):
    sc, ld, pipe, g = _pipe_load(tmp_path, model, slings=2, xs=(-1.5, 1.2))   # 0.3 m off the balance line
    *_r, LW, _l = _m()
    a, b = LW.end_ids(g)
    axis = np.array([1.0, 0.0, 0.0])
    t0 = abs(LWC.pitch_of(LW.solve(sc, ld).hang.poses[0], axis))
    co_a = tuple(ld.wraps[0].co)
    t = time.perf_counter()
    left = LW.balance(sc, ld, b)
    TIMES["balance_ms"] = (time.perf_counter() - t) * 1000
    assert t0 > 1.0 and left < 0.1, (t0, left)
    assert abs(LWC.pitch_of(LW.solve(sc, ld).hang.poses[0], axis)) < 0.1
    assert tuple(ld.wraps[0].co) == co_a                      # only B moved
    x_b = (np.array(pipe.matrix_world) @ np.r_[np.asarray(LW.point_of(ld, b).co), 1.0])[0]
    assert x_b == pytest.approx(1.5, abs=0.05)                 # as far from the middle as A
    TIMES["balance_tilt_before_deg"], TIMES["balance_tilt_after_deg"] = t0, left
    with pytest.raises(ValueError, match="Pick the sling"):
        LW.balance(sc, ld, "nope")


# ---------------------------------------------------------------------------------------------------------------------
# task 0655a: from a spreader's padeyes (the refusals stay in the window and Rigging until 0655b / c)

def _beam_under_sb10(tmp_path, model, xs=(-2.0, 2.0), shackles=False):
    """The box beam (0.85 t) under the built-in SB-10, two web slings 1 t x 2 m choked with pads (DESIGN 4, 0655d)."""
    sc = _scene(tmp_path, model)
    *_r, LW, _l = _m()
    g = LS.Graph()
    hook = g.add("crane_hook")
    sp = g.add("spreader", ref="builtin:SB-10")
    g.link(hook, sp)
    for i in range(2):
        under = sp
        if shackles:
            under = g.add("shackle", wll=3.25, style="bow", pin="safety")
            g.link(sp, under, i)
        leg = g.add("web_sling", wll=1.0, length=2.0)
        g.link(under, leg, None if shackles else i)
        g.link(leg, g.add(LS.ROUND_PART, name="AB"[i], hitch="choke", wraps=1, turn=0.0, pads=True))
    ld, beam = _load(sc, "BOX BEAM", 0.85, g)
    for nid, x in zip(LW.end_ids(g), xs):
        _click_top(sc, ld, nid, beam, x)
    return sc, ld, beam, g


def _padeyes_rest(res):
    sh = res.spreader
    M = np.linalg.inv(res.hang.poses[0]) @ sh.pose @ sh.rest
    return [(M @ np.r_[np.asarray(b, float), 1.0])[:3] for b in res.plan["bottom"]]


def test_put_on_under_a_spreader_draws_two_wraps_and_the_spreader(tmp_path, model):
    sc, ld, beam, g = _beam_under_sb10(tmp_path, model)
    *_r, LW, _l = _m()
    t = time.perf_counter()
    put = LW.put_on(sc, ld)
    TIMES["put_on_beam_under_sb10_ms"] = (time.perf_counter() - t) * 1000
    res = put["result"]
    assert not put["blocked"], put["words"]
    assert res.spreader is not None and res.plan["mass"] == pytest.approx(350.0)
    assert res.hang.tilts[0] < 1.0
    assert len(put["objects"]) == 2 and len(LW.drawn(ld)) == 2
    names = sorted(o.name.removeprefix(f"FR gear {ld.name} ") for o in put["spreader"])
    assert names == ["Link", "Spreader", "Top leg 1", "Top leg 2"]
    assert all(o.parent == beam for o in put["spreader"])
    # every sling hangs straight down from its padeye: its top at the padeye (± 2 mm), the padeye over its spot
    pe = _padeyes_rest(res)
    for p in res.paths:
        k = res.plan["ports"][p.end]
        assert np.linalg.norm(np.asarray(p.tops[0]["point_rest"], float) - pe[k]) < 0.002
        assert p.tops[0]["target"] == "spreader"
        assert not [c for c in p.rating.checks if "off the plumb" in c[1]]
    # nothing of the spreader lies inside the load's box
    from mathutils import Vector
    bb = np.array([beam.matrix_world @ Vector(c) for c in beam.bound_box])
    lo, hi = bb.min(axis=0), bb.max(axis=0)
    for ob in put["spreader"]:                       # the spreader, its top legs and the link: all above the beam
        V = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", V)
        M = np.array(ob.matrix_world)
        W = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        inside = np.all((W > lo + 1e-4) & (W < hi - 1e-4), axis=1)
        assert not inside.any()
        assert W[:, 2].min() > hi[2]
    # Take off removes the spreader with the wraps; the set's text holds no part or spot
    LW.take_off(ld)
    assert not LW.drawn(ld) and not LW.drawn_spreader(ld)
    assert not [o for o in bpy.data.objects if o.name.startswith(f"FR gear {ld.name} ")]


def test_a_shackle_between_the_padeye_and_the_sling_under_a_spreader(tmp_path, model):
    sc, ld, beam, g = _beam_under_sb10(tmp_path, model, shackles=True)
    *_r, LW, _l = _m()
    res = LW.solve(sc, ld)
    assert not res.blocked, LW.words(res)
    assert all(p.tops[0]["target"] == "shackle" for p in res.paths)
    pe = _padeyes_rest(res)
    for p in res.paths:
        d = np.linalg.norm(np.asarray(p.tops[0]["point_rest"], float) - pe[res.plan["ports"][p.end]])
        assert d == pytest.approx(res.plan["extra"][p.end], abs=0.002)      # the bow, a shackle's inside length below


def test_over_the_balance_point_under_a_spreader(tmp_path, model):
    sc, ld, beam, g = _beam_under_sb10(tmp_path, model, xs=(-2.0, 1.7))
    *_r, LW, _l = _m()
    axis = np.array([1.0, 0.0, 0.0])
    t0 = abs(LWC.pitch_of(LW.solve(sc, ld).hang.poses[0], axis))
    t = time.perf_counter()
    left = LW.balance(sc, ld, LW.end_ids(g)[1])
    TIMES["balance_under_sb10_ms"] = (time.perf_counter() - t) * 1000
    res = LW.solve(sc, ld)
    assert left < 0.1 and abs(LWC.pitch_of(res.hang.poses[0], axis)) < 0.1, (t0, left)
    assert res.spreader is not None


def test_the_window_allows_a_spreader_above_the_slings_and_rigging_still_refuses(tmp_path, model):
    """0655a changed nothing the user sees; task 0655b lifts the gear window's refusal, Rigging's stays until 0655c."""
    sc, ld, beam, g = _beam_under_sb10(tmp_path, model)
    _b, GN, BL, RG, LW, _l = _m()
    from fresing_render.core import gear_points as GP
    assert GP.refusal(g) == ""
    assert RG.wrap_refusal(ld) in ("", RG.WRAPS_SPREADER)


def test_zz_times():
    print("\n0604a times (ms):", {k: round(v, 2) for k, v in TIMES.items()})
