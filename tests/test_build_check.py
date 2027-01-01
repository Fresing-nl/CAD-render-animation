"""The maker's check (1023a), in metres, before merging the parts."""
import bpy  # noqa: F401 – mathutils
import numpy as np
import pytest

from fresing_render.core import build_check as check
from fresing_render.core.vehicles import kit


def box(name, centre, size=(1, 1, 1), node="body"):
    return kit.rbox(name, "steel", size, centre, 0, 0, node)


def test_real_depth_and_allowed_pair():
    a = box("A", (0, 0, .5))
    b = box("B", (.92, 0, .5))
    fault, = check.inspect([a, b])
    assert fault.depth == pytest.approx(.08, abs=.0001)
    assert fault.area == pytest.approx(1)
    assert .42 < fault.point[0] < .5
    assert not check.inspect([a, b], allowed={("B", "A"): "seat in the foundation"})
    with pytest.raises(ValueError):
        check.inspect([a, b], allowed={("B", "A"): ""})
    assert not check.inspect([a, b.moved(t=(.08, 0, 0))])


def test_boxes_are_not_enough():
    a = box("A", (0, 0, .5), (2, .15, 1))
    c = 2 ** -.5
    a = a.moved([[c, -c, 0], [c, c, 0], [0, 0, 1]])
    assert not check.inspect([a, a.moved(t=(0, .35, 0), name="B")])
    assert check.inspect([a, a.moved(t=(0, .05, 0), name="B")])


def test_open_pipe_and_support():
    pipe = kit.tube("PIPE", "steel", [(0, 0, .5), (0, .3, .7), (0, 1, .5)], .02)
    a, b = [box("WALL", (0, y, .5), (1, .1, 1)) for y in (-.05, 1.05)]
    assert not check.inspect([a, pipe, b])
    end, = check.inspect([a, pipe, b.moved(t=(0, .08, 0))])
    assert end.kind == "loose end" and np.allclose(end.point, (0, 1, .5))
    free, = check.inspect([a.moved(t=(0, 0, .08))])
    assert free.kind == "unsupported"


def test_access_needs_a_landing():
    ladder = box("LADDER", (0, 0, 1), (.1, .5, 2))
    platform = box("PLATFORM", (.55, 0, 1.95), (1, 1, .1))
    assert not check.inspect([ladder, platform])
    assert "short ladder" in {f.kind for f in check.inspect([ladder, platform.moved(t=(0, 0, .6))])}
    door = box("DOOR", (0, 0, 2), (.05, .9, 2))
    assert "no floor" in {f.kind for f in check.inspect([door])}
    assert not check.inspect([door, platform.moved(t=(-.025, 0, -1))])


def test_mirrored_joined_pipes_have_four_ends():
    a = kit.tube("PIPE", "steel", [(0, 1, 1), (0, 2, 1)], .02, 5)
    assert len(check.inspect([kit.join([a, a.moved(t=(0, 2, 0))]).mirrored()])) == 4


def test_only_meet_with_two_controls():
    from fresing_render.core.boats.model import Model, Move
    m = Model([box("A", (-2, 0, .5), node="x"), box("B", (0, -2, .5), node="y")],
              moves={"x": Move((0, 0, 0), (1, 0, 0), "slide", 0, 4),
                     "y": Move((0, 0, 0), (0, 1, 0), "slide", 0, 4)})
    moves = check.joints(m)
    states = list(check.poses({k: (q.lo, q.hi) for k, q in moves.items()}))
    assert len(states) == 35
    assert [s for s in states if check.inspect(check.posed(m.parts, moves, s))] == [{"x": 2, "y": 2}]
    assert m.parts[0].V[:, 0].mean() == -2


def test_nested_turn_and_slide():
    m = kit.Model([box("A", (1, 0, .5), node="handle")], doors={
        "door": kit.Door((0, 0, 0), "z", 90),
        "handle": kit.Door((0, 0, 0), "slide", (2, 0, 0), "door")})
    p, = check.posed(m.parts, check.joints(m), {"door": 90, "handle": .5})
    assert np.allclose(p.V.mean(0), (0, 2, .5))


