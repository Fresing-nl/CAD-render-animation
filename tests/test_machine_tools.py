"""What machines carry in front (task 0891h): every tool on every machine it fits – nothing stands in something else, its moving parts at both ends, all its
choices, light enough – and the loads with their pockets."""
import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import goods, looks, machine_frame as F, modular as M
from machine_hits import hits, loose

ON = {"forklift": "forklift", "telehandler": "telehandler", "wheel_loader": "wheel_loader", "digger": "digger"}


def tools(machine) -> list:
    m = V.design("machine_" + machine)
    return [o.id for o in V.field_of(V.new(m.kind, design=m.id), "tool").options if o.id != "none"]


PAIRS = [(m, t) for m in ON for t in tools(m)]
FORKLIFT = [p for p in PAIRS if p[0] == "forklift"]                # drawn in test_machine_tools_forklift.py (task 1027: the file took 5 - 8 minutes)
OTHERS = [p for p in PAIRS if p not in FORKLIFT]


def with_tool(machine, tool, sizes=("3_5", "22", "12", "5", "16", "2_5")):
    """The machine in the first size that takes the tool."""
    d = V.design("machine_" + machine)
    for size in [*sizes, *(o.id for o in V.field_of(V.new(d.kind, design=d.id), "size").options)]:
        try:
            sp = V.new(d.kind, design=d.id, size=size)
            sp = V.change(sp, tool=tool)
        except ValueError:
            continue
        if sp["tool"] == tool and sp["size"] == size and not F.FRAME.layout(sp).clashes:
            return sp
    raise AssertionError(f"no {machine} takes {tool}")


SEEN = {}


def drawn(pc, level) -> tuple:
    """(triangles, what is wrong with it) of a piece; each shape once."""
    k = (pc.module.id, pc.v.key(), level)
    if k not in SEEN:
        parts = M.model_of(pc, level, False, F.BUDGET).parts
        SEEN[k] = sum(len(p.T) for p in parts), [(p.name, p.mat) for p in parts if not np.isfinite(p.V).all() or p.mat not in looks.KEYS]
    return SEEN[k]


def choices(sp) -> list:
    """The machine once with every option of its tool that fits."""
    out = []
    for f in V.fields(sp):
        if not f.id.startswith("tool_"):
            continue
        for o in ([q.id for q in f.options] if f.sort == "one" else [f.lo, f.hi]):
            if o == sp.get(f.id) or V.why_not(sp, f.id, o):
                continue
            out.append((f"{f.id}={o}", V.change(sp, **{f.id: o})))
    return out


@pytest.mark.parametrize("machine,tool", OTHERS)
def test_a_tool_stands_clear_and_moves_from_end_to_end(machine, tool):
    a_tool_stands_clear_and_moves_from_end_to_end(machine, tool)


def a_tool_stands_clear_and_moves_from_end_to_end(machine, tool):
    sp = with_tool(machine, tool)
    lay = F.FRAME.layout(sp)
    assert not hits(lay), hits(lay)
    for m in lay.has["tool"].moves:
        q = next((x for x in lay.rig.moves if x.id == m.id), None)
        if q is None:                                                 # only with one of its choices (a basket on a ring)
            continue
        for end in (q.lo, q.hi):
            s = V.change(sp, **{"to_" + m.id: end})
            got = [h for h in hits(F.FRAME.layout(s)) if h[1] > .02]
            assert not got, (m.id, end, got)


@pytest.mark.parametrize("machine,tool", OTHERS)
def test_every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool):
    every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool)


def every_choice_of_a_tool_can_be_drawn_and_is_light(machine, tool):
    sp = with_tool(machine, tool)
    for what, s in [("as it is", sp), *choices(sp)]:
        lay = F.FRAME.layout(s)
        assert not lay.clashes, (what, [c.text for c in lay.clashes])
        for level, most in (("near", 60000), ("light", 6000)):
            got = [drawn(pc, level) for pc in lay.pieces()]
            assert sum(g[0] for g in got) <= most and not [b for g in got for b in g[1]], (what, level, sum(g[0] for g in got), [b for g in got for b in g[1]])


@pytest.mark.parametrize("i", list(goods.GOODS))
def test_a_load_is_as_big_as_it_says_and_stands_on_its_floor(i):
    g = goods.GOODS[i]
    for level in ("near", "light"):
        P = np.concatenate([p.V for p in goods.make(i, M.Values(None, {"part": i}, level)).parts])
        lo, hi = P.min(0), P.max(0)
        assert abs(lo[2]) < .04 and np.allclose((hi - lo)[:2], g.size[:2], atol=.13) and -.13 < hi[2] - lo[2] - g.size[2] < (.25 if i == "big_bag" else .08), (i, level, lo, hi, g.size)


def boxes(*rows):
    """A mesh of plain boxes (lo, hi)."""
    F_ = np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])
    P = [[((lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]) for k in (0, 1) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))] for lo, hi in rows]
    return np.array(P, float).reshape(-1, 3), np.concatenate([F_ + 8 * n for n in range(len(rows))])


