"""Task 0904f: the overhead line and the third rail worked out (``core/rail_wire*.py``) and their shapes. No Blender.

    ~/venv/bin/python -m pytest -q tests/test_rail_wire.py
"""

from __future__ import annotations

import json
from functools import lru_cache

import numpy as np
import pytest

from fresing_render.core import rail_beside_shapes as BS
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_wire as W
from fresing_render.core import rail_wire_parts as WP
from fresing_render.core import rail_wire_types as WT

NAMES = list(BS.PARTS)


def double(country="NL", long=900.0, end=None, use="main", **kw):
    pts = ((0, 0), (long, 0)) if end is None else ((0, 0), (0.6 * long, 0), end)
    return N.Net(country, (N.Track("t1", pts, use=use, **kw), N.Track("t2", (), beside=("t1", 4.0), use=use, **kw)))


@lru_cache(maxsize=None)
def nets(name):
    if name == "straight":
        n = double()
    elif name == "bend":
        n = double(end=(1000.0, 90.0))
    elif name == "banked":
        n = double("DE", 1400.0, (1700.0, 250.0))
    elif name == "crossover":
        n, *_ = M.crossover(double(), "t1", "t2", 300.0)
    elif name == "branch":
        n, _p, t = M.branch(double(long=1500.0), "t1", 150.0, ((400, -14), (760, -14)), use="side")
        n = n.put(N.Points("b1", "buffer", t))
    elif name == "station":
        n, *_ = M.yard(double(), "t1", 250.0, 4, 180.0, "right", use="side", both=False)
    elif name == "ring":
        n = N.Net("NL", (N.Track("t1", ((0, 0), (900, 0), (900, 900), (0, 900)), use="main", closed=True),))
    elif name == "tram":
        n = N.Net("NL", (N.Track("t1", ((0, 0), (150, 0), (190, 40)), use="tram"), N.Track("t2", (), beside=("t1", 3.0), use="tram")))
    return N.work(n)


ALL = ("straight", "bend", "banked", "crossover", "branch", "station", "ring", "tram")


@lru_cache(maxsize=None)
def line(name, kind=""):
    return W.Overhead(nets(name), W.Wire(kind=kind))


def own(o):
    return [i for i in o.kinds if o.has(i)]


# ---------------------------------------------------------------------------------------------------- what a bow touches

@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("kind", ("", "de_main", "be_main", "tram_ropes"))
def test_a_bow_finds_the_wire_at_every_metre(name, kind):
    o = line(name, kind)
    assert own(o) and set(own(o)) == set(o.kinds)
    for i in own(o):
        k = WT.LINES[o.kinds[i]]
        m = np.arange(0.0, o.w.tracks[i].length + 1e-6, 0.25)
        off, h = o.at(i, m)
        assert np.isfinite(off).all() and np.isfinite(h).all(), i
        assert np.abs(off).max() < W.BOW_MOST, i                      # on the bow's flat part
        assert k.height - 0.25 < h.min() and h.max() < k.height + 0.12, i
        assert np.abs(np.diff(h)).max() < (0.02 if k.bearer else 0.03), i                     # no step the bow would jump at: 8 cm in a metre


def test_the_wire_goes_left_and_right_in_turn():
    o = line("straight")
    off, _h = o.at("t1", np.arange(60.0, 840.0, 1.0))
    z = WT.LINES["nl_portal"].zig
    assert off.max() == pytest.approx(z, abs=0.03) and off.min() == pytest.approx(-z, abs=0.03)
    holds = [h.off for f in o.frames for h in f.holds if h.path == o.of["t1"][0].i]
    turns = [a * b < 0 for a, b in zip(holds, holds[1:])]
    assert sum(turns) >= len(turns) - 1


@pytest.mark.parametrize("name", ("straight", "bend", "banked", "station", "ring"))
def test_the_wire_drawn_is_the_wire_asked_for(name):
    """The copper that is drawn passes every point ``at`` tells a train – else a bow would hover beside it."""
    o = line(name)
    l = WP.overhead(o)[1].arrays()
    first = np.concatenate([[0], np.cumsum(l["n"])[:-1]])
    a, b = [], []
    for f, n in zip(first, l["n"]):
        if l["mat"][f] == BS.MAT["copper"]:
            a.append(l["at"][f:f + n - 1])
            b.append(l["at"][f + 1:f + n])
    a, b = np.concatenate(a), np.concatenate(b)
    for i in own(o):
        t = o.w.tracks[i]
        m = np.linspace(1.0, t.length - 1.0, 60)
        off, h = o.at(i, m)
        w = t.at(m)
        for p in w.mid + w.left * off[:, None] + w.up * h[:, None]:
            u = np.clip(((p - a) * (b - a)).sum(1) / np.maximum(((b - a) ** 2).sum(1), 1e-12), 0, 1)
            assert np.linalg.norm(a + u[:, None] * (b - a) - p, axis=1).min() < 0.035, (i, p)