def test_rope_geometry_independent_of_declared_reeving():
    from dataclasses import replace
    path = np.array([[0., 0, 2], [1, 0, 2], [2, 0, 2], [2.2, 0, 1.8], [2.2, 0, .8]])
    drum = check.Wheel("start", (0, 0, 1.8), (0, 1, 0), .2, "drum")
    head = check.Wheel("top", (2, 0, 1.8), (0, 1, 0), .2, "head")
    hook = check.Wheel("end", (2.2, 0, .8), (0, 1, 0), 0, "hook")
    rope = check.Rope(0, path, .02, ((drum, 0, 0), (head, 2, 3), (hook, 4, 4)), ("start", "top", "end"), 1)
    line = kit.tube("FALL", "steel", path, .01)

    def errors(**kw):
        return {f.kind for f in check.inspect([line], ropes=[replace(rope, **kw)])} - {"unsupported"}

    assert not errors()
    assert errors(falls=2) == {"fall count"}
    assert errors(order=("top", "start", "end")) == {"rope order"}
    assert errors(diameter=.024) == {"small wheel"}
    for at, delta, kind in [(0, (0, .15, 0), "fleet angle"), (1, (0, .08, 0), "bent span"),
                            (2, (0, .08, 0), "off groove"), (4, (0, 0, .08), "off anchor"),
                            (4, (0, 0, 2), "wrong side"), (4, (.4, 0, 0), "not tangent")]:
        p = path.copy()
        p[at] += delta
        assert kind in errors(path=p)


def test_two_wires_cross_and_one_cuts_the_boom():
    a = kit.tube("WIRE", "steel", [(-1, 0, 1), (1, 0, 1)], .01)
    b = kit.tube("ROPE", "steel", [(0, -1, 1), (0, 1, 1)], .01)
    boom = box("BOOM", (.5, 0, 1), (.25, .25, 2))
    assert {"crossed lines", "through steel"} <= {f.kind for f in check.inspect([a, b, boom])}
    assert "crossed lines" not in {f.kind for f in check.inspect([a, b.moved(t=(0, 0, .021))])}


def test_closed_handrail_has_no_ends():
    rail = kit.tube("RAIL", "steel", [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1)], .02, 6)
    assert not check.inspect([rail])


def test_real_hoist_path_moved_wheel_and_lifted_end():
    from dataclasses import replace
    from fresing_render.lifting_model import classes, equipment
    from tools import build_check as tool
    layout = classes.layout("AT-40")
    data = equipment.reeving("AT-40")
    for pose in ({}, {"Luff": 41, "Slew": -90}, {"Luff": 82, "Slew": 135, "Telescope": 7000}):
        M = classes.motions(layout, pose)
        pieces = []
        rope, = tool._reeve(layout, data, classes.CLASSES["AT-40"].hook_falls, M, pieces)
        faults = check.inspect(pieces, ropes=[rope])
        # The isolated line has no supporting solids in this fixture.
        assert {f.kind for f in faults} <= {"unsupported"}
        end = rope.path.copy()
        end[-1, 2] += .08
        missed = check.inspect(pieces, ropes=[replace(rope, path=end)])
        assert any(f.kind == "off anchor" and abs(f.depth - .08) < 1e-6 for f in missed)
        wheel, first, last = rope.contacts[1]
        pieces.append(box("ROLLER", np.array(wheel.centre) + .08*np.array(wheel.axis), (.04, .04, .04)))
        changed = replace(rope, contacts=(rope.contacts[0], (replace(wheel, part=1), first, last), *rope.contacts[2:]))
        assert any(f.kind == "misplaced wheel" for f in check.inspect(pieces, ropes=[changed]))


