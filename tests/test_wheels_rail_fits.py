"""Close-up fits from the wheels and rail scan (1023f)."""
import bpy  # noqa: F401 – mathutils
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import spec
from tools.build_check import maker


def draw(kind, seed=None, held=False):
    if seed is None:
        return spec.new(kind)
    hold = dict(kind=kind, design=[d.id for d in spec.designs_of(kind, False)])
    first = spec.random_spec(seed, hold)
    if not held:
        return first
    hold["body"] = spec.new(kind, design=first["design"])["body"]
    return spec.random_spec(seed, hold)


@pytest.mark.parametrize("seed,design", [(None, None), (10231, "telehandler_site"), (10232, "telehandler_compact"), (10233, "telehandler_rotating")])
def test_legacy_close_tyres(seed, design):
    # Keep the original three designs as the catalogue grows. Frame wheels have TYRE BLOCK instead.
    sp = spec.new("telehandler") if seed is None else spec.random_spec(seed, {"kind": "telehandler", "design": design})
    _, state = maker("vehicle", sp)
    parts, _ = state({})
    assert sum(p.name == "TYRE LUG" for p in parts) == 4


def contacts(parts, name, other):
    """Count actual mesh contacts for each fitting, even below the scan tolerance."""
    def trees(label):
        return [BVHTree.FromPolygons(p.V, p.T, all_triangles=True) for p in parts if p.name == label]

    fittings, rest = trees(name), trees(other)
    assert fittings and rest
    return [sum(bool(a.overlap(b)) for b in rest) for a in fittings]


@pytest.mark.parametrize("kind,seed,name", [
    ("rope_crawler", None, "ROPE"),
    ("forklift", None, "FENDER"),
    ("wheel_loader", 10231, "HOSE"),
    ("spmt", 10232, "END HOSE"),
    ("bus", 10231, "GAS PIPE"),
    ("truck", 10231, "DAMPER"),
    ("truck", 10233, "AIR PIPE"),
    ("semi_tank", 10231, "AIR PIPE"),
])
def test_fits(kind, seed, name):
    from fresing_render.core import build_check
    machine = kind in ("wheel_loader", "rope_crawler")
    if kind == "bus":
        # The bus table now draws a diesel coach for 10231. Keep the original city bus with bottles on the roof.
        sp = spec.new("bus", design="bus_city", seed=seed, length="l2", floor="low", doors="front_rear", power="gas", energy_at="roof",
                      way_out="hammer", mirror="one_each", dirt=.06, paint={"scheme": "line", "c1": "RAL 1021", "c2": "RAL 3020", "c3": "RAL 5010"})
    else:
        sp = draw(kind, seed, kind == "semi_tank")
    limits, state = maker("machine" if machine else "vehicle", sp)
    poses = [{}]
    if machine:
        for end in (0, 1):
            poses.append({k: bounds[end] for k, bounds in limits.items() if k in ("raise", "tip", "open", "slew")})
    for pose in poses:
        parts, _ = state(pose)
        assert any(p.name == name for p in parts)
        names = {name, "SENSOR CABLE"} if kind == "truck" and seed == 10233 else {name}
        assert not [f for f in build_check.inspect(parts, detailed=True) if names.intersection(f.names)]
        if kind == "rope_crawler":
            assert contacts(parts, "PENDANT PIN", "ROPE") == [2]
            assert contacts(parts, "PENDANT PIN", "CHORD") == [2]
            assert contacts(parts, "PENDANT PIN", "ROPE WHEEL") == [0]
        elif kind == "wheel_loader":
            assert contacts(parts, "FEED BLOCK", "HOSE") == [2]
            assert contacts(parts, "FEED BLOCK", "GRAB BEAM") == [1]
        elif kind == "bus":
            assert contacts(parts, "GAS PIPE", "BOTTLE VALVE") == [5]
        elif kind == "spmt":
            assert not any(contacts(parts, "HOSE MANIFOLD", "TURN MOTOR"))
            assert all(contacts(parts, "HOSE MANIFOLD", "DECK RIB"))
            assert all(contacts(parts, "END HOSE", "HOSE MANIFOLD"))
        elif kind == "semi_tank":
            assert contacts(parts, name, "AIR INLET") == [1]
            assert contacts(parts, name, "POWDER PIPE") == [1]
            assert not any(contacts(parts, name, "AIR SPRING"))
        elif "SENSOR CABLE" in names:
            assert all(contacts(parts, "SENSOR CABLE", "HUB CARRIER"))
            assert all(contacts(parts, "AIR FILTER", "FILTER BRACKET"))
