"""1017b4. The eight choices are independent, including in the narrow footwell."""

SECS = 189      # until a run has recorded it (task 1022)

import bpy
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit, kit, looks, parts
from fresing_render.core.vehicles import cab_room as room

SLOTS = ("floor", "tunnel", "pedals", "levers", "linings", "roof", "lamps", "things")
SETS = ("work", "comfort", "show")
CABS = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]


def test_choices():
    fields = {f.id: f for f in room.fields({})}
    for slot in SLOTS:
        assert {f"{style}_{slot}" for style in SETS} <= set(fields[f"in_{slot}"].ids())


@pytest.mark.parametrize("kind,size", CABS[:4])
@pytest.mark.parametrize("drive", ("left", "right"))
def test_fit_and_travel(kind, size, drive):
    check_fit_and_travel(kind, size, drive)


def check_fit_and_travel(kind, size, drive):
    r = room.room(kind, size, drive)
    for style in SETS:
        choices = {"in_" + s: style + "_" + s for s in SLOTS}
        stands, refused = room.filled(r, choices)
        assert not refused
        assert choices.items() <= {st.place.slot: st.part.choice for st in stands}.items()
        total = 0
        for st in stands:
            slot, p = st.place.slot, st.place
            if slot not in choices:
                continue
            m = st.part.make(st.v.at("full", True))
            assert not room.misplaced(st.part, p, r, model=m)
            n = kit.triangles(m.parts)
            assert 0 < n <= 45_000
            total += n
            assert all(q.mat in looks.KEYS and q.name.isupper() for q in m.parts)
            assert {q.node for q in m.parts} - {"body"} == set(m.doors)
            if slot == "in_lamps":
                assert {lamp.fn for lamp in m.lamps} == {"cab", "pos"}
                assert {lamp.name for lamp in m.lamps} == {q.lamp.split(":")[0] for q in m.parts if q.lamp}
            if slot == "in_floor":
                pan = next(q for q in m.parts if q.name == "FOOT PAN")
                assert pan.V[:, 0].max() + p.at[0] > r.heel[0] + 0.20
            if slot not in ("in_pedals", "in_levers"):
                continue
            assert p.at[1] * r.hand > 0
            for share in (0, 0.5, 1):
                posed = parts.opened(m.parts, m.doors, dict.fromkeys(m.doors, share))
                points = np.concatenate([q.V for q in posed]) + p.at
                assert r._in(points).max() < 0.004
                if slot == "in_pedals":
                    assert points[:, 2].min() >= r.floor - 1e-5
                    assert np.abs(points[:, 1]).min() > r.tunnel_half
                    brake, throttle = [next(q.V for q in posed if q.name == name + " PAD") for name in ("BRAKE", "ACCELERATOR")]
                    assert brake[:, 1].min() > throttle[:, 1].max()
                    assert max(brake[:, 0].max(), throttle[:, 0].max()) < 0.23
                else:
                    for grip in ("SELECTOR GRIP", "PARK GRIP"):
                        pts = next(q.V for q in posed if q.name == grip) + p.at
                        assert np.linalg.norm(pts - r.shoulder, axis=1).min() <= r.reach
        assert total < 100_000  # reserve over 250k for the rest of the interior


def test_mixed_choices_and_colour_on_truck():
    from fresing_render.core.vehicles import spec, truck_frame

    sp = spec.new(
        "truck",
        design="truck_long_round",
        cab="high",
        drive="right",
        quality="full",
        in_floor="comfort_floor",
        in_floor_accent="wear_blue",
        in_levers="show_levers",
    )
    layout = truck_frame.FRAME.layout(spec.read(spec.write(sp)))
    fitted, refused = layout.inner
    assert not refused
    got = {st.place.slot: st for st in fitted}
    assert got["in_floor"].v.accent == "wear_blue"
    assert got["in_levers"].part.id == "show_levers"
    assert got["in_pedals"].part.id == "work_pedals"
    assert got["in_levers"].place.at[1] < 0 and got["in_pedals"].place.at[1] < 0


