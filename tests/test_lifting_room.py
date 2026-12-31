"""1023i – the lifting plan must see the crane under its own hook."""

import csv
import math
from pathlib import Path
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, str(Path(__file__).parent))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.blender import lifting as L, lifting_path as LP  # noqa: E402
from fresing_render.core import lifting  # noqa: E402

registered = T.registered


def test_from_the_panel_and_back_to_the_first_hit(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import ui_lifting as ui
    sc = T._new(None)
    c = T._crane(sc)
    L.set_values(sc, c, {"Luff": 61.5, "Hoist": 11000, "Outriggers": 0, "Jacks": 0})
    L._update()
    before = L.values(sc, c)
    row = next(r for r in LP.live_rows(sc, force=True) if r.id == "ROOM")
    assert row.status == lifting.RED and row.measure > 0 and "mm" in row.words
    assert "block" in row.words and ("CHASSIS" in row.words or "OUTRIGGER" in row.words)
    assert L.values(sc, c) == before

    a = sc.fresing.animations.add()
    a.name = "Lower and lift clear again"
    for i, (start, end) in enumerate(((6, 11), (11, 6))):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from = "JOINT", L.prefix(c) + "Hoist", 2 * i, 2, False
        b.from_dist, b.to_dist = start, end
    LP.use_animation(sc, a.name)
    out = LP.check(sc, reference=True)
    row = next(r for r in out["rows"] if r["id"] == "ROOM")
    assert out["frames"][0] < row["t"] < sum(out["frames"]) / 2
    assert "frame" in row["words"] and row["status"] == lifting.RED
    reference = next(r for r in out["every"]["rows"] if r["id"] == "ROOM")
    assert row["t"] <= reference["t"] <= row["t"] + 1
    button = SimpleNamespace()
    layout = SimpleNamespace(column=lambda **kw: layout)
    words = []

    def operator(name, text, icon):
        assert (name, text) == ("fresing.lifting_path_go", "Show it")
        return button

    layout.operator = operator
    monkeypatch.setattr(ui, "fold", lambda *a, **kw: None)
    monkeypatch.setattr(ui, "wrap", lambda col, context, text, **kw: words.append((text, kw["alert"])))
    ui._draw_rows(layout, None, [LP.P.Row.from_dict(row)], go=True)
    assert words == [(row["words"], True)]
    assert bpy.ops.fresing.lifting_path_go(check=button.check) == {"FINISHED"}
    assert sc.frame_current_final == pytest.approx(row["t"])
    assert any(r.id == "ROOM" for r in LP.live_rows(sc, force=True))


def _obstructions():
    path = Path(__file__).parents[1] / "tasks" / "1023" / "d" / "obstructed.csv"
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("name", sorted({r["Class"] for r in _obstructions()} | {"CC-100", "CC-300", "CC-750", "CC-1600"}))
def test_steel_witnesses_and_parked_cranes(name):
    from fresing_render.blender import lifting_room
    sc = T._new(None)
    c = T._crane(sc, name)
    room = lifting_room.Room(sc, c, None)
    assert room.at(room.now) is None
    assert room.at({}) is None
    assert len(room.ends) == lifting_room.rope.falls_of(room.rig.data)
    if name == "AT-40":
        assert any(p.ob.name.startswith(lifting_room.rope.BLOCK) for p in room.block)
    rows = _obstructions()
    assert len(rows) == 141
    for row in rows:
        if row["Class"] != name:
            continue
        values = {k: float(row[k]) for k in room.now if k in row}
        hit = room.at(values)
        assert hit and hit.status == lifting.RED and hit.measure > 0, (name, values)
        if name == "KB-20" and values["Hoist"] in (267.495646, 1736.322326):
            assert "rope" in hit.words and "LOAD BED FLOOR" in hit.words, hit

    if name == "KB-20":
        lifting_room.lifting_hook_choice.hang(sc, c, True)
        T._update()
        fixed = lifting_room.Room(sc, c, None)
        assert fixed.block and fixed.head is None and fixed.at(fixed.now) is None


def test_only_the_sheave_rim_crosses_between_clear_frames():
    """A quick slew. Neither the saddle nor the chord between frames reaches the post."""
    from fresing_render.blender import lifting_room as R
    from fresing_render.core import lifting_reach as LR

    rig = LR.Kinematics({"rig": {"joints": [
        {"name": "Turn", "kind": "ROTATE", "point": [0]*3, "direction": [0, 0, 1]},
        {"name": "Lower", "kind": "SLIDE", "point": [0]*3, "direction": [0, 0, -1], "rides_on": "Turn"}]}})
    room = R.Room.__new__(R.Room)
    room.rig, room.hoist, room.scale = rig, "Lower", 1.
    room.load, room.lead, room.head = [], None, None
    rim = R.shapes.tube([(4, -.04, 1), (4, .04, 1)], .2, n=32)
    room.block = [R.Part("BLOCK SHEAVE", np.eye(4), shape=rim)]
    post = R.shapes.box((4.15, 0, 1), (.04, .02, .1))
    room.steel = {None: [R.Part("TEST POST", np.eye(4), shape=post)]}

    def read(t):
        return {"Turn": t * 90 - 40, "Lower": 0.}

    assert room.at(read(0)) is room.at(read(1)) is None
    hit = room.along(read, [0., 1.])
    assert hit and .42 < hit.t < .45 and "TEST POST" in hit.words
    assert room.at(read(hit.t)).measure == pytest.approx(hit.measure)


def test_a_fall_between_two_clear_poses_cuts_a_thin_plate():
    from fresing_render.blender import lifting_room as R
    from fresing_render.core import lifting_reach as LR

    room = R.Room.__new__(R.Room)
    room.rig = LR.Kinematics({"rig": {"joints": [
        {"name": "Reach", "kind": "SLIDE", "point": [0]*3, "direction": [1, 0, 0]},
        {"name": "Lower", "kind": "SLIDE", "point": [0]*3, "direction": [0, 0, -1], "rides_on": "Reach"}]}})
    room.hoist, room.head, room.scale, room.radius = "Lower", "Reach", 1., .008
    room.load, room.block, room.lead = [], [], None
    room.ends = np.array([[[0., 0., 10.], [0., 0., 1.]]])
    plate = R.shapes.box((.65, 0., 2.5), (.05, .2, .003))
    room.steel = {None: [R.Part("THIN PLATE", np.eye(4), shape=plate)]}

    def read(t):
        return {"Reach": t * 1000., "Lower": 0.}

    assert room.at(read(0)) is room.at(read(1)) is None
    hit = room.along(read, [0., 1.])
    assert hit and .617 < hit.t < .625 and "hoist rope" in hit.words and "THIN PLATE" in hit.words


def test_load_box_can_stand_on_its_bed_but_not_go_through_it():
    from mathutils import Vector
    from fresing_render.blender import lifting_room as R, lifting_rig as RG
    from test_lifting_zones_app import _wall

    sc = T._new(None)
    c = T._crane(sc)
    ld = T._box_load(sc, 4., (4., .6, 1.), cog_x=2.)
    for x in (-2., 2.):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0., 1.))))
    for point in ld.points:
        point.length = math.hypot(2., 3.)
    T._above(sc, c, ld)
    assert RG.hang(sc, c, ld).ok
    bottom = LP.load_bottom(ld)
    x, y = L.cog_world(ld)[:2]
    bed = _wall(sc, (x-3, y-2, bottom-.15), (x+3, y+2, bottom), "TRUCK BED")
    bed.parent = c.root
    bed.matrix_parent_inverse = c.root.matrix_world.inverted()
    T._update()
    assert R.check(sc, c, ld) is None
    bed.location.z += .025
    T._update()
    row = R.check(sc, c, ld)
    assert row and "load box" in row.words and "TRUCK BED" in row.words
    assert row.measure == pytest.approx(.025, abs=.001)


