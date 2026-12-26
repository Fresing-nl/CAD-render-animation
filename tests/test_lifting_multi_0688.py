"""Task 0688: a multi-crane lift's hook loads by hand, the share bar's use without a tandem limit, the load's box read
with one map, Propose read while the load hangs, Propose / Delete with as few scene updates as they need, and a REAL
model update (Import STEP with ``update_root``) in the app's own order (review 0667 cranes #1, #2, #3, #6; 0669 G1).

Hand numbers (0667 cranes #1): two AT-100s carry a 12 t beam by lift points 4 m either side of its middle, contingency
1.10, a grade-8 chain sling of 2 legs of 5.0 m at 5.7 kg/m with a 10.8 kg master link:
    the load     12 000 x 1.10                    = 13 200 kg, half on each crane = 6 600 kg
    the rigging  2 x 5.0 x 5.7 + 10.8             =     67.8 kg, one leg's half each = 33.9 kg
    the hook block of an AT-100 (its file: 1.0 t) =  1 000 kg
    each crane's gross                            = 6 600 + 33.9 + 1 000 = 7 633.9 kg   (the app said 8 327.8 before)
"""
from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import test_lifting_rigging as T  # noqa: E402
import test_lifting_multi_app as A  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered

LOAD_KG = 12000.0
CONTINGENCY = 1.10
LEG_M, PER_M, MASTER_LINK = 5.0, 5.7, 10.8
HOOK_BLOCK = 1000.0


def _mods():
    from fresing_render.blender import lifting as BL, lifting_multi as ML, lifting_multi_table as TB, lifting_rig as RG
    return BL, ML, TB, RG


def _proposed(sc, it):
    _BL, ML, _TB, _RG = _mods()
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    assert not pr.problems, pr.problems
    return pr


def test_hook_load_of_each_crane_by_hand():
    BL, ML, _TB, RG = _mods()
    sc, _c1, _c2, ld, it = A._two_cranes_and_a_beam()
    ld.contingency = CONTINGENCY
    ld.sling = "builtin:CH8-2L-16"
    T._update()
    rig_hand = 2 * LEG_M * PER_M + MASTER_LINK                       # 67.8 kg
    assert RG.rigging_mass(ld) == pytest.approx(rig_hand, abs=0.05)
    _proposed(sc, it)
    lift = ML.core_lift(sc, it)
    assert lift.load.mass == pytest.approx(LOAD_KG * CONTINGENCY, abs=0.5)
    for c in lift.cranes:
        assert c.plan.contingency == 1.0, "the core's load carries the contingency: the crane's plan must not again"
        assert c.plan.rigging_kg == pytest.approx(rig_hand / 2, abs=0.05), "each crane carries its own leg's rigging"
        assert c.plan.hook_block_kg == pytest.approx(HOOK_BLOCK, abs=0.5)
    for x in (0.0, 50.0, 100.0):
        m = lift.moment(x)
        for c in lift.cranes:
            share = m.share[c.key]
            if x == 50.0:                                            # hanging free, the CoG in the middle: half each
                assert share == pytest.approx(LOAD_KG * CONTINGENCY / 2, abs=1.0)
            ro = c.readout(m.values[c.key], share)
            hand = share + rig_hand / 2 + HOOK_BLOCK
            assert ro.gross == pytest.approx(hand, abs=0.5), (
                f"{c.key} at {x} %: gross {ro.gross:.1f} kg, by hand {share:.1f} + {rig_hand / 2:.1f} + "
                f"{HOOK_BLOCK:.0f} = {hand:.1f} kg")
            if x == 50.0:
                assert ro.gross == pytest.approx(7633.9, abs=1.0)
            c1 = m.row(c.key, "C1")
            assert ro.capacity and c1.use == pytest.approx(hand / ro.capacity, rel=1e-4), \
                f"{c.key}: chart use {c1.use} – by hand {hand:.1f} / {ro.capacity:.0f}"
            tandem = m.row(c.key, "TANDEM")
            assert tandem.use == pytest.approx(c1.use / 0.75, rel=1e-6)


def test_share_bar_use_without_a_tandem_limit_is_the_chart_use():
    _BL, ML, TB, _RG = _mods()
    from fresing_render.blender import ui_lifting_multi as UI
    sc, _c1, _c2, _ld, it = A._two_cranes_and_a_beam()
    for r in it.cranes:
        r.limit, r.limit_by = 0.0, ""                                 # none entered
    _proposed(sc, it)
    lift = ML.core_lift(sc, it)
    m = lift.moment(50.0)
    for k in (c.key for c in lift.cranes):
        assert m.row(k, "TANDEM").use is None                       # the row is there, without a use
        assert TB._use(m, k) == pytest.approx(m.row(k, "C1").use, rel=1e-9)
    for k, _t, _s, use, _deg, _st in UI.rows(sc, it, 50.0):
        assert not math.isnan(use), f"{k}: the bar shows 'use –' although its chart use is known"
        assert use == pytest.approx(m.row(k, "C1").use, abs=0.02)
    for r in it.cranes:                                             # with a limit: the use of the limit, as before
        r.limit, r.limit_by = 50.0, "Test"
    lift = ML.core_lift(sc, it)
    m = lift.moment(50.0)
    for c in lift.cranes:
        assert TB._use(m, c.key) == pytest.approx(m.row(c.key, "C1").use / 0.5, rel=1e-6)