def test_no_wire_and_tracks_that_are_not_there():
    w = nets("straight")
    o = W.Overhead(w, W.Wire(kind="none"))
    assert not o.frames and not o.has("t1") and np.isnan(o.at("t1", [5.0])[0]).all()
    assert np.isnan(o.at("nobody", [5.0])[1]).all() and not o.has("nobody")
    one = W.Overhead(w, W.Wire(tracks=(("t2", "none"),)))
    assert one.has("t1") and not one.has("t2")


def test_the_wire_comes_down_under_a_bridge():
    o = W.Overhead(nets("straight"), W.Wire(low=(("t1", 400.0, 430.0, 4.95),)))
    h = o.at("t1", [100.0, 415.0, 800.0])[1]
    assert h[1] < 5.05 and min(h[0], h[2]) > 5.3
    all_ = o.at("t1", np.arange(0, 900, 1.0))[1]
    assert np.isfinite(all_).all() and np.abs(np.diff(all_)).max() < 0.03


# ---------------------------------------------------------------------------------------------------- posts

@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("kind", ("", "de_main", "tram_arm"))
def test_no_post_stands_in_the_way_of_a_train(name, kind):
    o = line(name, kind)
    mids = np.concatenate([t.at(np.arange(0.0, t.length, 0.5)).mid for i, t in o.w.tracks.items() if "/" not in i])[:, :2]
    room = 1.45 if name == "tram" or kind == "tram_arm" else 2.2
    n = 0
    for f in o.frames:
        for j in range(len(f.posts)):
            n += 1
            assert np.linalg.norm(mids - o.post_at(f, j)[:2], axis=1).min() > room, (f.track, f.auto, f.posts)
    assert n > 5


@pytest.mark.parametrize("name", ("straight", "bend", "station", "branch"))
def test_posts_are_no_further_apart_than_the_kind_allows(name):
    o = line(name)
    for p in o.paths:
        if p.line and len(p.sup) > 1:
            s = np.array([q[0] for q in p.sup])
            assert np.diff(s).max() <= p.line.span * 1.02 and np.diff(s).min() > 3.0


def test_a_bend_brings_the_posts_closer():
    far = np.diff([q[0] for q in line("straight").of["t1"][0].sup]).max()
    near = np.diff([q[0] for q in line("tram", "nl_portal").of["t1"][0].sup]).min()
    assert near < 0.6 * far


def test_a_post_moved_taken_away_and_one_more():
    w = nets("straight")
    o = line("straight")
    f = o.frames[5]
    n = len(o.frames)
    m = W.Overhead(w, W.Wire(moved=((f.track, f.auto, f.auto + 8.0),)))
    assert len(m.frames) == n and any(abs(g.s - (f.s + 8.0)) < 0.02 and g.auto == pytest.approx(f.auto, abs=0.06) for g in m.frames)
    gone = W.Overhead(w, W.Wire(gone=((f.track, f.auto),)))
    assert len(gone.frames) == n - 1 and np.isfinite(gone.at("t1", np.arange(0, 900, 1.0))[0]).all()
    more = W.Overhead(w, W.Wire(own=((f.track, f.auto + 20.0),)))
    assert len(more.frames) == n + 1
    # what the posts are called does not change with the others: a second choice still finds its post
    names = {(g.track, round(g.auto, 1)) for g in o.frames}
    assert {(g.track, round(g.auto, 1)) for g in gone.frames} == names - {(f.track, round(f.auto, 1))}


def test_real_posts_stand_where_they_are():
    real = (12.0, 61.0, 118.0, 180.0, 233.0, 290.0)
    o = W.Overhead(nets("straight"), W.Wire(given=(("t1", real),)))
    s = [q[0] for q in o.of["t1"][0].sup]
    assert all(min(abs(a - r) for a in s) < 0.1 for r in real)


def test_choices_as_text_and_back():
    v = W.Wire(kind="de_main", tracks=(("t2", "none"),), gone=(("t1", 40.0),), moved=(("t1", 100.0, 108.0),), own=(("t1", 7.0),),
               given=(("t2", (1.0, 60.0)),), sides=(("t1", -1.0),), low=(("t1", 40.0, 60.0, 4.95),), age="WORN", colour="green")
    d = json.loads(json.dumps(W.to_dict(v)))
    assert W.from_dict(d) == v and W.from_dict({**d, "of a newer app": 3}) == v
    assert W.to_dict(W.Wire()) == {}
    for bad in (dict(kind="maglev"), dict(tracks=(("t1", "maglev"),)), dict(age="OLD"), dict(colour="pink"), dict(gone=(("t1", float("nan")),))):
        with pytest.raises(W.RailError):
            W.Wire(**bad)


