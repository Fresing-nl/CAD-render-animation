"""More offshore work ship checks. Split the larger geometry checks for the runners."""

SECS = 142      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from test_ship_work import F, _lay, _made, _piece

SPLIT_FROM = "test_ship_work"


def _gap(V, T, axis):
    """The smallest distance, seen from above, of a part's edges from an upright line."""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    A, d = V[e[:, 0], :2] - axis, V[e[:, 1], :2] - V[e[:, 0], :2]
    t = np.clip(-(A * d).sum(1) / ((d * d).sum(1) + 1e-12), 0, 1)
    return float(np.hypot(*(A + t[:, None] * d).T).min())


@pytest.mark.parametrize("level", ("close", "near", "light"))
def test_nothing_of_the_crane_goes_through_a_leg(level):
    """Owner, 28 Dec 2026: the boom's ropes ran straight through the leg the crane stands round."""
    for n, kind in ((80, "round"), (110, "lattice"), (140, "round"), (175, "lattice"), (175, "round")):
        for rise, turn in ((None, 0), (60, -80), (78, 35)):
            own = {} if rise is None else {"cranes": [["leg_crane", {"rise": rise, "turn": turn, "rest": "no"}]]}
            own["stands"] = [["work_legs", {"kind": kind}]]
            L = _lay("wind_installer", length=n, **own)
            c = _piece(L, "leg_crane")
            parts = F.placed(_made(c, level), c, set(), set()).parts
            for p in (p for p in L.puts if p.module.id == "work_legs"):
                r = max(np.hypot(q.V[:, 0], q.V[:, 1]).max() for q in _made(p).parts if q.name in ("LEG", "LEG RACK", "LEG BRACE", "LEG HEAD"))
                bad = {(q.name, round(g - r, 2)) for q in parts if q.node != "body" for g in [_gap(np.asarray(q.V), np.asarray(q.T), p.at[:2])] if g < r + .05}
                assert not bad, (n, rise, p.at, bad)
