"""Fire and rescue trucks (task 0894d): sizes and movements against the makers' sheets (tasks/0894/REF-special.md), what is refused and why, blue lights only where they belong, where water leaves."""

SECS = 26      # until a run has recorded it (task 1022)
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bpy  # noqa: E402, F401  (brings mathutils)

import truck_special_sheet as sheet  # noqa: E402
from fresing_render.core import lamps  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import kit, page, paint, truck_frame as F  # noqa: E402
from fresing_render.core.vehicles.bodies import _fire  # noqa: E402
from fresing_render.core.vehicles.modular import Values  # noqa: E402

KINDS = ("fire_engine", "fire_ladder", "fire_rescue", "fire_tank", "fire_command")


def lay(text):
    return F.FRAME.layout(sheet.spec(text)[0])


def model(text, level="near"):
    la = lay(text)
    v = Values(la.body, dict(la.body_values()._got), level)
    with kit.at_level(level):
        return la, v, la.body.make(v)


@pytest.mark.parametrize("i, long, high", [("fire_engine", 8.60, 3.30), ("fire_ladder", 10.15, 3.30), ("fire_tank", 7.90, 3.30), ("fire_command", 8.0, 3.30)])
def test_as_long_and_high_as_real_ones(i, long, high):
    """The makers' sheets, to 8 % (another cab stands on ours); the height without what stands on the roof."""
    s = lay(i).size()
    assert s.front - s.rear == pytest.approx(long, rel=.08) and s.width <= 2.55 + 1e-6
    top = _fire.TOP + lay(i).frame_z
    assert high - .40 < top < high + .20


@pytest.mark.parametrize("i", KINDS)
def test_blue_lights_are_blue_and_only_theirs(i):
    la, _v, m = model(i)
    blue = [q for q in m.lamps if q.kind == "beacon_blue"]
    assert blue and "emergency" in la.body.gives
    r, g, b = lamps.KINDS["beacon_blue"].colour if hasattr(lamps.KINDS["beacon_blue"], "colour") else lamps.BLUE
    assert b > 5 * max(r, g)


@pytest.mark.parametrize("thing", ["blue_bar", "blue_beacons", "blue_grille"])
def test_no_blue_light_on_another_truck(thing):
    """Together with a mixer it is refused; chosen alone the body gives way and the reason is said."""
    field = "front" if thing == "blue_grille" else "roof"
    sp = V.change(V.new("truck", design="truck_site"), body="mixer")
    with pytest.raises(ValueError, match="emergency"):
        V.change(sp, body="mixer", **{field: [thing]})
    got, said = V.change_said(sp, **{field: [thing]})
    assert got["body"].startswith("fire_") and any("emergency" in q for q in said)


@pytest.mark.parametrize("text, why", [
    ("fire_ladder pose=work raised=5 turned=0", "lie in the cab"),
    ("fire_ladder pose=work raised=60 out=0 bend=40", "draw the ladder out"),
    ("fire_ladder on_roof=blue_bar", "stands in its way"),
    ("fire_engine flaps=down shutters=shut", "footboards"),
    ("fire_tank water=w6 length=4.4", "6,000 l need"),
    ("fire_tank bumper=yes on_front=bull_bar", "no bull bar"),
    ("fire_rescue boxes=none lids=open", "no lids"),
    ("fire_command awning_fit=no awning=2.0", "no awning"),
])
def test_what_does_not_fit_is_refused_with_a_sentence(text, why):
    words = [w for w in text.split() if not w.startswith("on_")]
    more = {w[3:].split("=")[0]: [w.split("=")[1]] for w in text.split() if w.startswith("on_")}
    with pytest.raises(ValueError, match=why):
        sp = sheet.spec(" ".join(words))[0]
        bad = F.FRAME.layout(V.change(sp, body=words[0], **{k: x for k, x in sp.items() if k.startswith("body_")}, **more) if more else sp).clashes
        raise ValueError("; ".join(c.text for c in bad))


@pytest.mark.parametrize("i", KINDS)
def test_it_can_be_put_on_any_truck(i):
    """Chosen in the list on a truck with other axles, the truck gives way: nobody has to know which axles suit."""
    for d in ("truck_site", "truck_town", "truck_long_round"):
        for ax in ("4x2", "6x4", "8x4"):
            try:
                sp = V.change(V.new("truck", design=d), axles=ax)
            except ValueError:
                continue
            if i == "fire_ladder" and d == "truck_long_round":             # its cab is too high to lie over
                with pytest.raises(ValueError, match="lower cab"):
                    V.change(sp, body=i)
                continue
            la = F.FRAME.layout(V.change(sp, body=i))
            assert la.body.id == i and not la.clashes, (d, ax)


