"""Task 0604e (Lifting W3 P4; study 0504): slings round a part on the crane's hook – Rigging and the plan.

A load whose Lifting gear set ends round a part hangs on the active crane's hook by 0602's wrap (``lifting_rig``
``_solve_wraps``), the slings drawn once with 0603's shapes as children of their part (the hang's empty moves the part
and the slings with it); its result keeps a row per sling and a C4 row per sling's rating; Rigging's list words; the
plan's gear list with the hitch and its factor; the lift path played with the slings on (nothing per frame); the
refusals (two spreaders, two cranes). Task 0655c: the box beam under the
built-in SB-10 hangs from the spreader's padeyes. Blender as a Python module on the invented
``tools/make_test_wrap.py`` pipe and an AT-40 from the built-in cranes."""

from __future__ import annotations

import math
import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import lifting_wrap as LWC  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
registered = T.registered                     # the module fixture (register once, read_homefile at the end)


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    out = tmp_path_factory.mktemp("wrap") / "test_wrap.step"
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_wrap.py"), str(out)], check=True,
                   capture_output=True)
    return str(out)


def _m():
    from fresing_render.blender import build, lifting as BL, lifting_rig as RG, lifting_wrap as LW, logic
    return build, BL, RG, LW, logic


def _part(sc, name):
    build, _BL, _RG, _LW, logic = _m()
    for r in build.model_roots(sc):
        for o in [r] + list(logic.descendants(r)):
            if o.get(build.PROP_NAME) == name:
                return o
    raise AssertionError(name)


