"""Task 0604c (Lifting W3 P2; study 0504 picks 2 and 4): slings round a part in the Lifting gear window – without its
window. A click on the load with a "Round a part" end to place (``gear_window.look`` / ``pick_ray`` / ``pick_wrap``)
stores the end's spot in ``FRLiftLoad.wraps`` (never ``ld.points``) with one undo step; the hover's section preview
(the slice round the spot, closed, its plane square to the part); the refusals in words (not the load, nothing under
the mouse, the cut not closed, lift points and round parts in one set, a spot still to pick); task 0655b: round parts
under a spreader's padeyes (the card "Beam + 2 slings round a part", Put on draws the spreader, its use, its WLL); Put on the load through ``lifting_wrap.put_on`` (drawn, words, only red stops it) and the Put on button; Take
off; a removed end loses its spot; a new set takes the spots off; the canvas's node line. Blender as a Python module on
the invented ``tools/make_test_wrap.py`` model (a pipe Ø610 on two saddles, a box beam)."""

from __future__ import annotations

import os
import subprocess
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import steady  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import gear_points as GP  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPE_R = 0.305
TIMES: dict = {}


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    out = tmp_path_factory.mktemp("wrapwin") / "test_wrap.step"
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


@pytest.fixture()
def pushes(monkeypatch):
    from fresing_render.blender import gear_nodes as GN
    got = []
    monkeypatch.setattr(GN, "_push", lambda message: got.append(message))
    return got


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


def _named(sc, name):
    build, *_r, logic = _m()
    out = []
    for r in build.model_roots(sc):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def _load(sc, g, part_name="PIPE", t=1.15):
    _b, GN, GW, BL, _LW, _l = _m()
    part = _named(sc, part_name)[0]
    ld = BL.new_load(sc, [part], part_name.title())
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", t, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    ld[GN.KEY] = LS.as_graph(g).to_json()               # the set's text (the canvas is not opened here)
    bpy.context.view_layer.update()
    GW.set_load(ld)
    GN.select_node(None)
    return ld, part


def _top_ray(part, x):
    """A ray from above onto the part at world x, on its middle line."""
    from mathutils import Vector
    bb = np.array([part.matrix_world @ Vector(c) for c in part.bound_box])
    return (x, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0)


def _pipe(tmp_path, model, slings=1):
    sc = _scene(tmp_path, model)
    g = LS.round_part_set(slings, "round_sling", wll=2.0, length=4.0)
    ld, pipe = _load(sc, g)
    return sc, ld, pipe, g


# ---------------------------------------------------------------------------------------------------------------------
# the hover: the section under the mouse

def test_the_hover_shows_the_closed_section_square_to_the_pipe(tmp_path, model):
    sc, ld, pipe, g = _pipe(tmp_path, model)
    _b, _GN, GW, _BL, _LW, _l = _m()
    o, d = _top_ray(pipe, 0.4)
    ms = []
    for _k in range(6):
        h, why, nid = GW.look(bpy.context, o, d, ld)
        ms.append(GW.W["preview_ms"])
    assert why == "" and nid == GP.round_parts(g)[0] and h.kind == "wrap" and h.part == pipe.name
    P = np.asarray(h.outline)
    assert np.allclose(P[0], P[-1]) and len(P) > 8                       # closed
    assert abs(abs(np.asarray(h.plane) @ np.array([1.0, 0.0, 0.0])) - 1.0) < 1e-3   # square to the pipe (along x)
    assert np.allclose(P[:, 0], 0.4, atol=2e-3)                          # through the spot
    c = (P.min(axis=0) + P.max(axis=0)) / 2
    r = np.linalg.norm(P[:-1, 1:] - c[1:], axis=1)
    assert np.all(np.abs(r - PIPE_R) < 0.01)                             # the pipe's round outside
    GW.W["hover"] = (h, why, nid)
    words, bad = GW._mouse_words()
    assert not bad and words == "PIPE – click: sling A goes round it here"
    disc = GW.plane_disc(h.outline, h.plane)
    assert disc.shape[1] == 3 and len(disc) % 3 == 0
    assert np.allclose(disc[:, 0], 0.4, atol=2e-3)                       # the disc lies in the plane
    assert np.max(np.linalg.norm(disc[:, 1:] - c[1:], axis=1)) == pytest.approx(1.35 * PIPE_R, rel=0.05)
    TIMES["preview first ms"] = ms[0]
    TIMES["preview ms"] = float(np.median(ms[1:]))
    print("\n0604c window preview on the test pipe (ms):", [round(x, 2) for x in ms])
    # Task 0867: not the app's own clock (27 ms twice on a busy GitHub runner, 2.4 - 5 ms here) – this thread's
    # processor time of a whole look (ray and section), best of 5, on the yardstick of tests/steady.py
    took, y = steady.best(lambda: GW.look(bpy.context, o, d, ld), tries=5, clock=time.thread_time)
    assert steady.scaled(took, y) * 1000.0 < GW.SLOW_MS, (took, y)


