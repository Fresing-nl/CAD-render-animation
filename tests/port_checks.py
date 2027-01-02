"""Port machines (task 0891e): every size, look and choice goes together and stays light, nothing stands in something else or hangs loose at both ends of
every movement, and the real sizes (``tasks/0891/REF-port.md``) come out."""

import bpy                                                       # noqa: F401  (mathutils)

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M
from machine_hits import hits, loose

MOST = {"close": 200000, "near": 60000, "light": 6000}
DEEP = .020                                                      # as the tools' own test


def new(kind, **choices):
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id, **{k: v for k, v in choices.items() if k == "size"})
    for k, v in choices.items():
        if k != "size":
            sp = V.change(sp, **{k: v})
    return sp


def sizes(kind):
    return [k.id for k in F.module("machine", kind).sizes]


def looks_of(kind):
    """The machine as it is and once with every other module of its own."""
    m = F.module("machine", kind)
    return [{}] + [{r: i} for r in ("body", "run", "place", "arm", "tool") for i in m.has.get(r, ())[1:] if i]


def triangles(lay, level):
    return sum(len(p.T) for pc in lay.pieces() for p in M.model_of(pc, level, False, F.BUDGET).parts)


def test_every_size_and_look_goes_together_and_is_light(kind):
    for c in [*({"size": s} for s in sizes(kind)), *looks_of(kind)[1:]]:
        lay = F.FRAME.layout(new(kind, **c))
        assert not lay.clashes, (c, [q.text for q in lay.clashes])
        for level in ("near", "light"):
            assert triangles(lay, level) <= MOST[level], (c, level, triangles(lay, level))
    assert triangles(F.FRAME.layout(new(kind)), "close") <= MOST["close"]


def test_no_piece_is_thinned(kind):
    """Past its own limit ``modular.model_of`` thins a piece: every bevel then catches the light wrongly (found with 57 triangles too many)."""
    for c in looks_of(kind):
        lay, seen = F.FRAME.layout(new(kind, **c)), set()
        for pc in lay.pieces():
            m, b = pc.module, pc.module.budget or F.BUDGET[pc.kind]
            if m.id.startswith("port_") and (m.id, pc.v.key()) not in seen:
                seen.add((m.id, pc.v.key()))
                for i, level in enumerate(("close", "near")):
                    with kit.at_level(level):
                        n = sum(len(p.T) for p in m.make(pc.v.at(level, False)).parts)
                    assert n <= b[i], (c, m.id, level, n, b[i])


def test_nothing_stands_in_something_else_or_hangs_loose(kind):
    for c in [*({"size": s} for s in sizes(kind)), *looks_of(kind)[1:]]:
        lay = F.FRAME.layout(new(kind, **c))
        assert not hits(lay, nodes=True), (c, hits(lay, nodes=True))
        assert not [q for q in loose(lay) if "BEACON" not in q[0]], (c, loose(lay))


def test_every_movement_is_clear_at_both_ends(kind):
    sp = new(kind)
    for q in F.FRAME.layout(sp).rig.moves:
        for end in (q.lo, q.hi):
            lay = F.FRAME.layout({**sp, "to_" + q.id: end})
            got = [h for h in hits(lay, nodes=True) if h[1] > DEEP]
            assert not lay.clashes and not got, (q.id, end, [c.text for c in lay.clashes], got)
