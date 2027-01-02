"""Task 0858b in Blender: the app's two test cranes on its own work vessel and drawn in a vessel's own model – they belong to the
vessel, move with her, know their slew range and no-go areas; an A-frame's hook with and without Hold; "This is a crane of this
vessel" and Remove; a model update; save and open; set up by the steps' own buttons."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

import fresing_render  # noqa: E402
from mathutils import Matrix  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _m():
    from fresing_render.blender import deck_example as DE, joints, lifting, lifting_deck as LDK, setup_crane as SC
    return DE, joints, lifting, LDK, SC


def new(step=""):
    from fresing_render.blender import workspaces
    _DE, _j, lifting, _L, SC = _m()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    sc.fresing.out_folder = "/tmp/fr_deck_cranes"
    lifting.forget()
    SC.forget()
    if step:
        assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    return sc


def update():
    bpy.context.view_layer.update()


def on_deck(name="FR Vessel deck: floor"):
    """The two cranes on the app's own work vessel: the A-frame at the stern (+x), the other at starboard."""
    DE, _j, lifting, _L, _S = _m()
    sc = new()
    sc.fresing.background = "DECK"
    update()
    was = np.array(bpy.data.objects[name].matrix_world.translation)
    DE.on_own_vessel(sc)
    from fresing_render.blender import surroundings
    surroundings.ensure(sc, sc.fresing)                                  # (made again: the deck stays where the cranes were put on it)
    update()
    assert np.allclose(bpy.data.objects[name].matrix_world.translation, was, atol=1e-6)
    return sc


def crane(sc, k):
    _DE, _j, lifting, _L, _S = _m()
    return lifting.plan(sc).cranes[k]


def set_joint(sc, c, name, value):
    _DE, joints, lifting, _L, _S = _m()
    j = joints.find(sc, lifting.prefix(c) + name)
    joints.set_value(j, math.radians(value) if j.kind == "ROTATE" else value / 1000.0)
    update()


def hook(sc, c) -> np.ndarray:
    """The hook block's place in the world, read from its part."""
    _DE, _j, lifting, _L, _S = _m()
    ob = next(o for o in lifting.crane_objects(sc, c) if o.type == "MESH" and o.name.startswith("HOOK BLOCK")
              and "CHEEKS" in o.name)
    M = ob.matrix_world
    return np.array(sum((M @ v.co for v in ob.data.vertices), 0 * M.translation) / len(ob.data.vertices))