def test_the_hover_refuses_in_words(tmp_path, model, monkeypatch):
    sc, ld, pipe, g = _pipe(tmp_path, model)
    _b, _GN, GW, _BL, LWB, _l = _m()
    saddle = _named(sc, "SADDLE")[0]
    from mathutils import Vector
    sb = np.array([saddle.matrix_world @ Vector(c) for c in saddle.bound_box])
    # the saddle is no part of the load
    o = (float(sb[:, 0].mean()), float(sb[:, 1].min()) - 1.0, float(sb[:, 2].min()) + 0.05)
    h, why, nid = GW.look(bpy.context, o, (0.0, 1.0, 0.0), ld)
    assert (why, nid) == (GP.NOT_PART, None) and h.part == saddle.name
    # nothing under the mouse
    h, why, nid = GW.look(bpy.context, (0.0, 0.0, 50.0), (0.0, 0.0, 1.0), ld)
    assert (why, nid) == (LWB.NOTHING, None)
    GW.W["hover"] = (h, why, nid)
    assert GW._mouse_words() == ("", False)                              # (said on a click, not while moving)
    # the cut is not closed round the spot
    from fresing_render.core import lifting_wrap as LWC

    def open_cut(*_a, **_k):
        raise LWC.WrapError("open")
    monkeypatch.setattr(LWC, "section", open_cut)
    h, why, nid = GW.look(bpy.context, *_top_ray(pipe, 0.0), ld)
    assert (why, nid) == (GP.NO_SECTION, None)
    assert GW.pick_ray(bpy.context, *_top_ray(pipe, 0.0)) == (0, GP.NO_SECTION) and len(ld.wraps) == 0


# ---------------------------------------------------------------------------------------------------------------------
# the click

def test_a_click_stores_the_spot_with_one_undo_step_and_the_next_click_goes_to_b(tmp_path, model, pushes,
                                                                                 monkeypatch):
    sc, ld, pipe, g = _pipe(tmp_path, model, slings=2)
    _b, GN, GW, _BL, LWB, _l = _m()
    monkeypatch.setattr(GN, "load_of", lambda tree=None: ld)          # (the canvas shows this load)
    a, b = GP.round_parts(g)
    got = GW.pick_ray(bpy.context, *_top_ray(pipe, -1.0))
    assert got == ("A", "") and len(ld.wraps) == 1 and len(ld.points) == 0
    assert LWB.point_of(ld, a).obj == pipe and pushes == ["Sling A: its spot"]
    assert GW.W["msg"] == "Sling A: round PIPE, choke – Put on the load to see it" and not GW.W["bad"]
    assert GW._label({"id": a}) == "A · choke · picked" and GW._label({"id": b}) == "B · pick the spot"
    assert GW.pick_ray(bpy.context, *_top_ray(pipe, 1.0)) == ("B", "")
    assert set(GW.wraps_taken(ld)) == {a, b} and len(pushes) == 2
    # both have their spot: a third click is refused, unless an end is selected (then it moves that end's spot)
    assert GW.pick_ray(bpy.context, *_top_ray(pipe, 0.5)) == (0, GP.full_wraps(2))
    monkeypatch.setattr(GN, "selected", lambda: a)                    # (A selected on the canvas)
    assert GW.pick_ray(bpy.context, *_top_ray(pipe, -0.5)) == ("A", "")
    co = np.array(LWB.point_of(ld, a).co)
    world = np.array(pipe.matrix_world) @ np.r_[co, 1.0]
    assert world[0] == pytest.approx(-0.5, abs=2e-3) and len(ld.wraps) == 2 and len(pushes) == 3


