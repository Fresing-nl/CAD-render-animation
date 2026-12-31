"""The dumpers drawn anew (task 0891f, round 2): the types that came with it are as large as the real ones, move as they should and stand clear of themselves."""

SECS = 472      # until a run has recorded it (task 1022)
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
pytest.importorskip("bpy")

import machine_hits as H                                         # noqa: E402
from fresing_render.core import vehicles as V                    # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M      # noqa: E402

# machine, size -> the front end, the rear end (x from the front axle or track wheel), the highest place, half the width over tyres or tracks (tasks/0891/REF-dumpers.md), metres
DRAWN = {("dumper", "29"): (2.756, -7.502, None, 1.488), ("rigid_dumper", "60"): (3.316, -7.386, 4.44, None), ("track_dumper_cab_10t", "10"): (1.472, -4.481, 3.036, 1.45), ("track_dumper", "1.2"): (.33, -1.505, None, .43)}
# for the owner's page: wheelbase, width over the tyres, height of the driver's place, metres
REAL = {("rigid_dumper", "60"): (4.30, None, None), ("site_dumper_dual", "6"): (2.485, 2.23, 2.945), ("site_dumper_dual", "9"): (2.70, 2.42, 2.945), ("track_dumper_cab_10t", "10"): (None, 2.90, 3.036)}
MOVES = {"dumper": {"tip"}, "rigid_dumper": {"tip"}, "site_dumper": {"tip"}, "site_dumper_dual": {"tip", "look"}, "track_dumper": {"tip"}, "track_dumper_turning": {"tip", "slew"}, "track_dumper_cab_10t": {"tip"}}
TIPS = {"dumper": 74.0, "rigid_dumper": 48.0, "track_dumper_cab_10t": 62.0, "track_dumper_turning": 65.0, "track_dumper": 60.0, "site_dumper": 60.0, "site_dumper_dual": 60.0}
SHARED = ("beacon", "ram_tube")                                  # on the shelf all machines share
LOOSE = ("BEACON", "ram_tube")


def machine(kind, size=None, **choices):
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id, **({"size": size} if size else {}))
    for k, v in choices.items():
        sp = V.change(sp, **{k: v})
    return sp


def parts(sp, level="near"):
    return [(pc, p) for pc in F.FRAME.layout(sp).pieces() for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts]


@pytest.mark.parametrize("kind,size", sorted(DRAWN))
def test_its_ends_are_where_the_drawing_has_them(kind, size):
    front, rear, top, half = DRAWN[kind, size]
    P = np.concatenate([p.V for pc, p in parts(machine(kind, size)) if pc.kind not in ("thing",) and not any(w in p.name for w in ("AERIAL", "MIRROR", "BEACON", "TOW", "HAND RAIL"))])
    assert P[:, 0].max() == pytest.approx(front, abs=.05)
    assert P[:, 0].min() == pytest.approx(rear, abs=.05)
    assert top is None or P[:, 2].max() == pytest.approx(top, abs=.05)
    rolling = np.concatenate([p.V for pc, p in parts(machine(kind, size)) if pc.kind == "wheel" or p.name.startswith("RUBBER TRACK") or p.name.startswith("BED RIM")])
    assert half is None or np.abs(rolling[:, 1]).max() == pytest.approx(half, abs=.03)


@pytest.mark.parametrize("kind", ("rigid_dumper", "track_dumper_cab_10t", "site_dumper_dual"))
def test_the_new_ones_stand_clear_at_every_end(kind):
    m = F.module("machine", kind)
    for size in [k.id for k in m.sizes]:
        sp = machine(kind, size)
        moves = F.FRAME.layout(sp).rig.moves
        for pose in [{}] + [{"to_" + q.id: v} for q in moves for v in (q.lo, q.hi)]:
            lay = F.FRAME.layout({**sp, **pose})
            assert not lay.clashes, (size, pose, [c.text for c in lay.clashes])
            assert not H.hits(lay), (size, pose)
            assert not [q for q in H.loose(lay) if not q[0].startswith(LOOSE)], (size, pose)


@pytest.mark.parametrize("kind", sorted(MOVES))
def test_what_moves_and_that_it_is_not_offered_yet(kind):
    m = F.module("machine", kind)
    assert not m.offered
    sp = machine(kind)
    lay = F.FRAME.layout(sp)
    assert MOVES[kind] <= {q.id for q in lay.rig.moves}
    assert next(q.hi for q in lay.rig.moves if q.id == "tip") == TIPS[kind]
    top = lambda s: max(p.V[:, 2].max() for pc, p in parts(s) if pc.kind == "arm")      # noqa: E731
    assert top({**sp, "to_tip": 45.0}) > top(sp) + .2                # tipped it stands higher


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_as_large_as_the_real_one(kind, size):
    import test_earth_machines as T
    lay = F.FRAME.layout(machine(kind, size))
    got = T.sizes(lay, [(pc, M.placed(M.model_of(pc, "near", False, F.BUDGET), pc)) for pc in lay.pieces()])
    for ours, real in zip(got, REAL[kind, size]):
        assert real is None or ours == pytest.approx(real, abs=.06)