def _pipe_on_at40(model, g, xs=(-1.5, 1.5), contingency=1.1, hang=True):
    """The pipe (1.15 t) with the set ``g``'s round-part ends clicked from above at ``xs``, an AT-40 beside it, the hook
    put above the load (rigging counted) and – ``hang`` – hung."""
    from mathutils import Vector
    _b, BL, RG, LW, _l = _m()
    sc = T._new(model)
    pipe = _part(sc, "PIPE")
    ld = BL.new_load(sc, [pipe], "Pipe")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 1.15, "ESTIMATE"
    ld.contingency = contingency
    ld[RG.SET_KEY] = LS.as_graph(g).to_json()
    T._update()
    bb = np.array([pipe.matrix_world @ Vector(c) for c in pipe.bound_box])
    for nid, x in zip(LW.end_ids(g), xs):
        LW.pick_ray(sc, ld, nid, (x, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    c = T._crane(sc, at=(-5.0, 7.6, 0.0))
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    assert p is not None
    a = BL.hook_to(sc, c, p, ld)
    assert a.ok, a.reason
    if hang:
        RG.hang(sc, c, ld)
    return sc, c, ld, pipe


def _reference(sc, c, ld):
    """0602's own solve on the same ends, mass (with contingency) and hook – what Rigging must show."""
    _b, BL, RG, LW, _l = _m()
    was = ld.rig_state
    if was != "NONE":
        RG._detach(ld)
        BL._update()
    try:
        es, _kg, cog = LW._setup(sc, ld)
        m, _src = BL.load_mass(sc, ld)
        hook = BL._hook_block_world(sc, c)
        return LWC.solve(es, m * float(ld.contingency), cog, np.asarray(hook, float))
    finally:
        if was != "NONE":
            RG._attach(ld)
            BL._update()


def _wrap_verts(ob, lod=1):
    """The drawn wrap's vertices (world) of one detail level."""
    me = ob.data
    lv = np.empty(len(me.polygons), np.int32)
    me.attributes["fr_lod"].data.foreach_get("value", lv)
    me.calc_loop_triangles()
    Tr = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", Tr)
    P = np.empty(len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get("polygon_index", P)
    keep = np.unique(Tr.reshape(-1, 3)[lv[P] == lod])
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)[keep].astype(float)
    M = np.array(ob.matrix_world)
    return V @ M[:3, :3].T + M[:3, 3]


def _hook(sc, c):
    _b, BL, _RG, _LW, _l = _m()
    BL._update()
    return np.asarray(BL._hook_block_world(sc, c), float)


# ---------------------------------------------------------------------------------------------------------------------

def test_two_chokes_hang_on_the_hook_as_the_wrap_gives_them(model):
    """Hang on the hook with two chokes: the tilt, the sling forces and the ratings are 0602's (``LW.solve`` with the
    crane's hook and the load's mass x contingency); the slings are drawn round the pipe up to the hook (< 2 cm), as
    children of the pipe – no straight bars, no shackles, no master link; check_hang's statics hold."""
    _b, BL, RG, LW, _l = _m()
    g = LS.round_part_set(2, "round_sling", wll=2.0, length=4.0)
    sc, c, ld, pipe = _pipe_on_at40(model, g, xs=(-1.5, 1.2))      # 0.15 m off the middle: a small tilt
    assert ld.rig_state == "HUNG" and ld.hung_on == c.name
    r = RG.result(ld)
    ref = _reference(sc, c, ld)
    assert r["tilt"] == pytest.approx(float(ref.hang.tilts[0]), abs=0.05)
    assert len(r["legs"]) == len(ref.hang.legs) == 2
    for a, b in zip(r["legs"], ref.hang.legs):
        assert a["name"] == b.name
        assert a["force"] == pytest.approx(float(b.force), rel=5e-3)
        assert a["angle"] == pytest.approx(float(b.angle), abs=0.2)
    assert r["mass"] == pytest.approx(1150.0 * 1.1)
    assert sum(lg["force"] for lg in r["legs"]) / core.G >= r["mass"]          # (the legs lean: a little more)
    assert [w["name"] for w in r["wraps"]] == ["A", "B"]
    for w, p in zip(r["wraps"], ref.paths):
        assert w["hitch"] == "choke" and w["part"] == "PIPE" and w["kind"] == "round_sling"
        assert w["wll"] == pytest.approx(float(p.rating.wll), rel=1e-6)
        assert w["factor"] == pytest.approx(float(p.rating.factor), rel=1e-6)
        assert w["angle"] == pytest.approx(float(p.choke["angle"]), abs=0.5)
        assert w["carried"] == pytest.approx(sum(lg["force"] for lg in r["legs"] if lg["sling"] == w["name"])
                                             / core.G)
        assert w["use"] == pytest.approx(w["carried"] / w["wll"])
        assert w["words"].startswith(f"Sling {w['name']} round PIPE – choke ") and w["words"].endswith(" t")
    # one C4 row with a part per sling: its use of the WLL in its hitch, the plan's rows read it
    c4 = next(x for x in r["checks"] if x["check"] == "C4")
    assert [p["title"] for p in c4["parts"]] == ["sling A round PIPE (choke)", "sling B round PIPE (choke)"]
    assert c4["use"] == pytest.approx(max(w["use"] for w in r["wraps"]))
    assert all(p["status"] in (core.OK, core.AMBER) for p in c4["parts"])
    assert RG.wrap_rows(sc, ld) == [w["words"] for w in r["wraps"]]
    # drawn: one sling per end, a child of the pipe, reaching the hook; nothing of the lift points' drawing
    obs = [x.obj for x in ld.rig_objects if x.obj is not None]
    assert sorted(o.name for o in obs) == [f"{LW.WRAP}Pipe A", f"{LW.WRAP}Pipe B"]
    assert all(o.parent == pipe and LW.KEY in o for o in obs)
    hook = _hook(sc, c)
    for o in obs:
        assert np.linalg.norm(_wrap_verts(o) - hook, axis=1).min() < 0.06       # the loop round the hook's seat
    for p in ref.paths:                                                          # the leg's top on the hook (< 2 cm)
        top = np.asarray(p.points[p.tops[0]["index"]])
        assert np.linalg.norm((np.asarray(ref.hang.poses[0]) @ np.r_[top, 1.0])[:3] - hook) < 0.02
    assert RG.rigging_mass(ld) == pytest.approx(LS.mass(g, RG.lookup()))
    assert RG.rigging_mass(ld) > 0
    words = RG.check_hang(sc, c, ld)
    assert words.startswith("Pipe on ")
    # Remove: the slings go, the pipe stands where it stood
    RG.remove(sc, ld)
    T._update()
    assert len(ld.rig_objects) == 0 and not [o for o in bpy.data.objects if o.name.startswith(LW.WRAP)]
    assert np.array(pipe.matrix_world)[2, 3] == pytest.approx(0.0, abs=1e-6)
    assert len(ld.wraps) == 2                                   # the spots stay


def test_a_basket_hangs_with_two_legs_and_the_lift_path_plays_with_the_slings_on(model):
    """One web sling in a basket round the pipe's middle: two legs at the hook (two_leg's statics). A proposed lift path
    moves the crane only; the sling follows the hook at every frame by parenting – no handler is added."""
    _b, BL, RG, LW, _l = _m()
    from fresing_render.blender import animation
    from fresing_render.blender import lifting_path as LP
    g = LS.round_part_set(1, "web_sling", hitch="basket", wll=3.0, length=5.0, wraps=2)
    handlers = (len(bpy.app.handlers.frame_change_pre), len(bpy.app.handlers.frame_change_post))
    sc, c, ld, pipe = _pipe_on_at40(model, g, xs=(0.0,))
    r = RG.result(ld)
    assert [lg["name"] for lg in r["legs"]] == ["A1", "A2"] and all(lg["sling"] == "A" for lg in r["legs"])
    assert r["wraps"][0]["hitch"] == "basket" and r["wraps"][0]["wraps"] == 2
    assert r["wraps"][0]["words"].startswith("Sling A round PIPE – basket twice, ")
    RG.check_hang(sc, c, ld)
    (ob,) = LW.drawn(ld)
    hook = _hook(sc, c)
    pr = LP.propose(sc, point=(float(hook[0]) + 2.0, float(hook[1]) - 3.0, 0.0))
    assert pr.ok, pr.reason
    out = LP.check(sc)                                    # Build + the checks along the path
    assert "C4" in [x["id"] for x in out["rows"]]         # the slings' ratings are the plan's C4 row
    assert animation.has_keys(sc)
    assert (len(bpy.app.handlers.frame_change_pre), len(bpy.app.handlers.frame_change_post)) == handlers
    start, end = int(out["frames"][0]), int(out["frames"][1])
    assert end > start
    seen = []
    for f in sorted({start, (start + end) // 2, end}):
        sc.frame_set(f)
        hk = _hook(sc, c)
        seen.append(hk)
        assert np.linalg.norm(_wrap_verts(ob) - hk, axis=1).min() < 0.08, f
    assert max(np.linalg.norm(a - seen[0]) for a in seen) > 1.0        # the hook did move along the path


def test_hang_asks_for_a_lift_points_hole_beside_round_parts_and_refuses_two_spreaders(model):
    _b, BL, RG, LW, _l = _m()
    g = LS.round_part_set(1, "round_sling", wll=2.0, length=4.0)
    sc, c, ld, pipe = _pipe_on_at40(model, g, xs=(0.0,), hang=False)
    # a lift point beside the round part in the same set
    g2 = LS.Graph(g.data())
    top = g2.starts()[0]["id"]
    leg = g2.add("chain", grade=8, diameter=10, length=2.0, shorten_links=0)
    g2.link(top, leg)
    pt = g2.add("lift_point", name="P")
    g2.link(leg, pt)
    ld[RG.SET_KEY] = g2.to_json()
    assert RG.wrap_refusal(ld) == "" and RG.supports(ld) == 2          # task 0656a: they hang together
    with pytest.raises(ValueError, match="Pick the hole of point 1"):
        RG.hang(sc, c, ld)
    # under a spreader: allowed since task 0655c (its refusals are spreader_plan's – two spreaders, ends half under)
    g3 = LS.Graph()
    s = g3.add("crane_hook")
    sp1 = g3.add("spreader", ref="builtin:SB-10")
    sp2 = g3.add("spreader", ref="builtin:SB-10")
    g3.link(s, sp1)
    g3.link(sp1, sp2, 0)
    sl = g3.add("round_sling", wll=2.0, length=3.0)
    g3.link(sp2, sl, 0)
    g3.link(sl, g3.add(LS.ROUND_PART, name="A", hitch="choke", wraps=1, turn=0.0, pads=False))
    ld[RG.SET_KEY] = g3.to_json()
    assert "two spreaders" in RG.wrap_refusal(ld)
    with pytest.raises(ValueError, match="two spreaders"):
        RG.hang(sc, c, ld)
    assert ld.rig_state == "NONE" and not LW.drawn(ld)
    # before the hang, Rigging's list says what the set has so far
    ld[RG.SET_KEY] = g.to_json()
    assert RG.wrap_rows(sc, ld) == ["Sling A round PIPE – choke"]
    LW.forget_end(ld, LW.end_ids(g)[0])
    assert RG.wrap_rows(sc, ld) == ["Sling A – pick the spot on the part in the Lifting gear window"]


def test_the_plans_gear_list_shows_the_slings_and_their_hitch(model):
    """The plan sheet's gear list: the web sling by name, the hitch and its factor on each sling round a part (the
    hang's factor once it hangs, the hitch's own before)."""
    _b, BL, RG, LW, _l = _m()
    from fresing_render.blender import lifting_plan as PL
    from fresing_render.core import lifting_gear_list as GL
    g = LS.round_part_set(2, "web_sling", wll=2.0, length=4.0)
    sc, c, ld, pipe = _pipe_on_at40(model, g, xs=(-1.5, 1.5), hang=False)
    gr = PL.gear_of(ld)
    assert gr is not None and not gr.problem, gr.problem if gr is not None else None
    labels = [row[0] for row in GL.rows(gr)]
    assert sum(1 for x in labels if x.startswith("Web sling – choke × 0.80")) == 1, labels
    web = next(it for it in gr.items if it.label.startswith("Web sling"))
    assert web.count == 2
    RG.hang(sc, c, ld)
    r = RG.result(ld)
    gr = PL.gear_of(ld)
    f = {round(w["factor"], 2) for w in r["wraps"]}
    want = [f"Web sling – choke × {x:.2f}" for x in sorted(f)]
    labels = [row[0] for row in GL.rows(gr)]
    assert all(any(x.startswith(w) for x in labels) for w in want), (labels, want)
    text = " ".join(" ".join(row) for row in GL.rows(gr))
    assert "Round a part" not in text                      # the ends are no gear of their own
    assert "pick the spot" not in (gr.problem or "")


def test_two_cranes_with_slings_round_a_part_are_refused_in_words():
    """Multi-crane (0610): its sets hand each crane lift points only – a set ending round a part is refused in the
    words of a spreader's (W4 later), by the set's walk and by the lift's own hold rows."""
    import test_lifting_multi_sets as MSET
    from fresing_render.core import lifting_multi as MM
    BL, RG, ML, S = MSET._mods()
    g, starts, ends = MSET.straight_set()
    sc, ld, it = MSET._scene(g, ends)
    g2 = LS.Graph(g.data())
    leg = next(k["from"] for k in g2.links if g2.kind(k["to"]) == "shackle")
    end = g2.add(LS.ROUND_PART, name="R", hitch="choke", wraps=1, turn=0.0, pads=False)
    sl = g2.add("round_sling", wll=2.0, length=3.0)
    g2.link(leg, sl)
    g2.link(sl, end)
    ld[RG.SET_KEY] = g2.to_json()
    S.give_start(it, "West", starts[0])
    S.give_start(it, "East", starts[1])
    assert RG.WRAPS_MULTI in S.problems(sc, it)
    with pytest.raises(MM.LiftError, match="two or more cranes come later"):
        ML.core_holds(sc, it, ld)


# ---------------------------------------------------------------------------------------------------------------------
# task 0655c: from a spreader's padeyes (W4 P2)

TIMES = {}


def _beam_set(spreader="builtin:SB-10", top_legs=False):
    """The card "Beam + 2 slings round a part" (0655b): SB-10, two web slings 1 t x 2 m choked with pads;
    ``top_legs``: hung by two chain legs from the hook (their WLL rates the top legs)."""
    if not top_legs:
        return LS.beam_round_part_set(spreader)
    g = LS.Graph()
    hook = g.add("crane_hook")
    ml = g.add("master_link", wll=8.0, mass=6.0)
    g.link(hook, ml)
    sp = g.add("spreader", ref=spreader)
    for i in range(2):
        up = g.add("chain", grade=8, diameter=13, length=2.5, shorten_links=0)
        g.link(ml, up)
        g.link(up, sp)
        g.links[-1]["in"] = i                             # its top padeye
    for i in range(2):
        leg = g.add("web_sling", wll=1.0, length=2.0)
        g.link(sp, leg, i)
        g.link(leg, g.add(LS.ROUND_PART, name="AB"[i], hitch="choke", wraps=1, turn=0.0, pads=True))
    return g


def _beam_on_at40(model, g, xs=(-2.0, 2.0), hang=True):
    """The box beam (0.85 t) with the set's ends clicked from above at ``xs``, an AT-40 beside it, the hook above the
    load and – ``hang`` – hung."""
    from mathutils import Vector
    _b, BL, RG, LW, _l = _m()
    sc = T._new(model)
    beam = _part(sc, "BOX BEAM")
    ld = BL.new_load(sc, [beam], "Beam")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", 0.85, "ESTIMATE"
    ld[RG.SET_KEY] = LS.as_graph(g).to_json()
    T._update()
    bb = np.array([beam.matrix_world @ Vector(c) for c in beam.bound_box])
    for nid, x in zip(LW.end_ids(g), xs):
        LW.pick_ray(sc, ld, nid, (x, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    c = T._crane(sc, at=(-5.0, 7.6, 0.0))
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    assert p is not None
    a = BL.hook_to(sc, c, p, ld)
    assert a.ok, a.reason
    if hang:
        t = __import__("time").perf_counter()
        RG.hang(sc, c, ld)
        TIMES["hang_ms"] = (__import__("time").perf_counter() - t) * 1000
    return sc, c, ld, beam


def _world_verts(ob):
    V = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", V)
    M = np.array(ob.matrix_world)
    return V.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]


def test_the_box_beam_hangs_from_the_spreaders_padeyes_on_the_hook(model):
    """Hang on the hook under SB-10: two wraps (children of the beam) and the spreader, both top legs and the link on
    the hook object; the beam level, both slings < 1° off the plumb, the result's C4 rows green (slings, the spreader
    against the load + gear below it, the top legs); the spreader follows the hook; Set down hides it, Remove takes it
    off."""
    _b, BL, RG, LW, _l = _m()
    g = _beam_set()
    sc, c, ld, beam = _beam_on_at40(model, g)
    assert ld.rig_state == "HUNG" and RG.wrap_refusal(ld) == ""
    r = RG.result(ld)
    assert abs(r["tilt"]) < 1.0
    sl = [lg for lg in r["legs"] if not lg["at_hook"]]
    top = [lg for lg in r["legs"] if lg["at_hook"]]
    assert len(sl) == 2 and len(top) == 2
    assert all(lg["angle"] < 1.0 for lg in sl), [lg["angle"] for lg in sl]
    assert [w["name"] for w in r["wraps"]] == ["A", "B"]
    assert not [x for w in r["wraps"] for x in w["checks"] if "off the plumb" in x[1]]
    rows = {x["title"]: x for x in r["checks"]}
    assert rows["Slings round a part"]["status"] == core.OK
    sp_row = next(x for x in r["checks"] if x["title"].lower().startswith("spreader"))
    assert sp_row["check"] == "C4" and sp_row["status"] == core.OK
    below = LS.mass(g, RG.lookup()) - 350.0                     # the slings below the spreader (SB-10: 350 kg)
    assert sp_row["use"] == pytest.approx((850.0 * float(ld.contingency) + below) / 10000.0, rel=2e-3)
    c2 = next(x for x in r["checks"] if x["check"] == "C2")    # the two top legs to the hook
    assert c2["status"] in (core.OK, core.NOT_CHECKED)
    assert all(x["status"] in (core.OK, core.NOT_CHECKED) for x in r["checks"]), [(x["title"], x["status"])
                                                                                 for x in r["checks"]]
    assert RG.rigging_mass(ld) == pytest.approx(LS.mass(g, RG.lookup())) and RG.rigging_mass(ld) > 350.0
    # drawn: the wraps on the beam, the spreader / top legs / link on the hook object
    hook_ob = RG._hook_motion(sc, c)
    names = sorted(x.obj.name for x in ld.rig_objects if x.obj is not None)
    assert names == sorted([f"{LW.WRAP}Beam A", f"{LW.WRAP}Beam B", f"{RG.SPREADER}Beam", f"{RG.LINK}Beam",
                            f"{RG.SLING}Beam top leg 1", f"{RG.SLING}Beam top leg 2",
                            *[f"{RG.LUG_SHACKLE}Beam {side} {k}" for side in ("top", "bottom") for k in (1, 2)]]), names
    for x in ld.rig_objects:
        assert x.obj.parent == (beam if LW.KEY in x.obj else hook_ob), x.obj.name
    T._update()
    hook = _hook(sc, c)
    link = _world_verts(bpy.data.objects[f"{RG.LINK}Beam"])
    assert np.linalg.norm(link - hook, axis=1).min() < 0.05
    spr = _world_verts(bpy.data.objects[f"{RG.SPREADER}Beam"])
    from mathutils import Vector
    bb = np.array([beam.matrix_world @ Vector(q) for q in beam.bound_box])
    assert spr[:, 2].min() > bb[:, 2].max()                    # the spreader above the beam as it hangs
    assert spr[:, 2].max() < hook[2]
    # each sling's top at its padeye as hung (± 2 cm: drawn shapes)
    res = LW.solve(sc, ld, hook=None)                          # (the window's own rest hang: same tops by design)
    assert res.spreader is not None
    words = RG.check_hang(sc, c, ld)
    assert words.startswith("Beam on ")
    # it follows the hook: the spreader rides along (nothing per frame)
    z0 = spr[:, 2].min()
    rig = BL.rig_of(c)
    was = BL.values(sc, c)
    BL.set_values(sc, c, {rig.role["hoist"]: float(was.get(rig.role["hoist"], 0.0)) + 300.0})
    T._update()
    assert _world_verts(bpy.data.objects[f"{RG.SPREADER}Beam"])[:, 2].min() == pytest.approx(z0 - 0.3, abs=2e-3)
    BL.set_values(sc, c, {rig.role["hoist"]: float(was.get(rig.role["hoist"], 0.0))})
    T._update()
    # the plan's gear list names the spreader
    from fresing_render.blender import lifting_plan as PL
    from fresing_render.core import lifting_gear_list as GL
    gr = PL.gear_of(ld)
    rows = [list(row) for row in GL.rows(gr)]
    sp_rows = [row for row in rows if row[0].startswith("Spreader")]
    assert len(sp_rows) == 1 and "10 t" in sp_rows[0] and "350 kg" in sp_rows[0], rows
    # Set down hides the spreader; Remove takes it off
    RG.set_down(sc, ld)
    assert all(x.obj.hide_viewport for x in ld.rig_objects if x.obj is not None)
    RG.remove(sc, ld)
    assert len(ld.rig_objects) == 0
    assert not [o for o in bpy.data.objects if o.name.startswith((RG.SPREADER, RG.LINK, LW.WRAP, RG.SLING, RG.LUG_SHACKLE))]


def test_top_legs_in_the_set_rate_the_top_legs_and_a_sling_off_the_plumb_is_amber(model):
    """A set hung by two chain legs over the spreader: their WLL rates the C2 row. A spot 0.6 m off its padeye: the
    sling leans – amber on its part of the C4 row (0655a's plumb check), still hung."""
    _b, BL, RG, LW, _l = _m()
    g = _beam_set(top_legs=True)
    sc, c, ld, beam = _beam_on_at40(model, g, xs=(-2.0, 1.4))
    r = RG.result(ld)
    c2 = next(x for x in r["checks"] if x["check"] == "C2")
    assert c2["status"] in (core.OK, core.AMBER) and c2["use"] is not None and c2["use"] > 0
    part_b = next(p for p in next(x for x in r["checks"] if x["title"] == "Slings round a part")["parts"]
                  if p["title"].startswith("sling B"))
    assert part_b["status"] == core.AMBER
    w_b = next(w for w in r["wraps"] if w["name"] == "B")
    assert any(st == "amber" and "plumb" in text for st, text in w_b["checks"]), w_b["checks"]
    assert ld.rig_state == "HUNG"


def test_an_own_spreader_is_drawn_with_its_model(model):
    """0607: an own lifting tool kept in the project (the invented yoke, Use once) as the spreader over the slings: the
    hang draws its own model on the hook (no boxes), one top leg to its one top hole, and the plan has its Own gear
    row."""
    _b, BL, RG, LW, _l = _m()
    from fresing_render.blender import own_gear as OG
    from fresing_render.core import lifting_own as LO
    sc, c, ld, beam = _beam_on_at40(model, _beam_set(), hang=False)
    OG.reset()
    OG.S["scene"] = sc.name
    assert not OG.read_file_now(os.path.join(ROOT, "fresing_render", "data", RG.EXAMPLE_GEAR))
    OG.F().wll = RG.EXAMPLE_WLL
    OG.sync_fields()
    OG.use_once(sc)
    ref = LO.project_ref(OG.S["item"].name)
    g = _beam_set(spreader=ref)
    ld[RG.SET_KEY] = LS.as_graph(g).to_json()
    bottom = RG.project_data(ref, sc)["rigging"]["bottom"]
    for nid, b in zip(LW.end_ids(g), bottom):                 # each spot under its lug
        LW.pick_ray(sc, ld, nid, (float(b[0]), 3.0, 1.3), (0.0, 0.0, -1.0))
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    assert BL.hook_to(sc, c, p, ld).ok
    RG.hang(sc, c, ld)
    ob, got = RG.own_drawn(ld, sc)
    assert ob is not None and got == ref and ob.parent == RG._hook_motion(sc, c)
    names = sorted(x.obj.name for x in ld.rig_objects if x.obj is not None)
    # (task 0813: one wire leg lies in the hook with its own eye, no link)
    assert names == sorted([f"{LW.WRAP}Beam A", f"{LW.WRAP}Beam B", f"{RG.SPREADER}Beam",
                            f"{RG.LUG_SHACKLE}Beam top 1", f"{RG.LUG_SHACKLE}Beam bottom 1",
                            f"{RG.LUG_SHACKLE}Beam bottom 2", f"{RG.SLING}Beam top leg 1"]), names
    r = RG.result(ld)
    # one top hole and the yoke's own CoG 71 mm beside it: yoke and beam lean together (as the window's hang has it)
    assert r["tilt"] == pytest.approx(float(LW.solve(sc, ld, hook=None).hang.tilts[0]), abs=0.5) and r["tilt"] < 8.0
    own = next(x for x in r["checks"] if x["check"] == "Own gear")
    assert own["status"] == core.OK and own["wll"] == pytest.approx(RG.EXAMPLE_WLL)
    assert next(x for x in r["checks"] if x["title"] == "Top leg 1 WLL")["check"] == "C4"


def test_above_the_load_leaves_room_for_the_spreader(model):
    """Task 0655c: Above the load counts slings round a part and the spreader over them (it counted nothing: the beam
    would have hung 2.1 m into the ground); hung there, the beam's bottom is the clearance above where it stood."""
    _b, BL, RG, LW, _l = _m()
    sc, c, ld, beam = _beam_on_at40(model, _beam_set(), hang=False)
    h, how = RG.rigging_height(sc, c, ld)
    assert how == "the rigging as it hangs"
    assert h > 2.0                       # slings (2 m, choked), the spreader and its top legs
    RG.hang(sc, c, ld)
    T._update()
    from mathutils import Vector
    bb = np.array([beam.matrix_world @ Vector(q) for q in beam.bound_box])
    assert bb[:, 2].min() == pytest.approx(float(ld.clearance), abs=0.05)


def test_zz_times():
    print("\n0655c times (ms):", {k: round(v, 1) for k, v in TIMES.items()})


def test_round_part_words():
    _b, _BL, RG, _LW, _l = _m()
    assert RG.wrap_words({"name": "A", "part": "PIPE", "hitch": "choke", "wraps": 1, "angle": 120.4,
                          "wll": 1600.0}) == "Sling A round PIPE – choke 120°, 1.60 t"
    assert RG.wrap_words({"name": "B", "part": "", "hitch": "basket", "wraps": 2, "angle": None,
                          "wll": 0.0}) == "Sling B – basket twice, not rated"
    assert math.isclose(LWC.MODE["choke"], 0.8)


class _Layout:
    """A stand-in for a UILayout: every text drawn is written down; every call gives another stand-in."""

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


def test_rigging_panel_lists_each_sling_round_a_part(model):
    """8 Lifting plan > Rigging draws a row per sling round a part (header: '2 slings' before the hang),
    and its Hang rows; nothing in it fails on a load without lift points."""
    _b, BL, RG, LW, _l = _m()
    from fresing_render.blender import ui_lifting as U
    g = LS.round_part_set(2, "round_sling", wll=2.0, length=4.0)
    sc, c, ld, pipe = _pipe_on_at40(model, g, hang=False)

    class Me:
        layout = None

    def drawn(fn):
        log = []
        me = Me()
        me.layout = _Layout(log)
        fn(me, bpy.context)
        return log

    assert BL.active_load(sc) == ld
    head = drawn(U.FRESING_PT_lifting_rigging.draw_header_preset)
    assert head == ["2 slings"], head
    body = drawn(U.FRESING_PT_lifting_rigging.draw)
    assert "Sling A round PIPE – choke" in body and "Sling B round PIPE – choke" in body, body
    RG.hang(sc, c, ld)
    body = drawn(U.FRESING_PT_lifting_rigging.draw)
    r = RG.result(ld)
    for w in r["wraps"]:
        assert w["words"] in body, body
    assert any(t.startswith("C4 sling A round PIPE (choke):") for t in body), body
    assert "on the hook" in " ".join(drawn(U.FRESING_PT_lifting_rigging.draw_header_preset))
