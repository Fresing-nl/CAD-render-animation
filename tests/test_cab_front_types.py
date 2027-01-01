"""1017n1. Exercise the same choices as the vehicle page."""
import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import person_rig as rig, props_detail
from fresing_render.core.vehicles import cab_kit, cab_things, cab_room as R, kit, looks, page, parts, spec

SECS = 150


def fitted(r, want, **fields):
    stands, no = R.filled(r, want, lambda slot, m: fields.get(slot, {}))
    assert not no
    return {s.place.slot: s for s in stands}


def tree(st, t=0., only=None):
    m = st.part.make(st.v.at("full", True))
    ps = parts.opened(m.parts, m.doors, dict.fromkeys(m.doors, t))
    q = kit.join([p for p in ps if not only or p.name.startswith(only)])
    return BVHTree.FromPolygons(q.V+st.place.at, q.T, all_triangles=True)


def test_mix_on_page():
    p = page.Page(spec.new("truck", design="truck_long_round", cab="high", seed=3))
    assert p.quality("full")
    assert p.choose("in_wheel", "slotted_wheel"), p.said
    assert p.choose("in_wheel_column", "boot"), p.said
    assert p.choose("in_driver_seat", "head_seat"), p.said
    assert p.choose("in_driver_seat_base", "swivel"), p.said
    assert p.choose("in_driver_seat_arm", "long"), p.said
    assert p.choose("in_levers", "stick_shift"), p.said
    assert "column" in p.why_not("in_passenger_seat", "double_seat")
    assert "day cab" in p.why_not("in_levers_console", "table")
    assert spec.read(spec.write(p.sp)) == p.sp
    assert p.quality("") and p.quality("full")
    assert p.sp["in_driver_seat_arm"] == "long"
    for field, picks in (("in_dashboard", ("work_dashboard", "split_dash", "comfort_dashboard")),
                         ("in_instruments", ("glass_gauges", "work_instruments", "pods_gauges")),
                         ("in_linings", ("pressed_card", "padded_card", "work_linings"))):
        for pick in picks:
            assert not p.why_not(field, pick)
            assert p.choose(field, pick), p.said
    assert not spec.problems(p.sp)
    assert p.choose("cab_set", "comfort")
    assert "in_driver_seat_base" not in p.sp


def test_new_catalogue_and_materials():
    expected = {"wheel": 6, "instruments": 4, "dashboard": 6, "driver_seat": 4, "passenger_seat": 5,
                "linings": 4, "levers": 5, "tunnel": 6}
    fs = {f.id: f for f in R.fields({})}
    for name, count in expected.items():
        field = fs["in_"+name]
        assert field.ids()[0] == "standard"
        additions = {m.choice for m in R._modules()["in_"+name] if not m.weight}
        assert len(additions) >= count and additions.issubset(field.ids())
    r = R.room("long_round", "high")
    for slot, key, field, n in (("wheel", "thin_wheel", "column", 3), ("driver_seat", "high_seat", "base", 4),
                                ("driver_seat", "low_seat", "arm", 4), ("levers", "stalk_shift", "console", 6)):
        st = fitted(r, {"in_"+slot:key})["in_"+slot]
        assert len(next(f for f in st.part.fields if f.id == field).ids()) == n
        assert st.v.material in looks.KEYS
    assert R.choose(R.places(R.room("town", "crew"))["in_rear_seats"])[0] is not None


def test_sewn_inlay_and_seat_travel():
    r = R.room("long_round", "high")
    for base, arm in (("open", "short"), ("air", "pod"), ("box", "long"), ("swivel", "long")):
        st = fitted(r, {"in_driver_seat":"head_seat", "in_levers":"stalk_shift"},
                    in_driver_seat=dict(base=base, arm=arm, material="cab_suede", sewing="diamonds"))
        seat = st["in_driver_seat"]
        model = seat.part.make(seat.v.at("full", True))
        assert kit.triangles(model.parts) <= 45000
        assert any(p.name == "BACK INLAY THREAD" and p.node == "back" and p.mat == "cab_suede" for p in model.parts)
        for t in (0., .5, 1.):
            moved = parts.opened(model.parts, model.doors, dict.fromkeys(model.doors, t))
            assert min(q.V[:, 0].min() for q in moved) >= -seat.v.back-.001
            assert not tree(seat, t).overlap(tree(st["in_levers"], t))


