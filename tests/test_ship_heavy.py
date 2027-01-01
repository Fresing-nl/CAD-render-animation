"""The heavy transport ship built from pieces (task 0890b): whole at every length, nothing out of its room, her name in clean letters, plates of every kind."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import looks, ship_frame as F, ship_space, steel_house as S
from fresing_render.core.boats.ship_parts import heavy_hull as H, heavy_house as HH
from fresing_render.core.vehicles import kit

MINE = {"heavy", "bow_house", "side_house", "casing", "casing_fore", "heavy_foredeck", "heavy_mast", "laydown", "heavy_stores", "jacket", "finned"}


def _lay(design="heavy_transport", **kw):
    return F.FRAME.layout(B.new("heavy", design=design, **kw))


@pytest.mark.parametrize("design,lengths,house", [("heavy_transport", range(140, 291, 3), "bow_house"), ("heavy_transport_open", range(220, 301, 5), "side_house")])
def test_she_is_whole_at_every_length(design, lengths, house):
    for n in lengths:
        for load in ("none", "jacket") if n % 2 else ("none",):
            L = _lay(design, length=n, load=load)
            ids = {p.module.id for p in L.puts}
            assert not L.clashes, (n, load, [c.text for c in L.clashes])
            assert {house, "casing", "finned", "heavy_mast"} <= ids, (n, load, ids)


@pytest.mark.parametrize("design,length,load", [("heavy_transport", 142, "none"), ("heavy_transport", 217, "jacket"), ("heavy_transport", 288, "none"), ("heavy_transport_open", 275, "jacket")])
def test_every_piece_stays_in_its_room_close_by(design, length, load):
    seen = set()
    for p in _lay(design, length=length, load=load).puts:
        if p.module.id not in MINE - {"heavy"} or p.module.id in seen:
            continue
        seen.add(p.module.id)
        with kit.at_level("close"):
            parts = [q for q in p.module.make(p.v.at("close", False)).parts if "RAIL" not in q.name or "COVER" in q.name]
        for q in parts:
            V = q.V
            out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
            assert out.max() < .15, (p.module.id, q.name, round(float(out.max()), 2))


def test_a_longer_ship_gets_more_pieces_not_bigger_ones():
    def of(n):
        L = _lay(length=n)
        h = next(p for p in L.pieces() if p.module.id == "heavy")
        with kit.at_level("close"):
            m = h.module.make(h.v.at("close", False))
        P = [q for q in m.parts if q.name == "SIDE PLATFORM"]
        return sum(len(p) for i, _c, p in m.many if i == "side_bollard"), max(float(np.ptp(q.V[:, 0])) for q in P), max(sum(len(p) for i, _c, p in m.many if i == "rail"), 1)
    a, b = of(170), of(280)
    assert b[0] > a[0] * 1.3 and b[2] > a[2] * 1.3 and abs(a[1] - b[1]) < .01


def test_letters_end_level_and_hang_together():
    for word in ("NORRIMAR", "AVKWZ", "S235"):
        shape, w = H.lettering(word, 2.0)
        P = np.concatenate([np.asarray(p) for p in shape.to_polygons()])
        t = 2.0 * .165 / 2
        assert P[:, 1].min() == pytest.approx(-t, abs=1e-6) and P[:, 1].max() == pytest.approx(2.0 + t, abs=1e-6)
        assert np.ptp(P[:, 0]) <= w + t                                                # (the slanted ends of A, V and W may pass by half a stroke)
        assert len([p for p in shape.decompose()]) == len(word), word                  # no crumbs beside a letter, no letter in two


def test_no_window_where_a_door_is():
    h = next(p for p in _lay().pieces() if p.module.id == "bow_house")
    with kit.at_level("close"):
        v = h.v.at("close", False)
        b, w, step, _r = HH.main(v)
        l = v.long / 2
        W = S.Walls([(-l, -b), (step, -b), (step, -w), (l, -w), (l, w), (step, w), (step, b), (-l, b)], 0, HH.top(v))
        HH._windows(W, v, 3)
    doors = np.concatenate([np.asarray(p, float)[:, :3] for i, _c, p in W.many if i == "door"])
    panes = np.array([p.V.mean(0) for p in W.bits if p.name == "PANE"])
    assert len(doors) >= 8 and len(panes) > 60
    d = np.linalg.norm(panes[:, None, :2] - doors[None, :, :2], axis=-1) + 9 * (abs(panes[:, None, 2] - doors[None, :, 2] - 1.4) > 1.4)
    assert d.min() > .75


def test_every_steel_has_a_look():
    from fresing_render.blender import boats as BB
    assert set(looks.SHIP) <= set(looks.KEYS)
    for key in looks.SHIP:
        m = BB.material(key)
        assert any(n.bl_idname == "ShaderNodeBsdfPrincipled" for n in m.node_tree.nodes), key


@pytest.mark.parametrize("own", [{"load": "jacket"}, {"length": 288, "load": "jacket"}, {"design": "heavy_transport_open", "load": "jacket"}])
def test_at_normal_nothing_large_is_thinned(own):
    """Drawn plainly from the start: the plates of the hull and the walls of the house come out as they were drawn (thinned, the bow crumpled and the windows closed)."""
    sp = B.new("heavy", **{"design": "heavy_transport", **own})
    L = F.FRAME.layout(sp)
    drawn = 0
    for p in L.pieces():
        with kit.at_level("near"):
            n = kit.triangles(p.module.make(p.v.at("near", False)).parts)
        drawn += n
        assert n <= 1.01 * F.may(p, "near"), (p.module.id, n, F.may(p, "near"))
    assert drawn <= F.WHOLE[1]
    kept = kit.triangles(F.make(sp, "near").parts)
    assert abs(kept - drawn) < 200, (kept, drawn)


def test_a_module_may_ask_for_more_at_normal_only():
    p = next(p for p in _lay().pieces() if p.module.id == "bow_house")
    assert F.may(p, "near") == int(F.BUDGET["house"][1] * p.module.normal) > F.BUDGET["house"][1]
    assert [F.may(p, q) for q in ("close", "light")] == [F.BUDGET["house"][0], F.BUDGET["house"][2]]


@pytest.mark.parametrize("length", (225, 275, 298))
def test_no_mooring_place_is_cut_through_her_name(length):
    """The open one has her name on the low side, where the mooring places are: behind every letter there is plate."""
    h = next(p for p in _lay("heavy_transport_open", length=length).pieces() if p.module.id == "heavy")
    with kit.at_level("close"):
        m = h.module.make(h.v.at("close", False))
    names = np.concatenate([q.V for q in m.parts if q.name == "NAME" and np.ptp(q.V[:, 0]) > 1])
    x0, x1 = names[:, 0].min(), names[:, 0].max()
    posts = np.concatenate([np.asarray(p)[:, :3] for i, _c, p in m.many if i == "side_bollard"])
    assert x1 - x0 > 4 and not ((posts[:, 0] > x0 - 2) & (posts[:, 0] < x1 + 2)).any()
    # and nothing stands before a letter: seen straight from the side, the name is what is met first
    from mathutils.bvhtree import BVHTree
    V, T, mine, n = [], [], [], 0
    for q in m.parts:
        V.append(q.V)
        T.append(q.T + n)
        mine += [q.name == "NAME"] * len(q.T)
        n += len(q.V)
    tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())
    at = [q.V[t].mean(0) for q in m.parts if q.name == "NAME" and np.ptp(q.V[:, 0]) > 1 for t in q.T]
    seen = [mine[tree.ray_cast([c[0], 80 * np.sign(c[1]), c[2]], [0, -np.sign(c[1]), 0])[2]] for c in at]
    assert np.mean(seen) > .99, np.mean(seen)
