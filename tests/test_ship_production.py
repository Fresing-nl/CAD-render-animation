"""0890e5 · production ships, with and without a through well."""
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import boats as B, build_check, hull_read  # noqa: E402
from fresing_render.core.boats import ship_frame as F  # noqa: E402
from fresing_render.core.boats.ship_parts import production_ends, production_plant  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402

SIZES = (215, 270, 322)
HAVE = {"refuge", "process", "offload", "oil_cells", "flare"}


def ship(length, **options):
    lay = F.FRAME.layout(B.new("offshore", design="production_ship", length=length, **options))
    assert not lay.clashes
    assert {p.module.id for p in lay.puts} == HAVE
    assert lay.hull_module.id == "storage"
    return lay


def working(length, fill, lift):
    return ship(length, stands=[["oil_cells", {"fill": fill}], "offload", "refuge", ["process", {"lift": lift}], "flare"])


@pytest.mark.parametrize("length", (*range(215, 323, 5), 244.9, 295.9, 296, 322))
def test_production_set(length):
    lay = ship(length)
    p = lay.form.plan
    assert p.spread == (length >= 296)
    assert p.first > p.hx + p.hab
    assert p.spread or p.last < p.turret - p.radius < p.turret + p.radius < p.forecastle
    assert lay.top_of() == pytest.approx(lay.depth - lay.draught + p.tip)
    assert lay.gm > 0


@pytest.mark.parametrize("length", SIZES)
def test_station_choice_changes_the_hull_too(length):
    for station in ("spread", "turret"):
        lay = ship(length, hull_station=station)
        f, p = lay.form, lay.form.plan
        assert p.spread == (station == "spread")
        # A probe all the way from keel to main deck must find no steel inside a turret.
        import manifold3d as m3
        probe = m3.Manifold.cylinder(p.depth + 2, p.radius - .3, circular_segments=48).translate((p.turret, 0, -lay.draught - 1))
        solid = f.solid((32, 80))
        assert (solid ^ probe).is_empty() == (station == "turret")
        if not p.spread:
            delta = f.lines.water(lay.draught).weight - lay.weight
            assert delta == pytest.approx(1.025 * math.pi * p.radius ** 2 * lay.draught)


@pytest.mark.parametrize("length", SIZES)
def test_tank_weights(length):
    empty, part, full = [working(length, q, "park") for q in (0, 25, 100)]
    p = full.form.plan
    assert full.draught > empty.draught
    assert full.light == pytest.approx(empty.light)
    assert full.laden - empty.laden == pytest.approx(p.capacity)
    for lay, fill in ((part, .25), (full, 1)):
        assert len(lay.goods) == 2 * p.n
        for cargo in lay.goods:
            x, y, z = cargo.at
            assert min(abs(x - q) for q in p.xs) < 1e-5
            assert abs(y) == pytest.approx(p.cell / 2)
            assert z + lay.draught == pytest.approx(2.2 + p.fill_depth * fill / 2)
            assert cargo.tonnes == pytest.approx(p.capacity * fill / (2 * p.n))
    assert full.weight >= full.laden


@pytest.mark.parametrize("length", SIZES)
def test_line_routes(length):
    p = ship(length).form.plan
    routes = {name: path for name, _, path in production_plant.routes(p)}
    assert routes["To flare"][-1] == (p.forecastle, 0, 17)
    assert np.all(np.diff([q[2] for q in routes["To flare"]]) > 0)
    assert routes["To storage"][-1] == p.oil_inlet
    if p.n > 4:
        for i in (-1, 1):
            assert routes["Wet gas"][-1] == routes[f"Scrubber {i}"][0]
            assert routes[f"Hot gas {i}"][-1][1] == routes[f"Cooled gas {i}"][0][1]
    assert {routes[k][0] for k in ("Feed", "Dry gas", "Injection")} == {(p.last, y, p.rise + 11) for y in (0, 1.65, -1.65)}
    for path in routes.values():
        assert min(math.dist(a, b) for a, b in zip(path, path[1:])) > .3
    coil = np.array(production_ends.winding(p.aft + 9.5, p.reel, 432))
    assert np.ptp(coil[:, 1]) + .8 < 9.4
    assert np.min(np.linalg.norm(coil[48:] - coil[:-48], axis=1)) > .8
    assert np.linalg.norm(coil[:, (0, 2)] - [p.aft + 9.5, 5.65], axis=1) == pytest.approx(4.5)


@pytest.mark.parametrize("length", SIZES)
@pytest.mark.parametrize("level", F.LEVELS)
def test_levels_and_gear(length, level):
    lay = ship(length)
    model = F.joined(lay, level)
    assert 60 < kit.triangles(model.parts) <= F.WHOLE[F.LEVELS.index(level)]
    if level == "far":
        return
    p = lay.form.plan
    assert sum(len(t) for i, _, t in model.many if i == "bay_frame") == 2 * p.n
    assert sum(len(t) for i, _, t in model.many if i == "rescue_slide") == (2 if p.n == 4 else 4)
    assert {"door_p", "door_s", "search_p", "search_s", "radar_1", "radar_2"} <= model.moves.keys()
    assert ("turret" in model.moves) == (not p.spread)
    if level == "near":
        water = hull_read.Hull(*model.hull).at(0.)
        assert not water.hollow and water.weight == pytest.approx(lay.weight, rel=.02)
    if level != "light":
        names = {q.name for q in model.parts}
        assert {"MAIN WIRE", "LUFF WIRE", "HELIDECK", "FLARE RISER", "FLOATING HOSE", "EXPORT PIPE"} <= names
        assert {"END FRAME", "PIN BEARER", "NOSE CHEEK", "PENDANT PIN"} <= names
        assert {"FILL DROP", "FILL PIPE", "PUMP DISCHARGE", "CARGO PUMP", "TO STORAGE PIPE"} <= names
        assert ("BALCONY" in names) == p.spread
        assert ("SWIVEL" in names) != p.spread


@pytest.mark.parametrize("length", SIZES)
@pytest.mark.parametrize("lift", ("park", "work"))
def test_checker(length, lift):
    lay = working(length, 80, lift)
    model = F.joined(lay, "near", units=True)
    assert build_check.check(model, "near") == []
    p = next(p for p in lay.puts if p.module.id == "process")
    actual = max(v.V[:, 1].max() for v in model.parts if v.name in ("BOOM", "SHEAVE"))
    assert actual <= max(b[3] for b in p.boxes)
    assert (actual > lay.beam / 2 + 5) == (lift == "work")
    if "turret" in model.moves:
        assert model.moves["turret"].at[:2] == pytest.approx((lay.form.plan.turret, 0))
        turned = build_check.posed(model.parts, model.moves, {"turret": 137})
        assert build_check.check(turned, "near") == []
