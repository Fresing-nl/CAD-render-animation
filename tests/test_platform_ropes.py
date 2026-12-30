"""The cranes' ropes on a platform (task 0890c round 3; owner, 30 Dec 2026: "check how the cables run for the cranes"): from drum to hook without a gap, on their wheels, with the boom down, up and
turned; what hangs stays plumb and level; Blender puts every part where our own sums say."""
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import boats as B  # noqa: E402
from fresing_render.core.boats import pose, ship_frame as F  # noqa: E402
from fresing_render.core.boats.ship_parts import crane_wires as CW  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402
from tests.test_ship_scene import app, scene  # noqa: E402, F401

RING = 12                                                               # the points of a rope's round, each twice (its faces are flat)


def _cranes(design, **own):
    L = F.FRAME.layout(B.new("platform", design=design, **own))
    assert not L.clashes
    return [p for p in L.puts if p.module.id in ("offshore_crane", "post_crane")]


def _ropes(p):
    """(numbers, raw parts, moves with the crane's own two)"""
    from fresing_render.core.boats.ship_parts import offshore_crane as O, semi_deck as D
    great = p.module.id == "offshore_crane"
    v = p.v.at("close", False)
    q = (O.plan if great else D.post)(v)
    with kit.at_level("close"):
        parts, moves = (CW.great if great else CW.small)(q)
    from fresing_render.core.boats.model import Move
    moves = {CW.SLEW: Move((0, 0, 0)), CW.BOOM: Move(tuple(q.pin), (0, -1.0, 0), on=CW.SLEW), **moves}
    return q, parts, moves


def _ends(p):
    return p.V[:RING].mean(0), p.V[-RING:].mean(0), float(np.linalg.norm(p.V[0] - p.V[:RING].mean(0)))


@pytest.mark.parametrize("design, length", [("crane_platform", 201.6), ("crane_platform", 137), ("drill_platform", 112), ("living_platform", 106)])
def test_every_rope_goes_on_without_a_gap_whatever_the_boom_does(design, length):
    for p in {q.module.id: q for q in _cranes(design, length=length)}.values():
        q, parts, moves = _ropes(p)
        for angle in np.linspace(max(q.angle, 4), 80, 6) if q.lies else (4, 22, 45, 62, 80):
            P = pose.places(moves, {CW.BOOM: angle - q.angle, CW.SLEW: 40})
            now = [r.moved(*P[r.node]) for r in parts]
            ropes = [r for r in now if r.name in ("CRANE WIRE", "CRANE STAY WIRE")]
            hold = [r for r in now if r.name in ("CRANE ROPE DRUM", "WIRE SOCKET", "CRANE HOOK BALL", "CRANE SWIVEL")]
            C, own = [], []
            for k, r in enumerate(ropes):
                M = r.V.reshape(-1, RING, 3).mean(1)
                C.append(np.concatenate([M[:-1] + (M[1:] - M[:-1]) * t for t in (0, .5, 1)]))
                own += [k] * len(C[-1])
            C, own = np.concatenate(C), np.array(own)
            H = np.concatenate([r.V for r in hold])
            W = [r for r in now if "SHEAVE" in r.name]                 # (what lies round a wheel may end in its groove: it is as long as the boom's whole way needs)
            o = np.cumsum([0] + [len(r.V) for r in W])
            groove = BVHTree.FromPolygons(np.concatenate([r.V for r in W]).tolist(), np.concatenate([r.T + i for r, i in zip(W, o)]).tolist())
            for k, r in enumerate(ropes):
                a, b, t = _ends(r)
                for e in (a, b):
                    d = min(np.linalg.norm(C[own != k] - e, axis=1).min() - t, np.linalg.norm(H - e, axis=1).min() - 1.6 * q.k ** .5 * .1)
                    if len(r.V) > 2 * RING:
                        d = min(d, groove.find_nearest(e.tolist())[3] - t)
                    assert d < max(1.2 * t, .05), (p.module.id, angle, r.name, r.node, e.round(2), round(float(d), 3))


@pytest.mark.parametrize("own", [{"lifted": 80, "carries": "module"}, {"lifted": 45, "carries": "module", "turned": 90}, {}])
def test_what_hangs_stays_plumb_and_level_and_out_of_the_deck(own):
    p = next(q for q in _cranes("crane_platform", length=201.6, cranes=[["offshore_crane", {"stand": "port", "tower": "yes" if not own else "no", **own}]]) if q.module.id == "offshore_crane")
    with kit.at_level("near"):
        m = F.model_of(p, "near")
    b = m.moves[CW.BOOM]
    for v in np.linspace(b.lo, b.hi, 7):
        P = pose.places(m.moves, {CW.BOOM: v})
        for n in ("crane_main", "crane_aux", "crane_whip"):
            assert np.allclose(P[n][0], np.eye(3), atol=1e-9), n        # neither tilted nor turned
            top = P[n + "_top"][0] @ m.moves[n + "_top"].at + P[n + "_top"][1]
            at = P[n][0] @ m.moves[n].at + P[n][1]
            assert np.allclose(top[:2], at[:2], atol=1e-6) and top[2] - at[2] > .5, n
        low = min((q.V @ P[q.node][0].T + P[q.node][1])[:, 2].min() for q in m.parts if q.node == "crane_main")
        assert low > 1.0, (v, low)


