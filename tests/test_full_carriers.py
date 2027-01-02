"""1042f – measured on the production drawings, in metres."""

SECS = 43      # until a run has recorded it (task 1022)
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import assembly, kit, modular, parts

PORT, POT = "straddle_container", "pot_carrier"


def spec(kind, loaded=True, **kw):
    choices = (dict(over="two", load="box20" if loaded else "none", lift=1.6, **({} if loaded else {"spreader": 20}))
               if kind == PORT else dict(tonnes="80", load="pot" if loaded else "none"))
    return V.new(kind, **{**choices, **kw})


@pytest.mark.parametrize("kind,dimensions", [(PORT, (10.3, 4.87, 12.5)), (POT, (11., 7.2, 3.85))])
def test_envelope_and_detail(kind, dimensions):
    sp = spec(kind, False)
    design = V.design_of(sp)
    model = design.make(sp, "full", False)
    bounds = np.ptp(np.concatenate([p.V for p in model.parts]), axis=0)
    assert bounds == pytest.approx(dimensions, rel=.02)
    if kind == PORT:
        assert bounds == pytest.approx(dimensions, abs=.001)
        beams = np.concatenate([p.V for p in model.parts if p.name == "WHEEL BEAM"])
        assert 2*abs(beams[:, 1]).min() == pytest.approx(3.47, abs=.001)
        assert sum(p.name == "FENDER" for p in model.parts) == 8
    assert {"access", "service"} <= model.doors.keys()
    assert kit.triangles(model.parts) < 1_500_000
    assert any(p.name == "SEAT BELT" for p in model.parts)
    assert not V.spec.is_full(sp)
    assert V.spec.is_full(V.change(sp, quality="full"))
    # Far is a single atlas made by assembly, not another per-piece drawing.
    lay = design.frame.layout(sp)
    whole = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *design.frame.limits)
    assert 0 < len(whole.far["V"])//3 + len(whole.far["lamp_T"]) <= design.frame.limits[1]["most"]
    for level in ("close", "near", "light"):
        light = design.make(sp, level, False)
        assert not {"access", "service"}.intersection(light.doors)
        assert not any(p.name == "SEAT BELT" for p in light.parts)


def surface(group):
    from mathutils.bvhtree import BVHTree
    v, t, offset = [], [], 0
    for p in group:
        v.append(p.V)
        t.append(p.T + offset)
        offset += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(v), np.concatenate(t), all_triangles=True)


@pytest.mark.parametrize("kind", [PORT, POT])
def test_openings(kind):
    """Sweep every leaf against fixed steel and every position of the other leaves."""
    sp = spec(kind)
    m = V.design_of(sp).make(sp, "full", False)
    assert not build_check.check(m.parts, "full")
    if kind == PORT:
        assert {"switch0", "switch1", "switch2"} <= m.doors.keys()
    if kind == POT:
        assert m.doors["service"].far == -90.
        assert {"HEAT LAMELLA", "TYRE HEAT SHIELD", "REVERSE STICK"} <= {p.name for p in m.parts}
    keys = [k for k in m.doors if k in ("access", "service") or k.startswith("switch")]
    # The bearing and its shaft share a surface. Brackets, seals and strikes must clear.
    bearings = {"HINGE PIN", "STAY PIN", "SWITCH PIN"}
    fixed = surface(p for p in m.parts if p.node not in keys and p.name not in bearings)
    swept = []
    for key in keys:
        leaf = [p for p in m.parts if p.node == key]
        poses = []
        for f in np.linspace(0, 1, 25):
            tree = surface(parts.opened(leaf, m.doors, {key: f}))
            assert not tree.overlap(fixed), (key, f)
            assert not any(tree.overlap(other) for other in swept), (key, f)
            poses.append(tree)
        swept.extend(poses)


