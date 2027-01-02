"""Mobile winch, cable-drum truck and workshop made again (task 0894g)."""

SECS = 109      # until a run has recorded it (task 1022)
import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bpy  # noqa: E402, F401  (brings mathutils)

from fresing_render.core.vehicles import kit  # noqa: E402
from fresing_render.core.vehicles.bodies import cable_drums as C, winch as W, workshop as S  # noqa: E402
from fresing_render.core.vehicles.modular import Values, values  # noqa: E402

FRAME = 1.046                                                                  # frame's upper edge above the ground, on the building-site truck


def got(body, length, **own):
    return Values(body, {**values(body, dict(own), {"bed": length})._got, "length": length, "frame_z": FRAME}, own.pop("level", "near"))


def draw(module, length, level="near", **own):
    v = got(module.MODULE, length, **own)
    v.level = level
    v = Values(module.MODULE, v._got, level)
    with kit.at_level(level):
        return v, module.make(v)


def points(model, *names, node=None):
    P = [p.V for p in model.parts if (not names or p.name in names) and (node is None or p.node == node)]
    assert P, (names, node)
    return np.concatenate(P)


# ------------------------------------------------------------------ the winch's rope
@pytest.mark.parametrize("pull", [30, 100, 200])
def test_the_rope_lies_on_both_capstans_and_never_jumps(pull):
    g = W.shape(got(W.MODULE, 5.6, pull=pull))
    P = np.array(W.reeving(g, 25))
    r = g.R + g.r
    near = np.minimum(np.hypot(P[:, 0] - g.d1, P[:, 2] - g.zc), np.hypot(P[:, 0] - g.d2, P[:, 2] - g.zc))
    assert near == pytest.approx(r, abs=1e-6)                                   # every point of the arcs lies on a capstan, half a rope above its groove
    step = np.linalg.norm(np.diff(P, axis=0), axis=1)
    assert step.max() <= math.hypot(g.d1 - g.d2, g.pitch) + 1e-6                # the longest straight piece goes from one capstan to the other
    assert (np.diff(P[:, 1]) >= -1e-9).all()                                    # it wanders one way only: no turn crosses another
    assert g.pitch > 2 * g.r                                                    # and the turns do not touch


@pytest.mark.parametrize("rope,stores", list(itertools.product([300, 1000], ["one", "two"])))
def test_the_store_drum_holds_the_metres(rope, stores):
    g = W.shape(got(W.MODULE, 6.4, pull=100, rope=rope, stores=stores))
    room = math.pi * (g.wound ** 2 - g.core ** 2) * g.wide * len(g.ys)           # against the volume the rope itself needs, wound as tight as rope is
    need = rope * math.pi * g.r ** 2
    assert .60 < need / room < .95
    assert g.flange >= g.wound + .05


@pytest.mark.parametrize("pull,rope,stores", [(30, 300, "one"), (100, 500, "one"), (200, 1000, "one"), (200, 500, "two")])
def test_the_layer_being_laid_ends_at_the_guide(pull, rope, stores, monkeypatch):
    """The second AI on the clip: one did not see the turns lie down beside each other."""
    g = W.shape(got(W.MODULE, 6.4, pull=pull, rope=rope, stores=stores))
    assert g.wound + g.dia < g.flange - .01                                     # the new layer stays below the flange's edge

    def laid():
        _v, m = draw(W, 6.4, "close", pull=pull, rope=rope, stores=stores)
        V = points(m, "STORED ROPE", node="rope_drum")
        r = np.hypot(V[:, 0] + g.ds, V[:, 2] - g.zd)
        return V[r > g.wound + g.dia * .9][:, 1]
    first, stood = laid(), W.slack
    guide = stood(g)[0]
    assert first.max() > g.ys[0] + g.wide / 2 - W.lay(g) and guide - 1e-6 <= first.min() < guide + 1.3 * W.lay(g)      # from the left flange to the guide, nowhere past it
    monkeypatch.setattr(W, "slack", lambda g: (stood(g)[0] - 3 * W.lay(g), stood(g)[1]))
    assert first.min() - laid().min() == pytest.approx(3 * W.lay(g), abs=1e-4)  # three turns of the drum further: three turns more