def _seen(scene, root):  # noqa: F811
    from fresing_render.blender import boats as BB
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in BB._own(root)[0]:
        if o.type == "MESH" and len(o.data.vertices) and not o[BB.PART].startswith("many"):
            V = np.empty(3 * len(o.data.vertices), "f4")
            o.data.vertices.foreach_get("co", V)
            M = np.array(o.evaluated_get(dg).matrix_world)
            out[o[BB.PART]] = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    return out


@pytest.mark.parametrize("design, cranes", [("crane_platform", [["offshore_crane", {"stand": "port", "lifted": 60, "turned": 90, "carries": "module"}], ["offshore_crane", {"stand": "starboard"}]]), ("drill_platform", None), ("living_platform", None)])
def test_blender_puts_every_part_where_the_sums_say(scene, design, cranes):  # noqa: F811
    from mathutils import Matrix
    from fresing_render.blender import boats as BB
    from fresing_render.core.boats import bake
    sp = B.new("platform", design=design, **({"cranes": cranes} if cranes else {}))
    root = BB.add(scene, sp, at=(30, -12, 1), heading=.4, level="light", lights=False)
    root.rotation_euler = (.03, .02, .4)
    m = F.joined(F.FRAME.layout(sp), "light")
    have = {o[BB.PART]: o for o in BB._own(root)[0]}
    assert set(m.moves) <= set(have)
    values = {}
    for n, q in m.moves.items():
        if n.startswith("crane_slew"):
            values[n] = .3 * q.lo + .1 * q.hi
        elif n.startswith("crane_boom"):
            values[n] = .75 * q.hi
        elif n.startswith(("crane_main", "crane_aux", "crane_whip")) and q.how in ("slide", "under"):
            values[n] = -3.0
    for n, v in values.items():
        q = m.moves[n]
        have[n].matrix_basis = have[n].matrix_basis @ (Matrix.Rotation(math.radians(v), 4, q.axis) if q.how == "turn" else Matrix.Translation(np.array(q.axis) * v))
    seen = _seen(scene, root)
    W = np.array(root.matrix_world)
    P = pose.places(m.moves, values)
    del bake
    done = 0
    for n in m.moves:
        mine = [p for p in m.parts if p.node == n]
        if not mine or n not in seen:
            continue
        V = np.concatenate([p.V for p in mine]) @ P[n][0].T + P[n][1]
        V = V @ W[:3, :3].T + W[:3, 3]
        for f in (np.min, np.max, np.mean):
            assert np.allclose(f(V, 0), f(seen[n], 0), atol=.02), (n, f.__name__, f(V, 0), f(seen[n], 0))
        done += 1
    assert done > 15


