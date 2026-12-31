"""Task 0613c: the cranes' reeved hoist rope on the web 3D page.

The page holds the rope's line as points in the coordinates of a few of the crane's parts and joins them again
wherever those parts are (``core/web3d_rope.py``, fr_page.js ``setupRopes``). Compared with the rope as Blender works
it out (its hooks and tangents, before the tube is swept): 0610's tandem beam (two AT-100s, one slider) at six places of
the slider, and one AT-40 with a built animation – a Film – and lead motions of its own; in Python and in Chromium."""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lead_motions as lm  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402
from fresing_render.core import web3d_rope as rope  # noqa: E402

registered = A.registered
ROPE_M = 1e-3                    # the rope within 1 mm of Blender's
BYTES = 7000                     # a crane's rope in the page (14 falls since task 0833e)
PLACES = [10.0, 25.0, 30.0, 50.0, 75.0, 100.0]


def blender_rope(ob) -> np.ndarray:
    """The rope's line in the world as Blender works it out: the evaluated object with only the tube off."""
    tubes = [m for m in ob.modifiers if m.type == "NODES"][-1:]
    for m in tubes:
        m.show_viewport = False
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    M = np.array(ev.matrix_world)
    co = np.array([v.co for v in me.vertices], np.float64) @ M[:3, :3].T + M[:3, 3]
    ev.to_mesh_clear()
    for m in tubes:
        m.show_viewport = True
    return co


def _export(sc, folder, name, **kw):
    from fresing_render.blender import web3d
    job = web3d.Job(sc, os.path.join(str(folder), name), size=256, light="LIVE", **kw)
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    st = env.page_settings(open(out["html"], encoding="utf-8").read())
    return {"sc": sc, "job": job, "out": out, "doc": doc, "binary": binary, "st": st}


def _ropes(sc):
    from fresing_render.blender import web3d_rope
    return web3d_rope.ropes(sc)


def _worst(got: list, want: list) -> float:
    assert len(got) == len(want)
    return max(float(np.linalg.norm(g - w, axis=1).max()) for g, w in zip(got, want))


def _browser(html):
    from test_web_player import NODE, _browser_works
    if not NODE or not _browser_works(os.path.dirname(html)):
        pytest.skip("no browser (GitHub's Linux runners)")


LINES = ("frPage.tubeLines().filter(t => t.node.name === 'Hoist rope').map(t => ({n: t.count, r: t.r, shown: t.shown, "
         "p: Array.from(t.cp).slice(0, 3 * t.count).map(v => +v.toFixed(5))}))")     # (the probe's answer: 64 KB at most)


def _draw(action):
    """Wait for the requested frame even on a slow software renderer."""
    return {"eval": "new Promise(resolve => {const frame = frPage.frames; " + action + "; "
                    "function check(){if (frPage.frames > frame) resolve(0); else requestAnimationFrame(check)} check()})"}


def _page_lines(o) -> list:
    return [np.array(x["p"], np.float64).reshape(-1, 3) for x in o]


# ---------------------------------------------------------------------------------------------------------------------
# the numbers, without a crane

def test_the_entry_gives_the_points_back_where_the_parts_go():
    rng = np.random.default_rng(3)

    def place(scale=1.0):
        q, _r = np.linalg.qr(rng.normal(size=(3, 3)))
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = q * np.sign(np.linalg.det(q)) * scale, rng.uniform(-30, 30, 3)
        return m
    rest = np.array([place(), place(0.001), place(25.4)])       # a part in m, one drawn in mm, one scaled up
    world = rng.uniform(-20, 20, (40, 3))
    group = np.repeat([0, 1, 2, 1], 10)
    e = rope.entry(world, group, [7, 9, 4], rest, 0.011, 8, (0.5, 0.6, 0.7), 1.0, 0.4)
    assert e["runs"] == [[0, 10], [1, 10], [2, 10], [1, 10]] and e["nodes"] == [7, 9, 4] and len(e["p"]) == 120
    assert np.abs(rope.points(e, rest) - world).max() < 2e-5
    moved = [place() for _ in range(3)]
    want = np.array([(moved[g] @ np.r_[w, 1.0])[:3] for w, g in zip(world, group)])
    assert np.abs(rope.points(e, [moved[k] @ rest[k] for k in range(3)]) - want).max() < 2e-5
    json.dumps(e, allow_nan=False)


# ---------------------------------------------------------------------------------------------------------------------
# two cranes on one slider

