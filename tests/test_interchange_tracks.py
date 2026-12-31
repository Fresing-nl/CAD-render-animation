"""Task 0629f, after the reading 1011d: piers keep clear of railway tracks, the height over one is measured from its rails to the
concrete as drawn, and a slip road has asphalt beside its lines on both sides as each country's rule asks. All read from the mesh."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fresing_render.core import interchange_rules as Q  # noqa: E402
from fresing_render.core import interchange_tracks as TR  # noqa: E402
from fresing_render.core import rail_bed as RB  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import road_decks as D  # noqa: E402
from fresing_render.core import road_interchange as I  # noqa: E402
from fresing_render.core import road_look as L  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from test_road_interchange_shapes_tester import Faces, triangles  # noqa: E402

SPLIT_FROM = "test_road_interchange"


def ground(form, step=2.0):
    b = I.Interchange(form=form, speed=80, country="GB", drive="left").layout().box
    half = [2.4 * max(abs(b[k]), abs(b[k + 2])) + 300.0 for k in (0, 1)]
    t = T.Terrain.new(*half, step=step)
    t.base[:] = 1.0
    t.h[:] = 1.0
    return t


def track(t, points, z, name="Works line"):
    net = N.Net("GB", (N.Track("t1", points, use="side", name=name, heights=((0.0, z),), follow=False),))
    return RB.put(t, net)


def stone(t, iv):
    """The bridges' concrete as triangles."""
    P, mat = triangles(iv.meshes(t)[1])
    return P[mat == D.MAT_CONCRETE]


def through(P, a, b, zlo, zhi, half):
    """Is there concrete in the box round the straight line a-b, ``half`` m to both sides, from zlo to zhi? (vertices and edges)"""
    a, b = np.array(a, float), np.array(b, float)
    e = (b - a) / np.hypot(*(b - a))
    f = np.linspace(0.0, 1.0, 41)[:, None, None]
    X = np.concatenate([(P[:, i] + f * (P[:, j] - P[:, i])[None]).reshape(-1, 3) for i, j in ((0, 1), (1, 2), (2, 0))])
    o = np.abs((X[:, :2] - a) @ np.array([-e[1], e[0]]))
    return bool(((o < half) & (X[:, 2] > zlo) & (X[:, 2] < zhi)).any())


def test_a_pier_keeps_clear_of_a_track():
    """1011d, finding 1: a column of Left turn 1 stood through both rails and nothing was said."""
    t = ground("stack")
    iv = I.add(t, "stack", (0.0, 0.0), speed=80, country="GB", drive="left", level="up", below="rail")
    at = next((C[0] for s in iv.layout().slips for _s, C, *_ in s.piers or () if s.name == "Left turn 1" and len(C) == 1))
    a, b = (float(at[0]) - 90.0, float(at[1])), (float(at[0]) + 90.0, float(at[1]))
    assert through(stone(t, iv), a, b, 0.7, 6.0, 1.5)                       # without the track: it stands there
    track(t, (a, b), 0.60)
    P = stone(t, iv)
    assert not through(P, a, b, 0.7, 6.0, Q.TRACK_ROOM - 0.1)
    assert len(P) > 100
    spans = TR.piers(t, iv)[1]
    assert max(spans.values()) < 75.0
    lay = iv.layout()                                                        # a span longer than its deck carries is said, no other
    long = {n for (n, a), v in spans.items() for s in lay.slips + lay.mains
            if s.name == n and v > max(Q.span_of(s.depth), 32.0, lay.spans[n, a]) + 1.0}
    words = [w for w in I.problems(t, iv) if "No pier finds room" in w]
    assert len(words) == len(long) and all(any(f"'{n}'" in w for w in words) for n in long)


