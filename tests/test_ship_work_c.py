"""More offshore work ship checks. Split the larger geometry checks for the runners."""

SECS = 75      # until a run has recorded it (task 1022)
import pytest

from test_ship_work import B, F, LOADS, _lay, _made, kit

SPLIT_FROM = "test_ship_work"


@pytest.mark.parametrize("design,load", [("wind_installer", "turbines"), ("crane_ship", "foundations"), ("service_ship", "containers")])
def test_triangles(design, load):
    sp = B.new("offshore", design=design, load=load)
    for level, most in (("close", 400000), ("near", 80000), ("light", 8000), ("far", 400)):
        got = F.make(sp, level) if level != "far" else F.make(sp, "far")
        assert 0 < kit.triangles(got.parts) <= most, level


def test_nothing_of_a_cable_layer_on_them():
    for design in LOADS:
        words = " ".join(f"{p.module.id} {p.module.label} " + " ".join(q.name for q in _made(p).parts) for p in _lay(design).puts).lower()
        for w in ("carousel", "tensioner", "chute", "quadrant", "cable reel", "cable tank", "plough", "trench"):
            assert w not in words, (design, w)
