"""The refuse collector made again (task 0894b)."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bpy  # noqa: E402, F401  (brings mathutils)

from fresing_render.core.vehicles import kit, paint, spots, truck_frame as F  # noqa: E402
from fresing_render.core.vehicles.bodies import mixer, refuse as R  # noqa: E402
from fresing_render.core.vehicles.bodies._special import turn  # noqa: E402
from fresing_render.core.vehicles.modular import Values, values  # noqa: E402


def draw(level="close", length=7.0, body=R, **own):
    got = {**values(body.MODULE, dict(own), {"bed": length})._got, "length": length}
    v = Values(body.MODULE, got, level)
    with kit.at_level(level):
        return v, body.MODULE.make(v)


def points(m, *names, nodes=None):
    return np.concatenate([p.V for p in m.parts if (not names or p.name in names) and (nodes is None or p.node in nodes)])


def layout(text):
    import truck_special_sheet as sheet
    return F.FRAME.layout(sheet.spec(text)[0])


def test_what_it_holds_goes_with_the_makers_sheets():
    """20 to 23 m3 on three axles, 9 to 12 for a narrow one (tasks/0894/REF-special.md)."""
    of = lambda length, **own: R.cubes(draw("light", length, **own)[0])                                    # noqa: E731
    assert 20 <= of(7.0) <= 25 and 9 <= of(5.0, broad="narrow", tall="low") <= 13 and 26 <= of(8.0, tall="high") <= 31


@pytest.mark.parametrize("own", [{}, {"pose": "lift", "bins": "large", "used": "dirty", "tail": "slant"}, {"style": "square", "lifter": "none", "eyes": "both", "hoses": "covered", "step_now": "up", "broad": "narrow"}, {"pose": "tipped", "sign": "yes"}])
def test_all_faces_look_the_way_their_shine_does(own):
    for p in draw(**own)[1].parts:
        f = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
        big = np.linalg.norm(f, axis=1) > 1e-7
        wrong = (np.einsum("ij,ij->i", f, p.N[p.T].sum(1)) < 0) & big
        assert wrong.mean() < .02, f"{p.name}: {wrong.sum()} of {len(p.T)} triangles look the other way"


@pytest.mark.parametrize("own", [{f.id: o.id} for f in R.MODULE.fields for o in f.options[1:]], ids=str)
def test_every_choice_changes_the_shape_and_stays_light(own):
    more = {"pose": "lift"} if own.keys() & {"bins", "bin_look"} else {}
    m, plain = draw("near", **own, **more)[1], draw("near", **more)[1]
    n = sum(len(p.T) for p in m.parts)
    assert n <= 9000, n
    sig = lambda q, lev: sorted((p.name, p.mat, len(p.T), round(float(p.V.sum()), 2)) for p in q.parts)         # noqa: E731
    if sig(m, 0) == sig(plain, 0):
        assert sig(draw(**own, **more)[1], 1) != sig(draw(**more)[1], 1)


def test_the_tail_goes_up_with_everything_on_it():
    """Lamps, plate and lifter hang on the tail; up, it clears the container and leaves the rear open."""
    v, down = draw()
    up = draw(pose="tipped")[1]
    g = R.shape(v)
    lamps = {p.name for p in down.parts if p.lamp and p.node == "tailgate"}
    assert {"REAR LAMP", "HIGH LAMP", "REAR FOG LAMP"} <= lamps
    assert down.doors["tailgate"].far == R.UP and down.doors["comb"].on == "bin_lift" and down.doors["bin_lift"].on == "tailgate"
    assert points(up, "TAIL SIDE")[:, 2].min() > g.T - 1.0                                                 # a man walks under it
    h = np.array([-g.hinge[0], 0, g.hinge[2]])
    assert np.allclose(points(up, "TAIL SIDE"), (points(down, "TAIL SIDE") - h) @ turn("y", R.UP).T + h, atol=1e-6)
    wall = lambda m: points(m, "PUSH PLATE")[:, 0].mean()                                                  # noqa: E731
    assert wall(up) < wall(down) - 3 and points(up, "PUSH PLATE")[:, 0].min() > -g.seam(g.z0) - .3        # the load is pushed out


@pytest.mark.parametrize("bins, lifter", [("small", "comb"), ("small", "arms"), ("large", "arms")])
def test_a_lifted_bin_stands_over_the_hopper(bins, lifter):
    """Its mouth is before the sill and above the flap, its belly clear of the plate over the opening."""
    v, m = draw(pose="lift", bins=bins, lifter=lifter)
    b = points(m, "WASTE BIN")
    low = b[b[:, 2] < b[:, 2].min() + .45]
    assert low[:, 0].max() > -v.length + .15 and b[:, 2].min() > points(m, "SILL FLAP")[:, 2].max() + .05
    assert np.abs(b[:, 1]).max() < R.shape(v).w - .08
    head = points(m, "HEADER")
    inside = (b[:, 0] > head[:, 0].min()) & (b[:, 0] < head[:, 0].max()) & (b[:, 2] > head[:, 2].min()) & (b[:, 2] < head[:, 2].max())
    assert not inside.any()


def test_nothing_of_the_truck_stands_in_the_hopper():
    """The frame ends before the tail, the last wheel too, on every length; lamps and plate are the body's own."""
    for text in ("refuse cab=day axles=6x2", "refuse cab=day axles=6x4 length=8.0", "refuse cab=day axles=8x4 length=8.0", "refuse design=truck_town cab=day axles=4x2 length=5.0"):
        la = layout(text)
        assert la.body.id == "refuse" and not la.clashes
        g = R.shape(la.body_values())
        front = la.body_front - g.L
        assert la.end >= front + R.OVER - .02
        wheel = min(x for x, *_ in la.xs) - la.tyre[0]
        assert wheel > la.body_front - g.seam(-.40) + .03
        assert not [p for p in la.puts if p.thing.id in ("lamps", "lamps_round", "underrun")]


