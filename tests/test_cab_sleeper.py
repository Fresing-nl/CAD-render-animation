"""1017b3 · Full cab furniture, in metres relative to each slot."""

SECS = 114      # until a run has recorded it (task 1022)

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import cab_kit, cab_room as room, kit, looks, parts

SLOTS = ("in_bunk_low", "in_bunk_high", "in_under_bunk", "in_back_wall",
         "in_curtains", "in_lockers_front", "in_lockers_rear")
CABS = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]


def choices(r, trim):
    return {i: ("plain_bunk" if i == "in_bunk_low" and trim == "work" else i[3:] + "_" + trim)
            for i in SLOTS if i in room.places(r)}


def test_all_seven_choices_are_independent():
    for trim in ("work", "comfort", "show"):
        for size in ("high", "sleeper"):
            r = room.room("long_round", size)
            want = choices(r, trim)
            stands, refused = room.filled(r, want)
            assert not refused
            assert {s.place.slot: s.part.choice for s in stands if s.place.slot in want} == want


@pytest.mark.parametrize("kind,size", CABS[:4])
def test_all_furniture_fits(kind, size):
    check_all_furniture_fits(kind, size)


def check_all_furniture_fits(kind, size):
    for drive in ("left", "right"):
        r = room.room(kind, size, drive)
        for trim in ("work", "comfort", "show"):
            want = choices(r, trim)
            stands, refused = room.filled(r, want)
            assert not refused
            total = 0
            for st in stands:
                if st.place.slot not in want:
                    continue
                assert st.part.choice == want[st.place.slot]
                model = st.part.make(st.v.at("full", True))
                assert not room.misplaced(st.part, st.place, r, model=model)
                assert 0 < kit.triangles(model.parts) <= 45_000
                total += kit.triangles(model.parts)
                assert {p.node for p in model.parts} - {"body"} == set(model.doors)
                assert all(p.mat in looks.KEYS and p.name.isupper() for p in model.parts)
                if st.place.slot == "in_bunk_low":
                    pillow = next(p for p in model.parts if p.name == "BUNK PILLOW")
                    assert pillow.V[:, 1].mean()*r.hand > .4
                if st.place.slot == "in_under_bunk":
                    cold = next(p for p in model.parts if p.name == "FRIDGE FLOOR")
                    assert max(cold.V[:, 1]*r.hand) < -r.tunnel_half
            assert total <= 350_000 * len(SLOTS) / len(room.INSIDE)


@pytest.mark.parametrize("size", ("sleeper", "high", "extra_high"))
def test_travel_and_latches(size):
    r = room.room("long_round", size)
    stands, _ = room.filled(r, choices(r, "show"))
    for st in stands:
        if st.place.slot not in SLOTS:
            continue
        model = st.part.make(st.v.at("full", True))
        for p in model.parts:
            assert not kit.loops(kit.weld(p.V, p.T)[1]), p.name
        for f in (.25, .5, .75, 1):
            moved = parts.opened(model.parts, model.doors, dict.fromkeys(model.doors, f))
            points = np.concatenate([p.V for p in moved]) + st.place.at
            assert r.inside(points, slack=.004).all(), st.place.slot
        moved_by_name = {p.name: p for p in moved}
        if "lift" in model.doors:
            pad = moved_by_name["BUNK MATTRESS"]
            assert pad.V[:, 2].max() > .5
        if "drawer" in model.doors:
            handle = moved_by_name["DRAWER PULL"]
            assert handle.V[:, 0].min() > st.place.deep + .20
            assert model.doors[handle.node].on == "drawer"
        if "lid_0" in model.doors:
            assert model.doors["catch_0"].on == "lid_0"
            assert moved_by_name["LOCKER CATCH"].V[:, 2].mean() > .10


def surface(meshes, at=(0, 0, 0)):
    offsets = np.cumsum([0] + [len(p.V) for p in meshes])
    vertices = np.concatenate([p.V for p in meshes]) + at
    triangles = np.concatenate([p.T + i for p, i in zip(meshes, offsets)])
    return BVHTree.FromPolygons(vertices.tolist(), triangles.tolist(), all_triangles=True)


@pytest.mark.parametrize("kind,size", [("old_bonnet", "sleeper"), ("site", "sleeper_low"), ("electric", "high")])
def test_raising_the_bed_and_pulling_out_the_drawer(kind, size):
    r = room.room(kind, size)
    stands, _ = room.filled(r)
    slots = ("in_driver_seat", "in_passenger_seat", "in_back_wall", "in_bunk_low", "in_curtains", "in_under_bunk")
    models = {st.place.slot: (st.part.make(st.v.at("full", True)), st.place.at)
              for st in stands if st.place.slot in slots}
    bed, origin = models["in_bunk_low"]
    wall, at = models["in_back_wall"]
    lining = [p for p in wall.parts if p.name == "BACK LINING"]
    flanges = [p for p in bed.parts if p.name == "BERTH WALL FLANGE"]
    assert len(flanges) == 2
    for flange in flanges:
        # Fixed wall plates must touch the lining, without sinking into it.
        assert surface([flange], origin).overlap(surface(lining, at))
        assert flange.V[:, 0].min()+origin[0] == pytest.approx(max(p.V[:, 0].max() for p in lining)+at[0])
    for f in (0, .25, .5, .75, 1):
        tree = {}
        for slot, (m, at) in models.items():
            meshes = parts.opened(m.parts, m.doors, dict.fromkeys(m.doors, f))
            tree[slot] = surface([p for p in meshes if p.name != "BERTH WALL FLANGE"], at)
        for seat in ("in_driver_seat", "in_passenger_seat"):
            assert not tree[seat].overlap(tree["in_under_bunk"]), (seat, f)
        for side in ("in_back_wall", "in_curtains"):
            assert not tree[side].overlap(tree["in_bunk_low"]), (side, f)