def test_pins_and_stroke():
    """Check all four rams in the actual split assembly. The tractor eyes stay on the tractor."""
    from fresing_render.core.vehicles.heavy_kinds._rams import motion, pins
    sp = spec(POT, quality="full")
    frame = V.design_of(sp).frame
    rest = frame.drawn(sp, True)
    p = next(p for p in rest.pieces() if p.module.id == "pot_frame")
    d = dict(p.v.d)
    outer = d["y"] + d["thick"]/2 + .14
    w = assembly.put_together(rest.pieces(), rest.axle_list(), rest.size(), *frame.limits, split=True, top="full")
    doors = {k: kit.Door(**v) for k, v in w.meta["doors"].items()}
    assert set(doors) >= {"access", "service", "rear", "arms", "pot"}
    assert tuple(doors["arms"].how) == tuple(doors["pot"].how) == (0, 1, 0)
    for bend, raised in zip(np.linspace(-40, 40, 25), np.linspace(-26, 30, 25)):
        pose = {"rear": bend/40}
        for side in (-1, 1):
            pose.update(motion(side, d["pivot"], d["long"], outer, d["rh"], bend, raised))
            if bend == -40:
                saved = frame.layout({**sp, "bend": -40., "raised": -26.}).pose()
                assert all(saved[k] == pytest.approx(v) for k, v in pose.items())
            for kind, foot, rest_eye, eye, axis, barrel, rod, radius in pins(
                    side, d["pivot"], d["long"], outer, d["rh"], bend, raised):
                key = "rear." + kind + ("_l" if side > 0 else "_r")
                end = key+"_rod"
                length = np.linalg.norm(np.subtract(eye, foot))
                assert max(rod, barrel)+radius < length < rod+barrel-.05
                assert doors[end].on == key and doors[key].on == "rear"
                mark = kit.rbox("EYE", "steel", (.01,)*3, doors[end].pivot, 0, 1, end)
                actual, = parts.opened([mark], doors, {**pose, "rear": 0.})
                np.testing.assert_allclose(actual.V.mean(0), np.add(p.at, eye), atol=.0002)
                if kind == "steer":
                    fixed, = parts.opened([mark], doors, pose)
                    np.testing.assert_allclose(fixed.V.mean(0), np.add(p.at, rest_eye), atol=.0002)


def test_pickup_and_pour():
    sp = spec(POT, raised=0., quality="full")
    frame = V.design_of(sp).frame
    lay = frame.layout(sp)
    shapes = {p.module.id: modular.spun(modular.model_of(p, "full", False, frame.limits[0]), p)
              for p in lay.pieces() if p.module.id in ("pot_arms", "pot_frame", "slag_pot_at")}
    hinges = {p.node: p.hinge for p in lay.pieces() if p.hinge}
    fixed = surface(p for p in shapes["pot_frame"].parts if p.node == "rear" and p.name != "PIVOT PIN")
    arms = shapes["pot_arms"].parts
    pot = shapes["slag_pot_at"].parts
    # Put the missing cap in the plane of the rim. It then contributes zero
    # to the signed tetrahedral volume of the interior triangle mesh.
    inner = next(p for p in pot if p.name == "SLAG POT INSIDE")
    rim = inner.V[inner.V[:, 2].argmax()]
    a, b, c = (inner.V[inner.T]-rim).transpose(1, 0, 2)
    assert abs(np.sum(a*np.cross(b, c))/6) == pytest.approx(21., abs=.001)
    assert inner.V[:, 2].max()-max(p.V[:, 2].max() for p in pot if p.name == "SLAG") == pytest.approx(.30)
    for angle in np.linspace(-26, 30, 25):
        assert not fixed.overlap(surface(parts.opened(arms, hinges, {"arms": angle/30}))), angle
    # All combinations of lift and pour above the carrying position.
    # Only the pot's trunnions and their retaining plates belong in the hooks.
    for angle in np.linspace(0, 30, 25):
        arm = surface(parts.opened(arms, hinges, {"arms": angle/30}))
        for tip in np.linspace(0, 115, 25):
            load = parts.opened(pot, hinges, {"arms": angle/30, "pot": (angle+tip)/145})
            assert min(p.V[:, 2].min() for p in load) > 0
            assert not surface(load).overlap(fixed), (angle, tip)
            bowl = surface(p for p in load if not p.name.startswith("TRUNNION"))
            assert not bowl.overlap(arm), (angle, tip)


