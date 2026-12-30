"""1016a – many vehicles on the two levels of a motorway crossing."""
import random
from dataclasses import asdict, replace

import bpy
import pytest
from mathutils import Vector

from fresing_render.blender import maker_roads, maker_terrain, vehicle_sets as T
from fresing_render.core import road_interchange as I, roads as R, vehicles
from fresing_render.core.vehicles import many as M, page, spec
from test_vehicle_sets import scene, shapes  # noqa: F401


def crossing(scene, form):
    # Draw only the two ribbons at the crossing.
    t = maker_terrain.make(scene, 2600, 1500, 1 if form == "diamond" else 2)
    gb = dict(country="GB", drive="left")
    R.add(t, R.new("motorway", [(-1270, 0), (1270, 0)], id="A1", **gb))
    I.add(t, form, (0, 0), speed=80, **gb)
    upper = R.add(t, R.new("road", [(1050, -470), (1050, 470)], id="B", **gb), cross=True)
    lower = t.stamp("A1 (2)")
    assert maker_roads.write(scene, {upper.id, lower.id}) == 2
    return upper, lower


def place(scene, a, plan, p):
    sid, n, _ = T.make(scene, a, plan["sid"], planned={**plan, "puts": [p]})
    bpy.context.view_layer.update()
    assert n == 1
    root, = T.members(scene, sid)
    return root


def test_diamond(scene):
    upper, lower = crossing(scene, "diamond")
    a = M.ask(road=upper.id, only=("truck",), seed=5, gap=30)
    plan = T.plan(scene, a)
    p = min(plan["puts"], key=lambda p: abs(p.y))
    assert (p.x, p.y) == pytest.approx((1051.75, -7.7103), abs=.001)
    root = place(scene, a, plan, p)
    assert root.matrix_world.translation.z == pytest.approx(6.86125, abs=.02)
    sid = T.by(root)[0]
    a = {**T.wishes(scene, sid), "road": lower.id}
    plan = T.plan(scene, a, sid)
    q = next(q for q in plan["puts"] if q.y == -8)
    q = replace(q, x=p.x, y=p.y, metres=q.metres + q.x - p.x)
    root = place(scene, a, plan, q)
    assert root.matrix_world.translation.z == pytest.approx(.005, abs=.02)


@pytest.mark.parametrize("form,count", [("diamond", 67), ("trumpet", 67), ("cloverleaf", 66)])
def test_wheels(scene, form, count):
    upper, lower = crossing(scene, form)
    rng = random.Random(1016)
    truck = page.sample(vehicles.design("truck_town"))
    size = spec.design_of(truck).size(truck)
    lanes = [(name, M.Line(xy)) for road in (upper, lower) for name, xy, _ in T.lanes(road)]
    puts = []
    for i in range(count):
        name, line = rng.choice(lanes)
        # Sample the bridge and underpass often, as well as both approaches.
        middle = line.nearest((1050, 0))[0]
        m = middle + rng.uniform(-20, 20) if i % 2 else rng.uniform(15, line.length - 15)
        puts.append(M.Put(i, truck, *M._stand_on(line, m + size.front, size), name, m))
    # Use the real truck layouts and the same wheel search as put(), without building 200 bodies and lamps.
    starts = T._starts(scene, M.ask(), puts)
    ground = T.ground_of(scene)
    errors = []
    for p in puts:
        road = upper if p.lane.startswith("B ") else lower
        axles = spec.design_of(p.spec).frame.layout(p.spec).axle_list()
        feet = T.feet(p.spec, {"axles": [asdict(axle) for axle in axles]})
        start = T.start_at(ground, p.x, p.y, starts[p.i])
        matrix = T.stand(ground, feet, p.x, p.y, p.heading, start)
        for axle in axles:
            for sign in (-1, 1):
                v = matrix @ Vector((axle.x, sign * axle.y, 0))
                errors.append(abs(v.z - R.surface_z(road, v.x, v.y) - .005))
    print(form, len(errors), max(errors))
    assert max(errors) < .02


def test_queue_rebuilt_from_saved_wishes(monkeypatch):
    road = R.new("road", [(0, 0), (600, 0)], levels=(0., 7., 0.))
    monkeypatch.setattr(T, "roads", lambda scene: [road])
    y = R.lane_offset(road, -1)
    line = T.tail_line(None, (10, y), (590, y))
    a = M.read(M.write(M.ask(way="QUEUE", line=line.round(3).tolist(), number=40, design="truck_town")))
    puts, _ = M.queue(a, a["line"])
    starts = T._starts(None, a, puts)
    assert max(starts.values()) > 6
    for p in puts:
        assert starts[p.i] == pytest.approx(R.surface_z(road, p.x, p.y), abs=.002)
    assert not T._starts(None, {**a, "line": [(590, 12), (10, 12)]}, puts)


def test_same_lane_back_over_itself(monkeypatch):
    # A loop with the same XY twice. A nearest-point lookup would give both the same height.
    road = R.new("road", [(-300, 0), (0, 0), (200, 0), (200, 200), (0, 200), (0, 0), (0, -300)],
                 lanes=1, levels=(0., 0., 7., 7.))
    monkeypatch.setattr(T, "roads", lambda scene: [road])
    line = M.Line(R.lane_line(road))
    visits = [m for xy, m in zip(line.P, line.s) if abs(xy).max() < .0001]
    assert len(visits) == 2
    puts = [M.Put(i, {}, 0, 0, 0, f"{road.id} 1", m) for i, m in enumerate(visits)]
    starts = T._starts(None, M.ask(), puts)
    assert starts[1] - starts[0] > 6