@pytest.mark.parametrize("look,way", [(0.0, -1), (180.0, 1)])
def test_he_looks_over_the_engine_as_he_drives_and_at_the_tub_as_he_tips(look, way):
    P = parts({**machine("site_dumper_dual", "9"), "to_look": look})
    mid = lambda *w: np.mean([p.V[:, 0].mean() for pc, p in P if pc.kind == "cab" and any(q in p.name for q in w)])      # noqa: E731
    assert way * (mid("STEERING WHEEL") - mid("SEAT")) > .2          # the tub is at the front, the engine behind


def test_the_high_one_lifts_before_it_tips():
    lay = F.FRAME.layout(machine("site_dumper", "1.5", arm="site_high"))
    assert len(lay.rig.moves) >= 2 and not lay.clashes


@pytest.mark.parametrize("kind,size", [("rigid_dumper", "60"), ("track_dumper_cab_10t", "10"), ("site_dumper", "1.5"), ("site_dumper", "3"), ("site_dumper_dual", "9"), ("track_dumper", "1.2")])
def test_no_piece_is_thinned(kind, size):
    """A piece over its number of triangles is thinned by the app, and its rounds then show corners."""
    whole = [0, 0, 0]
    for pc in F.FRAME.layout(machine(kind, size)).pieces():
        for i, level in enumerate(("close", "near", "light")):
            got = sum(len(p.T) for p in M.model_of(pc, level, False, {pc.kind: (1e9, 1e9, 1e9)}).parts)
            whole[i] += got
            assert pc.module.id in SHARED or got <= F.BUDGET[pc.kind][i], (pc.module.id, level, got)
    assert whole[0] < 200_000 and whole[1] < 60_000 and whole[2] < 6_000


def test_small_tracked_ones_sit_low_between_their_tracks():
    """The tub's floor of the 1.2-tonner is no higher than its tracks are, or a hand above them (12 cm drawn)."""
    P = parts(machine("track_dumper", "1.2"))
    track = max(p.V[:, 2].max() for _pc, p in P if p.name.startswith("RUBBER TRACK"))
    tub = min(p.V[:, 2].min() for _pc, p in P if p.name == "TUB")
    assert tub - track < .13


def test_the_rigid_ones_twin_tyres_are_behind():
    lay = F.FRAME.layout(machine("rigid_dumper"))
    n = {}
    for pc in lay.pieces():
        if pc.kind == "wheel":
            m = M.model_of(pc, "near", False, F.BUDGET)
            wide = max(np.ptp(p.V[:, 1]) for p in m.parts if p.name == "TYRE")
            n[round(pc.at[0], 1)] = (sum(p.name == "TYRE" for p in m.parts), wide)
    assert n[max(n)][0] == 1 and n[min(n)][0] == 2, n


@pytest.mark.parametrize("size", ("1", "1.5", "3", "6", "9"))
def test_under_a_roll_bar_the_column_and_the_pedals_stay_behind_the_desk(size):
    from mathutils.bvhtree import BVHTree
    P = [p for _pc, p in parts(machine("site_dumper", size, place="roll_bar"), "close")]
    desk = [p for p in P if p.name == "DESK"]
    trees, top = [BVHTree.FromPolygons(p.V.tolist(), np.asarray(p.T).tolist()) for p in desk], max(p.V[:, 2].max() for p in desk)
    seen = 0
    for p in P:
        for v in (p.V.tolist() if p.name in ("COLUMN", "PEDAL") else ()):
            if v[2] < top - .02:                                     # looking ahead from it there is still desk
                seen += 1
                assert any(t.ray_cast(v, (1.0, 0.0, 0.0), 1.0)[0] is not None for t in trees), (p.name, np.round(v, 3).tolist())
    assert seen > 20


@pytest.mark.parametrize("kind,size,numbers,words", [("rigid_dumper", "60", {"wheelbase": 3.9}, "rear tyres"), ("rigid_dumper", "60", {"top": 4.55}, "higher cab"), ("site_dumper", "6", {"wheelbase": 2.96}, "tail"),
                                                     ("dumper", "29", {"wheelbase": 5.2}, "hinge")])
def test_a_size_that_cannot_be_built_says_why(kind, size, numbers, words):
    sp = machine(kind, size)
    with pytest.raises(ValueError) as e:
        V.change(sp, **numbers)
    assert words in str(e.value) and H.sentence(str(e.value))


@pytest.mark.parametrize("kind", sorted(MOVES))
def test_random_ones_stand_clear(kind):
    """Sizes of its own too, at any pose: it is refused in words or nothing stands in anything."""
    import random
    d = [V.design("machine_" + kind)]
    for i in range(12):
        sp = H.anyone(random.Random(900 + i), d)
        lay = F.FRAME.layout(sp)
        assert lay.clashes or not H.hits(lay), (i, {k: v for k, v in sp.items() if isinstance(v, (int, float))}, H.hits(lay))
