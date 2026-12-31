"""Task 0629f: more shapes of interchange, sizes and heights from rules, put on two roads that cross, what fits at a place.
Every number is read back from the layout, the ground or the mesh."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fresing_render.core import interchange_rules as Q  # noqa: E402
from fresing_render.core import road_decks as D  # noqa: E402
from fresing_render.core import road_interchange as I  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

SPLIT_FROM = "test_road_interchange"
NEW = [k for k in I.SHAPES if k not in ("diamond", "trumpet", "cloverleaf")]


def faults(iv) -> list:
    """What is wrong in numbers: too steep, too little height between two roads, a pier on a road."""
    iv.check()
    lay, out = iv.layout(), []
    for s in lay.mains + lay.slips:
        g = float(np.abs(np.diff(s.h) / np.diff(s.s)).max())
        if g > I.GRADE_MAX + 5e-4:
            out.append((s.name, f"{100 * g:.1f} %"))
    for s in lay.strips:
        q = np.arange(s.span[0] + 0.5, s.span[1], 2.0)
        for f in (-0.98, 0.0, 0.98):
            P = s.place(q, f * np.where(f >= 0, s.of("left", q), s.of("right", q)))
            for r in lay.strips:
                if r is s:
                    continue
                n, sc, o, a = r.locate(P[:, 0], P[:, 1], r.wide)
                gap = np.abs(r.of("h", sc) - s.of("h", q[n]))[(np.abs(o) < r.edge(sc, o) - 0.1) & (a <= 1e-6)]
                bad = (gap >= 0.02) & (gap < lay.free + 1.2)
                if bad.any():
                    out.append((s.name, r.name, round(float(gap[bad].min()), 2)))
    for s in lay.mains + lay.slips:
        for at, C, _foot, _way in s.piers or ():
            for r in lay.mains + lay.slips:
                if r is s:
                    continue
                n, sc, o, a = r.locate(C[:, 0], C[:, 1], r.wide + 1.0)
                on = (np.abs(o) < r.edge(sc, o) + 0.5) & (a <= 0) & (r.of("h", sc) < s.of("h", at) - 1.0)
                if r.kind == "dual":
                    on &= np.abs(o) > 0.5 * D.RES - 0.45
                if on.any():
                    out.append((f"a pier of {s.name} on {r.name}", round(at)))
    return out


@pytest.mark.parametrize("form", I.SHAPES)
def test_every_shape_keeps_the_rules(form):
    """Wide motorways, the lower road in a cutting, half and half, the motorway on top, traffic on the left, a waterway below."""
    for k in ({}, {"lanes": 3, "lanes2": 4, "width2": 9.0}, {"level": "down"}, {"level": "half", "drive": "left", "speed": 120},
              {"top": "motorway"}, {"below": "water", "speed": 80}):
        assert not faults(I.Interchange(form=form, **k)), (form, k)


@pytest.mark.parametrize("form", I.SHAPES)
def test_at_an_angle_it_is_made_or_refused_in_words(form):
    made = 0
    for angle in (30.0, 60.0, 75.0, 105.0, 140.0):
        iv = I.Interchange(form=form, angle=angle, drive="left" if angle == 75.0 else "right")
        try:
            iv.check()
            iv.layout()
        except T.TerrainError as why:
            assert len(str(why)) > 30
            continue
        assert not faults(iv), (form, angle)
        made += 1
    assert made >= 2


def test_the_rules_in_numbers():
    """One size does not fit all: faster means wider bends, a country's height and a longer span mean a higher bridge."""
    assert Q.radius(85) > Q.radius(70) > Q.radius(60) >= 100
    assert Q.between(13.1, Q.clear("")) == (6.9, 1.2)                      # (what 0629e drew)
    assert Q.clear("GB") == 5.3 and Q.clear("DE") == 4.7 and Q.clear("", "water") == 9.1 and Q.clear("GB", "rail") == 7.4
    assert Q.between(20.0, 9.1, 0.7)[1] > 1.8
    size = {v: max(np.ptp(I.Interchange(form="stack", speed=v).layout().box[::2]), 0) for v in I.SPEEDS}
    assert size[80] < size[100] < size[120]
    up = {c: I.Interchange(form="diamond", country=c, drive=I.L.COUNTRIES[c].drive).rise for c in ("GB", "DE", "NL")}
    assert up["DE"] < up["GB"] < up["NL"]
    lay = I.Interchange(form="diamond", up=8.0).layout()
    assert abs(lay.up - 8.0) < 0.02