def test_where_no_pier_finds_room_it_is_said():
    t = ground("stack")
    iv = I.add(t, "stack", (0.0, 0.0), speed=80, country="GB", drive="left", level="up", below="rail")
    s = next(q for q in iv.layout().slips if q.name == "Left turn 1")
    m = s.piers[len(s.piers) // 2][0]
    P = s.place(np.linspace(m - 90.0, m + 90.0, 7), 0.0)                     # a track that runs along right under the bridge
    track(t, tuple(map(tuple, P.tolist())), 0.60)
    words = I.problems(t, iv)
    assert any("No pier finds room" in w and "'Works line'" in w and "'Left turn 1'" in w for w in words), words


def low_over(P, x, y, z):
    """The lowest concrete over a place (rays straight up)."""
    p, h = Faces(P).at(np.array([[x, y, 0.0]]))
    return float(min(v for v in h if v > z + 0.3))


@pytest.mark.parametrize("country", ["", "GB"])
@pytest.mark.parametrize("z", [0.60, 1.0 + Q.RAIL_UP["rail"]])
def test_a_railway_below_has_its_height_from_the_rails(country, z):
    """1011d, finding 2: 7.4 m were promised, 7.0 m were there. The track lies where a drawn one lies: up to 0.75 m over the ground."""
    t = ground("diamond")
    iv = I.add(t, "diamond", (0.0, 0.0), speed=80, country=country, drive="left" if country else "right", below="rail", level="up")
    track(t, ((-250.0, 18.0), (250.0, 18.0)), z)
    P = stone(t, iv)
    free = min(low_over(P, x, 18.0 + s * 0.7524, z) - z for x in (-2.0, 0.1, 2.0) for s in (-1, 1))
    assert free >= Q.clear(country, "rail") - 0.02
    assert not [w for w in I.problems(t, iv) if "overhead" in w]


def test_too_little_height_over_a_track_is_said_as_measured():
    t = ground("diamond")
    iv = I.add(t, "diamond", (0.0, 0.0), speed=80, country="GB", drive="left", level="up")        # room for lorries only
    track(t, ((-250.0, 18.0), (250.0, 18.0)), 1.6)
    P = stone(t, iv)
    free = min(low_over(P, x, 18.0 + s * 0.75, 1.6) - 1.6 for x in np.arange(-3.5, 3.6, 0.5) for s in (-1, 1))
    (got,) = TR.problems(t, iv)
    assert got[0] == "t1" and got[4] == pytest.approx(free, abs=0.06)
    assert f"Only {got[4]:.1f} m" in got[-1] and "7.4 m" in got[-1] and "Works line" in got[-1] and got[-1] in I.problems(t, iv)
    I.move(t, iv.id, below="rail")
    assert not [w for w in I.problems(t, iv) if "overhead" in w and got[4] > 5.0 and "make Bridge" not in w]


def test_a_track_as_high_as_the_bridge_and_one_through_its_end():
    t = ground("diamond")
    iv = I.add(t, "diamond", (0.0, 0.0), speed=80, country="GB", drive="left", level="up")
    st = track(t, ((-250.0, 18.0), (250.0, 18.0)), 7.5)
    assert any("There is no room for" in w for w in I.problems(t, iv))
    s = next(q for q in iv.layout().mains if q.decks)
    y = float(s.place(np.array([s.decks[0][0]]), 0.0)[0, 1])
    st.net = N.to_text(N.Net("GB", (N.Track("t1", ((-250.0, y), (250.0, y)), use="side", heights=((0.0, 1.6),), follow=False),)))
    assert any("runs into the end of the bridge" in w for w in I.problems(t, iv))


def test_a_track_on_its_own_bridge_far_over_and_none_near_say_nothing():
    t = ground("diamond")
    iv = I.add(t, "diamond", (0.0, 0.0), speed=80, country="GB", drive="left", level="up")
    before = I.problems(t, iv)
    assert TR.piers(t, iv) is None
    track(t, ((-250.0, 18.0), (250.0, 18.0)), 40.0)
    assert I.problems(t, iv) == before


# ---- line, asphalt edge, barrier (the owner's question of 30 December) ---------------------------------------------------

RULE = {"GB": (0.70, 3.30, 0.60, 1.20), "NL": (0.80, 3.45, 0.50, 1.00), "": (0.80, 3.45, 0.50, 1.00), "DE": (0.75, 1.65, 0.50, 0.0),
        "FR": (0.75, 2.00, 0.0, 0.0), "US": (1.22, 2.44, 0.61, 0.0)}   # left, right, barrier from the asphalt, … from the left line


def measured(iv, ends=False):
    """Of every slip road where it runs by itself (``ends``: 35-75 m from the junctions it ends on): [(m asphalt from the traffic's edge of the left line, of the right line, barrier's
    face to the asphalt left, right (nan: none))], read from the drawn faces every 5 mm across."""
    ribbon, bridges = iv.meshes()
    P, mat = triangles(ribbon)
    asphalt, white = (Faces(P[np.isin(mat, k)]) for k in ((R.MAT_ASPHALT, D.MAT_WHITE), (D.MAT_WHITE,)))
    steel = [P[mat == L.MAT_PAINT].reshape(-1, 3)]
    if bridges is not None:
        Q_, m2 = triangles(bridges)
        steel.append(Q_[m2 == L.MAT_PAINT].reshape(-1, 3))
    steel = np.vstack(steel)
    lay, out = iv.layout(), []
    o = np.arange(-8.0, 8.0, 0.005)
    for s in lay.slips:
        if s.kind != "slip":
            continue
        a, b = s.free
        go = [s.span[k] + d for k in (0, 1) if s.on[k] is None for d in ((35.0, 45.0, 60.0, 75.0) if k == 0 else (-35.0, -45.0, -60.0, -75.0))]
        for q in go if ends else np.linspace(a + 45.0, b - 45.0, 5) if b - a > 100.0 else ():
            if not ends and (s.of("left", q) < lay.wl - 1e-3 or s.of("right", q) < lay.wr - 1e-3):
                continue
            X = np.column_stack([s.place(np.full(len(o), q), o), np.zeros(len(o))])
            z0 = float(iv.plane(*X[len(o) // 2, :2])) + float(s.of("h", q))
            on, line = np.zeros(len(o), bool), np.zeros(len(o), bool)
            for f, mark in ((asphalt, on), (white, line)):
                i, h = f.at(X)
                mark[i[np.abs(h - z0) < 0.3]] = True
            k = np.nonzero(on)[0]
            if on[0] or on[-1] or np.diff(k).max() > 1 or o[k[-1]] - o[k[0]] > s.of("left", q) + s.of("right", q) + 0.05:
                continue                                           # (another road lies beside it here)
            left, right = np.nonzero(line & (o > 0))[0], np.nonzero(line & (o < 0))[0]
            c, t, _k = s.line.at(np.array([q]))
            d = steel[(np.abs((steel[:, :2] - c[0]) @ t[0]) < 1.5) & (np.abs(steel[:, 2] - z0) < 1.4)]
            y = (d[:, :2] - c[0]) @ np.array([-t[0, 1], t[0, 0]]) * s.hand
            y = y[np.abs(y) < 9.0]
            out.append((o[k[-1]] - o[left[0]], o[right[-1]] - o[k[0]], (y[y > 0].min() if (y > 0).any() else np.nan) - o[k[-1]],
                        o[k[0]] - (y[y < 0].max() if (y < 0).any() else np.nan)))
    return np.array(out)


@pytest.mark.parametrize("country", list(RULE))
@pytest.mark.parametrize("form", I.SHAPES)
def test_the_asphalt_beside_the_lines_is_as_wide_as_the_rule_asks(form, country):
    iv = I.Interchange(form=form, speed=100, country=country, drive="left" if country == "GB" else "right")
    iv.check()
    m = measured(iv)
    assert len(m), "no place where a slip road runs by itself"
    left, right, off, line = RULE[country]
    assert m[:, 0].min() >= left - 0.011 and m[:, 1].min() >= right - 0.011
    assert not (m[:, 2:] < off - 0.011).any() and not (m[:, 0] + m[:, 2] < line - 0.011).any()


@pytest.mark.parametrize("country", list(RULE))
@pytest.mark.parametrize("form", ["diamond", "lights", "one_side"])
def test_the_left_strip_goes_on_to_the_junction(form, country):
    """The picture he asked about: 75 m before the roundabout of a diamond the line lay on the asphalt's edge."""
    iv = I.Interchange(form=form, speed=80, country=country, drive="left" if country == "GB" else "right")
    iv.check()
    m = measured(iv, ends=True)
    left, _right, off, line = RULE[country]
    assert len(m) >= 4 and m[:, 0].min() >= left - 0.011 and m[:, 1].min() >= min(D.SLIP - 0.8, RULE[country][1]) - 0.011
    assert not (m[:, 2:] < off - 0.011).any() and not (m[:, 0] + m[:, 2] < line - 0.011).any()