def _open_ends(parts, name, hold):
    """How far each end of these ropes is from the next rope or from what holds it: the rope's own thickness taken off."""
    ropes = [r for r in parts if r.name == name]
    C, own = [], []
    for k, r in enumerate(ropes):
        n = next(n for n in range(3, 40) if len(r.V) % n == 0 and np.ptp(np.linalg.norm(r.V[:n] - r.V[:n].mean(0), axis=1)) < 1e-6 and np.linalg.norm(r.V[:n].mean(0) - r.V[0]) < .2)
        M = r.V[:len(r.V) // n * n].reshape(-1, n, 3).mean(1)
        C.append(np.concatenate([M[:-1] + (M[1:] - M[:-1]) * t for t in np.linspace(0, 1, 9)]))
        own += [k] * len(C[-1])
    P, own = np.concatenate(C), np.array(own)
    held = [r for r in parts if r.name.startswith(hold)]
    o = np.cumsum([0] + [len(r.V) for r in held])
    tree = BVHTree.FromPolygons(np.concatenate([r.V for r in held]).tolist(), np.concatenate([r.T + i for r, i in zip(held, o)]).tolist())
    return [min(float(np.linalg.norm(P[own != k] - e, axis=1).min()), tree.find_nearest(e.tolist())[3]) for k, c in enumerate(C) for e in (c[0], c[-1])]


@pytest.mark.parametrize("length", [92.0, 112.0, 135.0])
def test_the_drilling_platforms_lines_run_without_a_gap(length):
    """The drill line from its winch to its anchor, the wires that hold the great pipe from its ring to the rams."""
    L = F.FRAME.layout(B.new("platform", design="drill_platform", length=length, afloat="works"))
    p = next(q for q in L.puts if q.module.id == "drill")
    from fresing_render.core.boats.ship_parts import drill_deck as DD
    v = p.v.at("close", False)
    with kit.at_level("close"):
        parts, q = [], DD.Bed(v)
        DD._derrick(q, v, parts, [])
        DD._floor(q, v, parts, [])
    gaps = _open_ends(parts, "DRILL LINE", ("DRAW WORKS ROPE", "LINE ANCHOR ROPE", "CROWN SHEAVE", "TRAVELLING BLOCK SHEAVE"))
    assert len(gaps) >= 30 and max(gaps) < .05, max(gaps)
    gaps = _open_ends(parts, "RISER WIRE", ("RISER RING", "WIRE SOCKET", "RISER WHEEL"))
    assert len(gaps) >= 60 and max(gaps) < .05, max(gaps)


@pytest.mark.parametrize("way", [{"out": "yes"}, {"out": "no"}])
@pytest.mark.parametrize("length", [92.0, 106.0, 125.0])
def test_the_gangway_never_slides_out_of_itself(length, way):
    """However far it slides, 3 m of the inner bridge stay in the outer one, and its ropes and rams reach what they hold at every angle."""
    stands = [["platform_gangway", {"side": "port", **way}]]
    p = next(q for q in F.FRAME.layout(B.new("platform", design="living_platform", length=length, stands=stands)).puts if q.module.id == "platform_gangway")
    from fresing_render.core.boats.ship_parts import semi_deck as D
    q = D.bridge(p.v)
    m = F.model_of(p, "close", 1.0)
    t = next(k for k in m.moves if "slide" in k)
    lift, turn = next(k for k in m.moves if "lift" in k), next(k for k in m.moves if k.endswith("turn"))
    assert q.fixed - (q.tail + m.moves[t].hi) > 2.9
    for s, u, a in ((m.moves[t].lo, m.moves[lift].lo, 0), (m.moves[t].hi, m.moves[lift].hi, 30), (0, 8, -20)):
        P = pose.places(m.moves, {t: s, lift: u, turn: a})
        now = [r.moved(*P[r.node]) for r in m.parts]
        ram = {n: np.concatenate([r.V for r in now if r.node == n]) for n in ("gangway_ram", "gangway_rod")}
        assert BVHTree.FromPolygons(ram["gangway_ram"].tolist(), [t_ for r, o in _shift(now, "gangway_ram") for t_ in (r.T + o).tolist()]).overlap(
            BVHTree.FromPolygons(ram["gangway_rod"].tolist(), [t_ for r, o in _shift(now, "gangway_rod") for t_ in (r.T + o).tolist()])) or _along(ram) < 0, (s, u, a)


def _shift(parts, node):
    o = 0
    for r in parts:
        if r.node == node:
            yield r, o
            o += len(r.V)


def _along(ram):
    """How far the rod's end is from the ram's mouth along the ram; under 0 = it is in it."""
    a, b = ram["gangway_ram"], ram["gangway_rod"]
    d = b.mean(0) - a.mean(0)
    d /= np.linalg.norm(d)
    return float((b @ d).min() - (a @ d).max())


@pytest.mark.parametrize("way", ["davits", "slides"])
def test_a_lifeboat_goes_down_to_the_sea_and_touches_nothing(way):
    """On its ropes straight down, or along its slide; the ropes go with it."""
    L = F.FRAME.layout(B.new("platform", design="living_platform", stands=[["boat_row", {"side": "port", "boats": 3, "way": way}]]))
    assert not L.clashes
    p = next(q for q in L.puts if q.module.id == "boat_row")
    m = F.model_of(p, "near", 1.0)
    boats = [k for k, q in m.moves.items() if q.how == "slide" and k.startswith("lifeboat") and q.on in ("", "body", None)]
    assert len(boats) == 3, sorted(m.moves)
    for k in boats:
        for share in (.5, 1.0):
            P = pose.places(m.moves, {k: share * m.moves[k].hi})
            mine = [r.moved(*P[r.node]) for r in m.parts if r.node == k]
            rest = [r.moved(*P[r.node]) for r in m.parts if r.node != k and not r.name.startswith(("FALL", "DAVIT", "SLIDE", "LIFEBOAT SKATE"))]
            tree = lambda ps: BVHTree.FromPolygons(np.concatenate([r.V for r in ps]).tolist(), np.concatenate([r.T + o for r, o in zip(ps, np.cumsum([0] + [len(r.V) for r in ps]))]).tolist())      # noqa: E731
            assert not tree(mine).overlap(tree(rest)), (k, share)
