"""1017b1. Driver's controls in the Full slots."""

SECS = 213      # until a run has recorded it (task 1022)

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core.vehicles import cab_kit, cab_room as room, kit, modular, spec, truck_frame

SLOTS = ("in_dashboard", "in_instruments", "in_screen", "in_wheel", "in_stalks")
SETS = ("work", "comfort", "show")


def choices(style):
    return {slot: style + slot[2:] for slot in SLOTS}


def test_full_sets():
    for style in SETS:
        stands, refused = room.filled(room.room("long_round", "high"), choices(style))
        assert not refused
        assert {s.place.slot: s.part.choice for s in stands if s.place.slot in SLOTS} == choices(style)


def _tree(parts):
    from mathutils.bvhtree import BVHTree
    p = kit.join(parts)
    return BVHTree.FromPolygons(p.V.tolist(), p.T.tolist(), all_triangles=True)


def _models(r, style):
    stands, refused = room.filled(r, choices(style))
    assert not refused
    return {s.place.slot: (s, s.part.make(s.v.at("full", True))) for s in stands if s.place.slot in SLOTS}


@pytest.mark.parametrize("style", SETS)
def test_finished_parts_and_controls(style):
    from fresing_render.core import lamps
    from fresing_render.core.vehicles import looks
    r = room.room("long_round", "high")
    models = _models(r, style)
    assert set(models) == set(SLOTS)
    for slot, (s, m) in models.items():
        assert kit.triangles(m.parts) <= modular.FULL_MOST["inside"]
        assert not lamps.check(m.lamps)
        for p in m.parts:
            assert p.mat in looks.KEYS and p.name.isupper()
            assert not kit.loops(kit.weld(p.V, p.T)[1]), p.name
            assert np.isfinite(p.N).all()
        if slot in ("in_instruments", "in_screen"):
            assert m.lamps and {p.lamp for p in m.parts if p.lamp} == {l.name+":source" for l in m.lamps}
            off = s.part.make(room.values_at(s.part, s.place, r, {"power": "off"}).at("full", False))
            assert not off.lamps and not any(p.lamp or p.name in ("ROAD SPEED", "RADIO", "ROUTE", "TRIP") for p in off.parts)
    _, wheel = models["in_wheel"]
    assert np.allclose(wheel.steer[0], (0, 0, 0))
    assert wheel.steer[1][0] < 0 < wheel.steer[1][2]
    assert {p.node for p in wheel.parts if p.name == "STEERING RIM"} == {"steer"}
    stalks = models["in_stalks"][1]
    assert not any(p.node == "steer" for p in stalks.parts)
    assert stalks.doors["indicator_collar"].on == "indicator"
    assert stalks.doors["wiper"].far == -10
    from fresing_render.core.vehicles.parts import opened
    dash = models["in_dashboard"][1]
    assert dash.doors["glove_lid"].far == 64
    assert dash.doors["catch"].on == "glove_lid"
    for fraction in (.5, 1):
        ps = opened(dash.parts, dash.doors, {"glove_lid": fraction, "catch": 1})
        moving = _tree([p for p in ps if p.node in ("glove_lid", "catch")])
        fixed = _tree([p for p in ps if p.node not in ("glove_lid", "catch") and p.name != "GLOVE BOX PIN"])
        assert not fixed.overlap(moving)
        assert next(p for p in ps if p.name == "CATCH HANDLE").V[:, 0].max() < -.05
    assert wheel.doors["wheel_horn"].on == "steer"
    assert all(wheel.doors[p.node].on == "steer" for p in wheel.parts if p.name in ("THUMB KEY", "THUMB ROLLER"))


CABS = [(k.id, s.id) for k in cab_kit.cabs().values() for s in k.sizes]


@pytest.mark.parametrize("kind,size", CABS[:8])
def test_fit_and_readings(kind, size):
    check_fit_and_readings(kind, size)


def check_fit_and_readings(kind, size):
    """Both driving sides. Look through the rim at the actual pixels, including the lowest row."""
    from mathutils import Vector
    for drive in ("left", "right"):
        r = room.room(kind, size, drive)
        for style in SETS:
            stands, no = room.filled(r, choices(style))
            assert not no
            assert set(SLOTS) <= {s.place.slot for s in stands}
        # Work is covered by test_cab_room, Show has the extra crown inlay.
        models = _models(r, "show")
        for slot, (s, m) in models.items():
            vertices = np.concatenate([p.V for p in m.parts])
            for i, (lo, hi) in enumerate(s.place.box):
                assert lo-.001 <= vertices[:, i].min() <= vertices[:, i].max() <= hi+.001, slot
            assert r.inside(vertices + s.place.at, .001).all(), slot
        if kind == "town" and size == "day":
            # The hatch return reaches back to 155 mm immediately below the dash top.
            for slot in ("in_dashboard", "in_instruments"):
                for p in models[slot][1].parts:
                    if p.name in ("BINNACLE CHEEK", "CLUSTER SHOULDER", "CLUSTER PLINTH", "INSTRUMENT SHELF"):
                        assert p.V[:, 0].max() < .15
        _, fascia = models["in_dashboard"]
        for p in fascia.parts:
            if p.name in ("DASH FOOT", "DASH SUPPORT"):
                # The cooling tank and straps rise through the floor in a complete truck.
                assert np.abs(p.V[:, 1]).min() > r.tunnel_half
            if kind == "long_square":
                # Inner edge of the entry handle measured on the square cab mesh.
                assert np.abs(p.V[:, 1]).max() < 1.054 - .035
        origin = Vector(r.eye)
        wheel = _tree([p.moved(t=r.wheel) for p in models["in_wheel"][1].parts if p.node != "body"])
        s, cluster = models["in_instruments"]
        for p in cluster.parts:
            if p.name in ("ROAD SPEED", "SPEED UNIT", "CLOCK", "FUEL", "BRAKE AIR", "GEAR"):
                for point in p.V[::12]+s.place.at:
                    ray = Vector(point)-origin
                    assert wheel.ray_cast(origin, ray.normalized(), ray.length)[0] is None, (drive, p.name)
        for side in (-1, 1):
            assert np.linalg.norm(np.subtract(r.wheel, r.shoulder) + [0, side*.202, 0]) < r.reach


def test_mix_on_a_truck():
    sp = spec.new("truck", design="truck_long_round", seed=3, quality="full")
    want = {slot: choices(SETS[i % 3])[slot] for i, slot in enumerate(SLOTS)}
    sp = spec.change(sp, drive="right", **want)
    sp = spec.change(sp, in_wheel_finish="case_blue", in_screen_power="off")
    lay = truck_frame.FRAME.layout(spec.read(spec.write(sp)))
    assert not lay.inner[1]
    own = {s.place.slot: s for s in lay.inner[0] if s.place.slot in SLOTS}
    assert {slot: s.part.choice for slot, s in own.items()} == want
    assert own["in_wheel"].v.finish == "case_blue"
    assert own["in_screen"].v.power == "off" and own["in_instruments"].v.power == "on"
    pieces = [p for p in lay.full_pieces() if getattr(p.module, "slot", "") in SLOTS]
    built = modular.joined(pieces, [], "full", True, {})
    assert built.steer[0][1] < 0
    assert built.doors["wheel_horn"].on == "steer"
    assert len(built.lamps) == 1
    assert built.doors["in_stalks.indicator_collar"].on == "in_stalks.indicator"