@pytest.mark.parametrize("side", ("left", "right"))
def test_boot_pedals_and_gauges(side):
    r = R.room("long_round", "high", side)
    for column in ("boot", "lift"):
        st = fitted(r, {"in_wheel":"thin_wheel", "in_instruments":"pods_gauges"},
                    in_wheel={"column":column})
        wheel = tree(st["in_wheel"])
        assert not wheel.overlap(tree(st["in_instruments"]))
        for step in (0., .5, 1.):
            assert not wheel.overlap(tree(st["in_pedals"], step))


@pytest.mark.parametrize("side", ("left", "right"))
def test_seated_person(side):
    r = R.room("long_round", "high", side)
    person = rig.Figure()
    pose = person.rest()
    pose.local["pelvis"] = rig.rz(np.pi/2)
    pose.pelvis += np.subtract(r.hip, (person.hip(pose, "l")+person.hip(pose, "r"))/2)
    hand = "r" if r.hand == 1 else "l"
    for m in R._modules()["in_wheel"]:
        if m.weight:
            continue
        st = fitted(r, {"in_wheel":m.choice})["in_wheel"]
        rim = next(q for q in m.make(st.v).parts if q.name == "STEERING RIM")
        for arm, sign in (("l", 1), ("r", -1)):
            grip = rim.V[(sign*rim.V[:, 1]).argmax()]+st.place.at
            wrist = grip+.075*person.k*rig.unit(person.shoulder(pose, arm)-grip)
            assert person.arm_ik(pose, arm, wrist) < .001, m.id
    for m in R._modules()["in_levers"]:
        if m.weight:
            continue
        st = fitted(r, {"in_levers":m.choice, "in_driver_seat":"head_seat"})
        control = "in_driver_seat" if m.choice == "seat_shift" else "in_levers"
        for slot in (control, "in_pedals"):
            item = st[slot]
            model = item.part.make(item.v.at("full", True))
            if slot == control:
                assert any(q.name == "SELECTOR GRIP" for q in model.parts)
            for step in (0., .5, 1.):
                for q in parts.opened(model.parts, model.doors, dict.fromkeys(model.doors, step)):
                    if q.name == "SELECTOR GRIP":
                        grip = q.V.mean(0)+item.place.at
                        wrist = grip+.075*person.k*rig.unit(person.shoulder(pose, hand)-grip)
                        assert person.arm_ik(pose, hand, wrist) < .001, m.id
                    if q.name in ("BRAKE PAD", "ACCELERATOR PAD"):
                        toe = q.V[q.V[:, 2].argmax()]+item.place.at
                        toe[1] = q.V[:, 1].mean()+item.place.at[1]
                        pitch = np.arcsin((toe[2]-r.floor-.010)/(.272*person.k))
                        foot = rig.rz(np.pi/2) @ rig.rx(-pitch)
                        ankle = toe+foot @ (np.array((0, .212, props_detail.ANKLE_H))*person.k)
                        assert person.leg_ik(pose, "r", ankle, foot) < .001
                        assert person.fk(pose)["r_shin"][0][0]+.08 < r.dash


def test_pod_rides_on_the_pan():
    for side in ("left", "right"):
        r = R.room("long_round", "high", side)
        for base in ("swivel", "air"):
            st = fitted(r, {"in_levers": "seat_shift", "in_driver_seat": "sport_seat"},
                        in_driver_seat={"base": base}, in_levers={"console": "cups"})
            seat = st["in_driver_seat"]
            model = seat.part.make(seat.v.at("full", True))
            assert model.doors["selector"].on == "lift"
            assert next(p.node for p in model.parts if p.name == "POD BRIDGE") == "lift"
            for t in (0., .5, 1.):
                assert not tree(seat, t, ("POD", "SELECTOR")).overlap(tree(st["in_levers"], t))


def test_accessories_keep_their_mounts():
    r = R.room("electric", "day")
    for place, choices in (("console", dict(in_levers="short_shift", in_levers_console="tray")),
                           ("pocket", dict(in_linings="pressed_card"))):
        item = next(k for k, t in cab_things.catalogue().items() if place in t.places.split())
        order = {"cab_items": [[item, {"place":place}]]}
        assert cab_things.fit(r, {**order, **choices})[1]
        assert not cab_things.fit(r, order)[1]
        fits, refused = cab_things.fit(r, {**choices, "cab_load":"full"})
        assert not refused and all(f.place.name != place for f in fits)