def test_the_loads_box_takes_one_map_not_a_search_per_part(monkeypatch):
    """0667 cranes #3: ``_rest_box`` asked ``children_recursive`` (a search of the whole file) per top object of the
    load – 2.6 s for a load of 1,170 separate parts in an 11,336-object project, at every Propose, Check, sheet."""
    BL, ML, _TB, RG = _mods()
    from fresing_render.blender import build, tree_maps
    sc = T._new(step=None)
    root = bpy.data.objects.new("Frame", None)
    sc.collection.objects.link(root)
    bpy.ops.mesh.primitive_cube_add(size=0.5)
    cube = bpy.context.active_object
    parts = []
    for i in range(12):
        ob = bpy.data.objects.new(f"Plate {i}", cube.data)
        ob.location = (i * 0.6, 0.0, 0.25)
        sc.collection.objects.link(ob)
        ob.parent = root
        ob[build.PROP_KIND] = "part"
        kid = bpy.data.objects.new(f"Bolt {i}", cube.data)
        kid.location = (0.0, 0.0, 0.5)
        kid.scale = (0.2, 0.2, 0.2)
        sc.collection.objects.link(kid)
        kid.parent = ob
        parts.append(ob)
    T._update()
    ld = BL.new_load(sc, parts, "Plates")
    tops = RG.top_objects(ld)
    assert len(tops) == 12
    asked = [0]
    real = tree_maps.Maps.children_recursive

    def counted(self, ob):
        asked[0] += 1
        return real(self, ob)

    monkeypatch.setattr(tree_maps.Maps, "children_recursive", counted)
    scans = tree_maps.SCANS[0]
    P = ML._rest_box(ld)
    assert asked[0] == len(tops), "the box must read the children from one map"
    assert tree_maps.SCANS[0] - scans <= 1, "one pass over the file for the whole load"
    want = []                                                        # by hand: every mesh's 8 corners in the world
    for ob in tops:
        for o in [ob] + [x for x in ob.children_recursive if x.type == "MESH"]:
            M = np.array(o.matrix_world)
            for v in o.bound_box:
                want.append((M @ np.r_[np.array(v), 1.0])[:3])
    assert P.shape == (24 * 8, 3)
    assert np.allclose(np.sort(P, axis=0), np.sort(np.array(want), axis=0), atol=1e-6)


def _seen_updates():
    n = [0]

    def h(_s, _d):
        n[0] += 1
    bpy.app.handlers.depsgraph_update_post.append(h)
    return n, h


def test_propose_while_it_hangs_gives_the_same_lift_and_keeps_its_objects():
    """Propose reads the lift where it hangs (no scene update to take it off first); a Propose again keeps the slider
    joint, the hang empties' drivers and the parts' constraints (writing them anew rebuilt the relations of the whole
    scene: ~6 s on 100,000 objects)."""
    BL, ML, TB, _RG = _mods()
    from fresing_render.blender import lead_motions as LMA
    sc, _c1, _c2, ld, it = A._two_cranes_and_a_beam()
    _proposed(sc, it)
    want = {x: ML.core_lift(sc, it).moment(x).share for x in (25.0, 50.0, 75.0)}
    LMA.find(sc, it.master).position = 50.0
    T._update()
    hung = ML.load_matrix(sc, it)
    assert np.linalg.norm(hung[:3, 3]) > 0.5, "the beam hangs off its rest place at 50 %"
    sj = ML.slider_of(sc, it)
    joint, motion = sj.name, sj.motion.name
    emp = TB.hang_empty(sc, it, 0)
    fcs = [fc.as_pointer() for fc in emp.animation_data.drivers]
    con = ld.box.constraints.get(TB.CON).as_pointer()
    n, h = _seen_updates()
    try:
        _proposed(sc, it)
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(h)
    assert n[0] <= 3, f"a Propose again made {n[0]} scene updates (7 before task 0688)"
    sj = ML.slider_of(sc, it)
    assert (sj.name, sj.motion.name) == (joint, motion), "the slider joint was made again"
    assert [fc.as_pointer() for fc in TB.hang_empty(sc, it, 0).animation_data.drivers] == fcs, \
        "the hang empty's drivers were written anew (their keys alone change)"
    assert ld.box.constraints.get(TB.CON).as_pointer() == con, "the beam was taken off and put on again"
    lift = ML.core_lift(sc, it)
    for x, share in want.items():
        got = lift.moment(x).share
        for k in share:
            assert got[k] == pytest.approx(share[k], abs=1.0), f"proposed while hung: {k} at {x} % differs"
    T._update()                                                      # Propose stops at 0 %: the beam at rest
    assert np.allclose(ML.load_matrix(sc, it), np.eye(4), atol=1e-5)
    LMA.find(sc, it.master).position = 50.0
    T._update()
    assert np.allclose(ML.load_matrix(sc, it), hung, atol=2e-3), "the beam hangs as before at 50 %"
    with pytest.raises(MM.LiftError):                                # refused: nothing changed, it still hangs
        ML.propose(sc, it, [MM.Pose("Too far", np.array(((1, 0, 0, 900.0), (0, 1, 0, 0), (0, 0, 1, 0),
                                                         (0, 0, 0, 1)), float))])
    T._update()
    assert np.allclose(ML.load_matrix(sc, it), hung, atol=2e-3)
    assert ld.box.constraints.get(TB.CON) is not None