@pytest.mark.parametrize("size", ("sleeper", "high", "extra_high"))
@pytest.mark.parametrize("drive", ("left", "right"))
def test_seated_reach(size, drive):
    """Pose the app's standard person at the survey hip. Reach each control separately."""
    from fresing_render.core import person_rig as rig
    from fresing_render.core import props_detail

    r = room.room("long_round", size, drive)
    person = rig.Figure()
    pose = person.rest()
    pose.local["pelvis"] = rig.rz(np.pi / 2)  # figure forward (-Y) to cab forward (+X)
    pose.pelvis += np.subtract(r.hip, (person.hip(pose, "l") + person.hip(pose, "r")) / 2)
    hand = "r" if r.hand == 1 else "l"
    fitted = {st.place.slot: st for st in room.filled(r)[0]}
    for slot in ("in_pedals", "in_levers"):
        st = fitted[slot]
        m = st.part.make(st.v.at("full", True))
        for fraction in (0, 0.5, 1):
            moved = parts.opened(m.parts, m.doors, dict.fromkeys(m.doors, fraction))
            for q in moved:
                if q.name in ("SELECTOR GRIP", "PARK GRIP"):
                    grip = q.V.mean(0) + st.place.at
                    wrist = grip + (0.075 * person.k) * rig.unit(person.shoulder(pose, hand) - grip)
                    assert person.arm_ik(pose, hand, wrist) < 0.001
                elif q.name in ("BRAKE PAD", "ACCELERATOR PAD"):
                    # Toe on the high end of the tread, heel on the ribbed patch.
                    toe = q.V[q.V[:, 2].argmax()] + st.place.at
                    toe[1] = q.V[:, 1].mean() + st.place.at[1]
                    dz = toe[2] - r.floor - 0.010
                    pitch = np.arcsin(dz / (0.272 * person.k))
                    foot = rig.rz(np.pi / 2) @ rig.rx(-pitch)
                    ankle = toe + foot @ (np.array((0, 0.212, props_detail.ANKLE_H)) * person.k)
                    assert person.leg_ik(pose, "r", ankle, foot) < 0.001
                    sole = person.sole_points(pose, "r")
                    assert np.allclose(sole["toe"], toe)
                    assert sole["heel"][2] == pytest.approx(r.floor + 0.010)
                    assert abs(sole["heel"][1]) > r.tunnel_half + 0.04
                    knee = person.fk(pose)["r_shin"][0]
                    assert knee[0] + 0.08 < r.dash
                    assert abs(knee[1]) > r.tunnel_half + 0.06


def test_control_stops():
    """The rubber buffers and the bores under the gaiters set the end of the throw."""
    from mathutils.bvhtree import BVHTree

    fitted = {st.place.slot: st for st in room.filled(room.room("long_round", "high"))[0]}
    for slot, shaft, names in (("in_pedals", " ARM", ("BRAKE", "ACCELERATOR")), ("in_levers", " STEM", ("SELECTOR", "PARK"))):
        st = fitted[slot]
        m = st.part.make(st.v.at("full", True))
        for name in names:
            stop = next(q for q in m.parts if q.name == name + " STOP")
            hi, lo = stop.V.max(0), stop.V.min(0)
            probe = (lo + hi) / 2
            probe[2] = hi[2]
            if shaft == " ARM":
                probe[0] = lo[0]
            else:
                radius = np.linalg.norm(stop.V[:, :2] - probe[:2], axis=1).min()
                probe[0] += radius * (-1 if name == "PARK" else 1)
            gaps = []
            for share in (0, 0.5, 1):
                posed = parts.opened(m.parts, m.doors, {name.lower(): share})
                arm = next(q for q in posed if q.name == name + shaft)
                bvh = BVHTree.FromPolygons(arm.V, arm.T, all_triangles=True)
                contact, normal, _, distance = bvh.find_nearest(probe)
                assert np.dot(probe - contact, normal) >= -1e-6
                gaps.append(distance)
            assert gaps[0] > gaps[1] > 0.0005 > gaps[2]