def test_a_sleeping_driver_fits_between_the_ends():
    from fresing_render.core import props_detail as people
    # Lay the app's 1.75 m figure on its back with arms along the body.
    person = np.array([q for shape in people.person(1.75, {}, helmet=False) for q in people._points(shape)])
    for size in ("sleeper", "high", "extra_high"):
        r = room.room("long_round", size)
        for st in room.filled(r)[0]:
            if st.place.slot in ("in_bunk_low", "in_bunk_high"):
                meshes = st.part.make(st.v.at("full", False)).parts
                bed = next(p for p in meshes if p.name == "BUNK MATTRESS")
                if st.place.slot == "in_bunk_low":
                    pillow = next(p for p in meshes if p.name == "BUNK PILLOW")
                    assert surface([bed]).overlap(surface([pillow]))
                d, w, _ = np.ptp(bed.V, axis=0)
                assert d > np.ptp(person[:, 0]) and w > np.ptp(person[:, 2])
                centre = (bed.V.min(0) + bed.V.max(0))/2
                lying = person[:, [0, 2, 1]] * (1, 1, -1)
                lying += (centre[0], -.875, bed.V[:, 2].max() - lying[:, 2].min())
                assert r.inside(lying + st.place.at).all()


def test_mixed_choices_and_cloth_survive_a_round_trip():
    from fresing_render.core.vehicles import spec, truck_frame
    truck = spec.new("truck", design="truck_long_round", cab="high", quality="full", drive="right")
    truck = spec.change(truck, in_curtains="curtains_show", in_bunk_low="bunk_low_comfort",
                        in_under_bunk="under_bunk_work")
    truck = spec.change(truck, in_curtains_colour="bunk_ivory", in_curtains_folds="drawn")
    layout = truck_frame.FRAME.layout(spec.read(spec.write(truck)))
    stands, refused = layout.inner
    assert not refused
    got = {st.place.slot: st for st in stands}
    assert got["in_bunk_low"].part.id == "bunk_low_comfort"
    assert got["in_under_bunk"].part.id == "under_bunk_work"
    st = got["in_curtains"]
    curtains = [p for p in st.part.make(st.v.at("full", True)).parts if p.name == "PRIVACY CURTAIN"]
    assert len(curtains) == 2 and all(p.mat == "bunk_ivory" for p in curtains)
    assert all(p.V[:, 1].min() < 0 < p.V[:, 1].max() for p in curtains)
    assert not room.misplaced(st.part, st.place, layout.room, st.v)


def test_sleeper_fittings_leave_the_driver_room_at_the_door_and_wheel():
    """Sweep a seated person sideways through the opening, past the tied curtains."""
    from fresing_render.core import props_detail as people
    pose = {side+bone: angle for side in ("l_", "r_") for bone, angle in (
        ("thigh", (92, 3, 0)), ("shin", 67), ("foot", -25), ("arm", (31, 6, 0)),
        ("forearm", 59), ("fingers", .6))}
    shapes, bones, _ = people._raw_person(pose, "WORKSHOP", False, False, 0, people.DETAILED)
    hip = (bones["l_thigh"][0]+bones["r_thigh"][0])/2

    def driver(points):
        # The person faces -y. In the cab one faces +x.
        p = (np.array(points) - hip)*(1.75/people.REST_HEIGHT)
        return p[..., [1, 0, 2]]*(-1, 1, 1)
    body = driver([p for shape in shapes for p in people._points(shape)])
    for size in ("sleeper", "high", "extra_high"):
        for drive in ("left", "right"):
            r = room.room("long_round", size, drive)
            xyz = body + r.hip
            for sign, side in ((1, "l_"), (-1, "r_")):
                wrist, _, fingers = bones[side+"hand"]
                palm = driver((wrist+fingers)/2) + r.hip
                rim = np.array(r.wheel) + (0, sign*room.DRIVER["wheel_r"], 0)
                assert np.linalg.norm(palm-rim) < .05
            assert np.min(xyz[:, 2]) >= r.floor
            door = r.doors["door_fl"]  # The room gives one x,z outline for the pair.
            # Odd crossings of the outline on a horizontal ray.
            x, _, z = xyz.T
            inside = np.zeros(len(x), bool)
            outline = door["outline"]
            for (a, b), (c, d) in zip(outline, outline[1:]+outline[:1]):
                if b != d:
                    inside ^= ((b > z) != (d > z)) & (x < a+(z-b)*(c-a)/(d-b))
            assert inside.all(), (size, drive, xyz[~inside][0])
            for st in room.filled(r)[0]:
                if st.place.slot not in SLOTS:
                    continue
                for p in st.part.make(st.v.at("full", False)).parts:
                    v = p.V + st.place.at
                    if np.max(v[:, 0]) < x.min() or np.min(v[:, 2]) > z.max():
                        continue
                    lo, hi = v.min(0), v.max(0)
                    in_path = (x >= lo[0]) & (x <= hi[0]) & (z >= lo[2]) & (z <= hi[2])
                    assert not np.any(in_path & (xyz[:, 1]*r.hand <= max(v[:, 1]*r.hand))), p.name
