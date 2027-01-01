"""The loaders with the large cab between two arms, and the loader on steel tracks (task 0891f, round 2): as large as the real ones, clear of themselves, their doors and
arms where one expects them; and the shine of a body cut from a smooth one."""

SECS = 778      # until a run has recorded it (task 1022)
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
pytest.importorskip("bpy")

import machine_hits as H                                         # noqa: E402
from fresing_render.core import vehicles as V                    # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M      # noqa: E402

# kind, size -> between the wheels or idlers, width over tyres or tracks, height of the cab, the bucket's pin at the most (REF-skid-steer.md, REF-crawler-loader.md), metres
REAL = {("track_roomy", "43"): (1.525, 1.65, 2.00, 3.02), ("track_roomy", "53"): (1.72, 1.98, 2.106, 3.18), ("skid_roomy", "33"): (1.07, 1.70, 1.89, 2.85), ("skid_roomy", "41"): (1.18, 1.86, 2.02, 3.05),
        ("crawler_loader", "17"): (2.45, 2.30, 3.16, 3.663), ("crawler_loader", "22"): (2.58, 2.39, 3.33, 4.051)}
KINDS = sorted({k for k, _s in REAL})
ROOMY = ("skid_roomy", "track_roomy")
SHARED = ("BEACON", "ram_tube")                                  # pieces of the shared shelf with a word of their own elsewhere


def machine(kind, size=None, **choices):
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id, **({"size": size} if size else {}))
    for k, v in choices.items():
        sp = V.change(sp, **{k: v})
    return sp


def posed(sp, **share):
    """The numbers named at this share of their way."""
    for q in F.FRAME.layout(sp).rig.moves:
        if q.id in share:
            sp = {**sp, "to_" + q.id: q.on_step(q.lo + (q.hi - q.lo) * share[q.id])}
    return sp


def drawn(lay, level="near"):
    return [(pc, p) for pc in lay.pieces() for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts]


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_as_large_as_the_real_one(kind, size):
    between, width, top, up = REAL[kind, size]
    sp = machine(kind, size)
    lay = F.FRAME.layout(sp)
    assert not lay.clashes, [c.text for c in lay.clashes]
    assert lay.wheelbase == pytest.approx(between, abs=.005)
    parts = drawn(lay)
    runs = [p.V for pc, p in parts if pc.kind == "wheel" or p.name in ("TRACK", "TRACK BAR", "TRACK SHOE")]
    assert 2 * max(abs(q[:, 1]).max() for q in runs) == pytest.approx(width, abs=.03)
    assert min(q[:, 2].min() for q in runs) == pytest.approx(0, abs=.02)
    assert max(p.V[:, 2].max() for pc, p in parts if pc.kind == "cab" and "AERIAL" not in p.name) == pytest.approx(top, abs=.06)
    high = F.FRAME.layout(posed(sp, **{"raise": 1}))
    pin = np.concatenate([p.V for pc, p in drawn(high) if p.name == "BUCKET PIN" and pc.module.id in ("crawler_beams", "roomy_beam")])
    assert (pin[:, 2].min() + pin[:, 2].max()) / 2 == pytest.approx(up, abs=.05)


@pytest.mark.parametrize("kind", KINDS)
def test_new_kinds_wait_for_the_owner(kind):
    m = F.module("machine", kind)
    assert not m.offered and m.starts and m.about
    for i, (name, _q) in m.starts.items():
        assert i.startswith(kind) and "FR" not in name


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_clear_of_itself_at_every_end(kind, size):
    sp = machine(kind, size)
    for share in ({}, {"raise": 1}, {"raise": 1, "tip": 0}, {"raise": 1, "tip": 1}, {"raise": .5, "tip": 1}, {"raise": .5, "tip": .3}, {"tip": 1}):
        lay = F.FRAME.layout(posed(sp, **share))
        assert not lay.clashes, (share, [c.text for c in lay.clashes])
        assert not H.hits(lay), share
        assert not [q for q in H.loose(lay) if not q[0].startswith(SHARED)], share


def test_the_crawler_loaders_door_opens_beside_the_machine():
    """The door is in the left side, turns about its rear edge, and hits nothing on its way."""
    sp = machine("crawler_loader")
    shut, wide = (F.FRAME.layout(V.change(sp, doors=d)) for d in ("closed", "open"))
    assert not wide.clashes and not H.hits(wide)
    a, b = (np.concatenate([p.V for _pc, p in drawn(q) if p.name == "CAB DOOR" and p.V[:, 1].mean() > 0]) for q in (shut, wide))
    assert np.ptp(a[:, 1]) < .30 and b[:, 1].max() > a[:, 1].max() + .4
    assert b[:, 0].mean() < a[:, 0].mean()