def test_output_keeps_names_location_and_picture(tmp_path):
    import json
    from tools import build_check as tool
    pytest.importorskip("PIL")
    parts = [box("A", (0, 0, .5)), box("B", (.92, 0, .5))]
    f, = check.inspect(parts)
    tool.report(tmp_path, [(f, {"angle": 45}, parts)], {})
    item, = json.loads((tmp_path / "findings.json").read_text())["findings"]
    assert item["names"] == ["A", "B"] and item["pose"] == {"angle": 45}
    assert (tmp_path / item["picture"]).read_bytes().startswith(b"\x89PNG")
    assert "80.0 mm" in (tmp_path / "findings.txt").read_text()


def test_mates_and_visibility():
    for name, other in (("PIPE", "FLANGE"), ("PIN", "EYE"), ("BOLT", "HOLE"), ("WELD", "BEAM")):
        assert not check.inspect([box(name, (0, 0, .5)), box(other, (.9, 0, .5))])
    hidden = [box("TANK", (0, 0, .5)), box("LOAD", (.9, 0, .5)), box("HOUSING", (0, 0, 1), (4, 4, 4))]
    visible = [box("TYRE", (6, 0, .5)), box("DOOR PANEL", (6.92, 0, .5))]
    a, b = check.inspect(hidden + visible, detailed=True)
    assert a.visible and not b.visible and a.depth < b.depth


def test_cab_needs_floor_inside_and_stationary():
    door = box("CAB DOOR", (0, 1, 2), (.9, .06, 2), node="leaf")
    step = box("STEP", (0, 1.3, .95), (1, .5, .1))
    floor = box("FLOOR", (0, .5, 1.15), (1, 1, .1))
    def missing(parts, **kwargs):
        return any(f.kind == "no floor" for f in check.inspect(parts, **kwargs))
    assert missing([door, step])
    assert not missing([door, step, floor])
    assert not missing([door, step], opened={"leaf"})


def test_wrong_drawn_dead_end_is_not_used_as_anchor(monkeypatch):
    from fresing_render.core import lifting_reeve
    from fresing_render.lifting_model import classes, equipment
    from tools import build_check as tool
    draw = lifting_reeve.path

    def broken(*args, **kwargs):
        points = draw(*args, **kwargs)
        points[-1][1][2] += .08
        return points

    monkeypatch.setattr(lifting_reeve, "path", broken)
    layout = classes.layout("AT-40")
    parts = []
    ropes = tool._reeve(layout, equipment.reeving("AT-40"), 10, classes.motions(layout, {}), parts)
    assert any(f.kind == "off anchor" and f.depth == pytest.approx(.08)
               for f in check.inspect(parts, ropes=ropes))


def test_steering_and_boom_against_cab_in_a_detailed_model():
    axle = kit.Axle(2., 1., .4, .25, {"L": "left", "R": "right"}, steered=True)
    wheels = [box("TYRE", (2.1, y, .4), node=node) for y, node in [(1, "left"), (-1, "right")]]
    moves = check.joints(kit.Model(wheels, axles=[axle]))
    assert {check.control(k, m) for k, m in moves.items()} == {"steering"}
    l, r = check.posed(wheels, moves, {"steering": 30})
    assert np.allclose([l.V[:, 1].mean(), r.V[:, 1].mean()], [1.05, -.95])
    boom = box("CRANE BOOM", (0, 0, .5), node="luff")
    cab = box("CRANE CAB", (.92, 0, .5), node="slew")
    fault, = check.inspect([boom, cab], detailed=True)
    assert fault.kind == "overlap"


def test_stored_turns_can_touch_but_a_wire_still_crosses_the_coil():
    from fresing_render.core.boats import boat_kit
    coil, = boat_kit.coil((0, 0, 1))
    assert not check.inspect([coil])
    path, _ = next(check.tubes(coil))
    point = (path[0] + path[1]) / 2
    wire = kit.tube("WIRE", "steel", [point - (0, 0, .5), point + (0, 0, .5)], .01)
    assert any(f.kind == "crossed lines" and set(f.parts) == {0, 1} for f in check.inspect([coil, wire]))


