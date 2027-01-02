"""1042d · The two trial machines. Dimensions in tasks/1042/d/REF.md."""

SECS = 74      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import machine_frame as F, modular, spec


@pytest.mark.parametrize("kind, node", [("reach_truck", "tray"), ("reach_stacker", "hood_l")])
def test_service_parts_only_in_full(kind, node):
    sp = next(iter(F.starts(kind).values()))[1]
    assert spec.can_be_full(sp) and not spec.is_full(sp)
    assert spec.is_full({**sp, "quality": "full"})
    for split in (False, True):
        lay = F.FRAME.drawn(sp, split)
        required = {node}
        if kind == "reach_truck":
            # The rams mount to the tilting crosshead and the hoses run from the drum.
            required.update(("ram_shift", "ram_fork_tilt", "drum_0", "drum_1"))
        assert required <= {p.node for p in modular.pieces_at(lay, "full")}
        for level in modular.LEVELS:
            assert all(p.node not in required for p in modular.pieces_at(lay, level))


def test_drawer_clears_the_post_before_the_cells_leave():
    lay = F.FRAME.layout(F.starts("reach_truck")["reach_1_6t"][1])
    rig = lay.rig
    assert rig.solve({"battery": 20}).M["tray"][1, 3] == 0
    assert rig.solve({"battery": 100}).M["tray"][1, 3] > 1.15
    assert np.isclose(lay.plan.face - lay.plan.rear, 1.293, rtol=.02)


def test_stacker_locks_only_turn_empty():
    sp = F.starts("reach_stacker")
    for start, expected in (("reach_45t", 0), ("reach_box", 90)):
        rig = F.FRAME.layout(sp[start][1]).rig
        for angle in (0, 30, 60, 90):
            state = rig.solve({"locks": angle})
            assert [v for k, v in state.value.items() if k.startswith("lock_")] == [expected or angle]*4


@pytest.mark.parametrize("kind", ["reach_truck", "reach_stacker"])
def test_rams_pins_and_clearances_over_pairs(kind):
    from itertools import combinations, product
    import math
    from fresing_render.core.vehicles.machine_arm import length

    lay = F.FRAME.layout(next(iter(F.starts(kind).values()))[1])
    rig = lay.rig
    assert not lay.clashes and not rig.impossible()
    sizes = rig.sizes()
    for ram in rig.rams:
        assert rig.rods(ram, *sizes[ram.id]) > 0
    chains = [q for q in rig.lines if q.shape == "chain"]
    lengths = [length(q.path(lay.state.at, lay.pose)) for q in chains]
    if kind == "reach_truck":
        assert len(chains) == 4
    grids = {m.id: np.linspace(m.lo, m.hi, 25) for m in rig.moves}
    for a, b in combinations(grids, 2):
        for u, v in product(grids[a], grids[b]):
            s = rig.solve({**lay.pose, a: u, b: v})
            for ram in rig.rams:
                lo, hi = sizes[ram.id]
                d = math.dist(s.at(*ram.a), s.at(*ram.b))
                assert lo - .0001 <= d <= hi + .0001, (a, u, b, v, ram.id, lo, d, hi)
            for chain, d in zip(chains, lengths):
                assert abs(length(chain.path(s.at, s.p)) - d) < .001
            if kind == "reach_truck":
                x = s.at("reach", rig.nodes["mast"].at)[0]
                assert lay.plan.nose - .040 < x-.060 < x+.060 < lay.tyre["tyre_r"]+.017
                assert s.value["tray"] == 0 or s.value["gate"] == 90
                assert abs(s.value["reel"]*.087*math.pi/180 + s.p["reach"]) < 1e-8
                assert abs(s.value["wheel_rl"] + s.p["steer"]) < 1e-6
                assert min(s.at("mast", rig.nodes["mast"].at)[2] + 2.79 - s.at("mast_2", rig.nodes["mast_2"].at)[2],
                           s.at("mast_2", rig.nodes["mast_2"].at)[2] + 2.774 - s.at("mast_3", rig.nodes["mast_3"].at)[2]) > .35
            else:
                # The head stays plumb. The sliding part keeps the heel shoe
                # inside the outer box, and the carriage rollers stay on the deck rails.
                assert abs(s.M["hang"][2, 2] - 1) < 1e-8
                heel = s.at("boom_2", rig.nodes["boom_2"].at, "boom")[0]
                assert lay.plan.face - .62 - heel - .20 > .7
                assert -.79 < s.value["cab_slide"]-.56 < s.value["cab_slide"]+.56 < 1.33
                assert abs(s.value["hood_l"] + s.value["hood_r"]) < 1e-8


