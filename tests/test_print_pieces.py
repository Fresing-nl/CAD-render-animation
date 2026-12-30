"""Model for 3D printing (task 0871): the pieces, how they hold together and the files – above all what the independent
test found wrong (core/print_pieces.py, print_model.py, print_files.py)."""

from __future__ import annotations

import math
import time

import manifold3d as mf
import numpy as np
import pytest

from print_jobs import closed

from fresing_render.core import print_files as files
from fresing_render.core import print_model as pm
from fresing_render.core import print_pieces as pp
from fresing_render.core import print_solid as ps

M = mf.Manifold
RED, BLUE = (0.8, 0.1, 0.1), (0.1, 0.1, 0.8)


def box(a, b):
    return M.cube(tuple(np.subtract(b, a).tolist())).translate(tuple(a))


def job(bodies, joints=(), **settings):
    """``bodies`` = [(name, solid in m, colour, moving body)]."""
    meshes = [ps.as_mesh(s) for _n, s, _c, _b in bodies]
    parts = [{"name": n, "mesh": i, "at": np.eye(4).tolist(), "group": str(c), "assembly": "A", "colour": list(c), "bolt": False,
              "body": b} for i, (n, _s, c, b) in enumerate(bodies)]
    return {"parts": parts, "joints": list(joints), "left": [],
            "settings": {"name": "Pieces", "ratio": 100.0, "strip": False, "base": False, **settings}}, meshes


def said(res, kind) -> str:
    return " | ".join(t for k, _n, t in res["notes"] if k == kind)


def test_a_piece_that_touches_nothing_is_held_or_named():
    frame = box((0, 0, 0), (4, 2, 1))
    res = pm.work(*job([("FRAME", frame, RED, 0), ("NEAR", box((1, 0.5, 1.1), (2, 1.5, 2)), BLUE, 0),
                        ("FAR", box((1, 0.5, 5), (2, 1.5, 6)), BLUE, 0)]))
    assert "bridge" in said(res, "held")
    assert "touches no other piece" in said(res, "loose")
    assert [p.loose for p in res["pieces"]].count(True) == 1


def test_a_pocket_leaves_no_film():
    """A cabin that stands 0.7 mm deep in a 0.8 mm deck: the pocket used to leave a floor of 0.1 mm."""
    deck, cabin = box((0, 0, 0), (60, 40, 0.8)), box((20, 10, 0.1), (40, 30, 20))
    q, own, thin = pp._seat(deck, cabin, 0.1, 0.8)
    assert not thin
    assert q.min_gap(own, 1.0) >= 0.09
    for body in (q, own):
        V, T = ps.as_mesh(body)
        n, area = ps.normals(V, T)
        P = V[T].mean(1)
        for p, w in zip(P[area > 5], n[area > 5]):
            hit = body.ray_cast(tuple(p - 1e-4 * w), tuple(p - 0.45 * w))
            assert not [h for h in hit if np.dot(h.normal, w) < -0.9], (p, w)


@pytest.mark.parametrize("size", (90, 93.5, 95, 100, 150))
def test_cut_or_laid_never_neither(size):
    """Between "fits" and "is cut" there was a band of 2 mm in which a piece lay beside the bed."""
    bed = pp.Bed((100.0, 100.0, 100.0))
    p = pp.Piece("Plate", box((0, 0, 0), (size, 50, 10)), 0)
    got, _d = pp.cut_to_space(p, pp.room(bed), 0.1, [])
    pp.pack(got, bed)
    for q in got:
        a, b = ps.box_of(q.solid.transform(np.asarray(q.turn)[:3]))
        assert (a > 2.0).all() or a[2] == pytest.approx(0, abs=1e-6)
        assert (b[:2] < 98.01).all() and not any("fit on the bed" in n for n in q.notes)


def test_a_square_cut_gets_two_dowels():
    p = pp.Piece("Bar", box((0, 0, 0), (150, 30, 30)), 0)
    got, dowels = pp.cut_to_space(p, pp.room(pp.Bed((100.0, 100.0, 100.0))), 0.1, [])
    assert len(got) == 2 and len(dowels) == 2