@pytest.fixture(scope="module")
def beam(tmp_path_factory):
    from fresing_render.blender import lead_motions as LMA, lifting_multi as ML
    sc, _c1, _c2, _ld, it = A._two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    for x in sc.fresing.lead_motions:
        x["position"] = 0.0
    bpy.context.view_layer.update()
    m = _export(sc, tmp_path_factory.mktemp("rope_beam"), "beam.glb", animation=False)
    m["master"] = LMA.find(sc, it.master)
    m["k"] = [x["name"] for x in m["st"]["lead"]["motions"]].index(it.master)
    m["want"] = {}
    for p in PLACES:                                         # Blender's ropes once, for Python and the browser
        m["master"].position = p
        bpy.context.view_layer.update()
        m["want"][p] = [blender_rope(ob) for ob in _ropes(sc)]
    m["master"].position = 0.0
    bpy.context.view_layer.update()
    return m


def test_each_crane_has_its_rope_and_it_is_small(beam):
    got = beam["st"]["ropes"]
    assert len(got) == 4 and beam["job"].result["ropes"] == 2 == beam["job"].result["slings"]     # (0813: the slings)
    assert "ropes_left" not in beam["job"].result
    for e, ob in zip(got, _ropes(beam["sc"])):
        assert len(e["p"]) == 3 * len(ob.data.vertices) == 3 * sum(n for _g, n in e["runs"])
        assert len(json.dumps(e, separators=(",", ":"))) <= BYTES
        assert 0.005 < e["r"] < 0.03 and e["sides"] == 8 and e["metal"] > 0.5
        assert len(set(e["nodes"])) == 6  # drum, two roller carriers, head, block and winding


@pytest.mark.parametrize("p", PLACES)
def test_the_beams_ropes_where_blender_has_them(beam, p):
    got = [rope.points(e, lead.page_places(beam["doc"], beam["binary"], beam["st"]["lead"], e["nodes"], [(beam["k"], p)]))
           for e in beam["st"]["ropes"][:2]]          # (the slings after them: test_web3d_multi_lift.py)
    assert _worst(got, beam["want"][p]) <= ROPE_M


def test_multi_lift_checks_read_the_drawn_ropes(beam):
    """At 25% the hook positions alone missed West's wheel contacts by 187 mm."""
    from fresing_render.blender import lifting_rope
    master = beam["master"]
    start = master.position
    try:
        master.position = 25.0
        bpy.context.view_layer.update()
        for ob, want in zip(_ropes(beam["sc"]), beam["want"][25.0], strict=True):
            np.testing.assert_allclose(lifting_rope.evaluated_line(ob), want, atol=1e-6)
            assert ob.modifiers["FR rope tube"].show_viewport
    finally:
        master.position = start
        bpy.context.view_layer.update()


def test_the_beams_ropes_in_a_browser(beam):
    from test_web_player import probe
    html = beam["out"]["html"]
    _browser(html)
    steps = []
    for p in PLACES:
        steps += [_draw(f"frPage.setMotion({beam['k']}, {p})"), {"eval": LINES}]
    o = probe(html, steps, query="soft=0", size="400x300")
    assert o["ok"], o
    for i, p in enumerate(PLACES):
        assert len(o["out"][2 * i + 1]) == 4                 # the two hoist ropes, then the two slings
        lines = o["out"][2 * i + 1][:2]
        assert all(x["shown"] for x in lines)
        assert _worst(_page_lines(lines), beam["want"][p]) <= ROPE_M, p


# ---------------------------------------------------------------------------------------------------------------------
# one crane: its animation (the Film) and its lead motion

@pytest.fixture(scope="module")
def single(tmp_path_factory):
    from fresing_render.blender import animation, cameras, joints, lead_motions, lifting as BL, tour
    sc = T._new(step=None)
    c = T._crane(sc, "AT-40")
    pre = BL.prefix(c)
    sc.camera = cameras.add_camera(sc, "ISO")
    slew, luff, tele, hoist = (joints.find(sc, pre + n) for n in ("Slew", "Luff", "Telescope", "Hoist"))
    out_m = 0.5 * joints.limits(tele)[1]
    lead_motions.add(sc, "Reach", [lm.Row(slew.name, 0.0, math.radians(70.0), 0, 100),
                                   lm.Row(luff.name, 0.0, math.radians(35.0), 0, 60),
                                   lm.Row(tele.name, 0.0, out_m, 40, 100, "LINEAR"),
                                   lm.Row(hoist.name, 0.0, 12.0, 20, 90, "LINEAR")])
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Crane film", 0.0, "25"
    for name, t0, dur, to, slide in ((slew.name, 0.0, 2.0, math.radians(60.0), False),
                                     (luff.name, 0.5, 2.0, math.radians(30.0), False),
                                     (tele.name, 1.0, 1.5, out_m, True), (hoist.name, 1.0, 2.0, 12.0, True)):
        tour._joint_step(a, name, t0, dur, to, slide=slide)
    cam = a.blocks.add()
    cam.kind, cam.camera_mode, cam.start, cam.duration = "CAMERA", "ORBIT", 0.0, 3.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    animation.bake(sc, a)
    sc.frame_set(sc.frame_start)
    m = _export(sc, tmp_path_factory.mktemp("rope_single"), "single.glb", animation=True)
    m["fps"] = 25.0
    return m