def test_spin_uses_signed_ratio_axis_pivot_and_parent():
    shaft = box("WEIGHT", (2, 1, 0), node="shaft")
    model = kit.Model([shaft], doors={
        "base": kit.Door((0, 0, 0), "slide", (2, 0, 0)),
        "shaft": kit.Door((2, 0, 0), "spin", (-2., 1., 0., 0.), "base")})
    moves = check.joints(model)
    assert (moves["shaft"].lo, moves["shaft"].hi) == (0, 1)
    turned, = check.posed(model.parts, moves, {"shaft": .125, "base": .5})
    assert np.allclose(turned.V.mean(0), (3, 0, -1))
    assert np.allclose(shaft.V.mean(0), (2, 1, 0))


@pytest.mark.parametrize("name", ["SUPPLY HOSE", "PIPE 3", "RED +", "CABLE"])
def test_one_self_crossing_per_run_even_with_an_unusual_name(name):
    t = np.linspace(0, 6*np.pi, 91)
    def helix(pitch):
        return kit.tube(name, "black", np.c_[.2*np.cos(t), .2*np.sin(t), 1+pitch*t/(2*np.pi)], .01, 8)
    def hits(p):
        return [f for f in check.inspect([p], detailed=True) if f.kind == "self crossing"]
    assert not hits(helix(.025))
    tight = helix(.011)
    assert len(hits(tight)) == 1
    assert len(hits(kit.join([tight, tight.moved(t=(0, 1, 0))]).mirrored())) == 2


def test_stored_hanging_turns_are_not_bad_bends_or_loose_ends():
    from fresing_render.core.boats import boat_kit
    coil, = boat_kit.coil((0, 0, 0), .17, 5, .034, tail=False)
    coil = coil.moved([[1, 0, 0], [0, 0, -1], [0, 1.25, 0]], (0, 0, 1))
    assert not check.inspect([coil])


@pytest.mark.parametrize("name", ["FAN BLADE", "BELT", "FLOOR"])
def test_hose_cuts_thin_obstacles_even_at_a_waypoint(name):
    hose = kit.tube("RETURN", "black", [(0, 0, 0), (0, 0, .5), (0, 0, 1)], .02)
    sheet = box(name, (0, 0, .5), (1, 1, .003))
    def hits(p):
        return [f for f in check.inspect([hose, p], detailed=True) if f.kind == "through steel"]
    hit, = hits(sheet)
    assert hit.names == ("RETURN", name) and abs(hit.point[2]-.5) < .002
    assert not hits(sheet.moved(t=(.53, 0, 0)))


def test_tank_through_floor_and_touching_sheet():
    tank = box("WATER TANK", (0, 0, .5))
    floor = box("FLOOR", (0, 0, .5), (2, 2, .002))
    def hits(p):
        return [f for f in check.inspect([tank, p], detailed=True) if f.kind == "overlap"]
    hit, = hits(floor)
    assert hit.depth == pytest.approx(.002, abs=1e-6)
    assert not hits(floor.moved(t=(0, 0, .501)))


def test_high_cab_floor_and_a_step_outside():
    door = box("CAB DOOR", (0, 1, 1.774), (.9, .06, 2))
    floor = box("FLOOR", (0, .5, 1.615), (1, 1, .04))
    assert not check.inspect([door, floor], detailed=True)
    assert any(f.kind == "no floor" for f in check.inspect([door, floor.moved(t=(0, 1, 0))]))