def test_portal_steering_and_rope_travel():
    sp = spec(PORT)
    frame = V.design_of(sp).frame
    rest = frame.layout(sp)
    piece = next(p for p in rest.pieces() if p.module.id == "straddle_frame")
    steel = modular.model_of(piece, "full", False, frame.limits[0])
    # Both ladder openings must go through the steelwork as well as the grating.
    # A vertical prism represents the climber between the ladder and its cage.
    structure = surface(steel.parts)
    for x, bottom in ((-.202, rest.zt-2.60), (-4.66, 2.60)):
        top = rest.zt+1.12
        passage = kit.rbox("CLIMB", "steel", (.36, .42, top-bottom),
                           (x, -1.52, (bottom+top)/2), 0)
        assert not structure.overlap(surface([passage])), x
    barrels = [p for p in steel.parts if p.name == "SPRING CYLINDER"]
    rods = [p for p in steel.parts if p.name == "SPRING PISTON"]
    assert len(barrels) == len(rods) == 8
    for rod, barrel in zip(rods, barrels):
        # Vertex density varies at the seam. Compare the centres of the two circular envelopes.
        centres = [(p.V[:, :2].min(0)+p.V[:, :2].max(0))/2 for p in (rod, barrel)]
        np.testing.assert_allclose(*centres, atol=1e-5)
        for bump in np.linspace(-.05, .05, 25):
            assert barrel.V[:, 2].min() < rod.V[:, 2].max()+bump < barrel.V[:, 2].max()
            assert 2*rest.wheel_["r"]+bump < rest.wheel_["ring"]
    # Match the actual straight rope ends with their sockets and returns. Each
    # purchase has a fixed end and a drum lead, on opposite sides of its wheel.
    whole = V.design_of(sp).make(sp, "full", False)
    fixed, returns = [], []
    for p in whole.parts:
        if p.name in ("ROPE SOCKET", "DRUM LEAD"):
            fixed.append(p.V[np.isclose(p.V[:, 2], p.V[:, 2].min())].mean(0))
        if p.name == "ROPE RETURN":
            mid = (p.V[:, 0].max()+p.V[:, 0].min())/2
            top = p.V[p.V[:, 2] > p.V[:, 2].max()-.002]
            returns.extend([top[top[:, 0] < mid].mean(0), top[top[:, 0] > mid].mean(0)])
    wire, = (p for p in whole.parts if p.name == "WIRE ROPE")
    assert len(returns) == len(fixed) == 16
    # Each straight section is a tube of eight quads. Average both end rings.
    sections = wire.V[wire.T].reshape(16, -1, 3)
    tips = [np.array([q[np.isclose(q[:, 2], limit(q[:, 2]))].mean(0) for q in sections])
            for limit in (np.max, np.min)]
    for target, actual in ((fixed, tips[0]), (returns, tips[1])):
        distances = np.linalg.norm(np.array(target)[:, None, :]-actual[None, :, :], axis=2)
        assert np.all((distances < .001).sum(0) == 1)
        assert np.all((distances < .001).sum(1) == 1)
    for i in range(25):
        radius = 5.0 + .5*i
        for sign, turn in ((1, "left"), (-1, "right")):
            lay = frame.layout({**sp, "wheels": turn, "radius": radius})
            assert not lay.clashes
            assert len(lay.corners) == 8 and sum(c.driven for c in lay.corners) == 4
            for c in lay.corners:
                direction = np.radians(c.turn)
                normal = (lay.middle[0]-c.x, sign*radius-c.y)
                assert abs(normal @ np.array([np.cos(direction), np.sin(direction)])) < .0002
        lift = round(6.5*i/24, 1)
        lay = frame.layout({**sp, "lift": lift})
        assert not lay.clashes
        hoist = next(p for p in lay.pieces() if p.module.id == "spreader")
        rope = next(p for p in lay.pieces() if p.module.id == "ropes")
        assert rope.at[2]-lay.rope_long == pytest.approx(hoist.at[2]+1.17, abs=.0001)
        assert lay.rope_long >= .399
        shift = hoist.at[2]-(tips[1][0, 2]-1.17)
        np.testing.assert_allclose(tips[0][:, 2]-lay.rope_long, tips[1][:, 2]+shift, atol=.0002)
