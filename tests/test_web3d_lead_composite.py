"""Task 0572e: a lead motion made of lead motions on the web 3D page – no Blender.

The page's data (child rows ``{"m": k, …}``, ``menu``, ``stops``), its Python twin (``core/web3d_lead.motion_values`` /
``child_positions``) against ``core/lead_motions.values`` / ``child_positions`` on random composites (whole, part,
backwards, up to 4 deep, overlapping bars, pauses, loops), the page's JavaScript against the twin in headless Chromium,
and the Motions panel (rows only for what is in the menu, stop chips that play there, children that follow).
"""

import json
import random

import pytest

from fresing_render.core import lead_motions as lm
from fresing_render.core import web3d_lead as core

JOINTS = ["J0", "J1", "J2", "J3"]
IDS = {n: i for i, n in enumerate(JOINTS)}
EASE = ["SMOOTH", "LINEAR", "EASE_IN", "EASE_OUT"]


def random_library(seed: int, n: int = 6, loops: bool = False) -> list:
    """``n`` lead motions M0 … : joint rows with windows that may overlap, pauses (a window of no width), a jump, and
    child rows that run other ones (whole, part, backwards); children come from lower indices – with ``loops`` from any."""
    rnd = random.Random(seed)
    out = []
    for k in range(n):
        rows = []
        for _ in range(rnd.randint(1, 3)):
            a = rnd.choice([0, 0, 10, 25, 40, 55, 70])
            b = rnd.choice([a, a + 20, a + 35, 100, 100])
            rows.append(lm.Row(rnd.choice(JOINTS), rnd.uniform(-1, 1), rnd.uniform(-1, 1), a, min(b, 100.0),
                               rnd.choice(EASE)))
        if k or loops:
            for _ in range(rnd.randint(0, 3)):
                c = rnd.randrange(n) if loops else rnd.randrange(k)
                a = rnd.choice([0, 0, 20, 50, 60])
                b = rnd.choice([a + 30, 80, 100, 100])
                f, t = rnd.choice([(0, 100), (100, 0), (0, 60), (30, 100), (80, 20)])
                rows.append(lm.ChildRow(f"M{c}", a, min(b, 100.0), f, t, rnd.choice(EASE)))
        rnd.shuffle(rows)
        out.append(lm.LeadMotion(f"M{k}", rows, 3.0))
    return out


def page_data(lib: list, in_menu=None) -> list:
    kids = {m.name: i for i, m in enumerate(lib)}
    return [core.motion_entry(m, IDS, None, ["0 %", "100 %"], kids) for m in lib]


POSITIONS = [0, 7.5, 20, 25, 33.3, 40, 50, 55, 60, 66.6, 70, 85, 99.9, 100]


@pytest.mark.parametrize("loops", [False, True])
def test_the_page_twin_gives_the_apps_values_and_follows(loops):
    worst = 0.0
    for seed in range(40):
        lib = random_library(seed, loops=loops)
        data = page_data(lib)
        look = {m.name: m for m in lib}
        for k, m in enumerate(lib):
            for p in POSITIONS:
                want = {IDS[j]: v for j, v in lm.values(m, p, look).items()}
                got = core.motion_values(data, k, p)
                assert set(got) == set(want), (seed, k, p)
                for j in want:
                    worst = max(worst, abs(got[j] - want[j]))
                wp = {int(n[1:]): v for n, v in lm.child_positions(m, p, look).items()}
                gp = core.child_positions(data, k, p)
                assert set(gp) == set(wp) and all(abs(gp[c] - wp[c]) < 1e-9 for c in wp), (seed, k, p, gp, wp)
    assert worst < 1e-9


def test_joint_values_over_composites_the_last_moved_wins():
    lib = random_library(3)
    data = page_data(lib)
    pos = [0.0] * len(lib)
    pos[4], pos[5] = 60.0, 30.0
    both = core.joint_values(data, pos, [0, 0, 0, 0, 1, 2])
    a, b = core.motion_values(data, 4, 60.0), core.motion_values(data, 5, 30.0)
    assert both == {**a, **b}
    assert core.joint_values(data, pos, [0, 0, 0, 0, 2, 1]) == {**b, **a}