def test_a_marker_per_sling_carries_its_letter(tmp_path, model):
    sc, ld, pipe, g = _pipe(tmp_path, model)
    _b, _GN, GW, _BL, _LW, _l = _m()
    GW.pick_ray(bpy.context, *_top_ray(pipe, 0.0))
    w = GW.wrap_of(ld, GP.round_parts(g)[0])
    at = GW.wrap_world(w)
    assert at[0] == pytest.approx(0.0, abs=2e-3) and at[2] == pytest.approx(0.455 + PIPE_R, abs=0.01)


def test_a_set_of_both_takes_the_sling_from_the_same_click_and_asks_for_the_hole(tmp_path, model):
    """Task 0656a (it was refused until then)."""
    sc = _scene(tmp_path, model)
    _b, _GN, GW, _BL, _LW, _l = _m()
    g = LS.round_part_set(2, "round_sling")
    leg = [n["id"] for n in g.nodes if n["kind"] == "round_sling"][1]
    g.remove(GP.round_parts(g)[1])
    g.link(leg, g.add("lift_point", name="1"))
    ld, pipe = _load(sc, g)
    assert GW.pick_ray(bpy.context, *_top_ray(pipe, 0.0)) == ("A", "") and len(ld.wraps) == 1 and not len(ld.points)
    with pytest.raises(ValueError, match="Pick the hole of point 1 on the load first"):
        GW.put_on(bpy.context, ld)


# ---------------------------------------------------------------------------------------------------------------------
# task 0655b: from a spreader's padeyes

def _beam(tmp_path, model, g=None, xs=(-2.0, 2.0)):
    """The box beam (0.85 t) on the card "Beam + 2 slings round a part" (SB-10, two web slings 1 t x 2 m choked, pads),
    both spots clicked from above at world x = ``xs``."""
    from fresing_render.blender import ops_gear
    sc = _scene(tmp_path, model)
    _b, _GN, GW, _BL, _LW, _l = _m()
    g = ops_gear.card_graph(LS.BEAM_ROUND) if g is None else g
    ld, beam = _load(sc, g, "BOX BEAM", 0.85)
    for x in xs:
        assert GW.pick_ray(bpy.context, *_top_ray(beam, x))[1] == ""
    return sc, ld, beam, g


def test_the_card_beam_and_two_slings_round_a_part(tmp_path, model):
    from fresing_render.blender import ops_gear
    assert (LS.BEAM_ROUND, "Beam + 2 slings round a part") in [(n, t) for n, t, _k, _p in ops_gear.CARDS]
    g = ops_gear.card_graph(LS.BEAM_ROUND)
    assert ops_gear.ROUND_CARDS[LS.BEAM_ROUND] == 2 and len(GP.round_parts(g)) == 2
    assert GP.refusal(g) == ""
    kind, node = ops_gear.card_picture(LS.BEAM_ROUND)
    assert kind == "spreader" and node.get("ref") == "builtin:SB-10"


