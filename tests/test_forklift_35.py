"""Task 0891b: the 3.5 t forklift in its finished look, put together from the frame's pieces."""
import os
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import machine_hits as H                                                 # noqa: E402
import smooth_check                                                      # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F      # noqa: E402
from fresing_render.core.vehicles.machine_parts import forklift_35 as F35           # noqa: E402

BASE = F.starts()["diesel_3_5t"][1]
ALL = ["beacon", "work_front", "work_rear", "spot", "camera", "extinguisher", "fire_guard", "marks", "number"]


def lay(**choices):
    return F.FRAME.layout({**BASE, **choices})


@pytest.mark.parametrize("level, whole, painted", [("close", 75, 3), ("near", 160, 32)])
def test_its_surfaces_stay_smooth(level, whole, painted):
    """What ``tools/smooth_check.py`` found when it landed, and a little: a change that brings bumps back fails here (before the mend: 439 and 518)."""
    P = F.make(BASE, level).parts
    got, _out = smooth_check.check(P)
    seen = [q for q in got if q.at[0] < -1.70 and P[q.index].mat == "body"]              # the counterweight, all that one sees of it
    assert len(got) <= whole and len(seen) <= painted, "\n".join(q.text() for q in [*seen, *got][:20])


FITS = [dict(place="guard", drive="gas"), dict(place="half", drive="electric"), dict(tool_guard="yes", things=ALL), dict(wheelbase=2.2, width=1.55, top=2.30), dict(wheelbase=1.85, width=1.35, top=2.2, arm_height=2.6),
        dict(arm_height=4.0), dict(arm_free="full"), dict(arm_stages="3", arm_free="full"), dict(tyre="air", doors="open"), dict(to_lift=3.1, to_tilt=6.0), dict(to_lift=1.0, to_tilt=-3.0, to_steer=40.0, to_side=.1)]


@pytest.mark.parametrize("choices", FITS, ids=lambda c: "-".join(f"{k}={v if not isinstance(v, list) else 'all'}" for k, v in c.items()))
def test_it_keeps_its_look_with_every_other_piece(choices):
    q = lay(**choices)
    assert q.clashes == [] and q.plan.look == F35.LOOK
    assert H.hits(q) == []
    assert kit.triangles(F.make({**BASE, **choices}, "near").parts) <= 60000 and kit.triangles(F.make({**BASE, **choices}, "light").parts) <= 6000


@pytest.mark.parametrize("choices", [dict(), dict(top=2.2), dict(arm_height=4.0), dict(arm_free="full"), dict(arm_stages="3", arm_free="full")], ids=str)
def test_nothing_cuts_the_mast_in_the_first_of_its_lift(choices):
    """0976f: both lift lugs stood 16 mm in the outer rails and 20 mm in their tie from 0 to 30 mm of lift. The outer section ends under them."""
    found = {z: got for z in (0.0, .03, .07) if (got := H.hits(lay(**choices, to_lift=z)))}
    assert found == {}


def test_other_sizes_and_weights_keep_the_plain_pieces():
    assert [lay(**c).plan.look for c in (dict(size="5"), dict(weight="plates"), dict(place="stand"))] == ["", "", ""]


def test_its_pieces_know_where_they_are_held():
    assert {"door_fl", "door_fr"} <= set(F.make(BASE, "near", True).doors)
    m = F.make(BASE, "near")
    P = {p.name for p in m.parts}
    assert {"COUNTERWEIGHT", "SIDE COVER", "CAB DOOR", "MAST RAIL", "INNER RAIL", "FORK", "TYRE BLOCK"} <= P
    tail = [q for q in m.lamps if q.name.startswith("tail.")]
    assert len(tail) == 2 and all(q.at[0] < -2.2 for q in tail)


def test_another_size_stretches_only_between_the_wheels():
    """The arch, the lamps and the round corners keep their size along the truck; the skins still end where the weight begins."""
    f = F35.Fit(type("V", (), {"wheelbase": 2.30, "width": 1.446, "top": 2.414})())
    a, b = f.at([[-2.40, 0, .5]])[0], f.at([[-1.66, 0, .5]])[0]
    assert np.isclose(b[0] - a[0], .74) and np.isclose(f.at([[0, 0, .5]])[0][0], 0) and np.isclose(a[0], -2.67)