@pytest.mark.parametrize("kind", list(cab_kit.cabs()))
def test_front_choices_in_each_room(kind):
    for size in cab_kit.cabs()[kind].sizes:
        for side in ("left", "right"):
            r = R.room(kind, size.id, side)
            for slot, modules in R._modules().items():
                for m in modules:
                    if m.weight or slot not in R.INSIDE:
                        continue
                    want = {slot: m.choice}
                    if slot == "in_tunnel" or m.choice == "double_seat":
                        want["in_levers"] = "stalk_shift"
                    stands, no = R.filled(r, want)
                    if no:
                        assert all(key.startswith("in_") and len(why) > 20 for key, why in no)
                    else:
                        assert next(s.part for s in stands if s.place.slot == slot).choice == m.choice


def test_dials_light_and_read_clockwise():
    r = R.room("long_round", "high")
    for kind in ("rings", "pods", "hybrid", "glass"):
        for power in ("on", "off"):
            st = fitted(r, {"in_instruments": kind+"_gauges"}, in_instruments={"power":power})["in_instruments"]
            model = st.part.make(st.v.at("full", True))
            assert bool(model.lamps) == (power == "on")
            assert {p.lamp for p in model.parts if p.lamp} == {l.name+":source" for l in model.lamps}
            if kind != "glass":
                ticks = [p.V[:, 1].mean() for p in model.parts if p.name == "SPEED TICK"]
                assert ticks[0] > ticks[12] > ticks[-1]  # Driver looks along +X, left is +Y.


def test_full_turn_and_speed_reading():
    from mathutils import Matrix, Vector
    r = R.room("long_round", "high")
    for kind in ("flat", "dish", "thin", "wing", "padded", "slotted"):
        stands = fitted(r, dict(in_wheel=kind+"_wheel", in_instruments="glass_gauges"))
        wheel = stands["in_wheel"]
        assembly = wheel.part.make(wheel.v.at("full", True))
        rim = kit.join([p for p in assembly.parts if p.node != "body"])
        fixed = [tree(stands[k]) for k in ("in_instruments", "in_stalks", "in_dashboard")]
        for angle in range(0, 360, 15):
            turn = np.array(Matrix.Rotation(np.radians(angle), 3, Vector(assembly.steer[1])))
            vertices = rim.V @ turn.T + wheel.place.at
            moving = BVHTree.FromPolygons(vertices, rim.T, all_triangles=True)
            assert all(not moving.overlap(t) for t in fixed), (kind, angle)
        gauge = stands["in_instruments"]
        speed = next(q for q in gauge.part.make(gauge.v).parts
                     if q.name == "READOUT" and np.ptp(q.V[:, 2]) > .033)
        straight = BVHTree.FromPolygons(rim.V+wheel.place.at, rim.T, all_triangles=True)
        for point in speed.V[::12]+gauge.place.at:
            ray = Vector(point)-Vector(r.eye)
            assert straight.ray_cast(Vector(r.eye), ray.normalized(), ray.length)[0] is None


def test_belt_and_lid_clearances():
    for kind, size, cover in (("town", "crew", "standard"), ("old_bonnet", "day", "doghouse_deck"),
                              ("site", "day", "hump_deck")):
        want = {"in_driver_seat": "head_seat", "in_levers": "stalk_shift"}
        if cover != "standard":
            want["in_tunnel"] = cover
        stands = fitted(R.room(kind, size), want)
        lid = tree(stands["in_tunnel"])
        for t in (0., .5, 1.):
            assert not tree(stands["in_driver_seat"], t).overlap(lid), (kind, t)


def test_roof_clearance_reason():
    for slot in ("in_driver_seat", "in_passenger_seat"):
        _, refused = R.filled(R.room("old_bonnet", "day"), {slot: "high_seat"})
        assert any(key == slot and "1295 mm" in why and "low back" in why for key, why in refused)
        fitted(R.room("old_bonnet", "sleeper"), {slot: "high_seat"})


def test_new_bases_use_the_frame_sleeves_and_the_cover_wraps_the_shell():
    r = R.room("long_round", "high")
    for base in ("open", "box", "swivel", "air"):
        st = fitted(r, {"in_driver_seat": "high_seat"}, in_driver_seat=dict(base=base, material="cab_twill"))["in_driver_seat"]
        model = st.part.make(st.v.at("full", True))
        bolts = [p for p in model.parts if p.name.endswith("FLOOR BOLT")]
        assert len(bolts) == 4
        for p in bolts:
            x, y = ((p.V.min(0) + p.V.max(0))/2)[:2]
            assert min(np.hypot(x-u, abs(y)-v) for u, v in ((-.093, .138), (.355, .176))) < .0001
        assert next(p for p in model.parts if p.name == "BACK SHELL").mat == "cab_twill"
