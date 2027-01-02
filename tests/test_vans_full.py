"""1042b. Road dimensions and rating plates are in tasks/1042/b/REF.md. Distances in m, masses in kg."""

SECS = 15      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import van_frame, van_full, kit, modular, parts
from fresing_render.core.vehicles.van_bodies import hoist


def spec(classic):
    if classic:
        return V.new("van", design="van_classic", van_face="split", form="closed", roof="low", seed=3)
    sp = V.new("van", design="van_large", length="l3", form="chassis", drive="front", body="tipper", seed=3)
    return V.change(sp, body_length=3.45, body_width=2.1, body_ways="rear", body_look="alu")


@pytest.mark.parametrize("classic", [True, False])
def test_road(classic):
    sp = spec(classic)
    assert not V.problems(sp)
    lay = van_frame.FRAME.layout(sp)
    assert lay.wb == pytest.approx(2.4 if classic else 3.64)
    assert lay.empty == pytest.approx(1.070 if classic else 2.340)
    assert lay.most == pytest.approx(2.070 if classic else 3.5)
    front, rear = (abs(a.y) for a in lay.axle_list())
    assert (front, rear) == pytest.approx((.6875, .680) if classic else (.8865, .892))
    # Estimated longitudinal centres behind the front axle and heights above the road.
    masses = [(1070, 1.31, .75)] if classic else [(1839, .78, .82), (501, 3.365, 1.14)]
    for loaded in (False, True):
        if loaded:
            masses.append((1000, 1.31, .93) if classic else (1160, 3.365, 1.25))
        mass = sum(m for m, _, _ in masses)
        reaction = sum(m * x for m, x, _ in masses) / lay.wb
        height = sum(m * z for m, _, z in masses) / mass
        assert 0 < mass - reaction <= (950 if classic else 1800)
        assert 0 < reaction <= (1150 if classic else 2100)
        assert classic or mass - reaction >= .4 * mass
        assert height * math.tan(math.radians(25)) < min(front, rear)
    # Ackermann, outside front wheel centre follows the maker's nominal turning circle.
    outer_radius = (12. if classic else 13.9) / 2
    radius = math.sqrt(outer_radius ** 2 - lay.wb ** 2) - front
    inner, outer = (math.atan2(lay.wb, radius + hand * front) for hand in (-1, 1))
    assert 0 < outer < inner < math.radians(45)
    assert lay.wb * (1 / math.tan(outer) - 1 / math.tan(inner)) == pytest.approx(2 * front)


def test_lift_at_the_actual_pins():
    lay = van_frame.FRAME.layout(V.change(spec(False), body_pose="rear"))
    p = next(p for p in lay.pieces() if p.kind == "body")
    for f in np.linspace(0, 1, 25):
        v = modular.Values(p.module, {**p.v._got, "raise_by": f * 100}, "full", False)
        m = p.module.make(v)
        pins = [q.V.mean(0) for q in m.parts if q.name == "HOIST PIN"]
        a, b, eye = hoist.centres(v.length, f)
        assert pins[0] == pytest.approx((-a[0], 0, a[1]), abs=.001)
        assert pins[1] == pytest.approx((-eye[0], 0, eye[1]), abs=.001)
        assert math.dist(a, eye) - math.dist(a, b) <= hoist.STROKE
        stages = [q for q in m.parts if q.name == "HOIST STAGE"]
        assert len(stages) == 5
        u = np.subtract(pins[1], pins[0])
        reach = np.linalg.norm(u)
        spans = [(q.V - pins[0]) @ (u / reach) for q in stages]
        assert spans[0].min() < .35
        assert all(b.min() < a.max() for a, b in zip(spans, spans[1:]))
        assert reach - spans[-1].max() == pytest.approx(.025, abs=.001)
        assert kit.triangles(m.parts) <= modular.FULL_MOST["body"]


@pytest.mark.parametrize("classic", [True, False])
def test_stays_and_hinge_centres(classic):
    doors = van_full.hinges(classic)
    for f in np.linspace(0., 1., 25):
        m = kit.Model([], doors=doors)
        shares = dict.fromkeys(doors, f)
        van_full.stays(m, shares)
        for i in range(0, len(m.parts), 4):
            barrel, rod, base, eye = m.parts[i:i+4]
            u = eye.V.mean(0) - base.V.mean(0)
            u /= np.linalg.norm(u)
            assert min(rod.V @ u) < max(barrel.V @ u)
            assert max(rod.V @ u) > max(barrel.V @ u)
        for key, joint in doors.items():
            pin = kit.rbox("CENTRE", "steel", (.002, .002, .002), joint.pivot, 0, 0, key)
            assert parts.opened([pin], doors, shares)[0].V.mean(0) == pytest.approx(joint.pivot, abs=.0001)


def test_moving_barrel_clears_the_chassis():
    from tools.van_pairs import contacts, surfaces
    lay = van_frame.FRAME.layout(V.change(spec(False), body_pose="rear"))
    p = next(p for p in lay.pieces() if p.kind == "body")
    rail = next(p for p in lay.pieces() if p.module.id == "rails")
    assert "press" in rail.v._got
    beams = modular.placed(modular.model_of(rail, "full", False, van_frame.BUDGET), rail)
    frame = list(surfaces(beams.parts))
    for f in np.linspace(0, 100, 25):
        v = modular.Values(p.module, {**p.v._got, "raise_by": f}, "full", False)
        m = modular.placed(p.module.make(v), p)
        fixed = [q for q in m.parts if q.node == "body" and q.name in
                 ("HOIST CROSSMEMBER", "PIVOT BEAM", "SUBFRAME MEMBER", "FORK TIE", "HOIST FORK")]
        ram = [q for q in m.parts if q.name in ("HOIST BARREL", "HOIST BAND", "HOIST STAGE", "WIPER SEAL")]
        assert len(ram) == 13
        assert not list(contacts(surfaces(ram), frame + list(surfaces(fixed)))), f


def test_classic_equipment_choices():
    sp = spec(True)
    picks = [
        ("bumper", "classic_chrome"), ("bumper", "classic_guards"), ("rearbumper", "classic_rear"),
        ("rearbumper", "classic_rear_guards"), ("headlamps", "classic_yellow"), ("headlamps", "classic_led"),
        ("mirrors", "classic_round"), ("badge", "classic_spare"), ("rim", "whitewall"), ("rim", "steel_old"),
        ("rim", "slots"), ("van_awning", "out"), ("van_awning", "rolled"), ("roof", "high"),
        ("roof", "medium"), ("roof", "extra_high"), ("side_door", "both"), ("side_door", "none"),
        ("on_roof", ["rack"]), ("form", "crew"), ("form", "glazed"), ("form", "chassis"),
        ("form", "chassis_crew"), ("van_face", "curved"),
    ]
    for field, part in picks:
        one = V.change(sp, **{field: part})
        assert one[field] == part, (field, part, one[field])
        assert V.problems(one) == []


def test_full_is_a_choice_for_these_builds():
    from fresing_render.core.vehicles import spec as settings
    for classic, field in ((True, "van_engine_lid"), (False, "van_hood")):
        normal = spec(classic)
        assert not settings.is_full(normal)
        full = V.change(normal, quality="full", **{field: 65})
        assert settings.is_full(full)
        assert settings.is_full(settings.read(settings.write(full)))
        cab = van_frame.FRAME.layout(full).shell_values()
        assert van_full.motion(cab)[field[4:]] == .65
    assert not settings.can_be_full(V.change(spec(True), van_face="curved"))
    assert not settings.can_be_full(V.change(spec(False), body_ways="three"))