def test_choices_for_tracks_that_are_gone_do_no_harm():
    v = W.Wire(tracks=(("x", "de_main"),), gone=(("x", 1.0),), moved=(("x", 1.0, 2.0), ("t1", 1.0, 9999.0)), own=(("x", 1.0), ("t1", -50.0)),
               given=(("x", (1.0,)),), sides=(("x", 1.0),), low=(("x", 1.0, 2.0, 5.0),))
    o = W.Overhead(nets("straight"), v)
    assert np.isfinite(o.at("t1", np.arange(0, 900, 5.0))[0]).all()


# ---------------------------------------------------------------------------------------------------- which kind where

def test_the_usual_kind():
    w = N.work(N.Net("NL", (N.Track("a", ((0, 0), (300, 0)), use="main"), N.Track("b", ((0, 20), (300, 20)), use="yard"),
                            N.Track("c", ((0, 40), (300, 40)), use="metro"), N.Track("d", ((0, 60), (300, 60)), use="tram"))))
    assert W.Overhead(w).kinds == {"a": "nl_portal", "b": "none", "c": "third_covered", "d": "tram_arm"}
    assert W.Overhead(w, W.Wire(kind="de_main")).kinds == {"a": "de_main", "b": "none", "c": "de_main", "d": "de_main"}
    assert W.Overhead(w, W.Wire(tracks=(("b", "nl_portal"),))).has("b")
    us = N.work(N.Net("US", (N.Track("a", ((0, 0), (300, 0)), use="main"),)))
    assert W.Overhead(us).kinds["a"] == "none" and W.Overhead(us, W.Wire(kind="us_main")).has("a")
    for k in WT.KINDS.values():
        assert k.words and k.about.endswith(".") and len(k.about) < 130
    for c in ("NL", "DE", "BE", "FR", "GB", "US", ""):
        for u in N.RT.USES:
            assert WT.usual(c, u) in (*WT.KINDS, WT.NONE)


@pytest.mark.parametrize("kind", list(WT.LINES))
def test_every_kind_can_be_drawn(kind):
    o = line("station", kind)
    parts, wires = WP.overhead(o)
    a, b = parts.arrays(), wires.arrays()
    assert len(a["kind"]) > 200 and len(b["at"]) > 500
    for k in ("at", "quat", "size"):
        assert np.isfinite(a[k]).all()
    assert np.isfinite(b["at"]).all() and (b["r"] > 0.001).all() and int(b["n"].sum()) == len(b["at"])
    assert np.allclose(np.linalg.norm(a["quat"], axis=1), 1.0) and (np.abs(a["size"]) > 1e-4).all()
    assert np.linalg.norm(np.diff(b["at"], axis=0), axis=1)[np.setdiff1d(np.arange(len(b["at"]) - 1), np.cumsum(b["n"]) - 1)].max() < 75.0


def test_posts_reach_the_ground():
    o = line("straight")
    a = WP.overhead(o, lambda x, y: -2.0 - 0.001 * x)[0].arrays()
    feet = np.array([NAMES[k] in ("foot_h", "foot_lattice", "foot_round") for k in a["kind"]])
    at = a["at"][feet]
    over = at[:, 2] + 2.0 + 0.001 * at[:, 0]                           # the foot's block goes on 1.1 m under its place
    assert len(at) >= len(o.frames) and (over > 0.0).all() and (over < 0.2).all()


# ---------------------------------------------------------------------------------------------------- third rail

@pytest.mark.parametrize("kind", ("third_open", "third_covered"))
@pytest.mark.parametrize("name", ("straight", "bend", "station", "ring"))
def test_a_third_rail_keeps_clear_of_other_tracks(name, kind):
    o = W.Overhead(nets(name), W.Wire(kind=kind))
    assert not o.frames and o.third
    a = WP.third(o).arrays()
    rail = np.array([NAMES[k] in ("third_rail", "third_hood") for k in a["kind"]])
    at, long = a["at"][rail], a["size"][rail, 0]
    assert long.sum() > 0.6 * sum(o.w.tracks[i].length for i in o.third)
    R = 0.5 * 1.435 + 0.3
    for t in (t for i, t in o.w.tracks.items() if "/" not in i):
        mids = t.at(np.arange(0.0, t.length, 0.5)).mid[:, :2]
        near = np.array([np.linalg.norm(mids - p[:2], axis=1).min() for p in at])
        assert near.min() > R                                          # never between or on another track's rails


def test_a_third_rail_stands_on_the_sleepers():
    o = W.Overhead(nets("straight"), W.Wire(kind="third_open"))
    a = WP.third(o).arrays()
    foot = np.array([NAMES[k] == "third_foot" for k in a["kind"]])
    on = o.w.own_sleepers("t1")
    near = np.abs(a["at"][foot][:, 1]) < 2.0
    assert near.sum() > 100 and np.abs(a["at"][foot][near][:, 0][:, None] - on[None]).min(1).max() < 0.02