def test_joint_only_data_is_exactly_what_it_was():
    boom = lm.LeadMotion("Boom up and out", [lm.Row("Boom", 0.0, 0.5, 0, 60), lm.Row("Trolley", 0.0, 1.5, 40, 100, "LINEAR")],
                         4.0, "The boom goes up, then the trolley runs out")
    e = core.motion_entry(boom, {"Boom": 0, "Trolley": 1}, 12.3456, ["0 %", "100 %"])
    assert json.dumps(e, sort_keys=False) == (
        '{"name": "Boom up and out", "about": "The boom goes up, then the trolley runs out", "seconds": 4.0, '
        '"rows": [{"j": 0, "v0": 0.0, "v1": 0.5, "start": 0.0, "end": 60.0, "easing": "SMOOTH"}, '
        '{"j": 1, "v0": 0.0, "v1": 1.5, "start": 40.0, "end": 100.0, "easing": "LINEAR"}], "at": 12.346, '
        '"ends": ["0 %", "100 %"]}')
    assert "menu" not in e and "stops" not in e


def test_a_composite_entry_has_child_rows_menu_and_stops():
    up = lm.LeadMotion("Boom up", [lm.Row("J0", 0.0, 0.6)], 3.0, in_menu=False)
    out = lm.LeadMotion("Trolley out", [lm.Row("J1", 0.0, 1.5, easing="LINEAR")])
    both = lm.LeadMotion("Set up", [lm.ChildRow("Boom up", 0, 40, 0, 100), lm.ChildRow("Trolley out", 40, 100, 100, 0),
                                    lm.ChildRow("Gone", 0, 100)], 6.0, stops=[lm.Stop("Out", 100.0), lm.Stop("Up", 40.0)])
    kids = {"Boom up": 0, "Trolley out": 1, "Set up": 2}
    assert core.motion_entry(up, IDS, None, ["0°", "34°"], kids)["menu"] is False
    assert "menu" not in core.motion_entry(out, IDS, None, ["0", "1"], kids)
    e = core.motion_entry(both, IDS, 5.0, ["0 %", "100 %"], kids)
    assert e["rows"] == [{"m": 0, "from": 0.0, "to": 100.0, "start": 0.0, "end": 40.0, "easing": "LINEAR"},
                         {"m": 1, "from": 100.0, "to": 0.0, "start": 40.0, "end": 100.0, "easing": "LINEAR"}]   # "Gone" out
    assert e["stops"] == [{"name": "Up", "at": 40.0}, {"name": "Out", "at": 100.0}] and "menu" not in e


def test_a_loop_and_a_fifth_level_are_left_out_as_in_the_app():
    chain = [lm.LeadMotion(f"C{k}", [lm.ChildRow(f"C{k + 1}")] if k < 5 else [lm.Row("J0", 0.0, 1.0)]) for k in range(6)]
    data = page_data(chain)
    assert core.motion_values(data, 0, 50.0) == {}                 # C0 > C1 > C2 > C3 > C4: five levels: too deep
    assert lm.values(chain[0], 50.0, chain) == {}
    assert core.motion_values(data, 2, 50.0) == {0: pytest.approx(0.5)}           # C2 > C3 > C4 > C5: four
    loop = [lm.LeadMotion("A", [lm.ChildRow("B"), lm.Row("J0", 0.0, 1.0)]), lm.LeadMotion("B", [lm.ChildRow("A")])]
    assert core.motion_values(page_data(loop), 0, 30.0) == {0: pytest.approx(lm.values(loop[0], 30.0, loop)["J0"])}


# ---------------------------------------------------------------------------
# the page in headless Chromium
# ---------------------------------------------------------------------------

def _write(tmp_path, lib, in_menu=None):
    from test_web_player import write
    data = page_data(lib)
    for m, e in zip(lib, data):
        if not m.in_menu:
            e["menu"] = False
    import test_web_player as tp
    keep = tp.lead_block
    tp.lead_block = lambda animated, n=3: {
        "t": 0.0, "joints": [{"clip": 1 if animated else 0, "lo": 0.0, "hi": 1.0, "apply": 0, "kind": "SLIDE", "parts": 1}
                             for _ in JOINTS], "motions": data}
    try:
        return write(tmp_path / "c.html", lead=1)[0]
    finally:
        tp.lead_block = keep


def _browser(tmp_path):
    from test_web_player import NODE, _browser_works
    if not NODE or not _browser_works(tmp_path):
        pytest.skip("no browser (GitHub's Linux runners): the twin is checked above in Python")