@pytest.mark.parametrize("kind,size", [q for q in sorted(REAL) if q[0] in ROOMY])
def test_the_front_door_opens_between_the_arms(kind, size):
    """The whole front is the door: it turns to the left with the arms up and touches neither the arms nor the cab."""
    sp = posed(machine(kind, size, doors="open"), **{"raise": 1})
    wide = F.FRAME.layout(sp)
    assert not wide.clashes and not H.hits(wide)
    a, b = (np.concatenate([p.V for _pc, p in drawn(q) if p.name == "CAB DOOR"]) for q in (F.FRAME.layout(machine(kind, size)), wide))
    assert abs(a[:, 1].mean()) < .05 and b[:, 0].max() > a[:, 0].max() + .4 and b[:, 1].min() > -.02


@pytest.mark.parametrize("level", ["close", "near", "light"])
@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_an_arm_on_each_side(kind, size, level):
    """The owner, 27 Dec: a loader with one arm looks as if the other is missing. Both sides carry the same arm, seen from any distance."""
    way = np.concatenate([p.V[p.T] for pc, p in drawn(F.FRAME.layout(machine(kind, size)), level) if pc.kind == "arm" and ("ARM" in p.name or "BEAM" in p.name)])
    big, y = np.linalg.norm(np.cross(way[:, 1] - way[:, 0], way[:, 2] - way[:, 0]), axis=1), way[:, :, 1].mean(1)
    assert big[y > .05].sum() > .5 and big[y > .05].sum() == pytest.approx(big[y < -.05].sum(), rel=.05)


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_no_piece_is_thinned(kind, size):
    for pc in F.FRAME.layout(machine(kind, size)).pieces():
        if pc.module.id in ("beacon", "ram_tube") or pc.kind == "tool":
            continue
        for i, level in enumerate(("close", "near", "light")):
            got = sum(len(p.T) for p in M.model_of(pc, level, False, {pc.kind: (1e9, 1e9, 1e9)}).parts)
            assert got <= F.BUDGET[pc.kind][i], (pc.module.id, level, got)


def test_a_cut_keeps_its_edge_and_a_bent_cap_has_no_break():
    from fresing_render.core.vehicles import earth_kit as X
    from fresing_render.core.vehicles.kit import TOP
    from fresing_render.core.vehicles.machine_parts._skin import bent, pressed
    with X.level("close"):
        a = pressed("A", "body", [(0, 0), (1, 0), (1, .6), (0, .6)], [.1, .1, 0, 0], TOP, 0, .4, (0, .04))
        b = bent("B", "body", [(0, 0), (1.6, 0), (1.6, 1.4), (0, 1.4)], [.12] * 4, .1, .03, [(0, 0), (.4, .2), (1.6, .2)], [(0, .25), (.8, .33), (1.6, .29)], 8, 5, 20)
    for p in (a, b):
        f = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
        size = np.linalg.norm(f, axis=1)
        f = f[size > 1e-7] / size[size > 1e-7][:, None]
        off = np.degrees(np.arccos(np.clip(np.einsum("tcj,tj->tc", p.N[p.T[size > 1e-7]], f), -1, 1)))
        assert np.allclose(np.linalg.norm(p.N, axis=1), 1, atol=1e-3)
        assert off.max() < 26, (p.name, off.max())
        edges = np.sort(np.concatenate([np.unique(np.round(p.V, 6), axis=0, return_inverse=True)[1].ravel()[p.T][:, e] for e in ([0, 1], [1, 2], [2, 0])]), 1)
        assert (np.unique(edges, axis=0, return_counts=True)[1] == 2).all(), p.name       # closed


@pytest.mark.parametrize("kind", [*KINDS, "skid_steer", "track_loader"])
def test_longer_shorter_wider_and_narrower_ones_stay_clear(kind):
    """Its own wheelbase and width, typed: the ends of what may be typed."""
    sp = machine(kind)
    ends = {q.id: (q.lo, q.hi) for q in F.FRAME.fields(sp) if q.id in ("wheelbase", "width")}
    for ch in [{i: v} for i in ends for v in ends[i]] + [{"wheelbase": ends["wheelbase"][0], "width": round(sum(ends["width"]) / 2, 2)}]:
        one = sp
        for i, v in ch.items():
            one = V.change(one, **{i: v})
        for share in (0, .5):
            lay = F.FRAME.layout(posed(one, **{"raise": share}))
            assert not H.hits(lay), (ch, share)


def test_a_skid_steer_s_wheels_closer_together_stay_clear_of_the_ledge():
    sp = V.change(V.change(machine("skid_steer", "28"), wheelbase=.99), width=1.55)
    assert not H.hits(F.FRAME.layout(sp))