@pytest.mark.parametrize("stores", ["one", "two"])
def test_the_rope_comes_to_its_guide_without_a_sharp_bend(stores):
    """An independent look found up to 44 degrees between the capstan and the guide at its ends."""
    for length, pull, rope in itertools.product([4.7, 5.4, 6.4], [30, 100, 200], [300, 1000]):
        v = got(W.MODULE, length, pull=pull, rope=rope, stores=stores)
        g = W.shape(v)
        assert W.bend(g) <= {4.7: 42, 5.4: 27, 6.4: 20}[length] + (15 if stores == "two" else 0) or (length == 4.7 and rope == 1000 and "need a body of" in W.check(v, None)[0][0]), (length, pull, rope)
        assert g.dr - g.d1 >= g.R + g.Rs + .02 and g.dg - g.ds > g.flange + .1 and g.d2 - g.R > g.dg + .1       # and nothing touches its neighbour


@pytest.mark.parametrize("hold", ["spade", "legs"])
def test_what_holds_the_winch_stays_clear_of_the_trucks_rails(hold):
    P = [p for p in draw(W, 5.4, "close", hold=hold)[1].parts if p.name.startswith(("LEG", "SPADE")) and p.name != "HOSE"]
    for p in P:                                                                 # the rails: 30 cm high, their outer faces 43 cm from the middle
        T = p.V[p.T]
        low, high, inner = T[..., 2].min(1), T[..., 2].max(1), np.abs(T[..., 1]).min(1)
        across = (T[..., 1].min(1) < .43) & (T[..., 1].max(1) > -.43)
        assert not (across & (low < -.01) & (high > -.29)).any(), (p.name, inner.min())


def test_the_spade_goes_into_the_ground_only_at_work():
    low = {pose: points(draw(W, 5.0, pose=pose)[1], node="anchor")[:, 2].min() for pose in ("road", "work")}
    assert low["work"] < -FRAME - .10
    assert low["road"] > -FRAME + .35


# ------------------------------------------------------------------ the drums
@pytest.mark.parametrize("drum,length", list(itertools.product([2.0, 2.4, 2.8], [4.6, 6.0, 8.0])))
def test_the_arms_set_the_drum_on_the_ground_and_clear_the_truck(drum, length):
    v = got(C.MODULE, length, drum=drum, holds="arms")
    s, R = C.swing(v, drum), drum / 2
    a0 = math.atan2(s.zc - s.zp, s.dc - s.dp)
    for q in np.linspace(0, 1, 60):
        a = a0 - math.radians(s.angle) * q
        d, z = s.dp + s.far * math.cos(a), s.zp + s.far * math.sin(a)
        assert z - R >= -FRAME - 1e-6                                           # never through the ground
        dx, dz = d - min(d, length), z - min(z, C.DECK)                          # nearest point of the deck, a block that ends at the rear beam
        assert math.hypot(dx, dz) >= R + .02, (q, d, z)
    assert z - R == pytest.approx(-FRAME, abs=1e-6)                             # and at the end it stands on it


