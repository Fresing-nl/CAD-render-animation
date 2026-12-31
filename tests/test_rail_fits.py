"""Rail fittings at Close-up (1023f)."""
import bpy  # noqa: F401 – mathutils
import pytest

from fresing_render.core import build_check
from tools.build_check import maker
from test_wheels_rail_fits import contacts, draw


@pytest.mark.parametrize("kind,seed,names", [
    ("rail_loco", 10233, {"AIR PIPE"}),
    ("rail_wagon", None, {"BRAKE ROD", "MARK PLATE"}),
    ("rail_wagon", 10232, {"FIXED BAR"}),
    ("rail_wagon", 10233, {"AIR PIPE"}),
    ("rail_coach", 10231, {"ROLL BAR ROD", "PIPE"}),
])
def test_rail_connections(kind, seed, names):
    _, state = maker("vehicle", draw(kind, seed))
    parts, _ = state({})
    assert names <= {p.name for p in parts}
    assert not [f for f in build_check.inspect(parts, detailed=True) if names.intersection(f.names)]
    if kind == "rail_coach":
        assert all(contacts(parts, "ROLL BAR ROD", "ROLL LINK MOUNT"))
        assert all(contacts(parts, "ROLL LINK MOUNT", "SPRING CAP"))
        assert all(contacts(parts, "SPRING CAP", "AIR SPRING"))
    if "MARK PLATE" in names:
        assert all(contacts(parts, "MARK PLATE", "PLATE BRACKET"))
        assert all(contacts(parts, "PLATE BRACKET", "LONG BEAM"))