def test_the_pages_javascript_gives_the_twins_numbers(tmp_path):
    _browser(tmp_path)
    from test_web_player import probe
    lib = random_library(7, n=6) + random_library(11, n=6, loops=True)
    for m in lib[6:]:
        m.name = "L" + m.name
    for m in lib[6:]:
        for r in m.rows:
            if lm.is_child(r):
                r.child = "L" + r.child
    path = _write(tmp_path, lib)
    data = page_data(lib)
    steps = [{"eval": f"[{POSITIONS!r}.map(p => frPage.motionValues({k}, p)), "
                      f"{POSITIONS!r}.map(p => frPage.childPositions({k}, p))]"} for k in range(len(lib))]
    out = probe(path, steps, query="soft=0")
    assert out["ok"], out
    worst = 0.0
    for k, (vals, pos) in enumerate(out["out"]):
        for p, v, c in zip(POSITIONS, vals, pos):
            want, wc = core.motion_values(data, k, p), core.child_positions(data, k, p)
            assert {int(j) for j in v} == set(want), (k, p)
            assert {int(j) for j in c} == set(wc), (k, p)
            worst = max([worst] + [abs(v[str(j)] - want[j]) for j in want] + [abs(c[str(j)] - wc[j]) for j in wc])
    assert worst < 1e-9


def _menu_library():
    up = lm.LeadMotion("Boom up", [lm.Row("J0", 0.0, 1.0, easing="LINEAR")], 2.0, in_menu=False)
    out = lm.LeadMotion("Trolley out", [lm.Row("J1", 0.0, 1.0, easing="LINEAR")], 2.0)
    both = lm.LeadMotion("Set up", [lm.ChildRow("Boom up", 0, 50, 0, 100), lm.ChildRow("Trolley out", 50, 100, 0, 100)],
                         2.0, stops=[lm.Stop("Raised", 50.0), lm.Stop("Out", 100.0)])
    return [up, out, both]


def test_the_panel_has_rows_for_the_menu_stop_chips_and_children_that_follow(tmp_path):
    _browser(tmp_path)
    from test_web_player import probe
    path = _write(tmp_path, _menu_library())
    names = "[...document.querySelectorAll('#fr-mpanel .fr-mname')].map(e => e.textContent)"
    chips = "[...document.querySelectorAll('#fr-mpanel .fr-mchip')].map(e => e.textContent)"
    state = "(function () { var s = frPage.leadState(); return [s.motions.map(m => m.pos), s.motions.map(m => m.movedBy), s.joints]; })()"
    out = probe(path, [
        {"click": "#fr-motions .fr-mbtn"},
        {"eval": f"[{names}, {chips}, document.querySelector('#fr-mpanel h2').textContent, "
                 "document.querySelector('#fr-motions .fr-count').textContent]"},
        {"eval": "frPage.setMotion(2, 75), " + state},
        {"eval": "frPage.setMotion(0, 20), " + state},               # the hidden child moved by hand: it has no row
        {"eval": "frPage.setMotion(2, 30), " + state},
        {"click": "#fr-mpanel .fr-mchip:nth-child(2)"}, {"wait": 1900},
        {"eval": "[frPage.leadState().playing, frPage.leadState().motions[2].pos, "
                 "[...document.querySelectorAll('#fr-mpanel .fr-mchip')].map(e => e.getAttribute('aria-pressed'))]"},
        {"eval": "frPage.motionsBack(), " + state},
        {"eval": "frPage.setMotion(2, 100), frPage.openMotions(true), frPage.viewLink()"},
    ], query="soft=0")
    assert out["ok"], out
    o = out["out"]
    assert o[1][0] == ["Trolley out", "Set up"] and o[1][1] == ["Raised", "Out"]       # no row for "Boom up"
    assert o[1][2] == "Motions (2)" and o[1][3] == "2"
    pos, by, joints = o[2]
    assert pos == [100.0, 50.0, 75.0] and by[0] == "Set up" and by[1] == "Set up"   # children follow
    assert joints[0] == 1.0 and joints[1] == pytest.approx(0.5)
    pos, by, joints = o[3]
    assert pos[0] == 20.0 and by[0] == "" and by[2] == "Boom up"     # 0309's rule: the composite says so
    pos, by, joints = o[4]
    assert pos == [60.0, 0.0, 30.0] and joints[0] == pytest.approx(0.6) and joints[1] is not None
    assert o[7][0] == -1 and o[7][1] == 100.0 and o[7][2] == ["false", "true"]    # the chip played to "Out" and stays
    assert o[8][0] == [0, 0, 0] and o[8][1][0] == "" and o[8][1][1] == ""     # the sliders all at 0 %
    assert "lead=" in o[9] and "2:100" in o[9]
