"""Task 0610 piece C: a multi-crane lift on a Lifting gear set with one start per crane (``lifting_multi_sets``) –
Blender as a Python module.

Two AT-100s face a 12 t beam with two lift points. The beam's set (the gear window's format, built here as its data)
has two crane hooks: each crane's row names its start, the set is walked read-only down to the points, and the core
lift is made from it – straight legs, or a spreader beam both cranes hold (a body of its own with links to the beam).
The set's problems are plain words; the Rigging path (no starts named) stays as it was."""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

registered = T.registered

LEG = 4.5                          # m: a crane's chain leg in the straight set
SHACKLE_INSIDE = 3.9 * 9.8 * math.sqrt(4.75) / 1000.0      # m: a 4.75 t bow shackle, pin to crown (0232's rule)


def _mods():
    from fresing_render.blender import lifting as BL, lifting_multi as ML, lifting_multi_sets as S, \
        lifting_rig as RG
    return BL, RG, ML, S


def _chain(g, length):
    return g.add("chain", grade=8, diameter=16, length=length, shorten_links=0)


def _end(g, above, name):
    sh = g.add("shackle", wll=4.75, style="bow", pin="safety")
    g.link(above, sh)
    p = g.add("lift_point", name=name)
    g.link(sh, p)
    return p


def straight_set():
    """Two crane hooks, each a chain leg + a shackle down to one lift point: (graph, starts, ends)."""
    g = LS.Graph()
    s1 = g.add("crane_hook", name="West hook")
    s2 = g.add("crane_hook", name="East hook")
    ends = []
    for s, nm in ((s1, "A"), (s2, "B")):
        leg = _chain(g, LEG)
        g.link(s, leg)
        ends.append(_end(g, leg, nm))
    return g, (s1, s2), ends


SPREADER = {"wll": 20.0, "mass": 800.0, "top": [[-3.0, 0.0, 0.2], [3.0, 0.0, 0.2]],
            "bottom": [[-4.0, 0.0, -0.2], [4.0, 0.0, -0.2]], "height": 0.4, "cog": [0.0, 0.0, 0.0]}


def spreader_set(turned=False):
    """Two crane hooks, each a chain leg to one top padeye of a spreader beam; under it a chain leg + shackle per bottom
    padeye to the beam's lift points. ``turned``: the beam's padeyes along y (the spreader must turn to fit)."""
    g = LS.Graph()
    s1 = g.add("crane_hook", name="West hook")
    s2 = g.add("crane_hook", name="East hook")
    d = dict(SPREADER)
    if turned:
        d = {**d, "top": [[0.0, -3.0, 0.2], [0.0, 3.0, 0.2]], "bottom": [[0.0, -4.0, -0.2], [0.0, 4.0, -0.2]]}
    sp = g.add("spreader", name="Beam spreader", **d)
    for i, s in enumerate((s1, s2)):
        up = _chain(g, 3.0)
        g.link(s, up)
        g.link(up, sp)
        g.links[-1]["in"] = i
    ends = []
    for i, nm in enumerate("AB"):
        leg = _chain(g, 2.5)
        g.link(sp, leg, i)
        ends.append(_end(g, leg, nm))
    return g, (s1, s2), ends, sp


