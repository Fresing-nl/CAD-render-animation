"""The machines that dig, load and carry earth (task 0891f): each size as large as the real one, clear of itself, whatever way its parts stand."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
pytest.importorskip("bpy")

import machine_hits as H                                         # noqa: E402
from fresing_render.core import vehicles as V                    # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M      # noqa: E402

# kind, size -> wheelbase, width over the tyres, height of the roof (REF-machines.md f), metres
REAL = {("wheel_loader", "5"): (2.10, 1.80, 2.50), ("wheel_loader", "12"): (3.00, 2.43, 3.27), ("wheel_loader", "20"): (3.20, 2.67, 3.38), ("wheel_loader", "52"): (4.30, 4.10, 4.18),
        ("backhoe", "6"): (1.99, 1.89, 2.60), ("backhoe", "8"): (2.17, 2.35, 3.03), ("backhoe", "9"): (2.22, 2.36, 3.03), ("skid_steer", "38"): (1.13, 1.832, 2.065), ("track_loader", "47"): (None, 1.981, 2.065),
        ("dumper", "25"): (5.845, 2.776, 3.356), ("dumper", "29"): (5.845, 2.976, 3.366), ("dumper", "39"): (6.458, 3.43, 3.599), ("site_dumper", "1"): (1.50, .99, 2.55), ("site_dumper", "6"): (2.48, 2.28, 3.39),
        ("site_dumper", "9"): (2.70, 2.493, 3.353), ("track_dumper", "0.7"): (None, .88, None), ("track_dumper_turning", "3.7"): (None, 2.0, 2.72)}
KINDS = sorted({k for k, _s in REAL})
NOT_OURS = ("BEACON", "ram_tube")                                # pieces of the shared shelf with a word of their own in 0891a / 0908b


def machine(kind, size=None, **choices):
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id, **({"size": size} if size else {}))
    for k, v in choices.items():
        sp = V.change(sp, **{k: v})
    return sp


def posed(sp, share):
    """Every number at this share of its way; a bucket that would then stand in the ground stays level."""
    out = sp
    for q in F.FRAME.layout(sp).rig.moves:
        out = {**out, "to_" + q.id: q.on_step(q.lo + (q.hi - q.lo) * share)}
    return {**out, "to_tip": 0.0} if F.FRAME.layout(out).clashes and "to_tip" in out else out


def sizes(lay, parts) -> tuple:
    """Wheelbase, width over the tyres, height of the cab's roof, as drawn."""
    tyres = [p.V for pc, m in parts for p in m.parts if pc.kind == "wheel" or p.name in ("TRACK", "TRACK LUG")]
    return lay.wheelbase, 2 * max(abs(q[:, 1]).max() for q in tyres), max(p.V[:, 2].max() for pc, m in parts if pc.kind == "cab" for p in m.parts if "AERIAL" not in p.name)


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_as_large_as_the_real_one(kind, size):
    lay = F.FRAME.layout(machine(kind, size))
    wheelbase, width, top = REAL[kind, size]
    assert not lay.clashes, [c.text for c in lay.clashes]
    assert wheelbase is None or lay.wheelbase == pytest.approx(wheelbase, abs=.005)
    parts = [(pc, M.placed(M.model_of(pc, "near", False, F.BUDGET), pc)) for pc in lay.pieces()]
    _wheelbase, wide, high = sizes(lay, parts)
    assert wide == pytest.approx(width, abs=.06)
    assert top is None or high == pytest.approx(top, abs=.06)


@pytest.mark.parametrize("kind", KINDS)
def test_every_look_and_every_end_stays_clear(kind):
    m = F.module("machine", kind)
    sets = [{"size": k.id} for k in m.sizes] + [{"body": b} for b in m.has["body"][1:]]
    for c in sets:
        sp = machine(kind, **c)
        for share in (None, 0.0, 1.0):
            lay = F.FRAME.layout(sp if share is None else posed(sp, share))
            assert not H.hits(lay), (c, share)
            assert not [q for q in H.loose(lay) if not q[0].startswith(NOT_OURS)], (c, share)


@pytest.mark.parametrize("kind,size", sorted(REAL))
def test_no_piece_is_thinned(kind, size):
    """A piece over its number of triangles is thinned by the app, and its rounds then show corners."""
    for pc in F.FRAME.layout(machine(kind, size)).pieces():
        if pc.module.id in ("beacon", "ram_tube"):
            continue
        for i, level in enumerate(("close", "near", "light")):
            got = sum(len(p.T) for p in M.model_of(pc, level, False, {pc.kind: (1e9, 1e9, 1e9)}).parts)
            assert got <= F.BUDGET[pc.kind][i], (pc.module.id, level, got)


def test_large_rear_wheels_do_not_steer():
    sp, said = V.change_said(machine("backhoe", "8"), run="four_hoe_all")
    assert sp["size"] != "8" and any("no room to steer" in q for q in said), said
    assert F.FRAME.layout(machine("backhoe", "9", run="four_hoe_all")).steer == "all"


@pytest.mark.parametrize("kind", sorted({k for k, _s in REAL}))
def test_no_two_movements_share_a_name(kind):
    """A digging arm that swings and a plough that swings are two things."""
    m = F.module("machine", kind)
    for t in m.has["tool"] if "tool" in m.has else (None,):
        rig = F.FRAME.layout(machine(kind, m.usual["size"], **({"tool": t} if t else {}))).rig
        for what in ([q.id for q in rig.moves], [r.id for r in rig.rams]):
            assert len(what) == len(set(what)), (kind, t, sorted(q for q in what if what.count(q) > 1))