@pytest.mark.parametrize("i, nodes", [
    ("fire_engine", ("monitor_turn", "monitor_raise", "mast", "crew_door")), ("fire_ladder", ("turret", "raise", "reach_1", "reach_2", "reach_3", "bend", "cage", "leg_1.L", "leg_2.R")),
    ("fire_rescue", ("roof_locker.L", "roof_locker.R", "mast")), ("fire_tank", ("monitor_turn", "monitor_raise")), ("fire_command", ("room_door.R", "entry_steps.R", "dish_turn", "dish_raise", "mast"))])
def test_what_moves_has_a_hinge(i, nodes):
    m = model(i)[2]
    have = {p.node for p in m.parts} | set(m.doors)
    for n in nodes:
        assert any(k == n or k.startswith(n) for k in have), (n, sorted(have))
    for k in {p.node for p in m.parts} - {"body"}:
        assert k in m.doors, k


def test_the_ladder_reaches_as_high_as_it_says():
    """Straight up at 75°, all out: the cage's floor 25 to 32 m over the ground (a 30 m ladder's sheet says 30 m at the hand rail)."""
    la, _v, m = model("fire_ladder pose=work raised=75 out=100")
    top = max(float(p.V[:, 2].max()) for p in m.parts if p.node.startswith("cage") or "CAGE" in p.name) + la.frame_z
    assert 26 < top < 33


@pytest.mark.parametrize("up, turned", [(0, 0), (30, 0), (45, 90), (15, -60)])
def test_water_leaves_the_mouth_the_way_the_barrel_points(up, turned):
    la, v, m = model(f"fire_tank monitor_up={up} monitor_turn={turned}")
    n = _fire.nozzles(la.body, v)[0]
    a, t = math.radians(up), math.radians(turned)
    assert n["way"] == pytest.approx((math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), math.sin(a)), abs=1e-4)
    P = np.concatenate([p.V for p in m.parts if p.name == "MONITOR NOZZLE" and p.node == n["node"]])
    tip = P[np.argsort(P @ np.array(n["way"]))[-6:]].mean(0)
    assert np.linalg.norm(tip - n["at"]) < .13


def test_the_cage_water_cannon_goes_with_the_ladder():
    la, v, _m = model("fire_ladder pose=work raised=60 out=50 monitor=yes")
    n, = _fire.nozzles(la.body, v)
    assert n["at"][2] > 10 and abs(n["way"][2]) < .2                                       # the cage stays level


@pytest.mark.parametrize("scheme", ["fire_line", "fire_slant"])
def test_the_fire_services_paints(scheme):
    assert scheme in paint.SCHEMES


@pytest.mark.parametrize("i", KINDS)
def test_its_ready_paints_can_all_be_put_on(i):
    sp = sheet.spec(i)[0]
    rs = page.Page(sp).ready()
    assert len(rs) >= 6 and len({r.label for r in rs}) == len(rs)
    for r in rs:
        assert not F.FRAME.layout(V.change(sp, **{"body_" + k: x for k, x in r.choose.items()})).clashes, r.id


@pytest.mark.parametrize("text, chain", [("fire_ladder pose=work raised=60 out=70 bend=20", ("cage", "bend", "reach_3", "reach_2", "reach_1", "raise", "turret", "")), ("fire_engine mast=up", ("mast_head", "mast_4", "mast_3", "mast_2", "mast_1", "")),
                                         ("fire_command door=open", ("tread_1.R", "entry_steps.R", ""))])
def test_what_rides_on_what(text, chain):
    """Each piece names the one that carries it, so moving that one takes everything along."""
    doors = model(text)[2].doors
    for a, b in zip(chain, chain[1:]):
        assert doors[a].on == b, a


@pytest.mark.parametrize("i", KINDS)
@pytest.mark.parametrize("design", ("truck_town", "truck_site"))
def test_blue_and_not_amber_on_the_cab(design, i):
    """Every cab has room for the blue lights, and its own amber ones stay off a fire engine."""
    la = F.FRAME.layout(V.change(V.new("truck", design=design), body=i))
    got = {p.thing.id for p in la.puts}
    assert got & {"blue_bar", "blue_beacons"} and not got & {"beacons", "light_bar"}


