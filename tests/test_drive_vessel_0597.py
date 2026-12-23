"""Study 0597's own tests of its ship, run on the app's drive core instead of the study's stand-in (task 0846a): the ship's file
and the tests are the study's, unchanged (``tests/drive_vessel_0597.py`` says what lies between them)."""

import drive_vessel_0597
import pytest

_tests = drive_vessel_0597.load()[2]
globals().update({k: v for k, v in vars(_tests).items() if k.startswith("test_")})


def _within_its_hold_limit(key, deg, cur) -> bool:
    """The study's own condition in ``test_hold_removes_a_steady_current``: a current above what the ship can hold against is not its
    case (``test_hold_above_its_limit_says_so`` is)."""
    m = _tests.VesselModel(_tests.P.BY_KEY[key])
    return cur <= 0.95 * (m.hold_beam if deg == 90 else m.hold_surge)


# the study lists two currents that are above the ship's limit and skips them as it runs; here they are not listed at all, so that a
# skip on GitHub still means that something is missing there. Every case that checks something runs.
_mark = next(q for q in test_hold_removes_a_steady_current.pytestmark if q.name == "parametrize")      # noqa: F821
_cases = [c for c in _mark.args[1] if _within_its_hold_limit(*c)]
assert len(_cases) == 4
test_hold_removes_a_steady_current.pytestmark = [pytest.mark.parametrize(_mark.args[0], _cases)]       # noqa: F821
