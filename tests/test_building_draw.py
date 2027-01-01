"""Drawing a building (task 1018c): the levels and their triangles, closed shapes, places that can be traced, shared pieces."""

import copy
import json
import math
import random

import numpy as np
import pytest

from fresing_render.core import building as B
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_kinds as K
from fresing_render.core import building_life as L
from fresing_render.core import building_pieces as P
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST
from fresing_render.core.building_pieces import looks as LK

STYLES = ("nl_thirties", "it_old_town", "gb_thirties", "plain")
LEAVES = {"plants", "climber", "flowers", "washing", "fence"}


def windows(b):
    return sum(len(r) - r.count("-") for p in b.parts for w in p.walls for r in w.rows)


@pytest.mark.parametrize("style", STYLES)
def test_every_kind_at_every_level(style):
    check_kinds(style, large=False)


def check_kinds(style, large):
    for n, kind in enumerate(K.KINDS):
        if (kind in ("flats", "gallery", "block", "tower")) != large:
            continue
        b = G.make(kind, n, style=style)
        before = copy.deepcopy(b)
        for level in D.LEVELS:
            d = D.draw(b, level)
            most = D.MOST[D.LEVELS[level]]
            if level == "light":
                most = max(most, D.WINDOW * windows(b))
            assert 10 < (d.mesh if level == "close" else d).triangles() <= most, (kind, level, d.triangles())
            assert not d.said, (kind, level, d.said)
            w = d.whole()
            assert np.isfinite(w.V).all() and np.isfinite(w.UV).all() and len(w.UV) == len(w.V) == w.N.sum()
            assert set(w.tag // D.STEP) <= set(range(len(d.slots))) and (w.tag % D.STEP < len(D.WHATS)).all()
            assert all(f in LK.OWN or f in ("roof", "ridge", "wall", "beam", "frame", "sill", "shutter", "door", "glass", "gutter", "plinth") for f, _c in w.looks)
        assert b == before


def back_faces(b, level, rays=900):
    """Rays from outside: how many meet the back of a face first – a hole, or a face the wrong way round."""
    import bpy  # noqa: F401  (brings mathutils)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d = D.draw(b, level)
    w = d.whole()
    at = np.concatenate([[0], np.cumsum(w.N)]).astype(int)
    tree = BVHTree.FromPolygons([tuple(v) for v in w.V.tolist()], [list(range(at[k], at[k + 1])) for k in range(len(w.N))], epsilon=0)
    lo, hi = w.V.min(0), w.V.max(0)
    c, r, rnd, bad = (lo + hi) / 2, float(np.linalg.norm(hi - lo)), random.Random(4), []
    for _ in range(rays):
        a, e = rnd.uniform(0, 2 * math.pi), math.asin(rnd.uniform(-.05, .95))
        o = Vector((c[0] + r * math.cos(a) * math.cos(e), c[1] + r * math.sin(a) * math.cos(e), max(.3, c[2] + r * math.sin(e))))
        q = Vector([rnd.uniform(lo[i], hi[i]) for i in range(3)])
        q.z = max(q.z, .05)
        v = (q - o).normalized()
        h, n, i, _s = tree.ray_cast(o, v)
        if h is not None and h.z > .02 and n.dot(v) > 1e-4 and D.WHATS[w.tag[i] % D.STEP] not in LEAVES:
            bad.append((d.place(int(w.tag[i])), tuple(round(x, 2) for x in h)))
    return bad


@pytest.mark.parametrize("style, kinds", (("nl_thirties", ("row", "farm", "school")), ("it_old_town", ("row", "church", "flats")),
                                          ("gb_thirties", ("semi", "detached", "shop")), ("plain", ("station", "barn", "office"))))
def test_closed_and_the_right_way_round(style, kinds):
    bad = [x for kind in kinds for level in D.LEVELS for x in back_faces(G.make(kind, 6, style=style), level)]
    assert len(bad) <= 12 * .9 * 3, bad                                  # of 10,800 rays: a ray through a seam now and then


def test_every_opening_is_drawn_where_it_is():
    for style, kind, n in (("nl_thirties", "row", 2), ("it_old_town", "shop", 4), ("gb_thirties", "semi", 1), ("plain", "office", 3)):
        b = G.make(kind, n, style=style)
        for level in ("light", "full"):
            d = D.draw(b, level)
            w = d.whole()
            first = np.concatenate([[0], np.cumsum(w.N)[:-1]]).astype(int)
            mid = np.add.reduceat(w.V, first) / w.N[:, None]
            for p in b.parts:
                for i in range(len(p.walls)):
                    a, c = p.outline[i], p.outline[(i + 1) % len(p.outline)]
                    long = math.dist(a, c)
                    for q in B.openings(b, p, i):
                        s = q.slot(p.id, i)
                        assert s in d.slots, (kind, level, s)
                        mine = w.tag // D.STEP == d.slots.index(s)
                        u = ((mid[mine, 0] - a[0]) * (c[0] - a[0]) + (mid[mine, 1] - a[1]) * (c[1] - a[1])) / long
                        z = mid[mine, 2]
                        assert ((u > q.u0) & (u < q.u1) & (z > q.z0) & (z < q.z1)).any(), (kind, level, s)


@pytest.mark.parametrize("count, plan", [(8, False), (12, True)])
def test_a_street_shares_its_pieces(count, plan):
    # Keep the original uniform row. Allow a full cycle of the three entrance
    # shapes in both hands and the two finishes for the planned street.
    ds = [D.draw(b, "light") for b in R.row(5, "row", "nl_thirties", count, plan=plan)]
    puts = [(p.key, tuple(p.looks)) for d in ds for p in d.puts]
    assert len(ds) > 5 and len(puts) > 4 * len(set(puts))
    alone = sum(p.pack.triangles() for d in ds for p in d.puts)
    once = sum({(p.key, tuple(p.looks)): p.pack.triangles() for d in ds for p in d.puts}.values())
    assert once * 3 < alone


def test_the_same_twice_and_the_same_outline_at_every_level():
    for kind, style in (("detached", "gb_thirties"), ("row", "it_old_town"), ("farm", "nl_thirties")):
        b = G.make(kind, 9, style=style)
        one, two = D.draw(b, "full").whole(), D.draw(b, "full").whole()
        assert np.array_equal(one.V, two.V) and np.array_equal(one.tag, two.tag) and one.looks == two.looks
        boxes = []
        for level in ("block", "light", "full"):
            d = D.draw(b, level)
            w = d.whole()
            wall = np.repeat(np.isin(w.tag % D.STEP, [D.WHAT["wall"], D.WHAT["gable"], D.WHAT["roof"]]), w.N)
            v = w.V[wall]
            boxes.append((*v.min(0)[:2], *v.max(0)))
        assert np.abs(np.array(boxes) - boxes[0]).max() < .35, (kind, boxes)


def test_a_word_nobody_drew_gets_the_plain_piece():
    b = G.make("row", 3, style="nl_thirties")
    for o in b.openings.values():
        o.words = {**(o.words or {}), "ledge": "gold"}
    d = D.draw(b, "full")
    assert any("gold" in s for s in d.said) and d.triangles() > 1000
    key, piece = P.single("life/elephant")
    assert piece.said and not len(piece.shared.N)


def test_what_people_add_is_drawn_and_can_be_traced():
    want = {"flower box": "flowers", "aircon": "aircon", "dish": "dish", "washing": "washing", "plants": "plants", "chairs": "chairs", "sign": "sign", "solar": "solar",
            "roof window": "roof window", "antenna": "antenna", "climber": "climber", "scaffold": "scaffold", "boarded": "boarded", "awning": "awning"}
    seen, there = {"light": set(), "full": set()}, set()
    for style in STYLES[:2]:
        for kind in ("row", "flats", "shop"):
            for n in range(14):
                b = G.make(kind, n, style=style)
                b.care = ("lived in", "run down", "renovated", "old")[n % 4]
                there |= {t.what for t in L.things(b)}
                for level in ("light",) if n % 3 else ("light", "full"):
                    d = D.draw(b, level)
                    seen[level] |= {D.WHATS[t] for t in np.unique(d.whole().tag % D.STEP)}
    assert len(there & set(want)) >= 9
    for what in there & set(want):
        assert want[what] in seen["light"], what


def test_every_word_of_the_note_has_its_piece():
    got = P.pieces()
    for family in ("lintel", "ledge", "surround", "rail"):
        for word in ST.OPENING_WORDS[family]:
            assert word == "none" or f"{family}/{word}" in got, (family, word)
    for word in ST.OPENING_WORDS["over"]:
        assert word in ("none", "fanlight") or f"over/{word}" in got, word              # a fanlight is part of the door
    for form in ST.OPENING_WORDS["box"]["form"]:
        assert f"box/{form}" in got
    for word in ST.DETAIL_WORDS["eaves"]:
        assert word == "none" or f"eaves/{word}" in got, word
    for word in ST.DETAIL_WORDS["chimney_top"]:
        assert f"chimney/{word}" in got, word


# ----------------------------------------------------------------------------------------------------------------------
# Blender
# ----------------------------------------------------------------------------------------------------------------------

def test_objects_attributes_and_shared_pieces():
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import buildings as BL
    bpy.ops.wm.read_homefile(use_empty=True)
    b = G.make("row", 3, style="nl_thirties")
    b.at, b.turn, b.level = [12.0, 5.0], 90.0, 0.4
    d = D.draw(b, "full")
    ob, pts = BL.add(b, "full")
    assert tuple(round(v, 4) for v in ob.location) == (12.0, 5.0, 0.4) and abs(ob.rotation_euler.z - math.pi / 2) < 1e-6
    me = ob.data
    assert len(me.polygons) == len(d.mesh.N) and not me.validate()
    names = {a.name: (a.domain, a.data_type) for a in me.attributes}
    assert names["fr_house"] == ("FACE", "FLOAT_VECTOR") and names["fr_window"] == ("FACE", "FLOAT_VECTOR")
    assert names["fr_pane"] == ("CORNER", "FLOAT_VECTOR") and names["fr_slot"] == ("FACE", "INT")
    assert abs(me.attributes["fr_house"].data[0].vector[0] - d.number) < 1e-6
    glass = [k for k in range(len(me.polygons)) if BL.place(ob, k)[1] == "glass"]
    assert glass and all(B_slot(b, BL.place(ob, k)[0]) for k in glass)
    assert len(pts.data.vertices) == len(d.puts)
    pieces = len(BL.library().objects)
    assert 0 < pieces <= len(d.puts)
    BL.add(b, "full")
    assert len(BL.library().objects) == pieces, "the same house again: the same pieces"
    dg = bpy.context.evaluated_depsgraph_get()
    put = [i.matrix_world.translation.copy() for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == pts]
    assert len(put) == len(d.puts)
    k = max(range(len(d.puts)), key=lambda j: d.puts[j].at[2])
    where = {tuple(round(v, 2) for v in q) for q in put}
    x, y, z = d.puts[k].at
    assert (round(12.0 - y, 2), round(5.0 + x, 2), round(z + .4, 2)) in where
    one, = BL.add(b, "block", joined=True)
    assert len(one.data.polygons) and len(one.data.materials) and all(one.data.materials)


def B_slot(b, slot) -> bool:
    return any(slot == q.slot(p.id, i) for p in b.parts for i in range(len(p.walls)) for q in B.openings(b, p, i)) or "/dormer/" in slot or slot.endswith("roof window")


def test_a_drawing_is_plain_numbers():
    d = D.draw(G.make("semi", 2, style="gb_thirties"), "light")
    json.dumps([d.slots, sorted(d.said), [list(p.at) for p in d.puts], [float(p.own) for p in d.puts]])


# ----------------------------------------------------------------------------------------------------------------------
# the fourth level: 1 m away
# ----------------------------------------------------------------------------------------------------------------------

def test_close_has_the_places_of_full():
    b = G.make("row", 24, style="nl_thirties")
    full, close = D.draw(b, "full"), D.draw(b, "close")
    assert close.level == D.CLOSE and full.slots == close.slots and not close.said


@pytest.fixture
def piece(monkeypatch):
    """A piece of a test: ``piece(name, fn)``."""
    P.pieces()
    monkeypatch.setattr(P, "_kept", {})
    return lambda name, fn: monkeypatch.setitem(P._found, name, fn)


def test_close_shares_unchanged_pieces_with_full(piece):
    # Every opening of this row now has close detail. Give it a deliberately
    # identical door at both levels to check sharing through the whole draw.
    def plain_door(op):
        op.shared.box(0, op.w, op.depth, op.depth + .04, 0, op.h, ("door", "{door}"))
    piece("kind/door", plain_door)
    b = G.make("row", 24, style="nl_thirties")
    full, close = D.draw(b, "full"), D.draw(b, "close")
    doors = {p.key: p.pack for p in full.puts if p.key[0] == "door"}
    near = {p.key: p.pack for p in close.puts if p.key[0] == "door"}
    assert doors and near.keys() == doors.keys()
    assert all(near[k] is pack for k, pack in doors.items())


def test_a_piece_draws_more_at_close_and_only_there(piece):
    def peg(op):
        op.shared.box(0, 1, 0, 1, 0, 1, ("frame", "iron black"))
        if op.close:
            op.shared.box(2, 3, 0, 1, 0, 1, ("frame", "iron black"))
    piece("life/test peg", peg)
    got = {lv: P.single("life/test peg", level=lv) for lv in (D.LIGHT, D.FULL, D.CLOSE)}
    assert got[D.CLOSE][1].shared.triangles() == 2 * got[D.FULL][1].shared.triangles()
    assert len({k for k, _p in got.values()}) == 3
    assert P.single("life/test peg", level=D.CLOSE)[0] == got[D.CLOSE][0]


def test_a_piece_too_heavy_for_close_is_the_full_one_and_says_so(piece):
    def heavy(op):
        for k in range(D.SHARED_MOST // 12 + 1 if op.close else 1):
            op.shared.box(k, k + .5, 0, 1, 0, 1, ("frame", "iron black"))
    piece("life/test heavy", heavy)
    for _ in range(2):
        got = P.single("life/test heavy", level=D.CLOSE)[1]
        assert got.shared.triangles() == P.single("life/test heavy")[1].shared.triangles()
        assert "test heavy" in " ".join(got.said) and not P.single("life/test heavy")[1].said


def test_a_house_too_heavy_for_close_falls_back(monkeypatch):
    b = G.make("row", 24, style="nl_thirties")
    monkeypatch.setitem(D.MOST, D.CLOSE, 100)
    d = D.draw(b, "close")
    assert d.level == D.FULL and d.triangles() == D.draw(b, "full").triangles()


def test_the_level_for_a_distance():
    from fresing_render.blender import buildings as BL
    assert [BL.level_at(m, close=6) for m in (1, 6, 40, 200)] == ["close", "full", "light", "block"]
    assert BL.level_at(1) == "full"