@pytest.mark.parametrize("own, said", [({"pose": "lift", "lifter": "none"}, "needs a bin lifter"), ({"pose": "lift", "lifter": "comb", "bins": "large"}, "needs the lifter with arms"), ({"doors": "open", "style": "square"}, "stands on smooth sides")])
def test_what_does_not_go_together_is_said(own, said):
    v = values(R.MODULE, own, {"bed": 7.0})
    v = Values(R.MODULE, {**v._got, "length": 7.0}, "close")
    got = R.check(v, None)
    assert len(got) == 1 and said in got[0][0] and {f"body_{k}" for k in own} & set(got[0][1])
    assert not R.check(Values(R.MODULE, {**values(R.MODULE, {}, {"bed": 7.0})._got, "length": 7.0}, "close"), None)


def test_too_short_for_the_truck_is_refused():
    from fresing_render.core import vehicles as V
    sp = V.change_said(V.new("truck", design="truck_site"), body="refuse", axles="6x4")[0]
    assert "does not reach past the last wheel" in V.why_not(V.change(sp, body_length=7.0), "body_length", 6.0)


@pytest.mark.parametrize("body", [R, mixer], ids=["refuse", "mixer"])
def test_ready_paints_and_places_for_words(body):
    """At least six ready paints, each a paint and choices this body has; a name lies on something painted, a logo on the skin."""
    m = body.MODULE
    assert len(m.ready) >= 6 and len({q.id for q in m.ready}) == len(m.ready)
    known = {f.id: f for f in m.fields}
    for q in m.ready:
        assert paint.PARTS.keys() | {"scheme", "c1", "c2", "c3", "finish"} >= set(q.paint), q.id
        for k, x in q.choose.items():
            assert x in [o.id for o in known[k].options], q.id
        draw("light", m.length[3], body, **q.choose)
    v, made = draw("close", m.length[3], body)
    assert {4, 5 if body is R else 4, 6} <= {p.zone for p in made.parts if p.mat == "body"}
    for _where, a, c, lo, hi, *_ in m.letters(v):
        assert c - a > .8 and hi - lo > .5
    for s in m.spots(v) if m.spots else ():
        assert s.on in spots.NAMES and s.w > .3 and s.h > .3


@pytest.mark.parametrize("own", [{}, {"sign": "yes"}, {"style": "square", "sign": "yes"}, {"tall": "low", "broad": "narrow"}], ids=str)
def test_a_name_lies_on_a_flat_place(own):
    """Under every corner of the name's place is the side's outermost skin, within 60 mm of one plane, and nothing before it."""
    v, m = draw(**own)
    (_side, a, c, lo, hi, _z), = R.letters(v)
    P = np.concatenate([p.V[p.T].reshape(-1, 3, 3) for p in m.parts])
    y = []
    for x in np.linspace(a, c, 5):
        for z in np.linspace(lo, hi, 5):
            A, B, C = P[:, 0], P[:, 1], P[:, 2]
            d = (B[:, 0] - A[:, 0]) * (C[:, 2] - A[:, 2]) - (C[:, 0] - A[:, 0]) * (B[:, 2] - A[:, 2])
            ok = np.abs(d) > 1e-9
            s = np.where(ok, ((x - A[:, 0]) * (C[:, 2] - A[:, 2]) - (z - A[:, 2]) * (C[:, 0] - A[:, 0])) / np.where(ok, d, 1), -1)
            t = np.where(ok, ((B[:, 0] - A[:, 0]) * (z - A[:, 2]) - (B[:, 2] - A[:, 2]) * (x - A[:, 0])) / np.where(ok, d, 1), -1)
            hit = ok & (s >= 0) & (t >= 0) & (s + t <= 1)
            y.append((A[:, 1] + s * (B[:, 1] - A[:, 1]) + t * (C[:, 1] - A[:, 1]))[hit].max())
    assert max(y) - min(y) < .06