def test_smaller_than_the_rules_says_so():
    t = site()
    iv = I.add(t, "cloverleaf", (0, 0), speed=80)
    assert not [w for w in I.problems(t, iv) if "bend" in w]
    big = iv.layout().box
    I.move(t, iv.id, size=0.8)
    assert np.ptp(iv.layout().box[::2]) < np.ptp(big[::2]) - 50.0
    assert any("60 m" in w and "75 m" in w for w in I.problems(t, iv))
    I.move(t, iv.id, size=1.2)
    assert np.ptp(iv.layout().box[::2]) > np.ptp(big[::2]) + 50.0
    assert not [w for w in I.problems(t, iv) if "bend" in w]
    I.move(t, iv.id, size=1.0, up=6.0)
    assert any("free under its bridges" in w for w in I.problems(t, iv))


@pytest.mark.parametrize("form", I.SHAPES)
def test_paint_signs_and_lights(form):
    """Arrows and nose bars face up and lie just over a road; signs only with a country; the lights and the car park's lamps."""
    from fresing_render.core import road_look as L
    parts = {}
    for c in ("", "DE", "GB"):
        iv = I.Interchange(form=form, country=c, drive="left" if c == "GB" else "right")
        lay = iv.layout()
        m, _b = iv.meshes()
        white = m["co"][m["tris"][m["tri_mat"] == D.MAT_WHITE]]
        n = np.cross(white[:, 1] - white[:, 0], white[:, 2] - white[:, 0])[:, 2]
        assert len(white) >= 40 and (n > 0).all()
        mid = white.mean(1)
        over = np.full(len(mid), np.inf)
        for s in lay.strips:
            i, sc, o, a = s.locate(mid[:, 0], mid[:, 1], s.wide + 1.0)
            on = (np.abs(o) < s.edge(sc, o) + 0.01) & (a <= 1e-6)
            over[i[on]] = np.minimum(over[i[on]], np.abs(mid[i[on], 2] - s.of("h", sc[on]) - iv.plane(*mid[i[on], :2].T)))
        inside = np.isfinite(over)
        assert inside.sum() >= 40 and over[inside].max() < 0.06, over[inside].max()
        parts[c] = int((m["tri_mat"] == L.MAT_PAINT).sum())
    assert parts["DE"] > parts[""]


# ---- on a terrain ---------------------------------------------------------------------------------------------------

def site(w=2208, d=2208, step=2.0):
    return T.Terrain.new(w, d, step)


def two(t, angle=90.0, big=True, over="A2", reach=1080.0):
    a = math.radians(angle)
    x, y = reach * math.cos(a), reach * math.sin(a)
    roads = [R.new("motorway", [(-1080, 0), (1080, 0)], id="A1"),
             R.new("motorway" if big else "road", [(-x, -y), (x, y)], id="A2")]
    low, high = roads if over == "A2" else roads[::-1]
    R.add(t, low, cross=True)
    high.over = (low.id,)
    R.add(t, high, cross=True)
    return t


@pytest.mark.parametrize("form,angle,big", (("cloverleaf", 80.0, True), ("turbine", 100.0, True), ("diamond", 70.0, False),
                                            ("half_across", 105.0, False)))
def test_put_on_two_roads_that_cross(form, angle, big):
    """It takes their angle, width and which one is on top; both go on from its four ends; taken off, both are as they were."""
    t = two(site(), angle, big)
    was = {r.id: r.line().length for r in R.roads(t)}
    iv = I.add(t, form, (20.0, 15.0), speed=80)
    assert math.dist(iv.at, (0, 0)) < 0.2 and abs(iv.angle - angle) < 0.1 and iv.top == "second"
    assert {iv.road, iv.road2} == {"A1", "A2"} and (big or iv.width2 == 6.0 or iv.width2 == t.stamp("A2").width)
    ends = sorted(p.name for r in R.roads(t) for k in (0, 1) if r.joins[k] == iv.id for p in [iv.ports()[int(r.dirs[k][2])]])
    assert ends == ["east", "north", "south", "west"]
    for r in R.roads(t):
        assert not r.over
        for k in (0, 1):
            if r.joins[k] == iv.id:
                p = iv.ports()[int(r.dirs[k][2])]
                assert math.dist(r.points[0 if k == 0 else -1], p.at) < 1e-6
                assert abs(float(r.z_centre(np.array([0.0 if k == 0 else r.line().length]))[0]) - iv.port_z(p)) < 0.02
    I.remove(t, iv.id)
    assert {r.id: round(r.line().length) for r in R.roads(t)} == {k: round(v) for k, v in was.items()}
    assert t.stamp("A2").over == ("A1",) and len(t.stamp("A2").decks) == 1


