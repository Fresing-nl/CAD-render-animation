"""More of the offshore sea trials, split for the test runners."""

SECS = 138      # until a run has recorded it (task 1022)
import numpy as np

from test_offshore_boats import cases, made  # noqa: F401

SPLIT_FROM = "test_offshore_boats"

TestShips = cases("flat_barge", "jackup_barge", "jackup_ship")


def test_the_legs_of_a_jack_up_reach_the_ground(made):
    """Up: no deeper than her bottom. Down: far under it, the same legs, and she can still be drawn up along them."""
    for n in ("jackup_barge", "jackup_ship"):
        low = {}
        for k in ("up", "down"):
            m = made(n, "near", hull_legs=k)
            low[k] = min(p.V[:, 2].min() for p in m.parts if p.node.startswith("leg_"))
            bottom = np.asarray(m.hull[0])[:, 2].min()
            assert all(m.moves[f"leg_{j}"].how == "slide" for j in range(1, 5))
        assert low["up"] > bottom - 1.5 and low["down"] < bottom - 8, (n, low, bottom)