@pytest.mark.parametrize("drum", [2.0, 2.4, 2.8])
def test_the_arms_rams_can_lift_the_drum_everywhere(drum):
    """A ram straight on the arm had a lever of two centimetres with the drum on the ground."""
    v = got(C.MODULE, 6.0, drum=drum, holds="arms")
    s = C.swing(v, drum)
    now = np.linspace(0, -s.angle, 240)
    pins = [C.crank(s, q) for q in now]
    for A, T, Q, foot in pins:
        assert np.hypot(*(T - Q)) == pytest.approx(C.ROCKER) and np.hypot(*(T - A)) == pytest.approx(C.LINK, abs=1e-6)
        assert min(A[1], T[1]) > C.DECK + .05                                    # clear of the deck
    long = np.array([np.hypot(*(T - foot)) for _A, T, _Q, foot in pins])
    lever = np.gradient(long, np.radians(now))
    assert (np.sign(lever) == np.sign(lever[0])).all() and np.abs(lever).min() > .15
    assert long.max() / long.min() < 1.68                                       # a ram cannot get twice as long
    a = math.atan2(s.zc - s.zp, s.dc - s.dp) + np.radians(now)
    load = s.far * np.abs(np.cos(a)) * 40e3                                     # a drum of 8 t on two arms
    assert (load / np.abs(lever)).max() < 330e3                                 # 33 t at most: a ram of 130 mm at 250 bar


@pytest.mark.parametrize("off,way", [("top", -1), ("bottom", 1)])
def test_drums_turn_so_the_cable_runs_off(off, way):
    m = draw(C, 6.0, holds="rollers", off=off)[1]
    assert np.sign(m.doors["drum_1"].far if hasattr(m.doors["drum_1"], "far") else m.doors["drum_1"][2]) == way


@pytest.mark.parametrize("choice,word", [({"holds": "arms", "off": "bottom"}, "roller at the tail"), ({"holds": "rollers", "drum": 2.8}, "need a body of")])
def test_what_does_not_go_together_is_said(choice, word):
    v = got(C.MODULE, 3.2, **choice)
    assert any(word in s for s, _w in C.check(v, None))


@pytest.mark.parametrize("holds", ["arms", "rollers", "stands", "chocks"])
def test_drums_stand_on_what_holds_them_and_apart_from_each_other(holds):
    v = got(C.MODULE, 8.0, drum=2.0, holds=holds)
    g = C.shape(v)
    assert len(g.at) >= 3 and min(np.diff(sorted(g.at))) >= 2.0 + .05
    assert min(g.at) - 1.0 >= .60 and max(g.at) + 1.0 <= 8.0
    assert g.zc - 1.0 >= C.DECK + .05                                           # it hangs or stands free of the deck, so it can turn


@pytest.mark.parametrize("off", ["top", "bottom"])
@pytest.mark.parametrize("holds", ["arms", "rollers", "stands"])
def test_the_cable_leaves_the_side_chosen_and_reaches_the_ground(holds, off):
    v, m = draw(C, 6.0, holds=holds, pose="work", off=off, carries="one", level="close")
    P = points(m, "CABLE RUN OFF")
    g = C.shape(v)
    first = P[np.argsort(P[:, 0])[-20:], 2].mean()                              # where it lies on the drum
    assert (first > g.zc) == (off == "top")
    assert P[:, 2].min() == pytest.approx(-FRAME, abs=.03)


def test_the_cable_lies_beside_itself_on_the_drum():
    for cable, d in C.CABLES.items():
        _v, m = draw(C, 6.0, cable=cable, carries="one", level="close")
        P = points(m, "DRUM CABLE")
        assert np.ptp(P[:, 1]) <= C.DRUMS[2.2][1] + 1e-3 if 2.2 in C.DRUMS else True
        assert d > .02


# ------------------------------------------------------------------ the workshop
@pytest.mark.parametrize("style", ["lockers", "room", "shutters", "flaps"])
@pytest.mark.parametrize("fitted", ["machines", "oil", "tyres"])
def test_shut_the_workshop_stays_within_the_road_width(style, fitted):
    for length in (3.4, 7.0):
        P = points(draw(S, length, style=style, fitted=fitted)[1])
        assert np.abs(P[:, 1]).max() <= 1.275
        wide = np.abs(points(draw(S, length, style=style, fitted=fitted, doors="open")[1])[:, 1]).max()
        assert wide > 1.30 or style == "room"


