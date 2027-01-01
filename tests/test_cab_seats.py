"""1017b2 · seat options, attachments, stops and occupant space."""

SECS = 142      # until a run has recorded it (task 1022)

import json

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit, cab_room as room, kit, modular, spec, truck_frame
from fresing_render.core.vehicles.parts import opened

FRONT = ("in_driver_seat", "in_passenger_seat")
CREW = "in_rear_seats"
SETS = ("plain_seat", "comfort_seat", "show_seat")


def seat(r, slot, family, **own):
    place = room.places(r)[slot]
    m, why = room.choose(place, family)
    assert m, why
    return m.make(room.values_at(m, place, r, own).at("full", True))


def test_sets_mix_in_one_truck():
    r = room.room("town", "crew", "right")
    for slot in (*FRONT, CREW):
        assert set(SETS) <= {m.choice for m in room.SHELF.list("inner") if m.slot == slot}
    choices = dict(zip((*FRONT, CREW), SETS))
    stands, refused = room.filled(r, choices)
    assert not refused
    assert {st.place.slot: st.part.choice for st in stands if st.place.slot in choices} == choices


def named(ps, label):
    return next(p for p in ps if p.name == label)


def tree(p):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(p.V.tolist(), p.T.tolist(), all_triangles=True)


def test_malformed_seat_choices_are_reported_on_read():
    saved = json.loads(spec.write(spec.new("truck", design="truck_town", seed=3)))
    for slot in (*FRONT, CREW):
        for bad in (["comfort_seat"], {"cover": "sand"}):
            sp = spec.read(json.dumps({**saved, slot: bad}))
            assert spec.problems(sp)
            assert truck_frame.FRAME.layout(sp).one(slot) == room.STANDARD
            assert not any(f.id.startswith(slot + "_") for f in room.fields(sp))


def test_choices_round_trip_and_moving_chain():
    sp = spec.new("truck", design="truck_long_round", seed=3, quality="full")
    sp = spec.change(sp, drive="right")
    baseline = truck_frame.FRAME.layout(sp)
    sp = spec.change(sp, in_driver_seat="comfort_seat", in_passenger_seat="show_seat")
    sp = spec.change(sp, in_driver_seat_web="red", in_driver_seat_cover="sand", in_passenger_seat_armrest="no")
    saved = spec.read(spec.write(sp))
    assert not spec.problems(saved)
    lay = truck_frame.FRAME.layout(saved)
    pieces = {p.prefix: p for p in lay.full_pieces() if p.prefix in {s + "." for s in FRONT}}
    models = [modular.placed(p.module.make(p.v.at("full", True)), p) for p in (pieces[s + "."] for s in FRONT)]
    d, p = models
    assert named(d.parts, "CUSHION CENTRE").mat == "seat_sand"
    assert named(d.parts, "SEAT BELT").mat == "belt_red"
    assert named(p.parts, "SEAT BELT").mat == "belt_web"
    assert named(p.parts, "CUSHION CENTRE").mat == "hide_claret"
    assert d.doors["in_driver_seat.arm"].on == "in_driver_seat.back"
    assert d.doors["in_driver_seat.back"].on == "in_driver_seat.lift"
    assert d.doors["in_driver_seat.lift"].on == "in_driver_seat.runner"
    assert "in_passenger_seat.arm" not in p.doors
    assert not any(q.kind == "inside" for q in lay.pieces())
    assert [(p.key, p.at, p.turn) for p in lay.pieces()] == [(p.key, p.at, p.turn) for p in baseline.pieces()]


CABS = [(k.id, s.id) for k in cab_kit.cabs().values() for s in k.sizes]


@pytest.mark.parametrize("kind,size", CABS[:6])
def test_fit_and_travel(kind, size):
    check_fit_and_travel(kind, size)


def check_fit_and_travel(kind, size):
    """Both hands, all sets, including the space taken up by the old box under the bunk."""
    for drive in ("left", "right"):
        r = room.room(kind, size, drive)
        for slot, hand in zip(FRONT, (r.hand, -r.hand)):
            place = room.places(r)[slot]
            for family in SETS:
                model = seat(r, slot, family)
                assert 0 < kit.triangles(model.parts) <= modular.FULL_MOST["inside"]
                belt = named(model.parts, "SEAT BELT")
                assert np.ptp(belt.V[:, 1]) == pytest.approx(.048)
                assert belt.V[:, 1].mean() * hand > .22
                assert named(model.parts, "BUCKLE").V[:, 1].mean() * hand < -.22
                assert len(model.parts) == len({p.name for p in model.parts})
                assert set(model.doors) == {p.node for p in model.parts} - {"body"}
                assert ("squab" in model.doors) == (slot == FRONT[1])
                assert ("arm" in model.doors) == (family != "plain_seat")
                # The different covers share a frame. Check loaded and extended limits.
                for amount in (0., .5, 1.):
                    ps = opened(model.parts, model.doors, dict.fromkeys(model.doors, amount))
                    points = np.concatenate([p.V for p in ps])
                    lo, hi = np.array(place.box).T
                    assert (points >= lo - .0001).all() and (points <= hi + .0001).all()
                    low = points[points[:, 2] < r.tunnel_top - r.floor]
                    assert (abs(low[:, 1] + place.at[1]) >= r.tunnel_half).all()
                    assert r.inside(points + place.at, slack=.0001).all()
                    assert not tree(named(ps, "TRACK RELEASE")).overlap(tree(named(ps, "AIR VALVE")))
                    if r.bunk:
                        dims, at = room.laid(r.body, r.given)["BUNK BASE"]
                        assert points[points[:, 2] < at[2] + dims[2] / 2 - r.floor, 0].min() + place.at[0] > at[0] + dims[0] / 2