FRAMES = (12, 40, 61, 72)


def test_a_film_frame_where_blender_has_the_rope(single):
    sc, st = single["sc"], single["st"]
    assert st["films"] and len(st["ropes"]) == 1
    e = st["ropes"][0]
    main = next(i for i, x in enumerate(single["doc"]["animations"])
                if i not in {j["clip"] for j in st["lead"]["joints"]})
    want, first = {}, None
    for f in FRAMES:
        sc.frame_set(sc.frame_start + f)
        want[f] = blender_rope(_ropes(sc)[0])
        first = want[f] if first is None else first
        at = lead.clip_places(single["doc"], single["binary"], main, e["nodes"], f / single["fps"])
        still = lead.file_places(single["doc"], e["nodes"])
        at = np.where(np.isnan(at), still, at)
        assert _worst([rope.points(e, at)], [want[f]]) <= ROPE_M, f
    assert np.linalg.norm(want[FRAMES[-1]] - first, axis=1).max() > 1.0                     # it did move
    sc.frame_set(sc.frame_start)
    from test_web_player import probe
    html = single["out"]["html"]
    _browser(html)
    steps = [{"eval": "frPage.setFilm(true), frPage.paused = true, 0"}, {"wait": 900}]
    for f in FRAMES:
        steps += [_draw(f"frPage.setTime({f / single['fps']})"), {"eval": LINES}]
    # Switch from Film to the slider and cross a layer boundary in both directions.
    slider = [80., 66.9, 0.]
    for p in slider:
        steps += [_draw(f"frPage.setMotion(0, {p})"), {"eval": LINES}]
    o = probe(html, steps, query="soft=0", size="400x300")
    assert o["ok"], o
    for i, f in enumerate(FRAMES):
        assert _worst(_page_lines(o["out"][2 * i + 3]), [want[f]]) <= ROPE_M, f
    for i, p in enumerate(slider, len(FRAMES)):
        at = lead.page_places(single["doc"], single["binary"], st["lead"], e["nodes"], [(0, p)])
        assert _worst(_page_lines(o["out"][2 * i + 3]), [rope.points(e, at)]) <= ROPE_M, p


@pytest.mark.parametrize("p", [0.0, 35.0, 66.9, 80.0, 100.0])
def test_the_single_cranes_slider_moves_its_rope(single, p):
    from fresing_render.blender import animation, joints, lead_motions
    sc, st = single["sc"], single["st"]
    e = st["ropes"][0]
    got = rope.points(e, lead.page_places(single["doc"], single["binary"], st["lead"], e["nodes"], [(0, p)]))
    if sc.fresing.anim_baked:
        animation.clear_keys(sc)
    for j in sc.fresing.joints:
        if not j.follows and j.motion is not None:
            joints.set_value(j, 0.0)
    lead_motions.apply(sc, sc.fresing.lead_motions["Reach"], p, refresh=True)
    assert _worst([got], [blender_rope(_ropes(sc)[0])]) <= ROPE_M


def test_a_rope_with_nothing_to_ride_on_is_left_out_and_said(single, tmp_path):
    from fresing_render.blender import lifting_rope
    sc = single["sc"]
    block = [ob for ob in sc.objects if ob.name.startswith(lifting_rope.BLOCK)]
    parts = [ob for ob in sc.objects if ob.type == "MESH" and ob not in _ropes(sc) and not ob.name.startswith("FR drum")]
    hook = block[0].parent
    ride = [ob for ob in parts if ob == block[0] or hook in _above(ob)]
    for ob in ride:
        ob.hide_set(True)
    try:
        m = _export(sc, tmp_path, "hidden.glb", animation=False, lead_motions=False)
        assert "ropes" not in m["st"] and len(m["job"].result["ropes_left"]) == 1
        assert "1 hoist rope not on the page" in m["out"]["text"]
    finally:
        for ob in ride:
            ob.hide_set(False)


def _above(ob) -> list:
    out = []
    while ob.parent is not None:
        ob = ob.parent
        out.append(ob)
    return out