def test_the_tools_lie_inside_when_it_is_shut():
    """Nothing on the shelves stands through a shut door (the reels' hoses did)."""
    for style, fitted in itertools.product(["lockers", "shutters"], ["machines", "oil", "tyres"]):
        for p in draw(S, 7.0, level="close", style=style, fitted=fitted)[1].parts:
            if any(w in p.name for w in ("REEL", "GUN", "METER", "HOSE", "BIN", "DRAWER", "CAN", "TOOL")) and p.V[:, 2].min() > S.FLOOR:
                assert np.abs(p.V[:, 1]).max() <= 1.235, (style, fitted, p.name)


def test_the_steps_chains_keep_their_length(monkeypatch):
    """The second AI on the clip: they grew longer while the step went down."""
    links = []
    for now in (.05, .3, .5, .7, .9, .999, 1):
        monkeypatch.setattr(S, "opened", lambda v, now=now: now)
        v, m = draw(S, 5.6, "close", style="flaps", doors="open")
        chain = [p for p in m.parts if p.name == "STEP CHAIN"]
        links.append(sum(len(p.T) for p in chain) / len(m.parts[m.parts.index(chain[0])].T))
        assert points(m, "STEP CHAIN")[:, 2].min() > S.shape(v).lo - .01        # slack, it hangs behind the step or lies on it, never through it
    assert max(links) - min(links) <= .02 * max(links), links                   # as many links all the way


def test_the_light_mast_stands_up():
    m = draw(S, 5.0, mast="yes", doors="open")[1]
    assert points(m, "MAST TUBE", node="light_mast")[:, 2].min() > S.FLOOR + 1.5


def test_oil_guns_hang_on_their_hoses():
    m = draw(S, 5.0, "close", fitted="oil", doors="open")[1]
    H = points(m, "HOSE")
    for p in m.parts:
        if p.name == "OIL GUN":
            assert np.linalg.norm(H - p.V[p.V[:, 2].argmax()], axis=1).min() < .035


def test_rear_doors_open_outwards(monkeypatch):
    """They once swung through the inside of the body."""
    for much in (.2, .5, 1.0):
        monkeypatch.setattr(S, "opened", lambda v, q=much: q)
        for style in ("lockers", "room"):
            for side in ("L", "R"):
                assert points(draw(S, 5.0, style=style, doors="open")[1], "REAR DOOR", node=f"rear_door.{side}")[:, 0].max() < -4.9


# ------------------------------------------------------------------ all three
@pytest.mark.parametrize("module", [W, C, S])
def test_every_ready_paint_names_real_choices(module):
    fields = {f.id: f for f in module.MODULE.fields}
    assert len(module.READY) >= 5
    for r in module.READY:
        for k, x in r.choose.items() if hasattr(r, "choose") else ():
            assert x in {o.id for o in fields[k].options}


@pytest.mark.parametrize("module,choice", [(W, {}), (C, {}), (C, {"flange": "steel", "holds": "stands"}), (S, {}), (S, {"style": "flaps"})])
def test_solid_pieces_face_outwards(module, choice):
    """A closed piece has its volume on the inside; one turned inside out renders black at its edges."""
    v, m = draw(module, module.MODULE.length[3], level="close", **choice)
    wrong, closed = [], 0
    for p in m.parts:
        T = np.unique(np.round(p.V, 5), axis=0, return_inverse=True)[1].reshape(-1)[np.asarray(p.T)]      # hard edges have their points twice: weld them
        T0, T = np.asarray(p.T), T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
        e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
        if (np.unique(e, axis=0, return_counts=True)[1] == 2).all():
            closed, T, V = closed + 1, T0, p.V - p.V.mean(0)
            if np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < -1e-7:
                wrong.append(p.name)
    assert closed > 200, closed
    assert not wrong, sorted(set(wrong))


def test_service_blue_and_freight_container_blue_are_distinct():
    from fresing_render.core.vehicles import looks
    assert looks.PLAIN["service_blue"] != looks.PLAIN["box_blue"]
