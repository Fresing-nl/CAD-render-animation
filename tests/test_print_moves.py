"""A printed model whose joints go together, hold and move (task 1010): every finding of the review of 29 Dec 2026
(tasks/1007/b/REVIEW-2nd.md) with its own example. What is measured is measured on the files, with this file's own moves."""

from __future__ import annotations

import functools
import math
import os
import re
import tempfile

import manifold3d as mf
import numpy as np
import pytest

import print_jobs

from fresing_render.core import print_files as files
from fresing_render.core import print_fit as pf
from fresing_render.core import print_joints as pj
from fresing_render.core import print_model as pm
from fresing_render.core import print_plate
from fresing_render.core import print_solid as ps

LOSS = 0.15


@functools.lru_cache(None)
def made(example, ratio, pins="SCREW", **_kw):
    """(the result, the list, the folder) of one of the review's examples."""
    job, meshes = print_jobs.machine(getattr(print_jobs, example), ratio=float(ratio), gap=0.2, how="GROUP", pin=pins)
    res = pm.work(job, meshes)
    folder = tempfile.mkdtemp(prefix=f"moves_{example}_{ratio}_")
    return res, pm.write_set(res, folder), folder


def solid(V, T):
    return mf.Manifold(mf.Mesh64(np.ascontiguousarray(V, float), np.asarray(T, np.uint64)))


def written(res, got, folder) -> dict:
    """body -> its solid, from the triangles of the STL files, back at their place in the model."""
    out: dict = {}
    for p, row in zip(res["pieces"], got["pieces"]):
        V, T = files.read_stl(os.path.join(folder, row["file"]))
        a = pj.moved(p.solid, p.turn).bounding_box()[:3]
        m = solid(V + a, T).transform(np.linalg.inv(p.turn)[:3, :4])
        for c in m.decompose() if p.sides else [m]:
            b = p.body if not p.sides else max(p.sides, key=lambda e: (e[1] ^ c).volume())[0]
            out.setdefault(b, []).append(c)
    return {b: mf.Manifold.batch_boolean(ms, mf.OpType.Add) for b, ms in out.items()}


def turn(m, at, axis, a):
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    at = np.asarray(at, float)
    return m.transform(np.c_[R, at - R @ at])


def at(m, q, v):
    d = np.asarray(q.axis, float) / np.linalg.norm(q.axis)
    return m.translate(tuple(d * v)) if q.kind == "SLIDE" else turn(m, q.origin, q.axis, v)


def least(P, C, q, n=41) -> float:
    lo, hi = (q.lo, q.hi) if q.lo is not None else (-math.pi, math.pi)
    return min(0.0 if (P ^ c).volume() > 1e-4 else P.min_gap(c, 0.5) for c in (at(C, q, v) for v in np.linspace(lo, hi, n)))


def out_along(P, C, d, far=200.0, step=0.4) -> float:
    """The smallest room while C goes straight out along d."""
    d, room = np.asarray(d, float), 0.5
    for s in np.arange(0.0, far, step):
        c = C.translate(tuple(d * s))
        a, b = np.array(c.bounding_box()), np.array(P.bounding_box())
        if (a[:3] > b[3:] + 0.5).any() or (a[3:] < b[:3] - 0.5).any():
            return room
        if (P ^ c).volume() > 1e-4:
            return 0.0
        room = min(room, P.min_gap(c, 0.5))
    return room


CASES = [(e, r) for e in ("upper", "tilts", "slide", "wheels") for r in (60, 75, 90)]


@pytest.mark.parametrize("example,ratio", CASES)
def test_what_the_sheet_calls_free_goes_together_and_moves(example, ratio):
    res, got, folder = made(example, ratio)
    assert not got["wrong"]
    if ratio == 75:                                                     # the review's scale: nothing stays stiff there
        assert not res["refused"] and len(res["made"]) == {"upper": 4, "tilts": 2, "slide": 1, "wheels": 2}[example]
    bodies = written(res, got, folder)
    names = {m.link.name for m in res["made"]}
    for m, row in zip(res["made"], got["joints"]):
        if m.style == "THREAD":
            continue
        q = m.link
        P, C = bodies[q.parent], bodies[q.child]
        room = least(P, C, q)
        assert row["least"] < room + 0.02 and (m.style == "LOOSE" or row["least"] > room - 0.02), (row["name"], room, row["least"])
        assert row["warn"] or room > LOSS + 0.015, (row["name"], room)
        assert m.way[0] >= LOSS - 0.005 and m.way[1] is not None
        if "first, with only" not in m.how:
            F = pj.frame(q.origin, q.axis)
            assert out_along(P, at(C, q, m.ways[m.way[2]][1]), F[:3, :3] @ np.array(m.way[1])) >= LOSS - 0.01, row["name"]
    a_head_has_a_seat(res, bodies)
    for j in print_jobs.machine(getattr(print_jobs, example), ratio=float(ratio))[0]["joints"]:       # the others: named, with what to do
        if j["name"] not in names:
            said = [t for k, n, t in res["notes"] if k == "joint" and n == j["name"]]
            assert said and re.search(r"\bbuy\b", said[0]), j["name"]