def test_the_motorway_on_top_stays_on_top():
    t = two(site(), 90.0, False, over="A1")
    iv = I.add(t, "round", (0, 0), speed=80)
    lay = iv.layout()
    assert iv.top == "motorway" and lay.level[0] > lay.level[1] + 6.0
    I.remove(t, iv.id)
    assert t.stamp("A1").over == ("A2",)


def test_what_fits_here():
    """Two motorways: only the shapes for two; smallest first; what does not fit says why."""
    t = two(site())
    got = I.fits(t, (0, 0), speed=80)
    assert {d["form"] for d in got} == {"cloverleaf", "flyovers", "turbine", "stack"}
    ok = [d for d in got if d["why"] is None]
    assert [d["long"] * d["wide"] for d in ok] == sorted(d["long"] * d["wide"] for d in ok) and ok[0]["form"] == "cloverleaf"
    assert all(d["bridge"] > 50 and d["height"] > 6 for d in ok)
    for d in got:
        assert d["why"] is None or len(d["why"]) > 30
    with pytest.raises(T.TerrainError, match="two motorways take one of"):
        I.add(t, "diamond", (0, 0), speed=80)
    free = I.fits(site(), (0, 0), speed=80)
    assert len(free) == len(I.SHAPES) and free[0]["form"] == "service" and all(d["why"] is None for d in free)


def test_lanes_go_through():
    """A motorway gets three lanes each way on both sides of the interchange, and the interchange with it."""
    t = site()
    R.add(t, R.new("motorway", [(-1080, 0), (1080, 0)], id="A1"), cross=True)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    I.lanes(t, "A1", 3)
    assert iv.lanes == 3 and {(r.lanes, r.width) for r in R.roads(t)} == {(6, D.motorway_width(3))}
    p = [q for q in iv.ports() if q.motorway][0]
    s = next(s for s in iv.layout().mains if s.kind == "dual")
    assert abs(2 * float(s.of("left", 1.0)) - D.motorway_width(3)) < 1e-6 and p
    I.move(t, iv.id, lanes=2)
    assert {(r.lanes, r.width) for r in R.roads(t)} == {(4, D.motorway_width(2))}


def test_the_ground_says_which_road_leaves_it():
    """On flat ground the upper road goes up; where the ground dips under the crossing the motorway goes down into it and the
    other road stays on the ground; the user's own choice stays."""
    t = site()
    iv = I.add(t, "diamond", (0, 0), speed=80)
    assert iv.lift == 1.0
    I.remove(t, iv.id)
    t = site()
    X, Y = np.meshgrid(*(t.rect[k] + t.step * np.arange(n) for k, n in ((0, t.h.shape[1]), (1, t.h.shape[0]))))
    t.base[:] = -7.0 * np.exp(-(np.hypot(X, Y) / 160.0) ** 4)
    t.refresh_all()
    iv = I.add(t, "diamond", (0, 0), speed=80)
    lay = iv.layout()
    assert iv.lift == 0.0 and lay.level[0] < -6.0 and abs(lay.level[1]) < 0.1 and abs(iv.plane(0.0, 300.0)) < 2.0
    I.move(t, iv.id, level="up")
    assert iv.lift == 1.0


def test_every_change_after_another():
    """Shape after shape on the same place, other choices in between; the ground stays finite and refused changes change nothing."""
    t = site(2752, 2752, 2.0)
    R.add(t, R.new("motorway", [(-1330, 0), (1330, 0)], id="A1"), cross=True)
    iv = I.add(t, "diamond", (0, 0), speed=80)
    for n, form in enumerate(I.SHAPES):
        h, was = t.h.copy(), R.state(t)
        try:
            I.move(t, iv.id, form=form, angle=(90.0, 75.0, 100.0)[n % 3], level=("auto", "half", "down")[n % 3])
        except T.TerrainError:
            assert np.array_equal(t.h, h) and R.state(t) == was
            continue
        assert np.isfinite(t.h).all() and iv.form == form
    I.remove(t, iv.id)
    assert [r.id for r in R.roads(t)] == ["A1"] and abs(t.stamp("A1").line().length - 2660.0) < 2.0


# ---- a truck through every slip road ------------------------------------------------------------------------------------

