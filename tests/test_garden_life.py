"""1015e. All plots invented. Metres."""
import json
import math

import pytest

from fresing_render.core import garden_life as life

PLOT = [(0, 0), (12, 0), (12, 18), (0, 18)]


def test_street_and_controls():
    def row(street, **kw):
        return [life.garden(PLOT, street=street, number=n, **kw) for n in range(40)]

    a = row("Lime")
    assert a == row("Lime")
    assert len({p["household"]["way"] for p in a}) >= 6
    assert len({p["household"]["mix"] for p in a}) >= 6
    assert all(0 <= p["household"][k] <= 1 for p in a for k in ("money", "tidy"))
    assert a[0]["household"] != row("Oak")[0]["household"]
    assert a[0]["household"] != life.garden(PLOT, street="Lime", country="DE")["household"]
    assert all(p["household"]["tidy"] > q["household"]["tidy"]
               for p, q in zip(row("Lime", tidy="Tidy"), row("Lime", tidy="Messy")))
    assert not any(p["things"] for p in row("Lime", amount=0))
    assert json.dumps(a, allow_nan=False)


def test_buildings():
    ring = [(2, 12), (4, 13), (3, 15), (1, 14)]
    p = life.garden(PLOT, buildings=[dict(id="r", kind="shed", outline=ring, source="register")])
    shed, = [t for t in p["things"] if t["kind"] == "shed"]
    assert shed["outline"] == ring
    assert shed["turn"] == pytest.approx(math.degrees(math.atan2(1, 2)))
    assert shed["confidence"] == "sure" and "register" in shed["why"]
    assert {"terrace", "lawn", "bed", "path"} <= {z["kind"] for z in p["zones"]}