def test_a_set_under_sb10_is_picked_put_on_drawn_and_taken_off(tmp_path, model, pushes):
    sc, ld, beam, g = _beam(tmp_path, model)
    _b, GN, GW, _BL, LWB, _l = _m()
    assert set(GW.wraps_taken(ld)) == set(GP.round_parts(g)) and len(pushes) == 2
    put = GW.put_on(bpy.context, ld)
    TIMES["put on under SB-10 ms"] = GW.W["put_ms"]
    assert isinstance(put, GW.WrapPut) and not put.blocked, put.words
    assert len(put.objects) == 2 and len(LWB.drawn(ld)) == 2
    names = sorted(o.name.removeprefix(f"FR gear {ld.name} ") for o in put.spreader)
    assert names == ["Link", "Spreader", "Top leg 1", "Top leg 2"] and LWB.drawn_spreader(ld) == put.spreader
    assert 0.0 <= put.tilt < 1.0 and put.rating.rating > 0
    # 0.85 t of 10 t: nothing to say of its WLL – but the slings it hangs by are no items of the set: the plan's top-leg row
    # says "not checked", and so does the window (task 0833a)
    said = [x for x in GW.put_words(ld) if "spreader" in x[0].lower()]
    assert said == [("Not checked: the spreader's own top slings have no WLL", "warn")], GW.put_words(ld)
    assert GW.state_of(ld) == "warn" and GN.STATE["summary_state"] == ""             # no tick
    # the spreader's node shows its use (load + slings of its 10 t), the ends their sling's checks
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    st, use = GN.STATE["res"][sp]
    assert st == "ok" and use == pytest.approx(0.085, abs=0.01)
    assert all(GN.RATED[(GN._ref(ld), e)][0] == "ok" for e in GP.round_parts(g))
    GW.take_off(sc, ld)
    assert LWB.drawn(ld) == [] and LWB.drawn_spreader(ld) == [] and len(ld.rig_objects) == 0
    assert not [o for o in bpy.data.objects if o.name.startswith(f"FR gear {ld.name} ")]


def test_a_sling_off_the_plumb_is_amber_on_its_end(tmp_path, model):
    sc, ld, beam, g = _beam(tmp_path, model, xs=(-1.4, 2.0))
    _b, GN, GW, _BL, _LW, _l = _m()
    put = GW.put_on(bpy.context, ld)
    assert not put.blocked
    a, b = GP.round_parts(g)
    st, words = GN.RATED[(GN._ref(ld), a)][:2]
    assert st == "warn" and words                          # its worst check: amber (the plumb, and how it leans)
    assert [w for w, s in GW.put_words(ld) if s == "warn" and "Sling A hangs" in w
            and "off the plumb from the spreader's padeye" in w]
    assert GW.state_of(ld) == "warn"


def test_a_spreader_over_its_wll_is_red_in_the_words(tmp_path, model):
    from fresing_render.blender import ops_gear
    g = ops_gear.card_graph(LS.BEAM_ROUND)
    sp = next(n for n in g.nodes if n["kind"] == "spreader")
    sp.pop("ref")
    sp.update(wll=0.8, mass=350.0, top=[[-0.6, 0.0, 0.26], [0.6, 0.0, 0.26]],
              bottom=[[-2.0, 0.0, -0.26], [2.0, 0.0, -0.26]], height=0.36, cog=[0.0, 0.0, 0.0])
    sc, ld, beam, g = _beam(tmp_path, model, g)
    _b, GN, GW, _BL, _LW, _l = _m()
    put = GW.put_on(bpy.context, ld)
    w, st = GW.put_words(ld)[0]
    assert st == "bad" and w.startswith("The spreader carries 0.8") and "more than its WLL 0.80 t" in w, w
    assert GW.state_of(ld) == "bad"
    assert GN.STATE["res"][sp["id"]][0] == "bad"
    assert put.spreader                                      # said red, still drawn (as a set below its load is)