def test_on_the_apps_own_vessel():
    DE, joints, lifting, LDK, _S = _m()
    sc = on_deck()
    a, p = crane(sc, 0), crane(sc, 1)
    # they belong to the vessel; angles count from her stern, 90 = starboard (the bow lies at -x)
    assert LDK.on(sc, a).key == LDK.on(sc, p).key == LDK.OWN
    assert LDK.angle(sc, p) == pytest.approx(90.0, abs=0.01) and "starboard" in LDK.words(sc, p)
    set_joint(sc, p, "Slew", 30.0)
    assert LDK.angle(sc, p) == pytest.approx(120.0, abs=0.01)               # on towards the bow
    boom = next(o for o in lifting.crane_objects(sc, p) if o.name.startswith("EXTENSION") and o.type == "MESH")
    tip = np.array(boom.matrix_world @ boom.data.vertices[0].co) - np.array(p.root.matrix_world.translation)
    assert math.degrees(math.atan2(tip[1], tip[0])) == pytest.approx(120.0, abs=3.0)
    # Hold the hook's height: the part itself stays level; without it the rope decides, as the core says
    a = crane(sc, 0)
    assert a.hold
    set_joint(sc, a, "Hoist", 3000.0)
    h = []
    for t in (-20.0, 0.0, 40.0):
        set_joint(sc, a, "Tilt", t)
        h.append(hook(sc, a)[2])
    assert np.ptp(h) < 1e-3, h
    a.hold = False
    rig = lifting.rig_of(crane(sc, 0))
    z0 = None
    for t in (-20.0, 0.0, 40.0):
        set_joint(sc, a, "Tilt", t)
        want = rig.radius_height({"Tilt": t, "Hoist": 3000.0})[1]
        z0 = hook(sc, a)[2] - want if z0 is None else z0
        assert hook(sc, a)[2] - want == pytest.approx(z0, abs=1e-3)
    assert not joints.find(sc, lifting.prefix(a) + "Winch payout").motion.animation_data.drivers[0].driver.type == "SCRIPTED" or \
        joints.find(sc, lifting.prefix(a) + "Winch payout").motion.animation_data.drivers[0].driver.is_simple_expression
    # what she carries: judged for waves by the next higher column
    ro = lifting.readout(sc, p, None)
    assert ro.capacity == 2000.0 or ro.capacity > 0
    still = ro.capacity
    p.hs = 1.2
    ro = lifting.readout(sc, p, None)
    assert ro.capacity < still and "1.5" in ro.chart_note
    p.hs = 2.0
    assert lifting.readout(sc, p, None).status == "red"
    # Propose: the A-frame beside it, and what of the ship is in reach; a slider that enters one says so
    out = LDK.propose(sc, p)
    assert out["areas"] >= 1 and any(x.name == a.name for x in p.areas), [x.name for x in p.areas]
    area = next(x for x in p.areas if x.name == a.name)
    mid = (math.degrees(area.first) + math.degrees(area.last)) / 2
    slew = lifting.prefix(p) + "Slew"
    set_joint(sc, p, "Slew", mid - 360.0 - 90.0 if mid > 270 else mid - 90.0)
    assert a.name in LDK.joint_state(sc, slew)
    assert a.name in LDK.joint_way(sc, slew, 0.0, math.radians(-150.0))
    assert not LDK.joint_way(sc, slew, 0.0, math.radians(20.0))
    v = LDK.view(sc, p)
    assert v["blocked"] and len(v["areas"]) == len(p.areas)


def _wave_places(sc, obs, frames=(1, 30, 60, 90)):
    out = []
    for f in frames:
        sc.frame_set(f)
        update()
        out.append([np.array(o.matrix_world) for o in obs])
    return out


def test_both_move_with_her_in_the_waves():
    _DE, _j, lifting, _L, _S = _m()
    from fresing_render.blender import vessel_motion as VM
    sc = on_deck()
    VM.settings(sc).enabled = True
    update()
    a, p = crane(sc, 0), crane(sc, 1)
    deck = bpy.data.objects["FR Vessel deck: floor"]
    block = next(o for o in lifting.crane_objects(sc, a) if o.name.startswith("LEG PORT"))
    got = _wave_places(sc, [deck, a.root, p.root, block])
    moved = max(np.abs(g[0] - got[0][0]).max() for g in got)
    assert moved > 0.01, "the vessel does not move"
    first = [np.linalg.inv(got[0][0]) @ m for m in got[0]]
    for g in got[1:]:
        for k in (1, 2, 3):
            assert np.abs(np.linalg.inv(g[0]) @ g[k] - first[k]).max() < 2e-4