def test_two_joints_on_one_pin_are_not_made_into_each_other():
    fork = box((-1, -1.2, 0), (1, 1.2, 0.6)) + box((-0.3, -0.9, 0.5), (0.3, -0.7, 1.3)) + box((-0.3, 0.7, 0.5), (0.3, 0.9, 1.3))
    turn = {"kind": "TURN", "origin": [0, 0, 1.0], "axis": [0, -1, 0], "lo": math.radians(-5), "hi": math.radians(60),
            "style": "AUTO"}
    res = pm.work(*job([("BASE", fork, RED, 0), ("ONE", box((-0.25, -0.6, 0.75), (5, 0.6, 1.25)), RED, 1),
                        ("TWO", box((-0.25, -0.5, 0.75), (5, 0.5, 1.25)), RED, 2)],
                       [{"name": "One", "parent": 0, "child": 1, **turn}, {"name": "Two", "parent": 0, "child": 2, **turn}]))
    works = [j for j in res["joints"]]
    assert len(works) < 2 and "fixed in the pose shown" in said(res, "joint")
    for j in works:
        assert j["least"] is None or j["least"] > 0.07


def test_a_stiff_joint_keeps_its_own_pin():
    pin = M.cylinder(2.4, 0.15, 0.15, 32, True).rotate((90, 0, 0)).translate((0, 0, 1))
    fork = box((-1, -1.2, 0), (1, 1.2, 0.5)) + box((-0.4, -1.2, 0.4), (0.4, -0.7, 1.4)) + box((-0.4, 0.7, 0.4), (0.4, 1.2, 1.4))
    arm = box((-0.4, -0.6, 0.6), (5, 0.6, 1.4)) - pin
    res = pm.work(*job([("BASE", fork, RED, 0), ("PIN", pin, RED, 0), ("ARM", arm, RED, 1)],
                       [{"name": "J", "kind": "TURN", "origin": [0, 0, 1], "axis": [0, -1, 0], "parent": 0, "child": 1,
                         "lo": -3.1, "hi": 3.1, "style": "HINGE"}]))
    if not res["joints"]:                                    # the joint could not be made: then the CAD's pin must be there
        assert not said(res, "pin") and len(res["pieces"]) == 1


def test_names_no_file_can_hold(tmp_path):
    names = ("a/b", "a:b", "Same", "SAME", "ctl\x01\x0b", "half\ud800", "CON")
    bodies = [(n, box((3 * i, 0, 0), (3 * i + 1, 1, 1)), (0.1 + 0.1 * i, 0.5, 0.2), 0) for i, n in enumerate(names)]
    j, meshes = job(bodies, name="Mo\x02del\ud800 & <1>")
    res = pm.work(j, meshes)
    got = pm.write(res, str(tmp_path))
    assert not got["wrong"]
    stl = [p["file"].lower() for p in got["pieces"]]
    assert len(set(stl)) == len(names)
    listed = [p["name"] for p in got["pieces"]]
    back = [n for f in got["files"] if f.endswith("plate 1.3mf") for n, *_ in files.read_3mf(str(tmp_path / f))]
    assert sorted(back) == sorted(listed)


def test_a_piece_is_one_body_and_closed_in_32_bits():
    p = pp.Piece("Two", box((0, 0, 0), (20, 20, 5)) + box((30, 0, 0), (40, 10, 5)) + box((60, 0, 0), (60.5, 0.5, 0.5)), 0)
    got = pp.clean([p])
    assert len(got) == 2 and all(len(q.solid.decompose()) == 1 for q in got)
    V, T = ps.as_mesh(box((0, 0, 0), (1, 1, 1)))
    assert files.sound(V, T) and closed(V, T)
    W = np.concatenate([V, V + 10.0, V + 10.0 + 1e-9])         # corners the file's 32 bits cannot tell apart
    assert not files.sound(W, np.concatenate([T, T + 8, T + 16]))