def test_the_turning_part_meets_nothing_on_the_deck():
    """All round, what turns with the ladder stays clear of the boxes, the tall locker and the steps' rails."""
    m = model("fire_ladder pose=legs", "close")[2]
    turret = m.doors["turret"]
    px = turret.pivot[0]
    moved = [p for p in m.parts if p.node in ("turret", "raise")]
    low = np.concatenate([p.V for p in moved if p.node == "turret"])
    for name in ("DECK BOX", "DECK BOX LID", "DECK BOX LATCH", "GRAB RAIL"):
        for q in (p for p in m.parts if p.name == name and p.node == "body"):
            z = q.V[:, 2].max()
            near = low[low[:, 2] < z + .02]
            assert not len(near) or np.hypot(near[:, 0] - px, near[:, 1]).max() < np.hypot(q.V[:, 0] - px, q.V[:, 1]).min(), name


@pytest.mark.parametrize("text", ("fire_engine shutters=open back=open flaps=down mast=up", "fire_rescue shutters=open back=open flaps=down edge=yes mast=up", "fire_tank shutters=open back=open flaps=down bumper=yes mast=up"))
def test_from_five_metres_it_keeps_what_one_knows_it_by(text):
    """Everything open and up, within the 9,000 triangles a body may have: the frame's own thinning (it tears stripes) has nothing left to do."""
    m = model(text)[2]
    names = {p.name for p in m.parts}
    assert kit.triangles(m.parts) <= 9000
    assert {"LADDER", "LADDER RUNG", "MAST TUBE", "MAST HEAD", "HATCHED REAR", "SHUTTER"} <= names
    assert kit.triangles(model(text, "close")[2].parts) <= 80000


@pytest.mark.parametrize("text", ("fire_ladder", "fire_ladder pose=work raised=62 out=60 turned=25", "fire_ladder pose=work shutters=open monitor=yes cage=five"))
def test_the_ladder_stands_on_something_from_five_metres(text):
    """The cheeks that carry the ladder, its rungs, its legs and the cage's door were left out for the lattice's sake."""
    m = model(text)[2]
    assert kit.triangles(m.parts) <= 9000
    assert {"TURRET CHEEK", "LADDER LATTICE", "LADDER RUNG", "LADDER END", "TURNTABLE RING", "CYLINDER", "CYLINDER ROD", "SEAT", "CAGE DOOR", "CAGE RAIL", "HATCHED REAR", "LEG"} <= {p.name for p in m.parts}
    for p in m.parts:                                                              # every face looks to the side its normal says
        c = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
        assert (np.einsum("ij,ij->i", c, p.N[p.T[:, 0]]) > -1e-9).all(), p.name


def test_the_awning_rolls_out_then_its_legs_come_down():
    """Its legs lie folded under the bar at first, swing down and only then stand on the ground, never in it."""
    low = {}
    for out in (.1, .5, .9, 1.1, 1.3, 1.5, 2.4):
        la, _v, m = model(f"fire_command awning={out}", "close")
        legs = np.concatenate([p.V for p in m.parts if p.name == "AWNING LEG"])
        low[out] = legs[:, 2].min() + la.frame_z
        assert any(p.name == "AWNING FOOT" for p in m.parts) == (out >= 1.5), out
    assert min(low.values()) > -.01 and low[1.5] < .04 and low[2.4] < .04
    assert low[.1] > 2.4 and low[.5] > 2.4 and low[.9] > low[1.1] > low[1.3] > low[1.5]


def points(m, name):
    return np.concatenate([p.V for p in m.parts if p.name == name])


def test_outriggers_stay_in_their_cases_and_land_on_pads():
    la, _, m = model("fire_ladder pose=legs", "close")
    feet = [p for p in m.parts if p.name == "LEG FOOT"]
    legs = [p for p in m.parts if p.name == "LEG"]
    assert len(legs) == len(feet) == 4
    for leg in legs:
        cases = [p for p in m.parts if p.name == "LEG CASE" and abs(p.V[:, 0].mean() - leg.V[:, 0].mean()) < .02]
        case, = cases
        assert abs(case.V[:, 1]).max() - abs(leg.V[:, 1]).min() > .32
    pads = [p for p in m.parts if p.name == "GROUND PAD"]
    assert len(pads) == 4
    for foot in feet:
        pad = min(pads, key=lambda p: np.linalg.norm(p.V.mean(0) - foot.V.mean(0)))
        assert pad.V[:, 2].min() == pytest.approx(-la.frame_z)
        assert pad.V[:, 2].max() == pytest.approx(foot.V[:, 2].min())
        assert (np.ptp(pad.V[:, :2], axis=0) >= .44).all()
    assert all(p.name != "GROUND PAD" for p in model("fire_ladder", "close")[2].parts)