# ---- 2: printed in place is one thing -----------------------------------------------------------------------------

def test_printed_in_place_stays_in_one_piece():
    res, got, folder = made("tilts", 75, "PLACE")
    held = [p for p in res["pieces"] if p.sides]
    assert len(held) == 2 and not got["wrong"]
    for p in held:
        assert len([c for c in p.solid.decompose() if c.volume() > 0.05]) == 2
        assert all(str(p.order) + "." not in q.into for q in held)
    one = {(m.link.parent, m.link.child) for m in res["made"]}
    assert {tuple(b for b, _s in p.sides) for p in held} == one
    path = next(f for f in os.listdir(folder) if f.endswith("1.3mf"))
    assert {p.name for p in held} <= {o[0] for o in files.read_3mf(os.path.join(folder, path))}
    bodies = written(res, got, folder)
    for m in res["made"]:                                               # and it is held: pulled, it hits its cones
        q = m.link
        for d in np.vstack([np.eye(3), -np.eye(3)]):
            c = bodies[q.child].translate(tuple(d * 1.5))
            assert (c ^ bodies[q.parent]).volume() > 0.01, (q.name, d)


# ---- 3: what is bought has a body ---------------------------------------------------------------------------------

def a_head_has_a_seat(res, bodies):
    """The review's wheel at 60: the head of its screw stood 2.8 mm³ in the frame."""
    for m in res["made"]:
        if m.style == "THREAD":
            continue
        assert m.hard
        q = m.link
        mine = pm.under(res["made"], q.child)
        for v in np.linspace(q.lo if q.lo is not None else -math.pi, q.hi if q.hi is not None else math.pi, 9):
            for h in m.hard:
                hard = at(h.solid, q, v) if h.on else h.solid
                for b, s in bodies.items():
                    assert ((at(s, q, v) if b in mine else s) ^ hard).volume() < 0.05, (q.name, h.what, b)


def fork(wall: float):
    """A wheel in a fork, and a wall beside it that is ``wall`` mm from the fork."""
    def box(a, b):
        return mf.Manifold.cube(tuple(np.subtract(b, a))).translate(a)
    P = box((-8, -5, -9), (8, -3, 6)) + box((-8, 3, -9), (8, 5, 6)) + box((-8, -5, -9), (8, 5, -7))
    C = mf.Manifold.cylinder(4.0, 6.0, 6.0, 48, True).rotate((90, 0, 0))
    W = box((-9, 5 + wall, -9), (9, 7 + wall, 9))
    return P, C, W


@pytest.mark.parametrize("wall,kind", ((60.0, "SCREW"), (4.0, "SCREW TURNED"), (0.5, "PIN TURNED")))
def test_another_way_to_fasten_it_is_found(wall, kind):
    P, C, W = fork(wall)
    link = pj.Link("Wheel", "TURN", (0, 0, 0), (0, 1, 0), 0, 1, None, None)
    m, p, c = pj.make(link, P, C, pj.Sizes(), [(2, W, 0)])
    assert m.style == "AXLE" and (m.option == kind or kind == "SCREW TURNED" and m.option.startswith("SCREW")), m.option
    back = np.linalg.inv(pj.frame(link.origin, link.axis))
    assert pj.goes_in(link, m, pj.moved(p, back), pj.moved(c, back))[0] >= LOSS and least(p, c, link) > 0.17
    for h in m.hard:
        assert (h.solid ^ (p + c + W)).volume() < 0.02


def test_no_room_for_anything_is_said():
    P, C, W = fork(0.3)
    both = W + W.mirror((0, 1, 0))
    with pytest.raises(pj.TooSmall, match="cannot be put in|no room"):
        pj.make(pj.Link("Wheel", "TURN", (0, 0, 0), (0, 1, 0), 0, 0, None, None), P + both, C, pj.Sizes())


