"""Cut from test_ship_cargo.py (no file over 5 minutes): a cargo ship's name on her bows and her stern, clear of the water and of the signs."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from test_ship_cargo import SHIPS, ship

SPLIT_FROM = "test_ship_cargo"  # a lane run that picks that file picks this one too


@pytest.mark.parametrize("design,length", sorted({(d, c["length"]) for d, c, _q in SHIPS if d != "inland_ship" and "length" in c}))
def test_her_name_stands_on_both_bows_and_her_stern(design, length):
    """A name that finds no plating is left out without a word."""
    lay, m = ship(design, {"length": length}, "close")
    P = np.concatenate([np.asarray(p.V) for p in m.parts if p.name == "NAME"])
    assert all((P[:, 0] > .3 * length)[s * P[:, 1] > .1].any() for s in (1, -1))
    assert (P[:, 0] < -.49 * length).any()
    v = lay.hull_put.v
    assert P[P[:, 0] > .3 * length][:, 2].min() > v.boot + .1, 'in the water'
    name = P[(P[:, 0] > .3 * length) & (P[:, 1] > 0)][:, [0, 2]]
    for p in m.parts:                                                      # no sign painted over it
        if p.name == "SIGN":
            for t in p.V[p.T]:
                q = t[:, [0, 2]]
                assert t[0, 1] < 0 or (q.min(0) > name.max(0)).any() or (q.max(0) < name.min(0)).any(), "a sign over her name"