@pytest.mark.parametrize("pose", ("raised=12 out=100", "raised=-15 out=45", "raised=10 out=95 bend=70", "raised=25 out=85 cage=five"))
def test_ladder_rejects_excess_projection_or_below_grade(pose):
    with pytest.raises(ValueError, match="reach|ground"):
        lay("fire_ladder pose=work turned=90 " + pose)


def test_ladder_centre_and_ram_at_both_ends_of_stroke():
    lengths = []
    for pose in ("legs", "work raised=75 out=100 turned=90"):
        la, _, m = model("fire_ladder pose=" + pose, "close")
        pivot = m.doors["turret"].pivot
        for name in ("OIL SWIVEL", "SLIP RING"):
            xyz = points(m, name)
            assert (np.linalg.norm(xyz[:, :2] - pivot[:2], axis=1) < .20).all()
        assert np.min(np.linalg.norm(points(m, "TURNTABLE RING")[:, :2] - pivot[:2], axis=1)) > .18
        barrel = next(p for p in m.parts if p.name == "CYLINDER")
        # A rotated bounding box includes part of the diameter. Project on
        # the long axis of the barrel to measure its actual length.
        axis = np.linalg.svd(barrel.V - barrel.V.mean(0), full_matrices=False)[2][0]
        lengths.append(np.ptp(barrel.V @ axis))
        assert np.ptp(points(m, "LIFT PIN")[:, :2], axis=0).max() > 1.2
        floor = points(m, "CAGE FLOOR")
        assert np.ptp(floor[:, 2]) < .04
        if pose.startswith("work"):
            assert 25 < floor[:, 2].min() + la.frame_z <= 30.9
    assert lengths == pytest.approx([.69, .69], abs=.001)


@pytest.mark.parametrize("kind", ["fire_engine", "fire_tank"])
def test_real_path_to_the_pump_and_up_to_a_monitor(kind):
    for setting in ("", " back=open shutters=open flaps=down mast=up"):
        _, v, m = model(kind + setting, "close")
        assert kit.triangles(m.parts) <= 80000
        assert np.ptp(points(m, "PUMP SHAFT")[:, 0]) > v.length - 1.6
        pipe = points(m, "DELIVERY MAIN")
        assert pipe[:, 2].max() >= points(m, "MONITOR FOOT")[:, 2].min() - .005
        assert pipe[:, 0].min() < -v.length + .7
        assert points(m, "TANK SUCTION")[:, 2].min() < .35
        if kind == "fire_engine":
            assert len([p for p in m.parts if p.name == "DOOR HANDLE"]) == 4
        if setting:
            assert {"GAUGE FACE", "GAUGE NEEDLE", "GAUGE MARK", "HANDWHEEL", "COUPLING CAP", "CAP TETHER",
                    "REEL LEAD", "HOSE ROLLER", "PUMP SWITCH", "PUMP CASING", "PUMP PIPE"} <= {p.name for p in m.parts}
    near = model(kind + " back=open")[2]
    assert {"GAUGE FACE", "COUPLING CAP", "PUMP CASING", "REEL HOSE"} <= {p.name for p in near.parts}
    assert kit.triangles(near.parts) <= 9000


def test_optional_pump_and_pipes():
    assert not {"PUMP SHAFT", "PUMP CASING", "DELIVERY MAIN"} & {p.name for p in model("fire_engine pump=rack", "close")[2].parts}
    _, _, m = model("fire_tank monitor=no bumper=yes", "close")
    assert "DELIVERY MAIN" not in {p.name for p in m.parts}
    assert points(m, "BUMPER MAIN")[:, 0].max() > 2


@pytest.mark.parametrize("spec, parts", [
    ("fire_engine", {"GANTRY ROLLER", "GANTRY LINK", "TROLLEY AXLE", "SHUTTER GRIP", "FLAP HINGE", "LADDER BRACKET"}),
    ("fire_rescue lids=open mast=up", {"LID STAY", "LID HINGE", "LID SEAL", "MAST LOOM", "LAMP YOKE"}),
    ("fire_command door=open awning=2", {"DOOR PIN", "DOOR SEAL", "TREAD PIN", "AWNING MOUNT"}),
])
def test_close_fittings_survive_the_triangle_limit(spec, parts):
    m = model(spec, "close")[2]
    assert parts <= {p.name for p in m.parts}
    assert kit.triangles(m.parts) <= 80000