# ---- 4, 5: the slide ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ratio", (60, 75, 90))
def test_the_slide_stays_in_once_its_screw_is_in(ratio):
    res, got, folder = made("slide", ratio)
    bodies = written(res, got, folder)
    m = res["made"][0]
    q = m.link
    head = next(h.solid for h in m.hard if "head" in h.what)
    a = np.array(head.bounding_box())
    mid = (a[:3] + a[3:]) / 2
    along = np.asarray(m.lie, float)
    F = pj.frame(mid, along)
    shaft = mf.Manifold.cylinder(4.0, 0.98, 0.98, 24).transform(F[:3, :4])
    for v, s in ((q.lo, -1), (q.hi, 1)):                                # at both ends the screw is the stop
        d = np.asarray(q.axis, float) / np.linalg.norm(q.axis)
        moved = (shaft + head).translate(tuple(d * (v + s * 1.0)))
        assert (moved ^ bodies[q.parent]).volume() > 0.05
    assert "3.4 mm wide" in sheet(folder) and "6.8 mm wide" not in sheet(folder)
    row = got["joints"][0]
    assert row["hold"][1] >= pf.HOLD and row["hold"][0] > 2.0


def sheet(folder) -> str:
    import pypdfium2
    path = next(f for f in os.listdir(folder) if f.endswith(".pdf"))
    doc = pypdfium2.PdfDocument(os.path.join(folder, path))
    text = " ".join(p.get_textpage().get_text_range() for p in doc)
    doc.close()
    return re.sub(r"\s+", " ", text)


@pytest.mark.parametrize("gap", (0.1, 0.2, 0.3, 0.4, 0.5))
def test_a_slides_head_lies_on_something_at_every_gap(gap):
    """The review measured 0 mm² at a gap of 0.40. Under ``pf.HOLD`` a washer is on the list."""
    P = mf.Manifold.cube((60, 4, 12)).translate((0, 0, 0))
    C = mf.Manifold.cube((30, 10, 12)).translate((0, 4 + gap, 0))
    link = pj.Link("Slide", "SLIDE", (15, 4, 6), (1, 0, 0), 0, 1, 0.0, 20.0)
    m, p, c = pj.make(link, P, C, pj.Sizes(gap=gap))
    back = np.linalg.inv(pj.frame(link.origin, link.axis))
    assert m.hold[1] >= pf.HOLD
    assert any("washer" in w for w, _n in m.bought) == (pf.bears(1.05 + gap + LOSS, pf.SMALLEST_HEAD) < pf.HOLD)
    assert pj.goes_in(link, m, pj.moved(p, back), pj.moved(c, back))[0] >= min(gap, pf.REACH) - 0.01 or gap < LOSS


# ---- 7, 8: the test print, two colours ----------------------------------------------------------------------------

def test_the_test_print_has_the_model_s_own_holes_and_slide():
    res, _got, _folder = made("slide", 75)
    names = [n for n, _m in print_plate.test_set(res["settings"], res["made"])]
    assert names[:2] == ["Gap test strip", "Gap test peg"] and [n[:10] for n in names[2:]] == ["Slide test"] * 2
    res, _got, _folder = made("upper", 75)
    rows = dict(print_plate.test_set(res["settings"], res["made"]))
    strip = rows["Screw test"]
    lo, hi = ps.box_of(strip)
    for i, r in enumerate([1 + pj.easy(g) for g in print_plate.GAPS] + [pj.TAP_R]):           # what print_joints drills
        x = lo[0] + 1 + 8.0 * (i + 0.5)
        y = lo[1] + 4.5
        inside = mf.Manifold.cylinder(10, r - 0.03, r - 0.03, 32).translate((x, y, lo[2] - 1))
        round_ = mf.Manifold.cylinder(10, r + 0.05, r + 0.05, 32).translate((x, y, lo[2] - 1))
        assert (strip ^ inside).volume() < 1e-3 < (strip ^ round_).volume(), i
    every = list(rows.values())
    for i, a in enumerate(every[2:], 2):
        for b in every[:i]:
            assert a.min_gap(b, 14.0) >= 5.9
    p, c = (m for n, m in print_plate.slide_test(0.2))
    assert len(p.decompose()) == len(c.decompose()) == 1


def test_two_colours_solid_beds_and_their_names(tmp_path):
    job, meshes = print_jobs.machine(print_jobs.upper, ratio=75, gap=0.2, how="GROUP", two=1)
    res = pm.work(job, meshes)
    colours = {p.colour for p in res["pieces"]}
    assert len(colours) == 2
    for k in range(res["beds"]):
        on = [p for p in res["pieces"] if p.plate == k]
        assert len({p.tone for p in on}) == 1 and len({p.full for p in on}) == 1
        name = res["bed_names"][k]
        assert name.startswith(on[0].tone) and ("solid" in name) == on[0].full
        assert all(p.solid.volume() < 6000 for p in on) or not on[0].full
    one = files.hex_colour(files.screen(next(p.colour for p in res["pieces"] if p.tone == "light")))
    assert pm.tone_of((1, 1, 1)) == "light" and pm.tone_of((1, 1, 1), ["#FFFFFF"]) == "dark" and one
    got = pm.write_set(res, str(tmp_path))
    assert not got["wrong"] and any("solid.3mf" in f for f in got["files"])