def euro(turned=False):
    """A pallet 1.2 x 0.8 as drawn: open along its long side, three runners."""
    rows = [((0, 0, .12), (1.2, .8, .144)), *(((0, y, 0), (1.2, y + .10, .022)) for y in (0, .35, .70)), *(((x, y, .022), (x + .145, y + .10, .12)) for x in (0, .5275, 1.055) for y in (0, .35, .70)),
            ((0, 0, .144), (1.2, .8, 1.1))]
    V_, T = boxes(*rows)
    return (np.stack([V_[:, 1], V_[:, 0], V_[:, 2]], 1), T[:, ::-1]) if turned else (V_, T)


def test_forks_find_a_pallet_s_pockets():
    for turned in (False, True):
        P, T = euro(turned)
        g = goods.fit(P.min(0), P.max(0), P, T, .13, .055)
        assert g.pockets and abs(g.z + .12) < .004                    # its deck lies on the blades
        inner, outer = g.spread / 2 - .065, g.spread / 2 + .065
        assert .0 <= inner and outer <= g.size[1] / 2                  # inside it


def test_a_plain_box_lies_on_the_forks_its_long_side_across():
    P, T = boxes(((0, 0, 0), (3.0, 1.0, .5)))
    g = goods.fit(P.min(0), P.max(0), P, T)
    assert g.quarter and not g.pockets and g.z == 0 and g.size == (1.0, 3.0, .5) and abs(g.spread - 1.5) < .01 and .8 <= g.long <= 1.2
    P, T = boxes(((0, 0, 0), (1.0, 3.0, .5)))
    assert not goods.fit(P.min(0), P.max(0), P, T).quarter
    small = goods.fit((0, 0, 0), (.4, .4, .4))
    assert small.spread >= .24
    with pytest.raises(ValueError, match="too thin"):
        goods.fit((0, 0, 0), (0, 1, 1))


def twins(m, level="near") -> dict:
    """{(part, part): share} of faces that lie in one plane with another part's, looking the same way: they come out black in a picture."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    rng, out = np.random.default_rng(1), {}
    P = [p for p in m.parts if len(p.T)]
    box = [(p.V.min(0) - 1e-3, p.V.max(0) + 1e-3) for p in P]
    trees = {}
    for i, p in enumerate(P):
        near = [j for j in range(len(P)) if j != i and (box[i][0] < box[j][1]).all() and (box[j][0] < box[i][1]).all()]
        if not near:
            continue
        A, B, C = (p.V[p.T[:, k]] for k in range(3))
        n = np.cross(B - A, C - A)
        size = np.linalg.norm(n, axis=1)
        pick = np.nonzero(size > 4e-4)[0]
        if not len(pick):
            continue
        pick = rng.choice(pick, 120, p=size[pick] / size[pick].sum())
        w = rng.dirichlet((1, 1, 1), 120)
        Q, N = A[pick] * w[:, :1] + B[pick] * w[:, 1:2] + C[pick] * w[:, 2:], n[pick] / size[pick][:, None]
        for j in near:
            if j not in trees:
                trees[j] = BVHTree.FromPolygons(P[j].V.tolist(), P[j].T.tolist())
            k = 0
            for q, d in zip(Q, N):
                hit = trees[j].ray_cast(Vector(q + d * 2e-4), Vector(-d), 4e-4)
                k += hit[0] is not None and hit[1].dot(Vector(d)) > .999
            if k > 1:
                out[(p.name, P[j].name)] = max(out.get((p.name, P[j].name), 0), k / 120)
    return out


@pytest.mark.parametrize("machine,tool", OTHERS)
def test_no_two_sheets_lie_in_one_plane(machine, tool):
    no_two_sheets_lie_in_one_plane(machine, tool)


def no_two_sheets_lie_in_one_plane(machine, tool):
    bad = {}
    for what, s in [("as it is", with_tool(machine, tool)), *choices(with_tool(machine, tool))]:
        for pc in F.FRAME.layout(s).pieces():
            if pc.kind != "tool" and pc.module.id not in ("quick", "hitch"):
                continue
            k = ("twins", pc.module.id, pc.v.key())
            if k not in SEEN:
                SEEN[k] = twins(M.model_of(pc, "near", False, F.BUDGET))
            bad.update({(pc.module.id, *q): round(x, 2) for q, x in SEEN[k].items()})
    assert not bad


FINE = {"BEACON FOOT / BEACON", "MAST CROSS / CHAIN WHEEL", "MAST RAIL / CHAIN WHEEL", "MAST CROSS / CYLINDER PORT"}      # (as in test_machine_frame.py: not of a tool)


@pytest.mark.parametrize("machine,tool", OTHERS)
def test_nothing_of_a_tool_hangs_in_the_air(machine, tool):
    nothing_of_a_tool_hangs_in_the_air(machine, tool)


def nothing_of_a_tool_hangs_in_the_air(machine, tool):
    assert {n: d for n, d in loose(F.FRAME.layout(with_tool(machine, tool))) if n not in FINE} == {}


@pytest.mark.parametrize("machine,tool", [p for p in PAIRS if p[1] in ("broom", "plough")])
def test_a_broom_and_a_plough_stand_on_the_ground(machine, tool):
    q = F.FRAME.layout(with_tool(machine, tool))
    low = min(p.V[:, 2].min() for pc in q.pieces() if pc.kind == "tool" for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts)
    assert abs(low) < .02