def test_maker_end_targets_and_unused_allowance():
    hose = kit.tube("RETURN", "black", [(0, 0, .5), (1, 0, .5)], .01)
    wall = box("WALL", (1.05, 0, .5), (.1, 1, 1))
    model = kit.Model([hose, wall])
    model.build_ends = {("RETURN", -1): "PUMP"}
    model.build_allowed = {("PUMP", "FRAME"): "the feet sit in the frame"}
    rows = check.check(model, "normal")
    wrong, = [f for f in rows if f.kind == "wrong end"]
    assert wrong.parts == (0, 1) and "WALL" in wrong.detail and "PUMP" in wrong.detail
    unused, = [f for f in rows if f.kind == "unused allowance"]
    assert unused.names == ("PUMP", "FRAME") and "feet" in unused.detail
    model.parts.append(wall.moved(name="PUMP"))
    assert not any(f.kind == "wrong end" for f in check.check(model, "normal"))


def test_checker_accepts_a_vehicle_spec_and_the_makers_reason():
    from fresing_render.core import vehicles
    from tools import build_check as tool
    sp = vehicles.new("forklift", design="forklift_diesel_cab")
    assert check.check(sp, "normal") == tool.check(sp, "near")
    model = kit.Model([box("TANK", (0, 0, .5)), box("LOAD", (.9, 0, .5))])
    model.build_allowed = {("LOAD", "TANK"): "test seat"}
    assert not check.check(model, "normal")
    model.parts[1] = model.parts[1].moved(t=(1, 0, 0))
    assert [f.kind for f in check.check(model, "normal")] == ["unused allowance"]


def test_cli_design_seed_level_choices_and_real_machine(monkeypatch):
    from fresing_render.core import vehicles
    from tools import build_check as tool
    sp = tool.specification("truck", design="truck_long_round", seed=0, choices={"body": "flat"})
    assert sp["design"] == "truck_long_round" and sp["body"] == "flat"
    assert sp == vehicles.change(vehicles.random_spec(0, {"design": "truck_long_round", "kind": "truck"}), body="flat")
    calls = []
    def make(spec, level, split):
        calls.append((spec, level, split))
        return kit.Model([])
    from dataclasses import replace
    from fresing_render.core.vehicles import modular
    monkeypatch.setattr(modular, "FULL", "full", raising=False)
    fake = replace(vehicles.design_of(sp), make=make)
    original = vehicles.design_of
    monkeypatch.setattr(vehicles, "design_of", lambda item: fake if item == sp else original(item))
    tool.maker("truck", sp, level="full")
    assert calls == [(sp, "full", True)]
    m = tool.specification("machine", design="machine_rope_crawler")
    limits, state = tool.maker("machine", m, level="normal")
    assert limits and state({})[0]


def test_crawler_hoist_ignores_the_auxiliary_drum():
    from fresing_render.lifting_model import classes, equipment
    from tools import build_check as tool
    layout = classes.layout("CC-100")
    parts = [box("AUXILIARY WINCH DRUM", (0, 0, .5))]
    ropes = tool._reeve(layout, equipment.reeving("CC-100"), classes.CLASSES["CC-100"].hook_falls,
                        classes.motions(layout, {}), parts)
    assert ropes[0].contacts[0][0].part is None
    rows = check.inspect(parts, ropes=ropes, detailed=True)
    assert {f.kind for f in rows} <= {"unsupported"}


def test_split_lead_wheel_is_measured_once():
    # Older drawings split the lead wheel between luffing and hanging arcs.
    from dataclasses import replace
    from fresing_render.lifting_model import classes, equipment
    from tools import build_check as tool
    layout = classes.layout("CC-100")
    parts = []
    rope, = tool._reeve(layout, equipment.reeving("CC-100"), classes.CLASSES["CC-100"].hook_falls,
                        classes.motions(layout, {}), parts)
    contacts = list(rope.contacts)
    i = next(i for i, (w, _, _) in enumerate(contacts) if w.role == "head")
    wheel, start, end = contacts[i]
    head = replace(wheel, r=wheel.r * .99)
    lead = replace(head, name="lead sheave", role="guide")
    mid = (start + end) // 2
    contacts[i:i+1] = [(lead, start, mid), (head, mid+1, end)]
    order = (*rope.order[:i], lead.name, *rope.order[i:])
    split = replace(rope, contacts=tuple(contacts), order=order)
    rows = check.inspect(parts, ropes=[split], detailed=True)
    assert [f.kind for f in rows if f.kind != "unsupported"] == ["small wheel"]


