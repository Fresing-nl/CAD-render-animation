"""Task 0699: workshop doors right and fast (the "Doors right and fast" row of review 0666, findings A 11 / A 13 and
B 0622a-1 … 4, B 0622c-1). Blender as a Python module.

* removing a door takes its joints out in ONE pass – no whole-scene update and no rewrite of every coupling per joint;
* a door made again (another Kind, gate style or hinge side) keeps its joint's name – animation steps, couplings and
  lead motions naming it keep working;
* every Blender scene has its own doors (its own collection);
* a claimed opening without its door (a workshop from before 0622a, a door taken out by hand) gets one at the next
  change;
* a sliding gate needs the room its leaf and rail really take, up to the corner wall's face;
* a hinged leaf never turns into its own wall (the swing is capped where the leaf meets the wall, and the problem line
  says so).

    FR_DOORS_NUMBERS=/tmp/doors_0699.json ~/venv/bin/python -m pytest -q -s tests/test_maker_doors_0699.py
"""

from __future__ import annotations

import json
import math
import os
import time

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402

NUMBERS: dict = {}
DOORS = {"o1": "roller", "o2": "door", "o3": "sectional", "o4": "door", "o10": "door", "o14": "roller", "o15": "double"}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    out = os.environ.get("FR_DOORS_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import joints, maker_doors, maker_workshop
    return maker_workshop, maker_doors, joints


def _scene():
    from fresing_render.blender import workspaces
    MW, _, _ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MW.forget()
    return bpy.context.scene


def _example(sc=None):
    MW, _, _ = _mods()
    sc = sc or _scene()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    return sc


class _Count:
    """Counts the joint module's whole-scene updates and its rewrites of every coupling while it is on."""

    def __init__(self, monkeypatch, joints):
        self.updates = 0
        self.all_couplings = 0
        real_update, real_refresh = joints._update, joints.refresh_couplings

        def update(scene):
            self.updates += 1
            return real_update(scene)

        def refresh(scene, names=None, update=True):
            if names is None:
                self.all_couplings += 1
            return real_refresh(scene, names=names, update=update)
        monkeypatch.setattr(joints, "_update", update)
        monkeypatch.setattr(joints, "refresh_couplings", refresh)


# ----------------------------------------------------------------------------------------------------------------------
# 1. removing a door: one pass
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("oid, change", [("o2", "remove"), ("o15", "window"), ("o3", "remove"), ("o14", "remove")])
def test_removing_a_door_updates_nothing_per_joint(monkeypatch, oid, change):
    """0666 A 11: ``joints.remove`` per joint updated the whole scene up to three times and rewrote every coupling
    driver of the project (2.9 s for one personnel door at 25,000 objects, 5.9 s for a double door → window)."""
    MW, MD, joints = _mods()
    sc = _example()
    j = MD.joint(sc, oid)
    joints.set_value(j, 0.5 * joints.limits(j)[1])                  # an open door (not at 0: the old whole pose)
    bpy.context.view_layer.update()
    others = {x.name: round(joints.get_value(x), 6) for x in sc.fresing.joints
              if not x.name.endswith(" " + oid) and f" {oid} " not in x.name}
    c = _Count(monkeypatch, joints)
    if change == "remove":
        MW.remove_opening(sc, oid)
    else:
        MW.set_opening(sc, oid, kind=change)
    assert c.updates == 0, c.updates
    assert c.all_couplings == 0, c.all_couplings
    monkeypatch.undo()
    bpy.context.view_layer.update()
    assert MD.objects(sc, oid) == {}
    assert not any(x.name.endswith(" " + oid) or f" {oid} " in x.name for x in sc.fresing.joints)
    # every other door is as it was: same joints, same values, still where the core puts its parts
    assert {x.name: round(joints.get_value(x), 6) for x in sc.fresing.joints} == others
    assert MD.check_places(sc)["worst"] < 1e-3


def test_a_follower_of_a_removed_door_stays_where_it_is(monkeypatch):
    """A user's joint that follows a door's joint: the door goes, the follower moves by itself from where it stood
    (``joints.remove``'s promise, kept by the one-pass removal)."""
    MW, MD, joints = _mods()
    sc = _example()
    lead, name = MD.joint(sc, "o2").name, MD.joint(sc, "o4").name     # names: items go stale when joints go
    joints.set_follows(sc, joints.find(sc, name), lead, ratio=0.5)
    joints.set_value(joints.find(sc, lead), math.radians(60.0))
    bpy.context.view_layer.update()
    was = joints.get_value(joints.find(sc, name))
    assert was == pytest.approx(math.radians(30.0), abs=1e-4)
    MW.remove_opening(sc, "o2")
    bpy.context.view_layer.update()
    other = joints.find(sc, name)
    assert other.follows == ""
    assert joints.get_value(other) == pytest.approx(was, abs=1e-5)
    assert MD.check_places(sc)["worst"] < 1e-3


def test_remove_the_workshop_takes_every_door_in_one_pass(monkeypatch):
    MW, MD, joints = _mods()
    sc = _example()
    c = _Count(monkeypatch, joints)
    MW.remove(sc)
    assert c.updates == 0 and c.all_couplings == 0, (c.updates, c.all_couplings)
    monkeypatch.undo()
    assert len(sc.fresing.joints) == 0
    assert MD.collection(sc, make=False) is None
    assert not [ob for ob in bpy.data.objects if ob.get(MD.DOOR_TAG) or ob.get(MD.KEY_TAG)]


# ----------------------------------------------------------------------------------------------------------------------
# 2. a door made again keeps its joint's name
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("oid, change", [("o3", dict(kind="roller")), ("o14", dict(kind="sectional")),
                                         ("o15", dict(kind="gate")), ("o2", dict(hand="right")),
                                         ("o15", dict(kind="door"))])
def test_a_door_made_again_keeps_its_joints_name(oid, change):
    """0666 B 0622c-1: a Kind / gate-style / hinge change made the door again under a new joint name; an animation
    step "Move joint", a coupling or a CNC axis naming the old one was left behind. The guide says the name is kept."""
    MW, MD, joints = _mods()
    from fresing_render.blender import maker_doors_motion as MDM
    sc = _example()
    MDM.open_doors(sc)
    before = MD.joint(sc, oid).name
    an = sc.fresing.animations.add()
    an.name = "doors"
    b = an.blocks.add()
    b.kind = "JOINT"
    b.joint = before
    fol_name = MD.joint(sc, "o4").name                               # a user's coupling on the door's joint
    joints.set_follows(sc, joints.find(sc, fol_name), before, ratio=1.0)
    if "hand" in change:
        MD.set_choices(sc, oid, hand=change["hand"])
    else:
        MW.set_opening(sc, oid, **change)
    bpy.context.view_layer.update()
    j = MD.joint(sc, oid)
    assert j is not None and j.name == before, (before, j and j.name)
    assert b.joint == before and joints.find(sc, b.joint) is not None
    assert before in [r.joint for r in MDM.find(sc).rows]
    fol = joints.find(sc, fol_name)
    assert fol.follows == before, fol.follows                        # still coupled to the door
    joints.set_value(joints.find(sc, before), 0.25 * joints.limits(joints.find(sc, before))[1])
    bpy.context.view_layer.update()
    assert MD.check_places(sc)["worst"] < 1e-3
    # one name per joint, no ".001"
    names = [x.name for x in sc.fresing.joints]
    assert len(names) == len(set(names)) and not any("." in n for n in names), names


# ----------------------------------------------------------------------------------------------------------------------
# 3. a second Blender scene
# ----------------------------------------------------------------------------------------------------------------------

def test_every_scene_has_its_own_doors():
    """0666 B 0622a-1: the doors' collection was found by name in the file and linked to the first scene only: a
    second scene's workshop got 0 of 7 doors."""
    MW, MD, joints = _mods()
    s1 = _example()
    s2 = bpy.data.scenes.new("Second")
    bpy.context.window.scene = s2
    MW.forget()
    MW.new_from(s2, W.example())
    bpy.context.view_layer.update()
    for sc in (s1, s2):
        col = MD.collection(sc, make=False)
        assert col is not None and col.name in sc.collection.children, sc.name
        assert sorted(ob[MD.DOOR_TAG] for ob in MD.doors(sc)) == sorted(DOORS), sc.name
        assert all(ob.name in sc.objects for ob in MD.doors(sc)), sc.name
        assert MD.joint(sc, "o3") is not None, sc.name
    assert MD.collection(s1, make=False) != MD.collection(s2, make=False)
    MW.remove_opening(s2, "o2")
    assert MD.objects(s2, "o2") == {} and MD.objects(s1, "o2") != {}
    assert MD.joint(s1, "o2") is not None
    MW.remove(s2)
    assert MD.collection(s2, make=False) is None
    assert sorted(ob[MD.DOOR_TAG] for ob in MD.doors(s1)) == sorted(DOORS)
    bpy.context.window.scene = s1


# ----------------------------------------------------------------------------------------------------------------------
# 4. a claimed opening without its door gets one
# ----------------------------------------------------------------------------------------------------------------------

def test_a_claimed_opening_without_a_door_gets_one_at_the_next_change():
    """0666 B 0622a-4: a workshop from 0.2.464–0.2.484 (still leaves, no doors) lost 5 of 7 doors at its first change –
    only the touched openings got theirs. Also a door taken away by hand."""
    MW, MD, joints = _mods()
    from fresing_render.blender import maker_doors_motion as MDM
    sc = _scene()
    MDM.unregister()
    MD.unregister()                                                  # the app before 0622a: no leaf hook
    try:
        MW.new_from(sc, W.example())
    finally:
        MD.register()
        MDM.register()
    assert MD.doors(sc) == []
    MW.set_opening(sc, "o2", width=1.1)                              # one ordinary change on the page
    assert sorted(ob[MD.DOOR_TAG] for ob in MD.doors(sc)) == sorted(DOORS)
    assert not [n for n in MW.objects(sc) if n.endswith(" leaf") and n.split()[1] in DOORS]
    MD.remove(sc, "o10")                                             # a door taken out (as by hand)
    MW.move_corner(sc, "B", 26.5, 0.0)
    assert MD.joint(sc, "o10") is not None
    bpy.context.view_layer.update()
    assert MD.check_places(sc)["worst"] < 1e-3


# ----------------------------------------------------------------------------------------------------------------------
# 5. a sliding gate's room, 6. the swing cap (core, no Blender needed)
# ----------------------------------------------------------------------------------------------------------------------

def _gate_at_wall_end(ws, beside: float):
    """o1 (5 m, wall wAB) as a sliding gate running to +x, its middle ``beside`` m from the wall's end."""
    o = ws.opening("o1")
    o.kind, o.more = "gate", {"style": "sliding", "hand": "left"}
    spec = W.opening_spec(ws, "o1")
    along_is_x = (spec["along"][0] * spec["inner"][1] - spec["along"][1] * spec["inner"][0]) > 0
    L = ws.length("wAB")
    o.at = (L - beside) if along_is_x else beside
    return o


def _gate_reach(ws) -> float:
    """How far the open gate or its rail reaches from the opening's middle along its run."""
    o = ws.opening("o1")
    spec = W.opening_spec(ws, "o1")
    m = D.model(spec, D.door_of(o))
    jd = m.joints[0]
    gate = next(p for p in m.pieces if p.key == "gate")
    rail = next(p for p in m.pieces if p.key == "rail")
    far = max(abs(v[0] + jd.direction[0] * jd.limits[1]) for v in gate.part.V)
    return max(far, max(abs(v[0]) for v in rail.part.V))


def test_a_sliding_gate_the_check_passes_stays_clear_of_the_corner_wall():
    """0666 B 0622a-2: the check asked width + 0.1 of wall to the wall's END (its centre line); the open gate runs
    0.30 m and its rail 0.35 m past the corner wall's face."""
    ws = W.example()
    corner_t = ws.wall("wBC").thickness
    for beside in [x / 100.0 for x in range(250, 900, 5)]:
        _gate_at_wall_end(ws, beside)
        named = [p for p in D.problems(ws) if p.where == ("opening", "o1") and p.code == "slide_room"]
        face = beside - corner_t / 2                                   # the corner wall's inner face
        if not named:
            assert _gate_reach(ws) <= face + 1e-6, (beside, _gate_reach(ws), face)
    # and the check is not stricter than it has to be: 1 cm more than the reach passes
    reach = _gate_reach(ws)
    _gate_at_wall_end(ws, reach + corner_t / 2 + 0.01)
    assert not [p for p in D.problems(ws) if p.where == ("opening", "o1") and p.code == "slide_room"], reach


def _leaf_in_wall(ws, oid) -> float:
    """How deep (m) the leaves at their upper limit reach into the wall's solid beside the opening (0 = clear):
    corners of every leaf face in the floor plan, and the wall's corner inside a leaf."""
    o = ws.opening(oid)
    spec = W.opening_spec(ws, oid)
    m = D.model(spec, D.door_of(o))
    t, wd = spec["thickness"], spec["width"]
    worst = 0.0
    for jd in m.joints:
        if jd.kind != "ROTATE":
            continue
        e = next(e for e in m.empties if e.key == jd.base)
        piece = next(p for p in m.pieces if p.key == jd.moves)
        a = jd.limits[1] * jd.direction[2]
        c, s = math.cos(a), math.sin(a)
        V = [(x, y) for (x, y, _z) in piece.part.V]
        pts = [(a[0] + (b[0] - a[0]) * k / 40.0, a[1] + (b[1] - a[1]) * k / 40.0)   # the leaf's faces, not only its
               for i, a in enumerate(V) for b in V[i:] for k in range(41)]       # corners (5 mm apart or less)
        for (x, y) in pts:
            px, py = x + e.at[0] - jd.origin[0], y + e.at[1] - jd.origin[1]
            qx, qy = jd.origin[0] + px * c - py * s, jd.origin[1] + px * s + py * c
            if abs(qx) > wd / 2 + 1e-6 and abs(qy) < t / 2 - 1e-6:
                worst = max(worst, t / 2 - abs(qy))
    return worst


@pytest.mark.parametrize("oid", ["o2", "o15", "o4", "o10"])
def test_a_hinged_leaf_never_turns_into_its_wall(oid):
    """0666 B 0622a-3: a swing of 180° (allowed) put the leaf 90 mm deep into its wall over 0.84 m. Checked along the
    leaf's faces, not only at its corners: near the hinge (which sits inside the wall's opening) the leaf's face crosses
    the wall's edge from ~128° on."""
    ws = W.example()
    o = ws.opening(oid)
    for swing in (90.0, 150.0, 170.0, 175.0, 180.0):
        o.more = {"swing": swing}
        assert _leaf_in_wall(ws, oid) < 1e-6, (oid, swing, _leaf_in_wall(ws, oid))
    o.more = {"swing": 180.0}
    cap = D.max_swing(W.opening_spec(ws, oid), D.door_of(o))
    assert 100.0 < cap < 180.0, cap
    named = [p for p in D.problems(ws) if p.where == ("opening", oid) and p.code == "swing"]
    assert len(named) == 1 and not named[0].stops, named
    assert "at most" in named[0].sentence(), named[0].sentence()
    o.more = {"swing": cap - 0.5}                                      # within the cap: no line, the limit as typed
    assert not [p for p in D.problems(ws) if p.where == ("opening", oid) and p.code == "swing"]
    m = D.model(W.opening_spec(ws, oid), D.door_of(o))
    assert m.joints[0].limits[1] == pytest.approx(math.radians(cap - 0.5))
    o.more = {"swing": 90.0}
    m = D.model(W.opening_spec(ws, oid), D.door_of(o))
    assert m.joints[0].limits[1] == pytest.approx(math.radians(90.0))


# ----------------------------------------------------------------------------------------------------------------------
# 7. a big scene: add / remove doors and remove the workshop at 25,000 objects
# ----------------------------------------------------------------------------------------------------------------------

def test_adding_and_removing_doors_on_a_big_scene():
    """0666 A 13: no big-scene test added / removed a door or removed the workshop. With 25,000 other objects a door
    taken out costs what one taken in costs (one Blender update for the objects that went), not two or three."""
    MW, MD, joints = _mods()
    sc = _scene()
    me = bpy.data.meshes.new("tri")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    for oid in DOORS:                                                # every door half open: no shortcut by value 0
        j = MD.joint(sc, oid)
        joints.set_value(j, 0.5 * joints.limits(j)[1])
    bpy.context.view_layer.update()

    def timed(fn):
        t0 = time.perf_counter()
        fn()
        bpy.context.view_layer.update()
        return time.perf_counter() - t0

    add = [timed(lambda k=k: MW.add_opening(sc, "wFA", 6.0 + 1.5 * k, "door")) for k in range(2)]
    remove = [timed(lambda: MW.remove_opening(sc, "o2")), timed(lambda: MW.remove_opening(sc, "o4"))]
    window = timed(lambda: MW.set_opening(sc, "o15", kind="window"))
    kind = timed(lambda: MW.set_opening(sc, "o14", kind="sectional"))
    gone = timed(lambda: MW.remove(sc))
    NUMBERS["big_scene_25k"] = dict(add_a_door_s=[round(t, 3) for t in add],
                                    remove_a_door_s=[round(t, 3) for t in remove],
                                    double_door_to_window_s=round(window, 3),
                                    roller_to_sectional_s=round(kind, 3),
                                    remove_the_workshop_s=round(gone, 3))
    print("\nbig scene (25,000 objects):", NUMBERS["big_scene_25k"])
    assert len(sc.fresing.joints) == 0 and MD.collection(sc, make=False) is None
    # before 0699 on the web machine: remove a door 6.4 s, double → window 6.6 s, roller → sectional 5.6 s, remove the
    # workshop 13.3 s, add a door 2.2 s. Now a removal is one Blender update like an add.
    a = min(add)
    assert min(remove) < 1.5 * a + 0.5, (remove, add)
    assert window < 1.5 * a + 0.5, (window, add)
    assert gone < 2.5 * a + 1.0, (gone, add)
