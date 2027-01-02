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


def test_twenty_distinct_people():
    signatures = set()
    for look in range(20):
        shapes = P.person(look=look, helmet=False, outfit="STREET")
        assert abs(max(z for sh in shapes for _, _, z in P._points(sh))-1.75) < .01
        signatures.add((frozenset(sh.mat for sh in shapes), round(np.ptp(points(shapes, "eye_white")[:, 0]), 5)))
    assert len(signatures) == 20


@pytest.mark.parametrize("outfit", P.OUTFITS)
def test_distance_keeps_body_and_clothing(outfit):
    levels = [P.person(look=3, outfit=outfit, lod=lod) for lod in (P.DETAILED, P.NORMAL, P.LIGHT)]
    for ss in levels:
        assert set(P._outfit_mats(outfit)[0:1]) <= {s.mat for s in ss}
    sizes = [np.ptp([p for sh in ss for p in P._points(sh)], axis=0) for ss in levels]
    assert np.max(np.ptp(sizes, axis=0)) < .07
    assert len(levels[2]) < len(levels[1]) < len(levels[0])


@pytest.mark.parametrize("seat", P.SEATED)
@pytest.mark.parametrize("height", P.HEIGHTS)
def test_feet_and_both_hands(seat, height):
    from fresing_render.core.person_rig import Figure
    fig = Figure(height)
    pose = fig.from_angles(seat)
    for s in ("l", "r"):
        assert abs(min(q[2] for q in fig.sole_points(pose, s).values())) < 1e-6
        hand = fig.palm(pose, s)[0]
        if seat.endswith("WHEEL"):
            bus = seat == "BUS_WHEEL"
            centre = np.array([0., -.69, .88] if bus else [0., -.46, .70])
            axis = np.radians(0 if bus else 52)
            offset = hand - centre
            assert np.linalg.norm(offset) == pytest.approx(.23 if bus else .202, abs=.001)
            assert abs(offset @ [0, -np.cos(axis), -np.sin(axis)]) < .001
        else:
            thigh = fig.fk(pose)[s+"_thigh"]
            assert np.linalg.norm(hand-(.32*thigh[0]+.68*thigh[2])) == pytest.approx(.096*fig.k, abs=.002)
    ss = P.person(height=height, pose=seat, outfit="DRIVER", helmet=False)
    assert abs(min(p[2] for sh in ss for p in P._points(sh))) < .002


def test_middle_distance_retains_visible_features():
    shapes = P.person(lod=P.NORMAL, gloves=True)
    assert {"zip", "eye_dark", "lips", "reflective"} <= {sh.mat for sh in shapes}
    for side in "lr":
        hand = [sh for sh in shapes if getattr(sh, "bone", "") == side+"_hand"]
        assert len(hand) >= 2  # separate thumb