def test_quick_reeving_matches_both_drawn_lines_and_only_the_hoist_drum():
    from fresing_render.lifting_model import classes, equipment
    from tools import build_check as tool
    layout = classes.layout("AT-500")
    motion = classes.motions(layout, {"Luff": 46, "Slew": -75, "Hoist": 5000})
    args = layout, equipment.reeving("AT-500"), classes.CLASSES["AT-500"].hook_falls, motion
    bare = tool._reeve(*args, [], mesh=False)
    drum = bare[0].contacts[0][0]
    guide = bare[0].contacts[1][0]
    parts = [box("SPARE WINCH DRUM", drum.centre), box("GUY MAST SHEAVE", guide.centre),
             box("HOIST WINCH DRUM", np.array(drum.centre) + .01)]
    quick = tool._reeve(*args, parts, mesh=False)
    assert len(parts) == 3
    drawn = tool._reeve(*args, parts)
    assert len(quick) == len(drawn) == 2 and len(parts) == 5
    for fast, full in zip(quick, drawn):
        np.testing.assert_array_equal(fast.path, full.path)
        assert fast.contacts == full.contacts
        assert fast.contacts[0][0].part == 2
        assert all(w.part is None for w, _, _ in fast.contacts[1:])


def test_lug_clearance_and_detached_pin():
    pin = kit.tube("BOOM FOOT PIN", "steel", [(0, -1, 1), (0, 1, 1)], .1, 32)
    lug = kit.revolve("BOOM FOOT LUG", "steel", [(.101, -.05), (.2, -.05), (.2, .05), (.101, .05)],
                      32, closed=True).moved(t=(0, 0, 1))
    assert not check.inspect([pin, lug], detailed=True)
    assert any(q.names == ("BOOM FOOT PIN",) and q.kind == "unsupported"
               for q in check.inspect([pin, lug.moved(t=(0, 1.2, 0))], detailed=True))


def test_end_contacts_use_the_faces_and_accept_a_part_number():
    line = kit.tube("BRAKE HOSE", "black", [(0, -1, 1), (0, 0, 1)], .01)
    tyre = kit.revolve("TYRE", "black", [(.25, -.1), (.5, -.1), (.5, .1), (.25, .1)], 20).moved(t=(0, 0, 1))
    assert not any(f.kind == "wrong end" for f in check.inspect([line, tyre]))
    belt = box("BELT", (0, .02, 1), (.1, .04, .1))
    rows = check.inspect([line, belt])
    assert any(f.kind == "wrong end" and "BELT" in f.detail for f in rows)
    socket = box("SOCKET", (0, .02, 1), (.1, .04, .1))
    rows = check.inspect([line, socket], ends={(0, -1): 1})
    assert not any(f.point == (0, 0, 1) for f in rows)


def test_allowance_through_travel_and_report_without_geometry(tmp_path):
    import json
    from tools import build_check as tool
    allowed = {("A", "B"): "sliding seat", ("C", "D"): "removed bracket"}
    used = set()
    for x in (2, .8, 2):
        assert not check.inspect([box("A", (0, 0, .5)), box("B", (x, 0, .5))], allowed=allowed, used=used)
    row, = check.unused(allowed, used)
    assert row.names == ("C", "D")
    tool.report(tmp_path, [(row, {}, {})], {})
    assert "C / D" in (tmp_path / "findings.txt").read_text()
    item, = json.loads((tmp_path / "findings.json").read_text())["findings"]
    assert item["detail"] == "removed bracket" and not item["picture"]


