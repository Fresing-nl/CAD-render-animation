"""The loaders with one arm in the middle (task 0891f, round 2): the yard loader and the one whose arm slides out – as large as the real ones, clear of themselves, the bucket
where the numbers say, the arm that slides in its box; and the front hinge of every loader that bends is whole."""

SECS = 125      # until a run has recorded it (task 1022)
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
pytest.importorskip("bpy")

import machine_hits as H                                         # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M      # noqa: E402
from fresing_render.core.vehicles.machine_parts import yard_arms as A          # noqa: E402
from test_earth_skids import drawn, machine, posed               # noqa: E402

REAL = {("yard_loader", "1"): (1.200, 1.181, None), ("yard_loader", "2"): (1.468, 1.044, None), ("yard_loader", "3"): (1.453, 1.331, None), ("tele_loader", "5"): (2.189, None, 2.45), ("tele_loader", "7"): (2.500, 2.290, 2.70)}       # wheelbase, width, height (REF-yard-loader.md)
KINDS = ("yard_loader", "tele_loader")
ALL = [("yard_loader", "1", {"arm": "tele"}), ("yard_loader", "2", {}), ("yard_loader", "2", {"place": "yard_cab"}), ("yard_loader", "3", {"place": "yard_cab"}), ("yard_loader", "3", {"arm": "tele"}), ("tele_loader", "5", {}), ("tele_loader", "7", {})]


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_as_large_as_the_real_one(kind, size):
    between, width, top = REAL[kind, size]
    lay = F.FRAME.layout(machine(kind, size))
    assert not lay.clashes, [c.text for c in lay.clashes]
    assert lay.wheelbase == pytest.approx(between, abs=.005)
    parts = drawn(lay)
    tyres = [p.V for pc, p in parts if pc.kind == "wheel"]
    if width:
        assert 2 * max(abs(q[:, 1]).max() for q in tyres) == pytest.approx(width, abs=.03)
    assert min(q[:, 2].min() for q in tyres) == pytest.approx(0, abs=.02)
    if top:
        assert max(p.V[:, 2].max() for pc, p in parts if pc.kind == "cab" and "AERIAL" not in p.name) == pytest.approx(top, abs=.06)


@pytest.mark.parametrize("kind", KINDS)
def test_new_kinds_wait_for_the_owner(kind):
    m = F.module("machine", kind)
    assert not m.offered and m.starts and m.about
    assert all(i.startswith(kind) and "FR" not in name for i, (name, _q) in m.starts.items())


@pytest.mark.parametrize("kind,size,more", ALL)
def test_clear_of_itself_at_every_end(kind, size, more):
    sp = machine(kind, size, **more)
    for share in ({}, {"raise": .12, "tip": 1}, {"raise": .12, "tip": .62, "steer": 1}, {"raise": 1, "tip": 0, "extend": 1}, {"raise": 1, "tip": 1, "steer": 0}, {"raise": .5, "tip": .3, "extend": .5, "steer": 1}):
        lay = F.FRAME.layout(posed(sp, **share))
        assert not lay.clashes, (share, [c.text for c in lay.clashes])
        assert not H.hits(lay), share
    assert [q for q in H.loose(F.FRAME.layout(sp)) if "BEACON" not in q[0]] == []


@pytest.mark.parametrize("kind,size,more", ALL)
def test_the_buckets_pin_is_where_the_numbers_say(kind, size, more):
    """Arm at its highest: the pin as high as the arm's length and angle give, further out by as much as it slides; every cylinder can be made."""
    sp = machine(kind, size, **more)
    tele = more.get("arm", "yard" if kind == "yard_loader" else "tele") == "tele"
    pins = []
    for out in (0, 1):
        lay = F.FRAME.layout(posed(sp, **{"raise": 1, "extend": out}))
        assert not lay.rig.impossible()
        v = lay.v("arm")
        s = lay.rig.solve(lay.pose)
        L = A.reach(v)[0]
        pins.append(s.at("bucket", (v.arm[0] + L, 0, v.arm[2])))
        way = A.slides(v) if tele and out else 0
        assert pins[-1][2] == pytest.approx(v.arm[2] + (L + way) * np.sin(np.radians(A.HIGH[tele])), abs=.02)
    assert (np.linalg.norm(pins[1] - pins[0]) > .35) == tele


def test_the_sliding_arm_stays_in_its_box():
    for kind, size, more in ALL:
        for out in (0, 1):
            parts = {p.name: p.V for _pc, p in drawn(F.FRAME.layout(posed(machine(kind, size, **more), **{"raise": .6, "extend": out})))}
            if "INNER BOX" not in parts:
                continue
            a, b = parts["ARM BOX"], parts["INNER BOX"]
            u = b[:, [0, 2]].max(0) - b[:, [0, 2]].min(0)
            u = u / np.linalg.norm(u)
            inside = (a[:, [0, 2]] @ u).max() - (b[:, [0, 2]] @ u).min()
            assert inside > .12, (kind, size, out, inside)


@pytest.mark.parametrize("kind", (*KINDS, "wheel_loader"))
def test_the_front_hinge_reaches_from_the_pin_to_the_frame(kind):
    """The front half's plates ended at the pin once: two corners of their outline were swapped."""
    lay = F.FRAME.layout(machine(kind))
    front = [p.V for pc, p in drawn(lay) if p.name == "HINGE PLATE" and pc.module.id.endswith("_front")]
    assert len(front) == 2
    for q in front:
        assert q[:, 0].min() < lay.plan.waist < q[:, 0].max() - .06
        assert abs(q[q[:, 0] > q[:, 0].max() - .01][:, 1]).max() > .08, "as wide at the frame as it should be"


@pytest.mark.parametrize("kind,size,more", ALL)
def test_no_piece_is_thinned_by_the_app(kind, size, more):
    """A piece over its budget loses triangles by itself, and its rounds then show corners."""
    lay, free = F.FRAME.layout(machine(kind, size, **more)), {k: (10 ** 9,) * 3 for k in F.BUDGET}
    for pc in lay.pieces():
        if pc.kind in ("body", "cab", "arm", "wheel", "axle"):
            for i, level in enumerate(("close", "near", "light")):
                n = sum(len(p.T) for p in M.model_of(pc, level, False, free).parts)
                assert n <= F.BUDGET[pc.kind][i], (pc.module.id, level, n)
