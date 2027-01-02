"""1050c. Inspect the generated surfaces, including what is still visible across the street."""
import numpy as np
import pytest

from fresing_render.core import props_detail as P


def points(shapes, name):
    return np.array([p for sh in shapes if sh.mat == name for p in P._points(sh)])


def test_two_workers():
    for k, outfit in enumerate(("OFFSHORE", "WORKSHOP")):
        ss = P.person(look=k, outfit=outfit, gloves=True)
        assert {"eye_white", "eye_dark", "zip", "reflective", "sole_rubber"} <= {s.mat for s in ss}
        eyes = points(ss, "eye_white")
        assert .05 < np.diff([eyes[eyes[:, 0] < 0, 0].mean(), eyes[eyes[:, 0] > 0, 0].mean()])[0] < .07
        assert 1.53 < eyes[:, 2].mean() < 1.65