def test_delete_the_lift_with_one_scene_update():
    BL, ML, TB, _RG = _mods()
    from fresing_render.blender import lead_motions as LMA
    sc, _c1, _c2, ld, it = A._two_cranes_and_a_beam()
    rest = np.array(ld.box.matrix_world)
    _proposed(sc, it)
    LMA.find(sc, it.master).position = 50.0
    T._update()
    uid, name = it.uid, it.name
    n, h = _seen_updates()
    try:
        ML.remove(sc, it)
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(h)
    assert n[0] <= 1, f"Delete made {n[0]} scene updates (2 before task 0688)"
    assert ML.find(sc, name) is None
    assert not [o for o in bpy.data.objects if o.get(TB.TAG) == uid], "the lift's objects are left"
    assert not [j for j in sc.fresing.joints if j.motion is not None and j.motion.get(TB.TAG) == uid]
    assert not [m for m in sc.fresing.lead_motions if m.made_by == uid]
    assert ld.box.constraints.get(TB.CON) is None
    T._update()
    assert np.allclose(np.array(ld.box.matrix_world), rest, atol=1e-5), "the beam is back where it stood"


def test_a_real_model_update_with_the_slider_at_50():
    """0667 cranes #6: the break test calls the two hooks by hand; here Import STEP with ``update_root`` runs them in
    the app's own order (``lifting.after_model_update`` calls the multi-crane lift's hooks after the parts were read)."""
    from fresing_render.blender import build, lead_motions as LMA, lifting as BL, lifting_multi as ML, lifting_rig as RG
    sc = T._new()
    ld = T._skid(sc)
    T._update()
    cog = np.array(BL.cog_world(ld))
    lib = os.path.join(T.DATA, "lifting", "AT-100")
    c1 = BL.place(bpy.context, lib, (cog[0] - 6.0, cog[1] - 10.0, 0.0), 0.0, "West")
    c2 = BL.place(bpy.context, lib, (cog[0] + 6.0, cog[1] - 10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        BL.apply_pose(sc, c, "Set up")
    ld = sc.fresing.lifting.loads[0]
    it = ML.add(sc, ld, [c1, c2], "Skid in tandem")
    for p in ld.points:
        ML.hold(it, p.name, "West" if RG.point_world(p)[0] < cog[0] else "East")
    for r in it.cranes:
        r.limit, r.limit_by = 75.0, "Test"
    _proposed(sc, it)
    rest0 = {o.name: np.array(ML._rest_world(o)) for o in RG.top_objects(ld)}
    LMA.find(sc, it.master).position = 50.0
    T._update()
    root = next(r for r in build.model_roots(sc) if BL.crane_of_root(sc, r) is None)
    assert bpy.ops.fresing.import_step(filepath=T.LOADS, quality="draft", update_root=root.name) == {"FINISHED"}
    T._update()
    ld = sc.fresing.lifting.loads[0]
    it = ML.lifts(sc)[0]
    assert not ML.problems(sc, it), ML.problems(sc, it)
    rest1 = {o.name: np.array(ML._rest_world(o)) for o in RG.top_objects(ld)}
    common = set(rest0) & set(rest1)
    assert common, "the load's parts are kept by the update"
    worst = max(float(np.abs(rest1[k][:3, 3] - rest0[k][:3, 3]).max()) for k in common)
    assert worst < 1e-3, f"a real model update moved the load's rest place by {worst * 1000:.1f} mm"
    assert np.allclose(ML._rest_cog(ld), cog, atol=2e-3), "the CoG at rest moved"
    LMA.find(sc, it.master).position = 50.0
    T._update()
    want = ML.core_lift(sc, it).moment(50.0).poses[0]
    off = float(np.linalg.norm(ML.load_matrix(sc, it)[:3, 3] - want[:3, 3]))
    assert off < 2e-3, f"at 50 % after the update the load is {off * 1000:.1f} mm from the played hang"