@pytest.mark.parametrize("angle,out,bend", [(0, 65, 0), (50, 65, 40), (75, 100, 0)])
def test_reach_is_measured_to_the_actual_level_basket(angle, out, bend):
    from fresing_render.core.vehicles.bodies import fire_ladder

    la, v, m = model(f"fire_ladder pose=work raised={angle} out={out} turned=90 bend={bend}", "close")
    radius, height = fire_ladder.cage_position(fire_ladder.shape(v))
    xyz = points(m, "CAGE FLOOR")
    pivot = m.doors["turret"].pivot
    corners = np.linalg.norm(xyz[:, :2] - pivot[:2], axis=1)
    assert radius - .06 < corners.max() <= radius + 1e-5 <= 19.801
    assert xyz[:, 2].min() == pytest.approx(height)
    assert 0 < height + la.frame_z < 30.9
    assert sum(p.name == "RAM HOSE" for p in m.parts) == 4
    for part in ("BEND CLEVIS", "BEND RAM", "BEND ROD"):
        assert len(points(m, part)) > 0
    assert points(m, "ROTARY CORE")[:, 2].max() >= points(m, "SLIP RING")[:, 2].max()


def test_stowed_lights_clear_the_cannon_and_the_rescue_lockers():
    for truck, part, axis in (("engine", "MONITOR NOZZLE", 2), ("rescue", "ROOF LOCKER", 0)):
        _, _, m = model("fire_" + truck, "close")
        sign = -1 if axis == 0 else 1
        lamps = points(m, "MAST LAMP")[:, axis] * sign
        assert lamps.max() + .01 < (points(m, part)[:, axis] * sign).min()
        assert points(m, "MAST NECK")[:, 2].max() >= points(m, "MAST HEAD")[:, 2].min()
        if truck == "rescue":
            # Use the two-sided window shader here. A solid-glass back face
            # turns the lamps black when viewed from the side.
            assert sum(p.name == "LAMP WINDOW" and p.mat == "pane" for p in m.parts) == 6


def test_entry_front_follows_the_bottom_step():
    la, _, m = model("fire_command door=open", "close")
    front = points(m, "STEP DRAWER")
    bottom = min((p for p in m.parts if p.name == "STEP"), key=lambda p: p.V[:, 2].min())
    assert front[:, 2].max() == pytest.approx(bottom.V[:, 2].max() + .01)
    assert front[:, 2].min() + la.frame_z > 0


@pytest.mark.parametrize("capacity,water", [(4, "w4"), (5, "w5"), (6, "w6")])
def test_tank_capacity_and_full_crew_fit_the_selected_chassis(capacity, water):
    la, v, m = model(f"fire_tank water={water}" + (" length=6.9 axles=6x4" if capacity == 6 else ""), "close")
    assert v.water == water
    assert la.empty + capacity + 1.0 <= la.most
    cell = points(m, "WATER CELL")
    assert np.prod(np.ptp(cell, axis=0)) == pytest.approx(capacity)
    assert cell[:, 2].min() > points(m, "PUMP SHAFT")[:, 2].max()
    assert cell[:, 2].max() < _fire.TOP
    # Compare in truck coordinates. The PTO input must enter the transmission.
    gearbox = F.joined([p for p in la.pieces() if p.kind == "gearbox"], [], "close", False, F.BUDGET)
    case = points(gearbox, "GEARBOX")
    pin = points(m, "PTO INPUT") + [la.body_front, 0, la.frame_z]
    assert np.all(pin.min(0) < case.max(0)) and np.all(case.min(0) < pin.max(0))
    assert points(m, "PUMP SHAFT")[:, 0].min() < points(m, "PUMP CASING")[:, 0].max()


def test_beacon_glass_keeps_a_source_and_feet_on_both_sides():
    from fresing_render.core.vehicles import looks

    la = lay("fire_tank")
    beacons = [p for p in la.pieces() if p.module.id == "blue_beacons"]
    assert beacons
    for level in ("close", "near", "light"):
        m = F.joined(beacons, [], level, False, F.BUDGET)
        assert len(m.lamps) == 2
        assert {p.lamp.split(":")[0] for p in m.parts if p.lamp} == {lamp.name for lamp in m.lamps}
        if level == "close":
            assert len([p for p in m.parts if p.mat == "beacon_glass" and p.lamp.endswith(":lens")]) == 2
            assert "beacon_glass" in looks.GLASS
            assert len([p for p in m.parts if p.lamp and p.lamp.endswith(":source")]) == 2
            for name in ("BEACON REFLECTOR", "BEACON FOOT"):
                assert sum(p.name == name for p in m.parts) == 2