@pytest.mark.parametrize("family", SETS)
def test_four_crew_places_are_separate_and_supported(family):
    r = room.room("town", "crew")
    model = seat(r, CREW, family)
    assert kit.triangles(model.parts) <= modular.FULL_MOST["inside"]
    pan = tree(named(model.parts, "BENCH PAN"))
    previous = -1.
    for i in range(1, 5):
        prefix = f"PLACE {i} "
        points = np.concatenate([p.V for p in model.parts if p.name.startswith(prefix)])
        assert points[:, 1].min() > previous
        previous = points[:, 1].max()
        assert pan.overlap(tree(named(model.parts, prefix + "BACK FRAME")))
        assert named(model.parts, prefix + "LAP BELT").mat == "belt_web"
        button = named(model.parts, prefix + "BUCKLE BUTTON")
        assert np.allclose(model.doors[button.node].pivot, button.V.mean(0))
    assert len({p.node for p in model.parts if p.name.endswith("HEAD REST")}) == 4


def test_seat_hardware_and_closed_outward_faces():
    r = room.room("long_square", "day")
    m = seat(r, FRONT[0], "show_seat")
    assert m.doors["runner"].far == (-.12, 0, 0)
    for f in (0., .25, .5, .75, 1.):
        ps = opened(m.parts, m.doors, {"runner": f, "lift": f})
        for side in ("LEFT", "RIGHT"):
            assert not tree(named(ps, side + " RUNNER")).overlap(tree(named(ps, side + " REAR FLOOR BOLT")))
        assert np.allclose(named(ps, "SEAT BELT").V - named(m.parts, "SEAT BELT").V, (-.12 * f, 0, .045 * f))
        assert named(ps, "LEFT FLOOR RAIL").V[:, 2].min() == pytest.approx(0.)
    for model in (m, seat(r, FRONT[1], "show_seat"), seat(room.room("town", "crew"), CREW, "show_seat")):
        for p in model.parts:
            assert not kit.loops(kit.weld(p.V, p.T)[1]), p.name
            a, b, c = (p.V[p.T] - p.V.mean(0)).transpose(1, 0, 2)
            assert np.einsum("ij,ij->", a, np.cross(b, c)) > 0, p.name
            face = np.cross(b - a, c - a)
            assert (np.einsum("ijk,ik->ij", p.N[p.T], face) >= -1e-9).all(), p.name


def test_driver_reaches_controls_with_heels_on_floor():
    from fresing_render.core.person_rig import Figure
    # Figure faces -Y, cab faces +X. The wrist lies a palm length behind the rim.
    fig = Figure()
    for drive in ("left", "right"):
        for size in cab_kit.cabs()["long_round"].sizes:
            r = room.room("long_round", size.id, drive)
            places = room.places(r)
            bunk = places["in_bunk_low"]
            assert bunk.wide >= fig.height and bunk.deep >= .50
            # A half-metre shoulder span through the opening, head lowered to sit.
            door = r.doors["door_fl"]
            assert door["front"] - door["rear"] >= .50
            assert door["low"] < r.floor and door["high"] > r.eye[2] + .14
            pose = fig.rest()
            pose.pelvis = np.array([0., 0., r.hip_high + .04 * fig.k])
            for side, sign in (("l", 1), ("r", -1)):
                # The ankle is 60 mm in front of the heel on the unscaled rig.
                ankle = (sign * .105, r.hip[0] - r.heel[0] - .060 * fig.k, .085 * fig.k)
                wrist = (sign * room.DRIVER["wheel_r"], r.hip[0] - r.wheel[0] + .076, r.wheel[2] - r.floor)
                assert fig.leg_ik(pose, side, ankle, np.eye(3)) < .001
                foot = fig.sole_points(pose, side)
                assert np.allclose(foot["heel"], (sign * .105, r.hip[0] - r.heel[0], 0))
                sole = [(r.hip[0] - y, r.hip[1] + x, r.floor + z) for x, y, z in foot.values()]
                assert r.inside(sole, slack=.0001).all()
                assert fig.arm_ik(pose, side, wrist) < .001
                knee = fig.fk(pose)[side + "_shin"][0]
                assert -knee[1] + .065 < r.dash - r.hip[0]
                for family in SETS:
                    cushion = named(seat(r, FRONT[0], family).parts, "CUSHION CENTRE")
                    assert tree(cushion).find_nearest((-knee[1], knee[0], knee[2]))[3] > .065
            assert places["in_pedals"].wide / 2 > .105 + .05
            lever = places["in_levers"]
            wrist = (lever.at[1] - r.hip[1], r.hip[0] - lever.at[0] + .06, lever.at[2] + lever.high - r.floor)
            assert fig.arm_ik(pose, "r" if r.hand == 1 else "l", wrist) < .001
