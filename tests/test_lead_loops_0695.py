"""Task 0695 (0667 lead 3): a loop of lead motions is left out whole, wherever it is played – no Blender.

A runs B and B runs A (picked through a bar's search field, which Add refuses). Before: B at 50 % played A's own rows
(Boom 15°), cut only at the second visit, while the app said the row was "left out". Now the row that leads back into
a lead motion on the way is left out, in the app's core, in the page's Python twin and in the page's JavaScript.
"""

import math

import pytest

from fresing_render.core import lead_motions as lm
from fresing_render.core import web3d_lead as page

IDS = {"Boom": 0, "Trolley": 1, "Hook": 2}


def loop_library():
    a = lm.LeadMotion("A", [lm.Row("Boom", 0.0, math.radians(30)), lm.ChildRow("B", 0.0, 100.0)])
    b = lm.LeadMotion("B", [lm.Row("Trolley", 0.0, 1.0), lm.ChildRow("A", 0.0, 100.0)])
    c = lm.LeadMotion("C", [lm.ChildRow("B", 0.0, 100.0), lm.Row("Hook", 0.0, 2.0)])
    return [a, b, c]


def page_data(lib):
    kids = {m.name: i for i, m in enumerate(lib)}
    return [page.motion_entry(m, IDS, None, ["0 %", "100 %"], kids) for m in lib]


def test_b_does_not_play_as_rows():
    lib = loop_library()
    v = lm.values(lib[1], 50.0, lib)
    assert "Boom" not in v                       # was 0.2618 (15°): A's own row was played through B
    assert v["Trolley"] == pytest.approx(0.5)
    assert "Trolley" not in lm.values(lib[0], 50.0, lib)       # and A does not play B's
    assert lm.joints_of(lib[1], lib) == ["Trolley"]
    assert lm.joints_of(lib[0], lib) == ["Boom"]
    assert lm.child_positions(lib[1], 50.0, lib) == {}


def test_a_lead_motion_that_runs_a_looping_one_plays_it_as_it_plays_alone():
    lib = loop_library()
    v = lm.values(lib[2], 50.0, lib)
    assert v == {"Trolley": pytest.approx(0.5), "Hook": pytest.approx(1.0)}
    assert lm.child_positions(lib[2], 50.0, lib) == {"B": pytest.approx(50.0)}


def test_the_app_marks_the_same_rows_it_leaves_out():
    lib = loop_library()
    d = {m.name: m for m in lib}
    assert lm.can_hold("C", "B", d)[0]             # C › B is no loop: played
    for parent, child in (("B", "A"), ("A", "B")):  # both rows of the loop say "left out" – and are left out
        ok, why = lm.can_hold(parent, child, d)
        assert not ok and "cannot end up running itself" in why


def test_the_pages_python_twin_leaves_the_loop_out_too():
    lib = loop_library()
    data = page_data(lib)
    assert page.motion_values(data, 1, 50.0) == {1: pytest.approx(0.5)}
    assert page.motion_values(data, 0, 50.0) == {0: pytest.approx(math.radians(15))}
    assert page.motion_values(data, 2, 50.0) == {1: pytest.approx(0.5), 2: pytest.approx(1.0)}
    assert page.child_positions(data, 1, 50.0) == {}
    assert page.child_positions(data, 2, 50.0) == {1: pytest.approx(50.0)}


def test_the_pages_javascript_leaves_the_loop_out(tmp_path):
    import test_web3d_lead_composite as tc
    tc._browser(tmp_path)
    from test_web_player import probe
    lib = loop_library()
    keep_ids, keep_joints = tc.IDS, tc.JOINTS
    tc.IDS, tc.JOINTS = IDS, list(IDS)
    try:
        path = tc._write(tmp_path, lib)
    finally:
        tc.IDS, tc.JOINTS = keep_ids, keep_joints
    steps = [{"eval": f"[frPage.motionValues({k}, 50), frPage.childPositions({k}, 50)]"} for k in range(3)]
    out = probe(path, steps, query="soft=0")
    assert out["ok"], out
    (va, ca), (vb, cb), (vc, cc) = out["out"]
    assert set(vb) == {"1"} and vb["1"] == pytest.approx(0.5)          # B: its own Trolley only (was Boom too)
    assert set(va) == {"0"} and va["0"] == pytest.approx(math.radians(15))
    assert set(vc) == {"1", "2"} and cb == {} and set(cc) == {"1"}
