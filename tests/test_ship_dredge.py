"""The dredgers built from pieces (task 0890e2): whole at every length, empty and at work; nothing out of its room; pipes, frames and cranes move free."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import boats as B
from fresing_render.core.boats import dredge_gear as G, ship_frame as F, ship_space
from fresing_render.core.boats.ship_parts import dredge_hopper as DH
from fresing_render.core.vehicles import kit

LONG = {"hopper_dredger": (*range(70, 225, 3), 92.1, 225)}
HAVE = {"hopper_dredger": {"dredger", "dredge_house", "dredge_bow", "suction_pipe", "sand_hopper", "radar_mast", "screws"}}
WORK = {"hopper_dredger": ({"load": "none", "stands": [["suction_pipe", {"side": "starboard", "state": "dig"}], ["suction_pipe", {"side": "port", "state": "out"}]]}, {"load": "sand", "load_kind": "mix", "load_full": 40}, {"load": "none"})}
FREE = ("RAIL", "ROPE", "AERIAL")                                        # what hangs free over the deck
INSIDE = ("HOPPER", "VALVE", "FEED", "OVERFLOW", "SAND", "INLET")                  # inside the open hold: its walls keep it, not its room


def _lay(design, **kw):
    return F.FRAME.layout(B.new("offshore", design=design, **kw))


def _made(p, level="close"):
    with kit.at_level(level):
        return p.module.make(p.v.at(level, False))


def _pieces(L, i):
    return [p for p in L.puts if p.module.id == i]


@pytest.mark.parametrize("design", list(LONG))
def test_she_is_whole_at_every_length(design):
    for k, n in enumerate(LONG[design]):
        for own in ({}, WORK[design][k % len(WORK[design])]):
            L = _lay(design, length=n, **own)
            ids = {p.module.id for p in L.pieces()}
            assert not L.clashes, (n, own, [c.text for c in L.clashes])
            assert HAVE[design] <= ids, (n, own, HAVE[design] - ids)
            assert n < 82 or "hopper_crane" in ids, (n, own, "no crane")          # (what finds no place is left out without a word)


@pytest.mark.parametrize("design,length", [("hopper_dredger", 72), ("hopper_dredger", 128), ("hopper_dredger", 201)])
def test_every_piece_stays_in_its_room_close_by(design, length):
    for own in ({}, WORK[design][0]):
        seen = set()
        for p in _lay(design, length=length, **own).puts:
            if (p.module.id, p.v._got.get("side")) in seen or p.module.role in ("hull", "drive", "load"):
                continue
            seen.add((p.module.id, p.v._got.get("side")))
            for q in _made(p).parts:
                if any(w in q.name for w in FREE + INSIDE):
                    continue
                V = q.V
                out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .25 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
                assert out.max() < .35, (length, p.module.id, q.name, round(float(out.max()), 2), V[out.argmax()].round(1).tolist())


@pytest.mark.parametrize("design,length", [("hopper_dredger", 70), ("hopper_dredger", 128), ("hopper_dredger", 201), ("hopper_dredger", 225)])
def test_triangles(design, length):
    sp = B.new("offshore", design=design, length=length)
    for level, most in (("close", 400000), ("near", 80000), ("light", 8000), ("far", 400)):
        assert 0 < kit.triangles(F.make(sp, level).parts) <= most, level


def test_nothing_of_a_cable_layer_on_them():
    for design in LONG:
        words = " ".join(f"{p.module.id} {p.module.label} " + " ".join(q.name for q in _made(p).parts) for p in _lay(design).puts).lower()
        for w in ("carousel", "tensioner", "chute", "quadrant", "cable reel", "cable tank", "plough", "trench"):
            assert w not in words, (design, w)


def test_a_full_hopper_dredger_lies_deeper_than_an_empty_one():
    for n in (70, 92.1, 155, 225):
        full, empty = _lay("hopper_dredger", length=n), _lay("hopper_dredger", length=n, load="none")
        assert empty.draught + .05 * empty.depth < full.draught < .86 * full.depth and full.gm > .3, (n, empty.draught, full.draught, full.gm)


def test_the_pipe_reaches_the_ground_where_it_digs():
    for n in (92.1, 201):
        L = _lay("hopper_dredger", length=n, stands=[["suction_pipe", {"side": "starboard", "state": "dig"}]], load="none")
        p = _pieces(L, "suction_pipe")[0]
        low = min(float(q.V[:, 2].min()) for q in _made(p).parts) + p.at[2]
        assert low < -L.draught - 5 and p.at[1] < 0, (n, low)


# ------------------------------------------------------------------------------------------------- what moves goes free (found by the independent check of the first round)
def _drawn(design, length, **own):
    """[(module and its side, part, node, V, T)] of all that is drawn close by, and {node: its Move}."""
    out, moves, taken, lamps = [], {}, set(), set()
    for p in _lay(design, length=length, **own).pieces():
        m = F.placed(F.model_of(p, "close"), p, taken, lamps)
        moves.update(m.moves)
        side = "" if abs(p.at[1]) < 1 else "p" if p.at[1] > 0 else "s"
        out += [(p.module.id + side, q.name, q.node, np.asarray(q.V, float), np.asarray(q.T)) for q in m.parts]
    return out, moves


def _where(parts, moves, pose):
    """The same parts with their joints at ``pose``."""
    def matrix(node):
        M = np.eye(4)
        while node in moves:
            m, v, A = moves[node], pose.get(node, 0.0), np.eye(4)
            d = np.asarray(m.axis, float) / np.linalg.norm(m.axis)
            if m.how == "slide":
                A[:3, 3] = d * v
            else:
                A[:3, :3] = G.about(d, v)
                A[:3, 3] = np.asarray(m.at) - A[:3, :3] @ np.asarray(m.at)
            M, node = A @ M, m.on
        return M
    at = {n: matrix(n) for n in {p[2] for p in parts}}
    return [(*p[:3], p[3] @ at[p[2]][:3, :3].T + at[p[2]][:3, 3], p[4]) for p in parts]


def _meet(A, B):
    """{(part of A, part of B)} whose surfaces cut each other."""
    tree = lambda p: BVHTree.FromPolygons([tuple(q) for q in p[3]], [tuple(int(i) for i in t) for t in p[4]])      # noqa: E731
    boxes, trees, out = [(b[3].min(0), b[3].max(0)) for b in B], {}, set()
    for a in A:
        lo, hi, ta = a[3].min(0), a[3].max(0), None
        for i, b in enumerate(B):
            if (boxes[i][0] > hi).any() or (boxes[i][1] < lo).any():
                continue
            ta = ta or tree(a)
            trees[i] = trees.get(i) or tree(b)
            if ta.overlap(trees[i]):
                out.add((a[1], b[1]))
    return out


@pytest.mark.parametrize("length", [72, 92.1, 155, 201])
def test_the_pipe_goes_over_the_side_without_touching(length):
    """Lifted off its rests, out, down, sloping: only its own rails, never a frame, a rest, a hose or her side."""
    parts, moves = _drawn("hopper_dredger", length, stands=[["suction_pipe", {"side": "starboard", "wires": "no"}]])
    pipe = {"pipe_slide", "pipe_upper", "pipe_lower", "draghead"}
    frames = [n for n in moves if n.startswith("pipe_frame")]
    lift, out, down = moves["pipe_slide"].lo, moves["pipe_out"].hi, moves["pipe_slide"].hi
    assert lift < 0
    for o, z, slope in ((0, lift, 0), (.1, lift, 0), (.25, lift, 0), (.5, lift, 0), (.75, lift, 0), (1, lift, 0), (1, .4 * down, 0), (1, down, 0), (1, down, 25), (1, down, 55)):
        pose = {"pipe_out": o * out, "pipe_slide": z, "pipe_upper": slope, **{n: o * (moves[n].hi - 4) for n in frames}}
        Q = _where(parts, moves, pose)
        got = _meet([q for q in Q if q[2] in pipe], [q for q in Q if q[2] not in pipe])
        assert not [g for g in got if not g[1].startswith("SLIDE")], (length, o, z, slope, got)


@pytest.mark.parametrize("length", [72, 92.1, 155, 201])
def test_stairs_lead_through_openings(length):
    """No stair of hers goes through a deck, a wall or a thing: only its ends touch what it leads to."""
    parts, _m = _drawn("hopper_dredger", length)
    for who in ("dredge_house", "sand_hopper", "dredge_bow"):
        mine = [p for p in parts if p[0].startswith(who)]
        got = _meet([p for p in mine if p[1] == "STEP"], [p for p in mine if p[1] not in ("STEP", "STAIR", "STAIR RAIL")])
        assert not got, (length, who, got)


@pytest.mark.parametrize("length", [72, 92.1, 201])
def test_the_lifeboat_slides_free(length):
    parts, moves = _drawn("hopper_dredger", length)
    for d in (.3, 1.5, 3, 4, 5, 7, 10, 14, 20):
        Q = _where(parts, moves, {"lifeboat": d})
        got = {g for g in _meet([q for q in Q if q[2] == "lifeboat"], [q for q in Q if q[2] != "lifeboat"]) if not g[1].startswith("SLIDE")}
        assert not got, (length, d, got)


@pytest.mark.parametrize("n", (72, 92.1, 155, 192, 225))
def test_the_sand_counts_where_it_lies(n):
    """Its middle of weight lies in the sand and climbs as the hold fills; it was a fixed height, with 15 % in it over the sand's own surface (review 0976d)."""
    for kind in ("sand", "mix"):
        last = -99.0
        for full in (15, 40, 70, 100):
            L = _lay("hopper_dredger", length=n, load="sand", load_kind=kind, load_full=full)
            p = next(p for p in L.puts if p.module.id == "sand")
            assert len(L.goods) == 1 and p.tonnes == 0, "counted once, as what she carries"
            c = L.goods[0]
            top = next(float(q.V[:, 2].max()) for q in p.module.make(p.v).parts if q.name == "HOPPER WATER")
            floor, middle = -DH.depth_of(p.v) + DH.FLOOR_DOWN, c.at[2] - p.at[2]        # over the hopper's floor, as the shape is
            assert floor + .5 * (top - floor) < middle < floor + .75 * (top - floor), (n, kind, full, floor, middle, top)      # (broader above than below)
            assert middle > last and abs(c.at[0] - p.at[0]) < .01 and abs(c.at[1]) < .01, (n, kind, full)
            assert c.floor is None and abs(L.figures()["cargo"] - c.tonnes) < .06 and L.weight >= L.laden * .999, "all of it counts, and she lies deeper for it"
            last = middle