# ---------------------------------------------------------------------------------------------------- shapes, odd nets

@pytest.mark.parametrize("name", NAMES)
def test_a_part_is_whole(name):
    for level in BS.LEVELS:
        a = BS.shape(name, level).arrays()
        V = np.asarray(a["co"]).reshape(-1, 3)
        assert len(V) and np.isfinite(V).all() and np.abs(V).max() < 12.0
    assert len(BS.shape(name, "far").arrays()["co"]) <= len(BS.shape(name, "close").arrays()["co"])


@pytest.mark.parametrize("points", (((0, 0), (4, 0)), ((0, 0), (30, 0)), ((0, 0), (61, 0))))
def test_short_tracks(points):
    w = N.work(N.Net("NL", (N.Track("a", points, use="main"),)))
    for k in ("nl_portal", "de_main", "tram_arm", "third_open", "third_covered"):
        o = W.Overhead(w, W.Wire(kind=k))
        WP.third(o, WP.overhead(o)[0]).arrays()
        if o.has("a"):
            assert np.isfinite(o.at("a", np.linspace(0, w.tracks["a"].length, 9))[0]).all()


@pytest.mark.parametrize("seed", range(40))
def test_nets_by_chance(seed):
    """Parallel tracks, a bend, crossovers and a yard anywhere: a wire at every metre, posts clear of the tracks, no two in one place."""
    r = np.random.default_rng(seed)
    long, use = float(r.uniform(600, 1500)), str(r.choice(["main", "side"]))
    many, y = int(r.integers(1, 4)), float(r.uniform(-1, 1)) * 0.3 * float(r.random() < 0.6)
    rows = [N.Track("t1", ((0, 0), (0.6 * long, 0), (1.2 * long, y * long)) if y else ((0, 0), (1.2 * long, 0)), use=use)]
    rows += [N.Track(f"t{j + 1}", (), beside=("t1", 4.0 * j + (2.0 if j > 1 else 0.0)), use=use) for j in range(1, many)]
    net = N.Net(str(r.choice(["NL", "DE", "BE", "GB"])), tuple(rows))
    try:
        if many > 1:
            net, *_ = M.crossover(net, "t1", "t2", float(r.uniform(60, 0.5 * long)), int(r.choice([-1, 1])))
        net, *_ = M.yard(net, "t1", float(r.uniform(60, 0.4 * long)), int(r.integers(1, 6)), float(r.uniform(80, 300)), "right", use=use)
    except N.RailError:                                               # no room for it there: what fitted
        pass
    w = N.work(net)
    o = W.Overhead(w, W.Wire(kind=str(r.choice(["", "de_main", "be_main", "nl_old", "tram_ropes"]))))
    a = WP.overhead(o)[0].arrays()
    assert np.isfinite(a["at"]).all()
    said = {(p.kind, p.track) for p in o.problems}
    for i in o.kinds:
        off, h = o.at(i, np.arange(0.0, w.tracks[i].length, 0.5))
        assert np.isfinite(off).all() and (np.abs(off).max() < W.BOW_MOST + 0.02 or ("wire", i) in said), i
    mids = np.concatenate([t.at(np.arange(0.0, t.length, 0.5)).mid for i, t in w.tracks.items() if "/" not in i])[:, :2]
    P = np.array([o.post_at(f, j)[:2] for f in o.frames for j in range(len(f.posts)) if j not in f.same])
    tight = np.array([np.linalg.norm(mids - p, axis=1).min() for p in P]) < 2.15
    assert not tight.any() or any(k == "post" for k, _t in said)
    D = np.linalg.norm(P[:, None] - P[None], axis=2) + 99.0 * np.eye(len(P))
    assert D.min() > 0.7


def test_an_empty_net():
    o = W.Overhead(N.work(N.Net("NL", ())))
    assert not o.frames and len(WP.overhead(o)[0].arrays()["kind"]) == 0 and len(WP.third(o).arrays()["kind"]) == 0


def test_the_big_net():
    """0904a's net of 40 km with its turnouts: in seconds, every wired metre with a wire."""
    from pathlib import Path
    w = N.work(N.from_text((Path(__file__).parent / "data" / "rail_big.txt").read_text()))
    o = W.Overhead(w)
    parts, wires = WP.overhead(o)
    assert o.frames and len(parts.kind) > 10 * len(o.frames)
    bad = 0
    for i in own(o):
        bad += int((~np.isfinite(o.at(i, np.arange(0.5, w.tracks[i].length, 2.0))[0])).sum())
    assert bad == 0