@pytest.mark.parametrize("kind,size,x,top", (("town", "day", 0.63, 1.224), ("electric", "low_entry", 1.21, 1.246)))
def test_pan_clears_hinge_and_engine(kind, size, x, top):
    """Probe the high end of the tilt arm and the space under the tunnel from below."""
    from mathutils.bvhtree import BVHTree

    r = room.room(kind, size)
    fits = {st.place.slot: st for st in room.filled(r)[0]}

    surfaces = {}
    for slot in ("in_floor", "in_tunnel"):
        st = fits[slot]
        surfaces[slot] = []
        for q in st.part.make(st.v.at("full", True)).parts:
            if q.name in ("FOOT PAN", "FLOOR INSULATION", "FLOOR COVER", "ENGINE COVER"):
                assert not kit.loops(kit.weld(q.V, q.T)[1])
                surfaces[slot].append(BVHTree.FromPolygons(q.V + st.place.at, q.T, all_triangles=True))

    def height(slot, x, y):
        hits = (tree.ray_cast((x, y, 0), (0, 0, 1))[0] for tree in surfaces[slot])
        return min((at.z for at in hits if at is not None), default=np.inf)

    for sign in (-1, 1):
        assert top < height("in_floor", x + 0.005, sign * 0.49) < r.tunnel_top
        # The bearing and the damper head pass below the seat foot.
        assert np.isinf(height("in_floor", r.hip[0] + 0.345, sign * 0.49))
    assert np.isinf(height("in_floor", 0.33, 0.05))
    # The town cab steps up over the engine here. tunnel_top is the lower rear edge.
    crown = r.floor + fits["in_tunnel"].place.high
    assert r.floor + 0.03 < height("in_tunnel", 0.33, 0.05) < crown


def test_full_choices_preserve_automatic_trucks():
    """Adding cab finishes must leave existing Automatic choices (including random trucks) alone."""
    from fresing_render.core.vehicles import spec

    sp = spec.new("truck", design="truck_town")
    wanted = {"in_" + s for s in SLOTS}
    assert wanted.isdisjoint(f.id for f in spec.fields(sp))
    full = spec.change(sp, quality="full")
    assert wanted <= {f.id for f in spec.fields(full)}
    custom = spec.change(full, in_floor="show_floor", in_floor_accent="wear_red")
    back = spec.read(spec.write(spec.change(custom, quality=None)))
    assert not spec.problems(back)
    again = spec.change(back, quality="full")
    assert (again["in_floor"], again["in_floor_accent"]) == ("show_floor", "wear_red")
    for value in ([], {}):
        broken = spec.read(spec.write({**full, "in_floor": value}))
        assert spec.problems(broken)


def test_full_cab_lamps_survive_reopening(tmp_path):
    """Keep the lamp carrier itself, so opening the same library needs no replacement object."""
    import fresing_render
    from fresing_render.blender import lamps, vehicles
    from fresing_render.core.vehicles import spec

    def inside(ob):
        return {q.name: q.fn for q in lamps.lamps_of(ob) if q.name.startswith("cab_")}

    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    previous, vehicles.FOLDER[0] = vehicles.FOLDER[0], str(tmp_path / "shapes")
    vehicles.KNOWN.clear()
    try:
        sp = spec.new("truck", design="truck_town", seed=2, quality="full", in_lamps="comfort_lamps")
        root = vehicles.add(bpy.context.scene, sp, name="Reading lights")
        expected = {"cab_dome": "cab", "cab_map.L": "cab", "cab_map.R": "cab", "cab_night.L": "pos", "cab_night.R": "pos"}
        assert inside(root) == expected
        name = vehicles._library(sp)["carry"].name
        path = str(tmp_path / "cab.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        vehicles.KNOWN.clear()
        root = bpy.context.scene.objects["Reading lights"]
        assert inside(root) == expected
        saved = bpy.data.objects.get(name)
        assert saved is not None and saved.data == root.data
        assert vehicles._library(vehicles.spec(root))["carry"] == saved
        vehicles.remove(bpy.context.scene, root)
        assert bpy.data.objects.get(name) is None
    finally:
        vehicles.KNOWN.clear()
        vehicles.FOLDER[0] = previous
        fresing_render.unregister()