@pytest.fixture(scope="module")
def workboat(tmp_path_factory):
    """The two cranes of the workboat's own model, set up and taken into the plan, saved as a project."""
    DE, _j, _l, _L, _S = _m()
    lib = str(tmp_path_factory.mktemp("library"))
    sc = new(DE.WORKBOAT)
    DE.set_up_aframe(sc, DE.IN_SHIP["A"])
    DE.adopt(sc, lib)
    DE.set_up_pedestal(sc, DE.IN_SHIP["P"])
    DE.adopt(sc, lib)
    path = os.path.join(lib, "workboat.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    return path


def reopen(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    update()
    return bpy.context.scene


def test_cranes_of_the_vessels_own_model(workboat):
    _DE, joints, lifting, LDK, SC = _m()
    sc = reopen(workboat)
    a, p = crane(sc, 0), crane(sc, 1)
    assert a.in_ship and p.in_ship and a.root == p.root and not a.root.get("fr_lifting")
    assert not os.path.exists(os.path.join(os.path.dirname(lifting.path_of(a)), "Test A-frame.step"))
    names = {str(o.get("fr_name", o.name)) for o in lifting.crane_objects(sc, p)}
    assert any("OUTER BOOM" in n for n in names) and not any("HULL" in n or "LEG" in n for n in names)
    assert "PEDESTAL" in names                                             # (what it stands on is the crane's)
    assert LDK.on(sc, p).name == "TEST WORKBOAT" and LDK.angle(sc, p) == pytest.approx(90.0, abs=0.01)
    assert lifting.readout(sc, a, None).capacity == 12000.0
    set_joint(sc, a, "Hoist", 3000.0)
    h = [(set_joint(sc, a, "Tilt", t), hook(sc, a))[1] for t in (0.0, 40.0)]
    assert h[1][0] - h[0][0] > 4.0 and abs(h[1][2] - h[0][2]) < 1e-3
    assert not SC.crane_joints(sc)                                         # the set-up is free for the next crane
    LDK.propose(sc, p)
    assert any("HOUSE" in x.name for x in p.areas) and any(x.name == a.name for x in p.areas)
    # Remove: the plan forgets it, the ship keeps every part and joint
    parts = {o.name for o in bpy.data.objects if o.get("fr_name") and o.type == "MESH"}
    lifting.remove(sc, a)
    assert parts <= {o.name for o in bpy.data.objects} and len(lifting.plan(sc).cranes) == 1
    assert joints.find(sc, "Tilt") is not None and joints.find(sc, "Winch payout").follows == "Tilt"
    assert sc.fresing.poses.find("Over the stern") >= 0


def test_the_clearance_of_a_crane_in_the_ships_model(workboat):
    """With task 0852l's check, which sees the ship: such a crane's root is the ship's – it stands where its own feet end (not
    where the ship's model begins), and the ship's other crane moving is a change of what stands round it."""
    from fresing_render.blender import lifting_zones as LZ
    _DE, _j, lifting, _L, _S = _m()
    sc = reopen(workboat)
    a, p = crane(sc, 0), crane(sc, 1)
    for c in (a, p):
        moving = LZ.moving_objects(sc, c, None)
        base, lo, hi = LZ._foot(sc, c, moving)
        feet = [r.obj for r in c.foot if r.obj is not None and r.obj.type == "MESH"]
        low = min(float((o.matrix_world @ LZ.Vector(v)).z) for o in feet for v in o.bound_box)
        assert base == pytest.approx(low, abs=1e-4)
        ship = np.array([o.matrix_world @ LZ.Vector(v) for o in bpy.data.objects if str(o.get("fr_name")) == "HULL"
                         for v in o.bound_box])
        assert hi[0] - lo[0] < 0.7 * np.ptp(ship[:, 0]), "the whole ship is taken for its feet"
        assert LZ.clearance_for(sc, c, None).row(lifting.values(sc, c)).status != "not_checked"
    before = LZ.fingerprint(sc, a, None)
    set_joint(sc, p, "Slew", 25.0)
    after = LZ.fingerprint(sc, a, None)
    assert after != before                                                 # (the other crane slewed)
    set_joint(sc, a, "Tilt", 12.0)
    assert LZ.fingerprint(sc, a, None) == after                            # (its own pose is no change of what stands round it)


def test_a_model_update_keeps_the_ships_cranes(workboat):
    from fresing_render.blender import build, reimport
    _DE, joints, lifting, LDK, _S = _m()
    sc = reopen(workboat)
    root = build.model_roots(sc)[0]
    LDK.add_area(sc, crane(sc, 1), "Life raft", 100.0, 120.0)
    reimport.update_model(bpy.context, root, root["fr_cache"])
    update()
    a, p = crane(sc, 0), crane(sc, 1)
    assert a.root is not None and a.root == p.root == build.model_roots(sc)[0]
    assert not lifting.missing_joints(sc, a) and not lifting.missing_joints(sc, p)
    set_joint(sc, a, "Hoist", 3000.0)
    h = [(set_joint(sc, a, "Tilt", t), hook(sc, a))[1] for t in (0.0, 40.0)]
    assert h[1][0] - h[0][0] > 4.0 and abs(h[1][2] - h[0][2]) < 1e-3
    assert [x.name for x in p.areas] == ["Life raft"] and not LDK.moved_ship(sc, p)
    assert lifting.readout(sc, a, None).radius > 0


def test_a_turned_ship_and_one_that_is_not_hers(workboat):
    from fresing_render.blender import vessel_motion as VM, vessel_sail as VS
    _DE, _j, lifting, LDK, _S = _m()
    sc = reopen(workboat)
    p = crane(sc, 1)
    root = p.root
    root.matrix_basis = Matrix.Translation((30.0, 5.0, 0.0)) @ Matrix.Rotation(math.radians(70), 4, "Z") @ root.matrix_basis
    update()
    sc.fresing.background = "SEA"
    update()
    VS.add(sc, [root], "Anna")
    VM.changed(sc)
    update()
    o = LDK.on(sc, p)
    assert o.name == "Anna" and LDK.angle(sc, p) == pytest.approx(90.0, abs=1.0)
    LDK.add_area(sc, p, "Raft", 80.0, 100.0)
    assert "Raft" in LDK.state(sc, p)
    # the vessel leaves the list: the angles were set on her, so nothing is judged until it is said again
    VM.settings(sc).ships.remove(0)
    LDK.forget()
    assert LDK.moved_ship(sc, p) and not LDK.state(sc, p) and LDK.view(sc, p) is None
    LDK.they_hold(sc, p)
    a = LDK.angle(sc, p)                                    # (the scene's one vessel now: its bow is the typed one)
    p.areas[0].first, p.areas[0].last = math.radians(a - 5), math.radians(a + 5)
    assert not LDK.moved_ship(sc, p) and "Raft" in LDK.state(sc, p)


def test_a_crane_put_down_on_a_vessel_of_the_list_is_hers():
    from fresing_render.blender import build, vessel_motion as VM, vessel_sail as VS
    DE, _j, lifting, LDK, _S = _m()
    sc = new(DE.WORKBOAT)
    ship = build.model_roots(sc)[0]
    sc.fresing.background = "SEA"
    update()
    VS.add(sc, [ship], "Anna")
    VM.changed(sc)
    deck = next(o for o in bpy.data.objects if o.name.startswith("HULL") and o.type == "MESH")
    c = lifting.place(bpy.context, DE.item("pedestal"), (2.0, -3.6, 0.0), math.radians(-90), on=deck)
    assert LDK.on(sc, c).name == "Anna" and LDK.angle(sc, c) == pytest.approx(270.0, abs=1.0)
    assert VS.ship_of(sc, c.root).name == "Anna"
    assert "ground" in LDK.stand_on(sc, c, None) and VS.ship_of(sc, c.root) is None
    assert "Anna" in LDK.stand_on(sc, c, deck)


def test_a_crane_for_the_ground_is_as_it_was():
    """KB-50 on a yard: no vessel, no chart column, no limit; its rows are there and say so."""
    DE, _j, lifting, LDK, _S = _m()
    from fresing_render.core import lifting_library as LL
    sc = new()
    path = os.path.join(LL.BUILTIN_DIR, "KB-50", "KB-50.json")
    c = lifting.place(bpy.context, path)
    assert LDK.on(sc, c).key == LDK.GROUND and LDK.state(sc, c) == "" and LDK.view(sc, c) is None
    assert not c.hold and not c.winch.speed and "hs" not in lifting.setup(sc, c)
    assert "moving" not in lifting.setup(sc, c)


def test_cable_lift_picks_one_hook_on_a_shared_model(workboat, tmp_path):
    from fresing_render.blender import cable_lift as CB, lifting_path
    sc = reopen(workboat)
    for i in range(2):
        c = crane(sc, i)
        picked = lifting_path._hook_part(sc, c)
        assert CB.crane_at(sc, picked) == c
        assert CB.lifting_root(sc, picked)
        item = CB.sets(sc).add()
        item.name = f"Hook {i}"
        item.crane = CB.crane_reference(sc, c)
        assert CB.crane_of(sc, item) == c
    assert not CB.lifting_root(sc, c.root)
    with pytest.raises(CB.CableLiftError):
        CB.crane_at(sc, c.root)
    path = str(tmp_path / "hooks.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    sc = reopen(path)
    for i in range(2):
        assert CB.crane_of(sc, CB.get(sc, f"Hook {i}")) == crane(sc, i)