@pytest.mark.parametrize("bad", ({"ratio": 0}, {"space": (0, 100, 100)}))
def test_settings_that_cannot_be_say_so(bad):
    with pytest.raises(ValueError, match="build space"):
        pm.work(*job([("B", box((0, 0, 0), (1, 1, 1)), RED, 0)], **bad))


def test_many_copies_on_a_deck_stay_quick():
    """600 posts that run into one deck are joined to it at once (it took 25 ms each)."""
    post = box((0, 0, 0), (0.3, 0.3, 0.5))
    bodies = [("DECK", box((0, 0, 0), (20, 20, 0.5)), RED, 0)]
    j, meshes = job(bodies)
    meshes.append(ps.as_mesh(post))
    for i in range(600):
        at = np.eye(4)
        at[:3, 3] = (0.2 + 0.78 * (i % 25), 0.2 + 0.8 * (i // 25), 0.45)
        j["parts"].append({**j["parts"][0], "name": "POST", "mesh": 1, "at": at.tolist(), "group": "p", "colour": list(BLUE)})
    calls = [0]
    real = pp.swell

    def count(*a):
        calls[0] += 1
        return real(*a)
    pp.swell = count
    try:
        t = time.perf_counter()
        res = pm.work(j, meshes)
        t = time.perf_counter() - t
    finally:
        pp.swell = real
    assert len(res["pieces"]) == 1 and calls[0] < 60, (calls, t)


# ---- task 1010: the beds -------------------------------------------------------------------------------------------

def test_pieces_lie_apart_and_from_the_edge_by_the_room_asked():
    """The review: 1.00 mm between two pieces, the skirt 7 mm outside the bed. Room is the free strip in each direction."""
    bed = pp.Bed((340.0, 320.0, 340.0), ((172.0, 302.0, 233.0, 322.0),), 13.0, 13.0)
    got = [pp.Piece(f"p{i}", box((0, 0, 0), (30 + 7 * i, 12 + 3 * i, 8)), 0) for i in range(24)]
    assert pp.pack(got, bed) <= 3
    at = [ps.box_of(ps.moved(p.solid, p.turn)) for p in got]
    for i, (a, b) in enumerate(at):
        assert min(a[:2]) >= 12.99 and b[0] <= 340 - 12.99 and b[1] <= 320 - 12.99
        assert not (b[1] > 302 - 12.99 and b[0] > 172 - 12.99 and a[0] < 233 + 12.99)
        for (c, d), q in zip(at[:i], got):
            assert q.plate != got[i].plate or max((a - d)[:2].max(), (c - b)[:2].max()) >= 12.99, (i, a, b, c, d)


def test_a_piece_that_hardly_touches_the_bed_is_turned_or_named():
    ball = pp.Piece("Ball", mf.Manifold.sphere(6.0, 48), 0)
    up, _s = pp.lay_down(ball, None)
    assert any("brim" in n for n in ball.notes)
    bar = pp.Piece("Bar", box((0, 0, 0), (60, 8, 3)), 0)
    up, _s = pp.lay_down(bar, None)
    assert pp.ground(bar.solid, up) > 400 and not bar.notes
    # an eye on a thin blade: upright it would stand on 2 mm²
    blade = pp.Piece("Blade", box((0, 0, 0), (1, 40, 30)), 0, lies=[("eye", np.array([0.0, 1.0, 0.0]))])
    up, _s = pp.lay_down(blade, None)
    assert pp.ground(blade.solid, up) >= pp.STAND


def test_a_long_underside_is_measured():
    table = box((0, 0, 10), (60, 30, 12)) + box((0, 0, 0), (3, 30, 11)) + box((57, 0, 0), (60, 30, 11))
    (z, wide), = pp.ceilings(table)
    assert 9.7 < z < 10.3 and wide in (24.0, 32.0)
    assert pp.ceilings(box((0, 0, 0), (60, 30, 12))) == []
