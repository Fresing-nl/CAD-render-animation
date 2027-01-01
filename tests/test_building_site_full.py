"""Access, articulation and loads of the 1042e pair."""

SECS = 79      # until a run has recorded it (task 1022)
import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M, spec


def machine(kind, **changes):
    name = "loader_20t" if kind == "wheel_loader" else "dozer_19t"
    return {**F.starts(kind)[name][1], "quality": "full", **changes}


@pytest.mark.parametrize("kind", ["wheel_loader", "bulldozer"])
def test_service_access(kind):
    sp = machine(kind)
    assert spec.is_full(sp)
    lay = F.FRAME.layout(sp)
    assert not lay.clashes
    pc = next(p for p in lay.pieces() if p.kind == "body")
    assert not any(p.name == "OIL FILTER" for p in M.model_of(pc, "close", False, F.BUDGET).parts)
    m = M.joined(lay.pieces(), lay.axle_list(), "full", False, F.BUDGET)
    assert kit.triangles(m.parts) < 1_500_000
    assert {"ENGINE BLOCK", "OIL FILTER", "FUEL FILTER", "FAN BLADE", "COOLER CORE", "AIR CLEANER",
            "COVER SEAL", "GAS SPRING", "COVER LATCH", "LOUVRE", "SEAT BELT"} <= {p.name for p in m.parts}
    assert all(np.isfinite(p.V).all() for p in m.parts)
    for node in ("service_l", "service_r", "fan_guard"):
        assert node in m.doors
        assert any(p.node == node for p in m.parts)


@pytest.mark.parametrize("kind", ["wheel_loader", "bulldozer"])
def test_openings_keep_their_hardware(kind):
    from fresing_render.core import build_check, vehicles as V
    from fresing_render.core.vehicles import looks

    sp = machine(kind)
    assert not spec.can_be_full({**sp, "size": "12" if kind == "wheel_loader" else "8"})
    edits = dict(body_covers=75, body_opposite=0, body_fan=100, place_opening=50)
    if kind == "bulldozer":
        edits.update(place_escape=100, body_boxes=100)
    shown = V.change(sp, **edits)
    assert all(shown[k] == v for k, v in edits.items())
    lay = F.FRAME.layout(shown)
    m = M.joined(lay.pieces(), lay.axle_list(), "full", True, F.BUDGET)
    assert not {p.mat for p in m.parts if p.mat not in looks.KEYS}
    assert m.doors["service_l"].far == pytest.approx(23.5)
    assert m.doors["service_r"].far == -94
    assert m.doors["fan_guard"].far == 0
    assert m.doors["door_fl"].far == 44
    assert "seat_tilt" in m.doors
    if kind == "bulldozer":
        assert m.doors["door_fr"].far == 0
        assert m.doors["door_fl"].pivot[1] > 0 > m.doors["door_fr"].pivot[1]
        assert len([p for p in m.parts if p.name == "LOCKER PANEL"]) == 2
        assert len([line for line in lay.rig.lines if line.shape == "dozer_hose"]) == 10
    parts = [p for p in m.parts if p.name == "ENGINE COVER"]
    assert len(parts) == 2
    assert any(np.ptp(p.V[:, 1]) > .5 for p in parts)
    assert all(np.isfinite(p.V).all() for p in m.parts)
    assert not build_check.inspect(m.parts, detailed=True)


@pytest.mark.parametrize("kind", ["wheel_loader", "bulldozer"])
def test_two_controls_at_a_time(kind):
    from itertools import combinations
    rig = F.FRAME.layout(machine(kind)).rig
    spans = rig.sizes()
    for a, b in combinations(rig.moves, 2):
        for i in range(25):
            for j in (i, 24-i):
                state = rig.solve({a.id:a.lo+(a.hi-a.lo)*i/24, b.id:b.lo+(b.hi-b.lo)*j/24})
                for ram in rig.rams:
                    length = np.linalg.norm(state.at(*ram.b) - state.at(*ram.a))
                    lo, hi = spans[ram.id]
                    assert lo <= length <= hi, (a.id, b.id, ram.id, length)
                    assert rig.rods(ram, lo, hi) in (1, 2)


def test_as_drawn():
    lay = F.FRAME.layout(machine("bulldozer"))
    assert lay.wheelbase == 3.165
    assert lay.plan.under == .39
    r = lay.rig
    moves = {m.id:m for m in r.moves}
    assert moves["raise"].hi == 1.025
    assert moves["angle"].hi == -moves["angle"].lo == 24
    assert 3.25*np.sin(np.deg2rad(moves["tilt"].hi)) == pytest.approx(.435, rel=.02)
    for z in (-.665, 0., .56):
        state = r.solve({"rip":z})
        parts = next(p for p in r.puts if p.shape == "rip_beam")
        tip = np.array(parts.at) - (0, 0, parts.v["drop"])
        assert state.at("ripper", tip)[2] == pytest.approx(z, abs=.001)