def _scene(graph, ends, points=((-4.0, 0.0, 1.0), (4.0, 0.0, 1.0)), width=0.6):
    """Two AT-100s (as test_lifting_multi_app), a 12 t beam, its two lift points picked for the set's ends."""
    BL, RG, ML, S = _mods()
    from mathutils import Vector
    sc = T._new(step=None)
    c1 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (-6.0, -10.0, 0.0), 0.0, "West")
    c2 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (6.0, -10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        BL.apply_pose(sc, c, "Set up")
    ld = BL.new_box(sc, (9.0, width, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
    T._update()
    box = ld.box
    for co, nid in zip(points, ends):
        p = RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector(co)))
        p.node = nid
    ld[RG.SET_KEY] = graph.to_json()
    it = ML.add(sc, ld, [c1, c2], "Beam on its set")
    it.cranes[0].limit, it.cranes[0].limit_by = 75.0, "J. Smit"
    it.cranes[1].limit, it.cranes[1].limit_by = 75.0, "J. Smit"
    it.plumb_limit, it.plumb_by = 2.0, "J. Smit"
    return sc, ld, it


# ---------------------------------------------------------------------------------------------------------------------

def test_two_starts_give_each_crane_its_point_and_the_lift_plays():
    BL, RG, ML, S = _mods()
    g, (s1, s2), ends = straight_set()
    sc, ld, it = _scene(g, ends)
    assert not S.uses_set(sc, it)                        # no start named yet: Rigging's hold rows (core_parts None)
    assert S.core_parts(sc, it, ld) is None
    assert [x[0] for x in S.starts(sc, it)] == [s1, s2]
    assert [x[1] for x in S.starts(sc, it)] == ["West hook", "East hook"]
    S.give_start(it, "West", s1)
    S.give_start(it, "East", s2)
    assert S.uses_set(sc, it) and S.problems(sc, it) == []
    # a start belongs to one crane: given to the other, the first loses it
    S.give_start(it, "East", s1)
    assert it.cranes[0].start == "" and it.cranes[1].start == s1
    S.give_start(it, "West", s1)
    S.give_start(it, "East", s2)

    got = S.holds_from_set(sc, it)
    assert sorted(got) == [("A", "West"), ("B", "East")]
    assert sorted((h.point, h.crane) for h in it.holds) == [("A", "West"), ("B", "East")]

    holds, spreaders, links = S.core_parts(sc, it, ld)
    assert spreaders == [] and links == []
    by = {h.name: h for h in holds}
    assert by["A"].crane == "West" and by["B"].crane == "East"
    from fresing_render.blender import gear_lug            # task 0825a: it ends in the hole of the lug on the box
    up = gear_lug.rise(ld, ld.points[0])
    assert up[2] > 0.01 and up[:2] == pytest.approx((0.0, 0.0), abs=1e-6)
    assert by["A"].point == pytest.approx((-4.0, 0.0, 1.0 + up[2]), abs=1e-5)
    assert by["B"].point == pytest.approx((4.0, 0.0, 1.0 + up[2]), abs=1e-5)
    assert by["A"].length == pytest.approx(LEG + SHACKLE_INSIDE, abs=1e-3)      # the leg + the shackle in it
    assert all(h.body == 0 for h in holds)

    lift = ML.core_lift(sc, it, with_motions=False)
    assert isinstance(lift, MM.Lift) and {h.crane for h in lift.holds} == {"West", "East"}
    poses = MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5)
    pr = ML.propose(sc, it, poses)
    assert not pr.problems and pr.rope_deg <= 1.0
    m = lift.moment(50.0)
    assert sum(m.share.values()) + m.resting == pytest.approx(lift.mass, rel=1e-3)

    # with the load on its hang (the slider moved), the points are still read at rest
    from fresing_render.blender import lead_motions as LMA
    LMA.find(sc, it.master).position = 60.0
    bpy.context.view_layer.update()
    moved = np.array(ld.box.matrix_world)[:3, 3]
    assert float(np.linalg.norm(moved)) > 0.5
    again = {h.name: h for h in S.core_parts(sc, it, ld)[0]}
    for k in "AB":
        assert again[k].point == pytest.approx(by[k].point, abs=1e-4)


def test_the_sets_problems_in_words():
    BL, RG, ML, S = _mods()
    g, (s1, s2), ends = straight_set()
    # a third lift point, linked under the West crane's leg as well (two ways into it), and a lone one
    sc, ld, it = _scene(g, ends)
    S.give_start(it, "West", s1)
    words = S.problems(sc, it)
    assert any(w.startswith("East hangs from no start") for w in words), words
    assert any("East hook is given to no crane" in w for w in words), words
    with pytest.raises(MM.LiftError, match="East hangs from no start"):
        S.core_parts(sc, it, ld)

    S.give_start(it, "East", s2)
    g2 = LS.Graph(g.data())
    shackle_b = next(k["from"] for k in g2.links if k["to"] == ends[1])
    shackle_a = next(k["from"] for k in g2.links if k["to"] == ends[0])
    g2.link(shackle_a, ends[1])                       # point B also under West's shackle
    lone = g2.add("lift_point", name="C")
    ld[RG.SET_KEY] = g2.to_json()
    words = S.problems(sc, it)
    assert any(("hangs from West and East at once" in w) or ("hangs from East and West at once" in w)
               for w in words), words
    assert any("hangs from no crane's start" in w for w in words), words
    assert any(w.startswith("Pick the hole of lift point") for w in words), words
    assert shackle_b and lone

    # the same start on two rows (set by hand) and a start that is gone
    ld[RG.SET_KEY] = g.to_json()
    it.cranes[1].start = s1
    assert any("the same start" in w for w in S.problems(sc, it))
    it.cranes[1].start = "n999"
    assert any("no longer in the load's Lifting gear set" in w for w in S.problems(sc, it))
    # a point not picked on the load
    it.cranes[1].start = s2
    ld.points[1].node = ""
    assert any(w.startswith("Pick the hole of lift point") for w in S.problems(sc, it))