def test_ends_half_under_the_spreader_are_refused_in_words(tmp_path, model):
    from fresing_render.blender import ops_gear
    g = ops_gear.card_graph(LS.BEAM_ROUND)
    hook = next(n["id"] for n in g.nodes if n["kind"] == "crane_hook")
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    leg = [n["id"] for n in g.nodes if n["kind"] == "web_sling"][1]
    ml = g.add("master_link", wll=14.0, mass=2.0)
    g.links = [k for k in g.links if k["to"] not in (sp, leg)]
    g._ver += 1
    g.link(hook, ml)
    g.link(ml, sp, 0)
    g.link(ml, leg, 1)
    sc, ld, beam, g = _beam(tmp_path, model, g)
    _b, _GN, GW, _BL, _LW, _l = _m()
    with pytest.raises(ValueError, match="Hang every sling round a part from the spreader, or none of them"):
        GW.put_on(bpy.context, ld)


def test_put_on_needs_every_spot_then_draws_the_sling_and_take_off_removes_it(tmp_path, model, pushes):
    sc, ld, pipe, g = _pipe(tmp_path, model, slings=2)
    _b, _GN, GW, _BL, LWB, _l = _m()
    GW.pick_ray(bpy.context, *_top_ray(pipe, -1.2))
    with pytest.raises(ValueError, match="Pick the spot of sling B on the load first"):
        GW.put_on(bpy.context, ld)
    GW.pick_ray(bpy.context, *_top_ray(pipe, 1.2))
    put = GW.put_on(bpy.context, ld)
    assert isinstance(put, GW.WrapPut) and not put.blocked and len(put.objects) == 2
    assert all(o.parent == pipe for o in put.objects) and LWB.drawn(ld) == put.objects
    assert put.rating.rating > 0 and 0.0 <= put.tilt < 5.0
    assert GW.state_of(ld) in ("ok", "warn") and GW.put_words(ld)
    p = GW._put(ld)
    assert p["wraps"] is True and p["objects"] == 2
    # task 0690 (0667 slings #6): Put on gives each end's dot its sling's checks (``gear_nodes.rated`` had no caller)
    assert [k for k in _GN.RATED if k[0] == _GN._ref(ld)], "no end was rated by Put on"
    TIMES["put on ms"] = GW.W["put_ms"]
    GW.take_off(sc, ld)
    assert LWB.drawn(ld) == [] and len(ld.rig_objects) == 0 and GW.PUT not in ld.keys() and len(ld.wraps) == 2
    assert not [o for o in bpy.data.objects if o.name.startswith(LWB.WRAP)]


def test_the_put_on_button_says_its_numbers_for_slings_round_a_part(tmp_path, model):
    sc, ld, pipe, g = _pipe(tmp_path, model, slings=2)
    _b, _GN, GW, _BL, LWB, _l = _m()
    GW.pick_ray(bpy.context, *_top_ray(pipe, -1.2))
    GW.pick_ray(bpy.context, *_top_ray(pipe, 1.2))
    assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}
    assert GW.W["msg"].startswith("On the load: tilt ") and " rating " in GW.W["msg"]
    assert len(LWB.drawn(ld)) == 2


def test_a_red_check_draws_nothing_and_says_why(tmp_path, model, monkeypatch):
    sc, ld, pipe, g = _pipe(tmp_path, model)
    _b, _GN, GW, _BL, LWB, _l = _m()
    GW.pick_ray(bpy.context, *_top_ray(pipe, 0.0))
    real = LWB.put_on

    def blocked(scene, load, hook=None):
        got = real(scene, load, hook)
        LWB.take_off(load)
        got.update(blocked=True, objects=[], words=[("The sling is over its WLL", "bad")] + got["words"])
        return got
    monkeypatch.setattr(LWB, "put_on", blocked)
    put = GW.put_on(bpy.context, ld)
    assert put.blocked and put.objects == [] and LWB.drawn(ld) == []
    assert GW.state_of(ld) == "bad" and GW.put_words(ld)[0][0].startswith("Not put on: a red check")


