"""Task 0839b: the rest of the app with vessels that sail – cameras, the clash check, the 3D page, a model update, copies,
Save As, hoses, cables, loads: each works, or says by name why not (before Build)."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import sail_scenes as S  # noqa: E402
from sail_scenes import apart, at, film, fleet, mods, model, parts, sea, truth, update  # noqa: E402

HOSES = os.path.join(S.DATA, "test_flex_hoses_a.step")


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    S.empty()
    fresing_render.register()
    yield
    fresing_render.unregister()


def bake(sc):
    animation = mods()[0]
    info = animation.bake(sc, sc.fresing.animations[0])
    return [w for w in info["warnings"] if "thrusters" not in w]


# ---- cameras --------------------------------------------------------------------------------------------------------

def test_a_camera_rides_along_and_another_watches_her_pass():
    _an, build, VM, VS = mods()
    from fresing_render.blender import cameras
    sc, a, _b, _q, _on, _off, ua, _ub = fleet("NORTH_SEA", seconds=12.0)
    anim = sc.fresing.animations[0]
    cam = cameras.add_camera(sc, "ISO", name="Start")
    sc.camera = cam
    part = parts(sc, a)[0]
    for mode, t0, dur in (("RIDE", 0.0, 6.0), ("AIM", 6.0, 6.0)):
        c = anim.blocks.add()
        c.kind, c.camera_mode, c.start, c.duration, c.cam_blend = "CAMERA", mode, t0, dur, 0.0
        c.target_uid, c.target_name = part.get(build.PROP_UID), part.get(build.PROP_NAME)
        c.aim_uid, c.aim_name = c.target_uid, c.target_name
    assert bake(sc) == []
    c = sc.camera

    def seen(f):
        at(sc, f)
        return part.matrix_world.inverted() @ c.matrix_world
    # riding: the camera keeps its place on the part to the frame's hair
    first = seen(3)
    for f in (40, 90, 140):
        assert (seen(f).translation - first.translation).length < 0.01, f
    at(sc, 3)
    p0 = c.matrix_world.translation.copy()
    at(sc, 140)
    assert (c.matrix_world.translation - p0).length > 25.0
    # watching: it stands, and the part stays in the middle of the picture
    at(sc, 170)
    p0 = c.matrix_world.translation.copy()
    centre = Vector([sum(q[i] for q in part.bound_box) / 8 for i in range(3)])
    for f in (170, 220, 290):
        at(sc, f)
        assert (c.matrix_world.translation - p0).length < 0.02
        v = (c.matrix_world.inverted() @ (part.matrix_world @ centre)).normalized()
        assert v.z < -0.999, f


# ---- the clash check ------------------------------------------------------------------------------------------------

def test_the_clash_check_sees_two_vessels_meet_and_so_does_the_list_before_build():
    _an, _bd, _vm, VS = mods()
    from fresing_render.blender import clash
    sc = S.empty()
    a, b = model(), model(x=140.0, y=0.0, deg=180.0)
    sea(sc)
    ua, ub = VS.add(sc, [a], "Anna").uid, VS.add(sc, [b], "Berta").uid
    for u, x in ((ua, 400.0), (ub, -400.0)):
        sh = VS.ship(sc, u)
        VS.set_line(sh, [VS.start_of(sc, sh), (x, 0.0)])
        sh.begins, sh.speed = "SAILING", 14.0
    film(sc, 8.0)
    said = VS.problems(sc)
    assert len(said) == 1 and "'Anna' and 'Berta' run into each other" in said[0], said
    assert bake(sc) == said                                       # Build says it as well
    run = clash.check(sc)
    assert len(run.rows) > 0 and clash.is_built(sc)
    # side by side: nothing to say, no clash
    for u, y in ((ub, 40.0),):
        sh = VS.ship(sc, u)
        b.matrix_basis = Matrix.Translation((0, y, 0)) @ b.matrix_basis
        update()
        VS.set_line(sh, [VS.start_of(sc, sh), (-400.0, y)])
    assert VS.problems(sc) == [] and bake(sc) == []
    assert not clash.check(sc).rows


# ---- the 3D page ----------------------------------------------------------------------------------------------------

def test_the_3d_page_says_that_the_vessels_stand_still_there(tmp_path):
    _an, _bd, VM, VS = mods()
    from fresing_render.blender import web3d, web3d_film
    sc, a, b, _q, _on, _off, ua, ub = fleet("NORTH_SEA", seconds=6.0)
    from fresing_render.blender import cameras
    sc.camera = cameras.add_camera(sc, "ISO", name="Start")
    bake(sc)
    at(sc, 100)
    said = VS.web_left_out(sc)
    assert len(said) == 1 and "Anna" in said[0] and "Berta" in said[0]
    assert web3d_film.camera(sc) is None                          # a film would show them passing: not on the page yet
    out = web3d.export(sc, str(tmp_path / "p.glb"), size=256, animation=True, light="LIVE")
    assert os.path.getsize(out["html"]) > 1000
    assert VS.is_keyed(VS.ship(sc, ua))                           # and the project is as it was
    at(sc, 1)
    p0 = a.matrix_world.translation.copy()
    at(sc, 140)
    assert (a.matrix_world.translation - p0).length > 20.0


# ---- model update, a deleted model, copies, Save As -----------------------------------------------------------------

def test_a_model_update_keeps_the_vessel_its_line_and_its_things():
    _an, build, VM, VS = mods()
    from fresing_render.blender import reimport
    sc, a, b, _q, on, _off, ua, ub = fleet("CUSTOM", seconds=8.0)
    S.no_camera(sc)
    VM.add_marks(sc, [parts(sc, a)[0]], "STILL")
    bake(sc)
    line = [tuple(p.at) for p in VS.ship(sc, ua).points]
    names = {r.name for r in build.model_roots(sc)}
    reimport.update_model(bpy.context, a, a["fr_cache"])
    update()
    roots = [r for r in build.model_roots(sc)]
    assert len(roots) == 3
    a = next((r for r in roots if r.name not in names), None) or min(roots, key=lambda r: r.matrix_basis.translation.length)
    who = VS.assign(sc)
    assert who[a.name] == ua and who[b.name] == ub and who[on.name] == ua
    assert [tuple(p.at) for p in VS.ship(sc, ua).points] == line
    base = S.rest(sc, [a, b, on])
    bake(sc)
    at(sc, 180)
    M = truth(sc, VS.ship(sc, ua), 180)
    for o in (a, on):
        assert apart(o, M @ base[o.name]) < 0.01, o.name


def test_a_deleted_model_leaves_a_vessel_that_says_so():
    _an, build, VM, VS = mods()
    from fresing_render.blender import remove
    sc, a, b, _q, on, _off, ua, ub = fleet("CUSTOM", seconds=8.0)
    bake(sc)
    remove.remove(sc, [a])
    update()
    VM.changed(sc)
    said = VS.problems(sc)
    assert any("'Anna' has no model" in t for t in said), said
    assert VS.assign(sc)[on.name] is None                          # nothing under the person's feet any more
    bake(sc)
    at(sc, 150)
    assert (b.matrix_world.translation - S.rest(sc, [b])[b.name].translation).length > 10.0
    VS.remove(sc, ua)
    assert [x.uid for x in VS.ships(sc)] == [ub] and VS.problems(sc) == []


def test_a_copy_of_a_vessels_model_goes_by_where_it_lands():
    _an, build, VM, VS = mods()
    from fresing_render.blender import copy
    sc, a, b, quay, _on, _off, ua, ub = fleet("CUSTOM", line=False)
    before = {r.name for r in build.model_roots(sc)}
    copy.paste(sc, [quay])
    update()
    new = next(r for r in build.model_roots(sc) if r.name not in before)
    assert VS.assign(sc)[new.name] is None and not new.constraints
    # put on the first vessel's deck: it sails along
    new.matrix_basis = Matrix.Translation((14.0, 0.0, 6.0))
    update()
    VM.changed(sc)
    assert VS.assign(sc)[new.name] == ua
    # a copy of the vessel's own model is a thing of its own, not a second hull of the same vessel
    h = VS.hull(sc, VS.ship(sc, ua))
    before = {r.name for r in build.model_roots(sc)}
    copy.paste(sc, [a])
    update()
    new = next(r for r in build.model_roots(sc) if r.name not in before)
    VM.changed(sc)
    now = VS.hull(sc, VS.ship(sc, ua))
    assert now.length == pytest.approx(h.length, abs=0.01) and (now.mid - h.mid).length < 0.01
    u3 = VS.add(sc, [new], "Clara").uid
    assert len({ua, ub, u3}) == 3 and VS.assign(sc)[new.name] == u3


def test_save_as_and_open_again(tmp_path):
    _an, build, VM, VS = mods()
    sc, a, b, _q, on, _off, ua, ub = fleet("NORTH_SEA", seconds=8.0)
    bake(sc)
    names = [a.name, b.name, on.name]
    at(sc, 170)
    was = {n: bpy.data.objects[n].matrix_world.copy() for n in names}
    key = VM.motion_key(sc)
    path = str(tmp_path / "sail.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    S.empty()
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    at(sc, 170)
    for n in names:
        assert apart(bpy.data.objects[n], was[n]) < 1e-6
    VM.sync(sc)
    assert VM.motion_key(sc) == key and VS.is_keyed(VS.ship(sc, ua))
    assert not sc.get(mods()[0].STALE)
    assert bake(sc) == []
    at(sc, 170)
    for n in names:
        assert apart(bpy.data.objects[n], was[n]) < 1e-5


# ---- joints, hoses, cables, loads -----------------------------------------------------------------------------------

def on_deck(path, seconds=8.0):
    """A machine on the Vessel deck that sails; ``rel(ob)`` = its place seen from the vessel."""
    _an, _bd, VM, VS = mods()
    sc = S.empty()
    root = model(path)
    sea(sc, "DECK", level=0.0)
    sh = VS.add(sc)
    x, y = VS.start_of(sc, sh)
    VS.set_line(sh, [(x, y), (x - 200.0, y), (x - 400.0, y + 100.0)])
    sh.begins = "SAILING"
    film(sc, seconds)
    return sc, root, sh.uid


def drawn(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    ev.to_mesh_clear()
    M = np.array(ev.matrix_world)
    return P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def sea_cable(sc):
    from fresing_render.blender import paths_sea
    f = getattr(paths_sea, "set_up_test_model", None)
    f(sc)
    return [it for it in sc.fresing.cables if it.b_kind == "SEA"]


def test_hoses_sail_with_the_machine():
    """Hoses that move with the machine: seen from the deck they lie as on a still vessel."""
    _an, build, VM, VS = mods()
    from fresing_render.blender import flex
    shapes = {}
    for sails in (False, True):
        sc, _root, uid = on_deck(HOSES, 6.0)
        flex.set_up_test_hoses(sc)
        VS.ship(sc, uid).sails = sails
        sc.fresing.vessel.strength = 0.0
        assert VS.cannot(sc) == []
        said = bake(sc)
        assert said == [], said
        at(sc, 100)
        M = np.array(VM.rig("pivot").matrix_world.inverted())
        for it in sc.fresing.flex:
            P = drawn(it.part)
            shapes.setdefault(it.name, []).append(P @ M[:3, :3].T + M[:3, 3])
    assert shapes
    for n, (still, sailing) in shapes.items():
        assert np.abs(still - sailing).max() < 0.003, n


def test_a_hose_or_cylinder_to_something_ashore_is_named_before_build():
    _an, build, VM, VS = mods()
    from fresing_render.blender import flex
    sc, root, uid = on_deck(HOSES)
    flex.set_up_test_hoses(sc)
    other = model(S.CRANE, x=0.0, y=90.0)
    VS.give(sc, [other], VS.ASHORE)
    VM.changed(sc)
    it = sc.fresing.flex[0]
    it.b_part = parts(sc, other)[0]
    said = VS.cannot(sc)
    assert any(f"The hose '{it.name}'" in t for t in said), said
    it.enabled = False
    assert not any(f"'{it.name}'" in t for t in VS.cannot(sc))


def test_a_load_on_the_hook_sails_with_its_crane():
    """A lift from deck to deck on a sailing vessel: every piece as on a still one, moved by her motion."""
    import lifting_page_scenes as L
    import test_lifting_at_sea as T
    _an, _bd, VM, VS = mods()
    seen = {}
    for sails in (False, True):
        L.own()
        sc = bpy.context.scene
        T.sea_on(sc)
        if sails:
            sh = VS.add(sc)
            x, y = VS.start_of(sc, sh)
            VS.set_line(sh, [(x, y), (x - 300.0, y)])
            sh.begins = "SAILING"
        sc.fresing.vessel.strength = 0.0
        update()
        obs = T.things(sc)
        film(sc, 5.0)
        assert bake(sc) == []
        at(sc, 90)
        seen[sails] = (obs and {o.name: VM.rig("pivot").matrix_world.inverted() @ o.matrix_world for o in obs})
    for n, M in seen[False].items():
        assert (M.translation - seen[True][n].translation).length < 0.003, n


def test_a_cable_down_to_the_seabed_is_named_and_the_rest_is_built():
    """A cable that hangs into the sea cannot follow: said before Build; Build itself goes on."""
    _an, build, VM, VS = mods()
    from fresing_render.blender import paths
    sc, root, uid = on_deck(os.path.join(S.DATA, "test_sea.step"))
    items = sea_cable(sc)
    if not items:
        pytest.skip("no sea cable")
    said = VS.cannot(sc)
    assert any("seabed" in t and f"'{items[0].name}'" in t for t in said), said
    got = bake(sc)
    assert any("seabed" in t for t in got), got
    at(sc, 150)
    assert root.matrix_world.translation.length > 20.0
    paths.forget()


def test_vessel_at_work_ahead_is_named():
    _an, _bd, _vm, VS = mods()
    sc, _root, uid = on_deck(S.CRANE)
    assert VS.cannot(sc) == []
    sc.fresing.vessel_work.mode = "AHEAD"
    sc.fresing.weather.vessel_speed = 6.0
    assert any("Vessel at work" in t for t in VS.cannot(sc))