def test_tandem_load_is_not_hung_twice():
    from test_lifting_multi_app import _two_cranes_and_a_beam
    from fresing_render.blender import lifting_multi as ML, lifting_room as R
    sc, west, east, ld, item = _two_cranes_and_a_beam()
    lift = ML.core_lift(sc, item, with_motions=False)
    poses = ML.MM.tandem_poses(lift, lift_by=1.5, travel=(0., 3.), set_down=.5)
    ML.propose(sc, item, poses)
    lift = ML.core_lift(sc, item)
    for crane in (west, east):
        room = R.Room(sc, crane, ld)
        assert not room.load
        for t in (0., 25., 50., 75., 100.):
            assert room.at(lift.joint_values(t)[crane.name]) is None


def test_saved_crate_actually_reaches_the_front_left_beam():
    """Check the new warning independently with rays through the two world meshes."""
    from types import SimpleNamespace
    from test_lifting_ground_independent import cad_crate_on_timbers
    from fresing_render.core import build_check

    lift, point = cad_crate_on_timbers()
    lift.propose(point)
    sc = lift.sc
    row = next(r for r in LP.check(sc)["rows"] if r["id"] == "ROOM")
    assert "OUTRIGGER BEAM FL STAGE 2" in row["words"] and "load box" in row["words"]
    frame = LP.go_to(sc, "ROOM")
    T._update()
    beam = next(o for o in L.crane_objects(sc, lift.c) if o.get("fr_name") == "OUTRIGGER BEAM FL STAGE 2")
    for offset in (0, 4):
        sc.frame_set(int(frame) + offset, subframe=frame - int(frame))
        T._update()
        for ob in (lift.parts[0], beam):
            ob.data.calc_loop_triangles()
            mesh = SimpleNamespace(name=ob.name, V=np.array([ob.matrix_world @ v.co for v in ob.data.vertices]),
                                   T=np.array([t.vertices[:] for t in ob.data.loop_triangles]))
            solid = build_check._Part(0, mesh)
            p = np.array([-4.247281, 4.53818, 1.410])
            for axis in range(3):
                assert any(lo < p[axis] < hi for lo, hi in solid.spans(p, axis)), (frame + offset, ob.name)
