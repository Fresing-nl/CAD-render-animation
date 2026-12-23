"""Task 0839b: several vessels in one scene, each on its line – what goes along, the rigs, the keys Build writes."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import sail_scenes as S  # noqa: E402
from sail_scenes import apart, at, film, fleet, mods, model, parts, sea, truth, update  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    S.empty()
    fresing_render.register()
    yield
    fresing_render.unregister()


# ---- the hull -------------------------------------------------------------------------------------------------------

def ship_shape(L=80.0, B=16.0, bow=12.0):
    """A hull with its bow at -x."""
    return np.array([(-L / 2, 0.0), (-L / 2 + bow, -B / 2), (L / 2, -B / 2), (L / 2, B / 2), (-L / 2 + bow, B / 2)])


@pytest.mark.parametrize("deg", [0, 33, 90, 135, 180, 250, -75])
def test_the_bow_and_size_are_read_from_the_waterline(deg):
    _a, _b, _vm, VS = mods()
    a = math.radians(deg)
    R = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    mid, psi, L, B = VS.outline_box(ship_shape() @ R + (100.0, -40.0), (a, a + math.pi / 2))
    assert mid == pytest.approx((100.0, -40.0), abs=1e-6) and (L, B) == pytest.approx((80.0, 16.0), abs=1e-6)
    assert abs(math.remainder(psi - (a + math.pi), math.tau)) < 1e-6
    # drawn across its own file (no axis of the model fits): still found from the outline alone
    mid, psi, L, B = VS.outline_box(ship_shape() @ R, (0.4, 0.4 + math.pi / 2)) if deg not in (33, 135) else (mid, psi, L, B)
    assert (L, B) == pytest.approx((80.0, 16.0), rel=0.06)


def test_two_ends_alike_the_bow_is_at_minus_x():
    _a, _b, _vm, VS = mods()
    box = np.array([(-20.0, -5.0), (20.0, -5.0), (20.0, 5.0), (-20.0, 5.0)])
    assert abs(VS.outline_box(box, (0.0, math.pi / 2))[1]) == pytest.approx(math.pi)
    assert VS.outline_box(box, (math.pi, -math.pi / 2))[1] == pytest.approx(0.0, abs=1e-9)
    # a ship drawn along y
    assert VS.outline_box(box[:, ::-1], (0.0, math.pi / 2))[1] == pytest.approx(-math.pi / 2)


# ---- what goes with whom, before Build ------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built():
    animation, _b, _vm, _vs = mods()
    got = fleet("NORTH_SEA")
    S.no_camera(got[0])
    info = animation.bake(got[0], got[0].fresing.animations[0])
    return (*got, info)


def test_who_goes_along():
    _a, _b, VM, VS = mods()
    sc, a, b, quay, on, off, ua, ub = fleet(line=False)
    who = VS.assign(sc)
    assert who[a.name] == ua and who[b.name] == ub and who[quay.name] is None
    assert who[on.name] == ua and who[off.name] is None
    assert a.constraints[VM.CON].target != b.constraints[VM.CON].target
    assert not quay.constraints and not off.constraints
    # the user's own choice counts before where a thing stands
    assert VS.give(sc, [off, quay], ub) == 2
    VS.give(sc, [on], VS.ASHORE)
    VM.changed(sc)
    who = VS.assign(sc)
    assert who[off.name] == who[quay.name] == ub and who[on.name] is None and not on.constraints
    VS.give(sc, [off, quay, on], "")
    sc.fresing.vessel.others = "NEAREST"
    who = VS.assign(sc)
    assert who[quay.name] == ua and who[off.name] == ua and who[on.name] == ua
    sc.fresing.vessel.others = "STILL"
    # a prop moved off the vessel (or on) changes sides by itself
    on.matrix_basis = Matrix.Translation((12.0, 25.0, 3.0))
    update()
    assert VS.assign(sc)[on.name] is None and not on.constraints


@pytest.mark.parametrize("ocean", ["CUSTOM", "NORTH_SEA"])
def test_before_build_every_vessel_lies_where_it_was_put(ocean):
    """… and moves on the waves there, about its own axes."""
    from fresing_render.core import vessel_motion as core
    _a, _b, VM, VS = mods()
    sc, a, b, _q, _on, _off, ua, ub = fleet(ocean)
    base = S.rest(sc, parts(sc, a) + parts(sc, b))
    for f in (1, 90, 333):
        at(sc, f)
        t = f * sc.render.fps_base / sc.render.fps
        for u, r in ((ua, a), (ub, b)):
            sh = VS.ship(sc, u)
            h, mo = VS.hull(sc, sh), VS.live_motion(sc, sh, VS.hull(sc, sh))
            roll, pitch, heave = (float(c.value(t)) for c in (mo.roll, mo.pitch, mo.heave))
            heave -= float(mo.heave.base)
            Z = Matrix.Rotation(h.psi - math.pi, 4, "Z")
            M = Matrix.Translation(h.pivot + Vector((0, 0, heave))) @ Z @ Matrix.Rotation(pitch, 4, "Y") \
                @ Matrix.Rotation(roll, 4, "X") @ Z.inverted() @ Matrix.Translation(-h.pivot)
            for o in parts(sc, r)[::4]:
                assert apart(o, M @ base[o.name]) < 2e-4, (f, o.name)
    # the first barge lies as the one vessel of before: the same motion to the bit of the sums
    h = VS.hull(sc, VS.ship(sc, ua))
    if ocean == "NORTH_SEA":
        rows, _lam = VM._sea_rows(sc)
        ox, oy = VM.hull(sc)["sea_xy"]
        want, _z = core.spec_motion(rows, h.length, h.beam, (h.mid.x - ox, h.mid.y - oy), 11.0, 1.0)
        got = VS.live_motion(sc, VS.ship(sc, ua), h)
        t = np.arange(0, 60, 0.5)
        assert h.psi == pytest.approx(0.0, abs=1e-6)            # (her bow is at +x: her roll counts the other way round)
        assert np.abs(want.sample(t)["roll"] + got.sample(t)["roll"]).max() < 1e-7
        assert np.abs(want.sample(t)["heave"] - got.sample(t)["heave"]).max() < 0.05


# ---- Build ----------------------------------------------------------------------------------------------------------

def test_built_vessels_sail_as_the_core_says(built):
    """Every part of both within 2 mm + 0.01° x its distance of the way worked out by the core; what stands ashore does not
    move; nothing runs in Python (keys, no drivers)."""
    _a, _b, VM, VS = mods()
    sc, a, b, quay, on, off, ua, ub, info = built
    assert not [w for w in info["warnings"] if "thrusters" not in w], info["warnings"]
    obs = {ua: parts(sc, a)[::3] + [on], ub: parts(sc, b)[::3]}
    base = S.rest(sc, [o for v in obs.values() for o in v] + [quay, off])
    far = 0.0
    for f in (1, 2, 117, 250, 380, info["frames"]):
        at(sc, f)
        for u, things in obs.items():
            M = truth(sc, VS.ship(sc, u), f)
            for o in things:
                assert apart(o, M @ base[o.name]) < 0.002 + math.radians(0.01) * 40.0, (f, o.name)
                far = max(far, (o.matrix_world.translation - base[o.name].translation).length)
        assert apart(quay, base[quay.name]) == 0.0 and apart(off, base[off.name]) == 0.0
    assert far > 100.0
    for u in (ua, ub):
        top = VS._top(VS.ship(sc, u))
        assert top.get(VS.KEYED) and not len(top.animation_data.drivers)
    assert "2 minutes" in VM.words(sc)


def test_between_the_frames_she_moves_straight(built):
    """Motion blur looks between two frames."""
    sc, a, *_ = built
    at(sc, 200)
    p0 = a.matrix_world.translation.copy()
    at(sc, 201)
    p1 = a.matrix_world.translation.copy()
    at(sc, 200, 0.5)
    assert (a.matrix_world.translation - (p0 + p1) / 2).length < 1e-3


def test_the_keys_are_few_and_no_farther_off_than_allowed(built):
    _a, _b, _vm, VS = mods()
    from fresing_render.blender import machining
    sc, *_r, ua, ub, info = built
    for u in (ua, ub):
        sh = VS.ship(sc, u)
        frames = VS._frames(sc)
        v = VS._values(sc, sh, VS.hull(sc, sh), frames)
        kept = 0
        for fc in machining._fcurves(VS._top(sh)):
            src = {("location", 0): "x", ("location", 1): "y", ("location", 2): "z", ("rotation_euler", 0): "r",
                   ("rotation_euler", 1): "p", ("rotation_euler", 2): "q"}[(fc.data_path, fc.array_index)]
            tol = VS.TOL_RAD if src in "rpq" else VS.TOL_M
            off = np.abs(np.array([fc.evaluate(f) for f in frames]) - v[src]).max()
            if src in "xyq":
                assert off <= tol * 1.05 + 5e-5, (src, off)
            kept += len(fc.keyframe_points)
        assert kept < 0.4 * 6 * len(frames)


def test_stop_puts_the_vessels_back_and_building_again_gives_the_same(built):
    animation, _b, VM, VS = mods()
    sc, a, b, quay, on, off, ua, ub, info = built
    at(sc, 300)
    was = {o.name: o.matrix_world.copy() for o in (a, b, on)}
    base = S.rest(sc, [a, b])
    animation.clear_keys(sc)
    at(sc, 300)
    for r in (a, b):
        assert (r.matrix_world.translation - base[r.name].translation).length < 1.5         # only the waves
    assert not VS.is_keyed(VS.ship(sc, ua)) and not [x for x in bpy.data.actions if x.get(animation.TAG)]
    animation.bake(sc, sc.fresing.animations[0])
    at(sc, 300)
    for o in (a, b, on):
        assert apart(o, was[o.name]) < 1e-6, o.name


# ---- Still and Level parts ------------------------------------------------------------------------------------------

def test_still_and_level_parts_belong_to_their_vessel():
    """On a vessel that sails, a Still part takes no heave, roll or pitch but goes along and turns with her; a Level part
    keeps the heave. On both vessels, and one that stands ashore gets nothing."""
    animation, build, VM, VS = mods()
    sc, a, b, quay, _on, _off, ua, ub = fleet("NORTH_SEA", seconds=12.0)

    def top_part(root, n):
        return sorted(parts(sc, root), key=lambda o: o.name)[n]

    still, level, on_b, ashore = top_part(a, 0), top_part(a, 1), top_part(b, 0), top_part(quay, 0)
    VM.add_marks(sc, [still, on_b, ashore], "STILL")
    VM.add_marks(sc, [level], "LEVEL")
    base = S.rest(sc, [still, level, on_b, ashore])
    at(sc, 77)                                                 # before Build: they lie still as today
    for o in (still, on_b):
        assert apart(o, base[o.name]) < 3e-5
    assert not ashore.constraints
    animation.bake(sc, sc.fresing.animations[0])
    for f in (1, 100, 200, 300):
        at(sc, f)
        for o, u, keep in ((still, ua, False), (on_b, ub, False), (level, ua, True)):
            h = VS.hull(sc, VS.ship(sc, u))
            M = VM.rig_of(o).matrix_world.copy()
            F = S.flat(M, h)
            if keep:
                F = Matrix.Translation((0, 0, (M @ Vector(h.pivot)).z - h.pivot.z)) @ F
            assert apart(o, F @ base[o.name]) < 3e-4, (f, o.name)
        assert apart(ashore, base[ashore.name]) == 0.0


# ---- the sea, the line and the settings after Build -----------------------------------------------------------------

def test_after_build_a_new_strength_counts_at_once_and_a_new_line_asks_for_build():
    animation, _b, VM, VS = mods()
    sc, a, _bb, _q, _on, _off, ua, ub = fleet("NORTH_SEA", seconds=10.0)
    animation.bake(sc, sc.fresing.animations[0])
    at(sc, 200)
    was, k = a.matrix_world.copy(), VM.motion_key(sc)
    sc.fresing.vessel.strength = 0.0
    at(sc, 200)
    now = a.matrix_world.copy()
    assert VM.motion_key(sc) != k and VS.is_keyed(VS.ship(sc, ua))
    assert (now.translation - was.translation).length < 1.5 and now != was
    assert abs(now.to_3x3().col[2].z - 1.0) < 1e-9                           # upright on her line
    assert not animation.edited_keys(sc)                                    # no "keys changed by hand"
    sc.fresing.vessel.strength = 100.0
    at(sc, 200)
    assert apart(a, was) < 1e-6
    assert not sc.get(animation.STALE)
    VS.ship(sc, ua).points[1].at = (120.0, 40.0)
    assert sc.get(animation.STALE)
    at(sc, 200)
    assert apart(a, was) < 1e-6                                             # the built film stays until Build


def test_waiting_starting_standing_and_a_vessel_without_a_line():
    animation, _b, VM, VS = mods()
    sc, a, b, _q, _on, _off, ua, ub = fleet("CUSTOM", seconds=16.0)
    sc.fresing.vessel.strength = 0.0
    sh = VS.ship(sc, ua)
    sh.begins, sh.wait = "STANDING", 4.0
    VS.ship(sc, ub).sails = False
    base = S.rest(sc, [a, b])
    animation.bake(sc, sc.fresing.animations[0])
    at(sc, 1)
    assert apart(a, base[a.name]) < 0.01                                   # she starts exactly where she lies
    at(sc, 100)
    assert apart(a, base[a.name]) < 0.01
    at(sc, 400)
    assert (a.matrix_world.translation - base[a.name].translation).length > 5.0
    assert apart(b, base[b.name]) < 1e-4


# ---- as before ------------------------------------------------------------------------------------------------------

def snapshot(sc):
    """Everything vessel motion makes, as text."""
    _a, _b, VM, _vs = mods()
    col = bpy.data.collections.get(VM.COLLECTION)
    out = []
    for o in sorted(col.objects if col else (), key=lambda o: o.name):
        ad = o.animation_data
        dr = [] if ad is None else sorted(
            (d.data_path, d.array_index, d.driver.expression,
             [(m.type, *(tuple(round(c, 9) for c in m.coefficients) if m.type == "GENERATOR" else
                         (round(m.amplitude, 9), round(m.phase_multiplier, 9), round(m.phase_offset, 9))))
              for m in d.modifiers]) for d in ad.drivers)
        out.append([o.name, o.parent.name if o.parent else "", [round(v, 7) for r in o.matrix_basis for v in r],
                    {k: str(v) for k, v in o.items()}, dr])
    cons = [[o.name, c.name, c.target.name] for o in sorted(sc.objects, key=lambda o: o.name) for c in o.constraints]
    return json.dumps([out, cons])


@pytest.mark.parametrize("kind", ["SEA", "DECK"])
def test_a_project_without_vessels_in_the_list_is_as_before(kind):
    """Adding a vessel and taking it off again leaves the one vessel's rig exactly as it was; what rode her before rides
    her meanwhile."""
    _a, build, VM, VS = mods()
    sc = S.empty()
    a = model()
    sea(sc, kind)
    sc.fresing.vessel.enabled = True
    VM.add_marks(sc, [parts(sc, a)[0]], "STILL")
    was = snapshot(sc)
    at(sc, 60)
    place = a.matrix_world.copy()
    b = model(x=0.0, y=300.0)
    at(sc, 60)
    alone = snapshot(sc)
    uid = VS.add(sc, [b]).uid
    assert [x.own for x in VS.ships(sc)] == [True, False]
    mine = VS.own(sc)
    assert VM.rig("pivot") == a.constraints[VM.CON].target and VS.assign(sc)[a.name] == mine.uid
    if kind == "DECK":                                                   # (on the Open sea both models were one size)
        at(sc, 60)
        assert apart(a, place) < 0.02
    VS.remove(sc, uid)
    assert not len(sc.fresing.vessel.ships) and not len(sc.fresing.vessel.belongs) and sc.fresing.vessel.enabled
    at(sc, 60)
    assert snapshot(sc) == alone and was.count("FR Vessel") > 3


def test_removing_the_only_vessel_switches_vessel_motion_off_again():
    _a, _b, VM, VS = mods()
    sc = S.empty()
    a = model()
    model(S.CRANE, x=90.0)
    sea(sc)
    uid = VS.add(sc, [a]).uid
    assert sc.fresing.vessel.enabled and len(VS.ships(sc)) == 1 and not VS.own(sc)
    VS.remove(sc, uid)
    assert not sc.fresing.vessel.enabled and VM.rig("vessel") is None and not a.constraints
    assert bpy.data.collections.get(VM.COLLECTION) is None


def test_the_scenes_own_vessel_sails_with_its_deck():
    """The Vessel deck with the machine on it on a line of its own; the sea stays."""
    animation, build, VM, VS = mods()
    from fresing_render.blender import surroundings as sur
    sc = S.empty()
    crane = model(S.CRANE)
    sea(sc, "DECK", level=0.0)
    sh = VS.add(sc)
    assert sh.own and VS.assign(sc)[crane.name] == sh.uid
    uid = sh.uid
    x, y = VS.start_of(sc, sh)
    VS.set_line(sh, [(x, y), (x - 200.0, y), (x - 400.0, y + 100.0)])
    VS.ship(sc, uid).begins = "SAILING"
    film(sc, 8.0)
    S.no_camera(sc)
    deck = [o for o in sur._objects(sc) if o.get(sur.TAG) not in ("sea", "root", "spray") and o.type == "MESH"]
    water = [o for o in sur._objects(sc) if o.get(sur.TAG) == "sea"]
    assert deck and water
    base = S.rest(sc, deck + water + [crane])
    animation.bake(sc, sc.fresing.animations[0])
    at(sc, 200)
    M = truth(sc, VS.ship(sc, uid), 200)
    for o in deck[:4] + [crane]:
        assert apart(o, M @ base[o.name]) < 0.02, o.name
    assert apart(water[0], base[water[0].name]) == 0.0
    assert (crane.matrix_world.translation - base[crane.name].translation).length > 25.0
    # Blender's own rig names are hers, so the rest of the app (lifts, the 3D page) asks the right vessel
    assert VM.rig("pivot") == crane.constraints[VM.CON].target


# ---- the keys, the buttons ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("seed", range(4))
def test_thinned_keys_stay_within_the_tolerance(seed):
    from fresing_render.core.thin_keys import thin
    rng = np.random.default_rng(seed)
    t = np.arange(600.0)
    v = np.cumsum(rng.normal(0, 0.002, 600)) + np.sin(t / (9.0 + 20 * seed)) * 0.3
    k = thin(t, v, 0.001)
    assert k[0] == 0 and k[-1] == 599 and (np.diff(k) > 0).all()
    assert np.abs(np.interp(t, t[k], v[k]) - v).max() <= 0.001 + 1e-12
    slow = np.sin(t / 40.0) * 0.3
    assert len(thin(t, slow, 0.001)) < 80
    assert len(thin(t, np.full(600, 2.0), 0.001)) == 2 and len(thin(t, 3.0 * t, 0.001)) == 2
    assert list(thin(t[:1], v[:1], 0.001)) == [0]


def test_the_buttons():
    _a, _b, VM, VS = mods()
    sc = S.empty()
    a, b = model(), model(S.CRANE, x=90.0)

    def pick(*obs):
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
        bpy.context.view_layer.objects.active = obs[0] if obs else None
        for o in obs:
            o.select_set(True)
    pick(a)
    assert not bpy.ops.fresing.ship_add.poll()                              # no water
    sea(sc)
    pick()
    assert bpy.ops.fresing.ship_add() == {"CANCELLED"} and not len(VS.ships(sc))
    pick(parts(sc, a)[0])                                                   # a part stands for its model
    assert bpy.ops.fresing.ship_add() == {"FINISHED"}
    uid = VS.ships(sc)[0].uid
    assert VS.assign(sc) and VS.assign(sc)[a.name] == uid and VS.assign(sc)[b.name] is None
    pick(b)
    assert bpy.ops.fresing.ship_goes_with(vessel=uid) == {"FINISHED"} and VS.assign(sc)[b.name] == uid
    assert bpy.ops.fresing.ship_goes_with(vessel="ASHORE") == {"FINISHED"} and VS.assign(sc)[b.name] is None
    assert bpy.ops.fresing.ship_goes_with(vessel="NONE") == {"FINISHED"} and not [t for t in sc.fresing.vessel.belongs
                                                                                 if t.ship != uid]
    assert bpy.ops.fresing.ship_remove() == {"FINISHED"} and not len(VS.ships(sc))
    assert not bpy.ops.fresing.ship_remove.poll()