def test_a_removed_end_loses_its_spot_and_a_new_set_takes_the_spots_off(tmp_path, model):
    sc, ld, pipe, g = _pipe(tmp_path, model, slings=2)
    _b, GN, GW, _BL, _LW, _l = _m()
    GW.pick_ray(bpy.context, *_top_ray(pipe, -1.0))
    GW.pick_ray(bpy.context, *_top_ray(pipe, 1.0))
    a, b = GP.round_parts(g)
    g2 = LS.as_graph(GN.graph(ld))
    g2.remove(b)
    assert GW.unbind_missing(ld, g2) == 1 and set(GW.wraps_taken(ld)) == {a}
    assert GW.clear_points(ld) == 1 and len(ld.wraps) == 0


def test_a_click_on_a_round_part_node_says_what_to_do(tmp_path, model, monkeypatch):
    sc, ld, pipe, g = _pipe(tmp_path, model)
    _b, GN, GW, _BL, _LW, _l = _m()
    monkeypatch.setattr(GN, "load_of", lambda tree=None: ld)          # (the canvas shows this load)
    a = GP.round_parts(g)[0]
    GW._on_click(a)
    assert GW.W["lit"] == a and GW.W["msg"] == "Sling A: now click the part it goes round, on the load (on the right)"
    GW.pick_ray(bpy.context, *_top_ray(pipe, 0.0))
    GW._on_click(a)
    assert GW.W["msg"].startswith("Sling A: its spot is lit on the load")


def test_a_set_of_lift_points_still_picks_holes(tmp_path, model):
    """A set without round parts goes the 0546 way (holes): a click on the pipe's outside is no hole."""
    sc = _scene(tmp_path, model)
    _b, _GN, GW, _BL, _LW, _l = _m()
    ld, pipe = _load(sc, LS.template("2 legs"))
    assert GW.pick_ray(bpy.context, *_top_ray(pipe, 0.0)) == (0, GP.NOT_HOLE) and len(ld.wraps) == 0


def test_the_direction_from_the_faces_near_the_spot_is_the_cores_own(tmp_path, model):
    """``axis_near`` (the triangles near the spot only, reach by reach) gives what 0602's ``axis_at`` gives on the whole
    part – on the box beam (flat faces: no CAD round face gives a direction) and on the pipe."""
    from fresing_render.core import lifting_wrap as LWC
    sc = _scene(tmp_path, model)
    _b, _GN, GW, _BL, LWB, _l = _m()
    for name, xs in (("BOX BEAM", (-1.5, 0.0, 2.2)), ("PIPE", (-2.5, 0.3))):
        ob = _named(sc, name)[0]
        V, T = LWB.mesh_world(ob)
        for x in xs:
            o, d = _top_ray(ob, x)
            hit, loc, *_r = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), o, d)
            assert hit
            full, _how = LWC.axis_at(V, T, np.array(loc))
            mine = GW.axis_near(ob, np.array(loc))
            assert abs(float(np.dot(full, mine))) > 1 - 1e-9, (name, x, full, mine)


def test_zz_times():
    print("\n0604c times:", {k: round(v, 2) for k, v in TIMES.items()})


def test_the_put_on_sentence_follows_the_units(tmp_path, model):
    """Task 0690 (0667 slings #5): "rating … t" was hard in Imperial."""
    from fresing_render.core import units
    sc, ld, pipe, g = _pipe(tmp_path, model, slings=2)
    _b, _GN, GW, _BL, LWB, _l = _m()
    GW.pick_ray(bpy.context, *_top_ray(pipe, -1.2))
    GW.pick_ray(bpy.context, *_top_ray(pipe, 1.2))
    old = units.current()
    units.set_current(units.IMPERIAL_CHOICE)
    try:
        assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}
        import re
        assert re.search(r"rating [\d\u00a0,.]+ lb", GW.W["msg"]) and not re.search(r"\d t\b", GW.W["msg"]), GW.W["msg"]
    finally:
        units.set_current(old)