def test_starter_cable_reversal_and_wire_return():
    # 1007j, 830 mm inline engine. The third and fourth points reverse.
    starter = kit.tube("STARTER", "red_hose", [(.34, -.075, .095), (.42, -.070, .080), (.52, -.040, .034),
                                              (.498, -.036, .036), (.59, -.030, .040), (.67, -.01, .09)], .009, 7, spline=4)
    grip = kit.tube("PULL WIRE", "steel", [(0, 0, 1), (0, .1, 1), (0, .1, .4), (.04, .1, .36),
                                          (-.04, .1, .36), (0, .1, .4)], .005, 6)
    hits = [f for f in check.inspect([starter, grip]) if f.kind == "self crossing"]
    assert [f.names for f in hits] == [("STARTER", "STARTER")]


def test_open_sheet_needs_a_real_face():
    tank = box("TANK", (0, 0, .5))
    sheet = kit.part("SHEET", "steel", [(-2, -2, .8), (2, -2, .8), (0, 2, .8)], [(0, 1, 2)])
    assert any(q.kind == "overlap" for q in check.inspect([tank, sheet], detailed=True))
    assert not any(q.kind == "overlap" for q in check.inspect([tank, sheet.moved(t=(2, 0, 0))], detailed=True))


def test_maker_rule_from_the_machine_file(monkeypatch):
    import sys
    from fresing_render.core import vehicles
    from fresing_render.core.vehicles import machine_frame
    sp = vehicles.new("rope_crawler")
    maker = sys.modules[machine_frame.machine_of(sp).plan.__module__]
    monkeypatch.setattr(maker, "build_allowed", lambda s: {("OLD", "SEAT"): s["design"]}, raising=False)
    assert any(f.kind == "unused allowance" and f.detail == sp["design"] for f in check.check(sp, "Normal"))


def test_arbitrary_name_and_mixed_join_do_not_hide_a_crossing():
    path = [(-1, -1, 1), (1, 1, 1), (1, -1, 1), (-1, 1, 1)]
    tube = kit.tube("ARM", "black", path, .01)
    p = kit.join([box("ARM", (4, 0, .5)), tube])
    assert [f.kind for f in check.inspect([p])] == ["self crossing"]


def test_vehicle_y_hinges_follow_the_maker():
    from fresing_render.core.vehicles import parts

    model = kit.Model([box("LID", (-1, 0, 0), node="lid"), box("ARM", (0, 0, -1), node="arm")],
                      doors={"lid": kit.Door((0, 0, 0), "y", -12),
                             "arm": kit.Door((0, 0, 0), "y", 100)})
    expected = parts.opened(model.parts, model.doors, {"lid": 1, "arm": 1})
    lid, arm = check.posed(model.parts, check.joints(model), {"lid": -12, "arm": 100})
    assert lid.V[:, 2].mean() > 0 and arm.V[:, 0].mean() > 0
    for actual, reference in zip((lid, arm), expected):
        np.testing.assert_allclose(actual.V, reference.V, atol=1e-8)


def test_slew_carries_both_knuckle_eyes_with_the_pin():
    from tools import build_check as tool

    _, state = tool._mobile("KB-20")
    names = {"KNUCKLE CYLINDER BARREL", "KNUCKLE CYLINDER ROD"}

    def eyes(slew):
        parts, _ = state({"Slew": slew})
        return {p.name: p.V for p in parts if p.name in names}

    start, turned = eyes(0), eyes(90)
    assert start.keys() == turned.keys() == names
    # Pure slew is rigid, even for the inclined cylinder. Compare all vertices
    # relative to the first one so the column position drops out.
    for name in names:
        v, w = start[name], turned[name]
        expected = np.column_stack((-v[:, 1], v[:, 0], v[:, 2]))
        np.testing.assert_allclose(w - w[0], expected - expected[0], atol=1e-7)


def test_explicit_y_axis_remains_right_handed():
    model = kit.Model([box("ARM", (1, 0, 0), node="arm")],
                      doors={"arm": kit.Door((0, 0, 0), (0, 1, 0), 90)})
    arm, = check.posed(model.parts, check.joints(model), {"arm": 90})
    np.testing.assert_allclose(arm.V.mean(0), (0, 0, -1), atol=1e-8)
