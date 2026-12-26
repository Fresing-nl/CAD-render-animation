"""The triangles of every type of boat and ship put together from modules (tasks 0890a, 0892c), as she comes and with as many things on her as she takes."""
from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from test_ship_frame import B, F, TYPES, _lay, _new, kit       # noqa: E402

SPLIT_FROM = "test_ship_frame"  # task 0892c: a lane run that picks that file picks this one too


@pytest.mark.parametrize("part", range(4))
@pytest.mark.parametrize("level", F.LEVELS)
def test_a_ship_keeps_its_triangles(level, part):
    most = F.WHOLE[F.LEVELS.index(level)]
    for design in TYPES[part::4]:
        if level == "close" and design not in ("heavy_transport", "ctv_large"):
            continue
        n = kit.triangles(F.make(_new(design), level).parts)
        assert 60 < n <= most, (design, n)


def _laden(design):
    """As many things on her as she takes."""
    sp = _new(design)
    for n in ("top", "ends", "stands", "cranes"):
        for o in F.FRAME.field(sp, n).options:
            for _ in range(3):
                now = F.FRAME.layout(sp).listed(n)
                if len(now) < 12 and not F.FRAME.why_not(sp, n, o.id):
                    sp = B.change(sp, **{n: [*now, o.id]})
    return sp


@pytest.mark.parametrize("part", range(4))
def test_a_laden_ship_keeps_its_triangles(part):
    for design in TYPES[part::4]:
        lay = _lay(_laden(design))
        for level, most in (("light", 8000), ("far", 400)):
            assert kit.triangles(F.joined(lay, level).parts) <= most, (design, level)