def test_stacker_steering_arms_follow_the_kingpins():
    import math

    lay = F.FRAME.layout(F.starts("reach_stacker")["reach_45t"][1])
    rods = lay.rods["r"]
    assert abs(lay.turns_to() - 62) < .1
    for angle in np.linspace(-lay.turns_to(), lay.turns_to(), 25):
        state = lay.rig.solve({"steer": angle})
        for side in "LR":
            link = rods[side]
            hub = "knuckle_r" + side.lower()
            a = state.at(rods["rack"], link["tie_in"])
            b = state.at(hub, link["tie_out"])
            assert abs(math.dist(a, b) - math.dist(link["tie_in"], link["tie_out"])) < .00001
            assert np.allclose(state.at(link["tie_rod"], link["tie_out"]), b)
            y = lay.rig.nodes[hub].at[1]
            ideal = math.degrees(math.atan2(lay.wheelbase, lay.wheelbase / math.tan(math.radians(abs(angle)))
                                           - y * np.sign(angle))) if angle else 0
            assert abs(abs(state.value[hub]) - ideal) < 2


def test_the_old_boom_does_not_offer_the_modern_engine_bay():
    sp = F.starts("reach_stacker")
    assert not spec.can_be_full(sp["reach_old"][1])
    for role in ("body", "arm", "place"):
        assert not spec.can_be_full({**sp["reach_45t"][1], role: sp["reach_old"][1][role]})


def test_seat_hardware_clears_the_two_decks():
    from fresing_render.core.vehicles.machine_parts._service import driver

    plan = F.FRAME.layout(F.starts("reach_truck")["reach_1_6t"][1]).plan
    x, y = plan.seat
    parts = driver((x-.004, y, plan.floor+.269), 90, .48, cushion_width=.390)
    for part in parts:
        if np.max(abs(part.V[:, 0] - x)) >= plan.room[0] / 2:
            assert part.V[:, 2].min() > plan.deck+.016, part.name


def test_stacker_reaches_first_row_at_rated_height():
    import math

    lay = F.FRAME.layout(F.starts("reach_stacker")["reach_45t"][1])
    rig = lay.rig
    out = next(m.hi for m in rig.moves if m.id == "extend")
    x = 2.50 + lay.tyre["tyre_r"]
    pin = rig.nodes["hang"].at
    # At full extension find the actual angle which puts the box in row one.
    low, high = 0., 65.
    for _ in range(24):
        angle = (low + high) / 2
        state = rig.solve({"raise": angle, "extend": out})
        if state.at("hang", pin)[0] > x:
            low = angle
        else:
            high = angle
    assert math.isclose(state.at("hang", pin)[0], x, abs_tol=.0001)
    locks = [state.at(k, n.at) for k, n in rig.nodes.items() if k.startswith("lock_")]
    assert len(locks) == 4 and all(math.isclose(pt[2], 15.71, rel_tol=.02) for pt in locks)
    assert math.isclose(max(state.at(*p)[2] for p in rig.marks), 18.90, rel_tol=.02)


def test_stacker_stops_the_rotator_before_the_swept_corner_hits():
    lay = F.FRAME.layout(F.starts("reach_stacker")["reach_45t"][1])
    rig = lay.rig

    def turn(angle, **values):
        return rig.solve(dict(lay.pose, turn=angle, **values)).value["frame_turn"]

    # The short, empty frame can turn through the whole arc while travelling.
    assert turn(210) == 210 and turn(-125) == -125
    for side in (-1, 1):
        assert abs(turn(98*side, long=11.985)) < 60
        assert abs(turn(84*side, **{"raise": 0})) < 40
        assert abs(turn(112*side, **{"raise": 59})) < 20
        assert turn(90*side, extend=5, long=11.985, **{"raise": 10}) == 90*side


def test_carriage_cheeks_clear_the_tilt_cylinder_and_fork_bars():
    """The narrow carriage caught its cylinder. The upper fork bar swung into both cheeks at 4 degrees."""
    from machine_hits import solid

    truck = F.starts("reach_truck")["reach_1_6t"][1]
    for width, tilt, side in ((1.14, 0, 0), (1.12, 4, -.05), (1.27, 4, .05)):
        lay = F.FRAME.layout({**truck, "width": width, "to_tilt": tilt, "to_side": side})
        cheeks, moving = [], []
        for pc in lay.full_pieces():
            if pc.node not in ("carriage", "nod", "side", "ram_fork_tilt", "ram_fork_tilt_rod", "ram_shift"):
                continue
            for p in modular.placed(modular.model_of(pc, "full", False, F.BUDGET), pc).parts:
                if p.name == "CARRIAGE CHEEK":
                    cheeks.append(solid(p))
                elif pc.node != "carriage" or p.name == "TILT FOOT":
                    moving.append((p.name, solid(p)))
        assert len(cheeks) == 2 and {"FORK BAR", "CYLINDER", "TILT FOOT"} <= {n for n, _ in moving}
        for cheek in cheeks:
            for name, part in moving:
                assert (cheek ^ part).volume() < 1e-8, (width, tilt, side, name)