def test_a_spreader_both_cranes_hold_is_a_body_with_links():
    BL, RG, ML, S = _mods()
    g, (s1, s2), ends, sp = spreader_set()
    sc, ld, it = _scene(g, ends)
    S.give_start(it, "West", s1)
    S.give_start(it, "East", s2)
    assert S.problems(sc, it) == []
    assert S.holds_from_set(sc, it) == []                 # both points hang from the shared spreader
    holds, spreaders, links = S.core_parts(sc, it, ld)
    assert len(spreaders) == 1 and spreaders[0].mass == pytest.approx(800.0)
    assert sorted(h.crane for h in holds) == ["East", "West"] and all(h.body == 1 for h in holds)
    assert all(h.length == pytest.approx(3.0) for h in holds)
    assert len(links) == 2
    for ln in links:
        assert ln.top[0] == 1 and ln.bottom[0] == 0
        d = float(np.linalg.norm(np.subtract(ln.top[1], ln.bottom[1])))
        assert d == pytest.approx(ln.length, abs=1e-6)     # at rest every leg just tight
        assert ln.length == pytest.approx(2.5 + SHACKLE_INSIDE, abs=1e-3)
    # the spreader's CoG over the beam's, its tops where the cranes' legs hang
    assert spreaders[0].cog[:2] == pytest.approx((0.0, 0.0), abs=1e-6)
    tops = sorted(h.point for h in holds)
    assert tops[0][0] == pytest.approx(-3.0, abs=1e-6) and tops[1][0] == pytest.approx(3.0, abs=1e-6)

    lift = ML.core_lift(sc, it, with_motions=False)
    assert len(lift.bodies) == 2 and lift.mass == pytest.approx(lift.load.mass + 800.0)
    m = lift.moment(0.0, exact=True)                      # the 3-D hang of beam + spreader on two hooks
    assert set(m.share) == {"West", "East"}

    # drawn for the lift: tagged, body 1, where the core has it at rest
    objs = S.draw_spreaders(sc, it)
    assert len(objs) == 1 and len(objs[0]) == 1
    ob = objs[0][0]
    assert ob.parent is None and int(ob[S.BODY]) == 1
    assert ML.body_objects(sc, it)[1] == [ob]
    assert np.array(ob.matrix_world)[:3, 3] == pytest.approx(S.parts(sc, it, ld).rest[0][:3, 3], abs=1e-5)
    S.draw_spreaders(sc, it)                              # drawn again: the old one goes
    assert len([o for o in bpy.data.objects if o.name.startswith(S.SPREADER)]) == 1


def test_a_spreader_turns_to_fit_and_too_short_legs_are_said():
    BL, RG, ML, S = _mods()
    g, (s1, s2), ends, sp = spreader_set(turned=True)
    sc, ld, it = _scene(g, ends)
    S.give_start(it, "West", s1)
    S.give_start(it, "East", s2)
    p = S.parts(sc, it, ld)
    for ln in p.links:                                    # turned a quarter: its bottom padeyes over the points
        assert ln.top[1][:2] == pytest.approx(ln.bottom[1][:2], abs=1e-6)
    g2 = LS.Graph(g.data())
    for n in g2.nodes:
        if n["kind"] == "spreader":
            n["bottom"] = [[0.0, -0.5, -0.2], [0.0, 0.5, -0.2]]     # 3.5 m in from each point: legs of 2.5 m + shackle
    ld[RG.SET_KEY] = g2.to_json()
    with pytest.raises(MM.LiftError, match="too short to reach"):
        S.core_parts(sc, it, ld)


def test_the_spreader_lift_proposes():
    BL, RG, ML, S = _mods()
    g, (s1, s2), ends, sp = spreader_set()
    sc, ld, it = _scene(g, ends)
    S.give_start(it, "West", s1)
    S.give_start(it, "East", s2)
    S.draw_spreaders(sc, it)
    lift = ML.core_lift(sc, it, with_motions=False)
    poses = MM.tandem_poses(lift, lift_by=1.0, travel=(0.0, 1.0), set_down=0.5)
    pr = ML.propose(sc, it, poses)
    assert not pr.problems, pr.problems
    lift = ML.core_lift(sc, it)
    m = lift.moment(50.0)
    assert len(m.poses) == 2
    # the drawn spreader rides on body 1's hang empty
    from fresing_render.blender import lead_motions as LMA
    LMA.find(sc, it.master).position = 50.0
    bpy.context.view_layer.update()
    ob = S.spreader_objects(sc, it)[0][0]
    want = (m.poses[1] @ np.r_[S.parts(sc, it, ld).rest[0][:3, 3], 1.0])[:3]
    assert np.array(ob.matrix_world)[:3, 3] == pytest.approx(want, abs=0.02)