def truck_through(iv) -> list:
    """The app's own tractor with its semi-trailer (16.5 m) driven through every slip road, as Drive along a path does it: (slip road, m,
    least room between a tyre and the pavement's edge, did it fold). It comes off the motorway's lane and goes on to it."""
    from fresing_render.core import drive as DR, drive_models as M, drive_plan as P, drive_trailer as TR
    lay, out = iv.layout(), []
    iv.meshes()                                                     # (the roundabouts stand)
    m, q = M.make("truck", "Tractor unit"), [TR.TRAILERS["Semi-trailer"]]
    rings = [(j._try(), np.array(j._try().C[:2])) for j in getattr(lay, "js", ())]
    for s in lay.slips:
        st = np.linspace(s.span[0], s.span[1], max(8, int((s.span[1] - s.span[0]) / 10.0)))
        for g, c in rings:
            st = st[np.hypot(*(s.place(st, 0 * st) - c).T) > g.core + 1.0]
        r = s.of("right", st)
        way = s.place(st, np.maximum(0.0, 2.4 - r))                  # (where it begins or ends as a point: in the lane beside it)
        lead = 0.0
        if r[0] < 0.0 and any(z.kind == "ring" for z in lay.strips):  # (off a roundabout as wide as the motorway: it comes round it)
            R0, a0 = np.hypot(*way[0]), math.atan2(way[0, 1], way[0, 0])
            a = a0 - lay.hand * np.arange(50.0, 5.0, -5.0) / R0
            way, lead = np.r_[R0 * np.c_[np.cos(a), np.sin(a)], way], 50.0
        track = P.plan(DR.Drive("truck", "Tractor unit", pieces=[DR.Piece(points=way)]), m, fps=4.0)
        b = TR.behind(m, track, q)
        W = []
        for unit, t in [(m, track), *zip(b.units, b.tracks)]:
            c, n = np.cos(t.heading), np.sin(t.heading)
            for a in unit.chassis.axles:
                for y in (0.5 * a.track + 0.2, -0.5 * a.track - 0.2):
                    W.append(np.c_[t.x + c * a.x - n * y, t.y + n * a.x + c * y])
        when = np.tile(track.s, len(W))
        W = np.concatenate(W)
        go = ((W - way[0]) @ (way[1] - way[0]) > 0.0) & (lead == 0.0) | (when > max(40.0, lead))  # (not where it stood before the slip road began)
        W, when = W[go], when[go]
        far = np.hypot(W[:, 0, None] - way[None, :, 0], W[:, 1, None] - way[None, :, 1])
        far = far[:, len(way) - len(st):]
        far[np.abs(when[:, None] - lead - (st - st[0])[None]) > 60.0] = 1e9  # (a loop passes under itself)
        h = s.of("h", st)[far.argmin(1)]
        room = np.full(len(W), -9.0)
        for z in lay.strips:
            n, sc, o, a = z.locate(W[:, 0], W[:, 1], z.wide + 0.02)
            ok = (a <= 0.01) & (np.abs(z.of("h", sc) - h[n]) < 0.4)
            free = z.edge(sc, o) - np.abs(o)
            np.maximum.at(room, n[ok], np.where(z.beside(sc, o) & (free > -0.02), 9.0, free)[ok])
        for g, c in rings:
            room[np.hypot(*(W - c).T) < g.core + 1.0] = 9.0
            room[g.cover(W[:, 0], W[:, 1], 0.2)] = 9.0
        out.append((s.name, round(track.s[-1]), round(float(room.min()), 2), bool(b.folds)))
    return out


@pytest.mark.parametrize("form", I.SHAPES)
def test_a_truck_drives_through_every_slip_road(form):
    """Every tyre stays on the pavement, at least 30 cm from its edge, and nothing jams."""
    for k in ({}, {"drive": "left", "speed": 80, "angle": 75.0}):
        for name, _long, room, folds in truck_through(I.Interchange(form=form, **k)):
            assert room >= 0.3 and not folds, (form, name, room, folds)


@pytest.mark.parametrize("form", list(I.SHAPES))
def test_no_ditch_in_a_bank(form):
    """No narrow trench or wall of ground: a point is never 2.5 m under (or over) what lies 4 m from it on both sides, away
    from the roads (a bank beside a bridge's end took the height of a road 20 m off)."""
    iv = I.Interchange(form=form, speed=80)
    b = iv.layout().box
    x, y = np.arange(b[0], b[2], 2.0), np.arange(b[1], b[3], 2.0)
    X, Y = np.meshgrid(x, y)
    H = iv.shape(X, Y, np.zeros(X.shape))
    far = iv.layout().field(X.ravel(), Y.ravel(), 8.0)[0].reshape(X.shape) > D.VERGE + 0.5
    for A, F in ((H, far), (H.T, far.T)):
        mid, lo, hi = A[2:-2], np.minimum(A[4:], A[:-4]), np.maximum(A[4:], A[:-4])
        bad = F[2:-2] & ((mid < lo - 2.5) | (mid > hi + 2.5))
        assert bad.sum() == 0, (int(bad.sum()), np.argwhere(bad)[:3])
