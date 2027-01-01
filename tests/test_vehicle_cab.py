"""How a truck's cab moves on its own springs (task 0886), without a scene: the sums, what goes with the cab, that a tilting cab goes through nothing,
and the text a vehicle carries. In Blender: tests/test_vehicle_cab_app.py."""

SECS = 177      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import vehicle_cab as C, vehicle_rig as V  # noqa: E402
from fresing_render.core.vehicles import cab_kit, cab_move as CM  # noqa: E402

FPS = 25.0
CAB = {"kind": "AIR", "at": [.3, 0, 1.0], "up": [-.02, .05], "nod": math.radians(1), "lean": math.radians(1)}


def places(x, y=None, z=None, head=None, pitch=None):
    n = len(x)
    G = np.tile(np.eye(4), (n, 1, 1))
    h, p = (np.zeros(n) if q is None else q for q in (head, pitch))
    c, s, cp, sp = np.cos(h), np.sin(h), np.cos(p), np.sin(p)
    G[:, :3, 0] = np.stack([c * cp, s * cp, -sp], 1)
    G[:, :3, 1] = np.stack([-s, c, 0 * c], 1)
    G[:, :3, 2] = np.stack([c * sp, s * sp, cp], 1)
    G[:, 0, 3], G[:, 1, 3], G[:, 2, 3] = x, 0 if y is None else y, 0 if z is None else z
    return G


def braking(dec=4.0, v=12.0, after=5.0):
    t = np.arange(int((2 + v / dec + after) * FPS)) / FPS
    u = np.clip(t - 2, 0, v / dec)
    return t, places(v * np.minimum(t, 2) + v * u - dec * u * u / 2)


def test_standing_still_it_does_nothing():
    m = C.solve(places(np.zeros(50)), FPS, CAB)
    assert np.abs([m.up, m.nod, m.lean]).max() == 0.0 and m.rest == 0


def test_it_nods_when_it_brakes_and_comes_to_rest():
    t, G = braking()
    m = C.solve(G, FPS, CAB)
    assert np.abs(m.nod[t < 1.8]).max() < 1e-4
    assert .4 < math.degrees(m.nod[(t > 3.5) & (t < 4.8)].mean()) < 1.0 and m.nod.min() < 0       # nose down, then back past its rest
    assert abs(m.nod[-1]) < 2e-5 and 0 < m.rest < len(t) and np.abs(m.lean).max() < 1e-9
    assert C.solve(places(-G[:, 0, 3]), FPS, CAB).nod[90] < 0                                     # pulling away the other way round


def test_it_leans_out_of_a_bend_a_little_later_than_it_is_pushed():
    a = np.clip(np.arange(200) / FPS - 2, 0, 3) * .35                                             # to the left from second 2 to 5
    x = np.cumsum(np.cos(a)) * 8 / FPS
    y = np.cumsum(np.sin(a)) * 8 / FPS
    G = places(x, y, head=a)
    m = C.solve(G, FPS, CAB)
    assert m.lean[75:120].min() > math.radians(.2)                                                # its left side up
    push = C.felt(G, CAB["at"], FPS)[:, 1]
    first = lambda q: int(np.argmax(q > .5 * np.median(q[80:120])))                               # noqa: E731
    assert 1 <= first(m.lean) - first(push) <= 8


def test_a_bump_makes_it_bob_and_it_stays_inside_its_travel():
    x = np.arange(200) * .3
    z = np.where((x > 20) & (x < 23), .12 * np.sin(np.pi * (x - 20) / 3) ** 2, 0)
    for firm in (0.0, .5, 1.0):
        m = C.solve(places(x, z=z), FPS, CAB, C.Feel(firm))
        assert m.up.max() > .008 and m.up.min() < -.004 and CAB["up"][0] <= m.up.min() and m.up.max() <= CAB["up"][1] and abs(m.up[-1]) < 1e-4


def test_soft_moves_more_than_firm_and_rubber_hardly():
    t, G = braking(2.0)
    nods = [np.abs(C.solve(G, FPS, CAB, C.Feel(f)).nod).max() for f in (0, .5, 1)]
    assert nods[0] > nods[1] > nods[2] > 0
    assert np.abs(C.solve(G, FPS, {**CAB, "kind": "RUBBER"}).nod).max() < .5 * nods[1]


def test_the_same_at_every_number_of_pictures():
    out = []
    for fps in (25.0, 50.0):
        t = np.arange(int(9 * fps)) / fps
        u = np.clip(t - 2, 0, 3)
        out.append(C.solve(places(12 * np.minimum(t, 2) + 12 * u - 2 * u * u), fps, CAB).nod)
    assert np.abs(out[0] - out[1][::2]).max() < .12 * np.abs(out[0]).max()


def test_put_somewhere_else_it_is_not_thrown_about():
    x = np.r_[np.zeros(40), np.full(40, 300.0)]
    assert np.abs(C.solve(places(x), FPS, CAB).nod).max() == 0.0


def test_the_idling_engine():
    f = np.arange(200)
    assert not C.idling(f, FPS, 0.0).any()
    r = C.idling(f, FPS, 1.0)
    assert .3e-3 < np.abs(r[0]).max() < 1e-3 and np.abs(r[3]).max() > np.abs(r[2]).max()          # the mirrors shake more
    assert np.abs(C.idling(f, FPS, 1.0, np.full(200, 15.0))).max() < .05 * np.abs(r).max()
    assert np.array_equal(r, C.idling(f, FPS, 1.0)) and not np.array_equal(r, C.idling(f, FPS, 1.0, seed=1))


def test_the_settings_whatever_is_in_the_text():
    assert C.feel_of({}) == C.Feel(.5, 0.0, 1.0)
    assert C.feel_of({"ride": {"cab_firm": 9, "idle": "x", "lean": True}}) == C.Feel(1.0, 0.0, 1.0)
    assert C.feel_of({"ride": {"idle": float("nan")}}).idle == 0.0


# ------------------------------------------------------------------------------------------------ the shapes

def tree(p, M=None):
    V_ = p.V if M is None else p.V @ M[:3, :3].T + M[:3, 3]
    return V_, BVHTree.FromPolygons(V_.tolist(), p.T.tolist())


CABS = ("long_round", "long_square", "electric", "site", "town", "old_bonnet")


@pytest.fixture(scope="module", params=CABS)
def moved(request):
    c = cab_kit.cab(request.param, level="near", split=True)
    return request.param, c, *CM.split(c, request.param)


def test_every_part_has_its_node_and_every_spring_its_ends(moved):
    kind, c, parts, doors, springs = moved
    nodes = {p.node for p in parts}
    assert {"cab", "cab_links", "body", "door_fl", "door_fr"} <= nodes
    loom = ("LOOM CLIP", "CAB LOOM", "LOOM STAY")
    assert sum(p.name not in loom for p in parts) == sum(p.name not in loom for p in (*c.cab, *c.fixed, *c.ties))
    assert {d.on for n, d in doors.items() if n.startswith("door")} == {"cab"} and springs["kind"] in C.KINDS
    for p in parts:
        assert (p.node == "cab_links") == hasattr(p, "tie")
        if p.node == "cab_links":
            assert p.tie.shape == (len(p.V), 3, 3) and np.isfinite(p.tie).all()


def test_the_site_trucks_front_mirror_tilts_with_the_cab():
    from fresing_render.core.vehicles import bake, spec
    truck = bake.model(spec.new("truck", design="truck_site", seed=3), "light", split=True)
    mirror = [p for p in truck.parts if p.name.startswith("FRONT MIRROR")]
    assert mirror and {p.node for p in mirror} == {CM.CAB}


def test_nothing_moves_nothing_and_a_nod_moves_the_heads_only(moved):
    _kind, c, parts, _doors, springs = moved
    ps = [p for p in parts if p.node == "cab_links"]
    P, T = np.concatenate([p.V for p in ps]), np.concatenate([p.tie for p in ps])
    assert np.abs(CM.follow(P, T, np.eye(4)) - P).max() < 1e-5
    M = V.shift(np.array([0, 0, springs["up"][1]])) @ V.turn_about(np.array(springs["mid"]), np.array([0, 1.0, 0]), math.radians(springs["nod"]))
    Q = CM.follow(P, T, M)
    share = T[:, 2, 1]
    ends = np.linalg.norm(Q - (P @ M[:3, :3].T + M[:3, 3]), axis=1)
    top, foot = share > .98, share < .02
    held = T[:, 2, 0] != CM.BARREL
    assert ends[top & held].max() < .004 and np.linalg.norm(Q - P, axis=1)[foot].max() < .004


# What the cab lies against, or hangs in, when it is down: hinge, locks, rubber seals and the dark strips behind the gaps. Those touch on the way too.
TOUCHES = {"HEAD LAMP", "HEAD LAMP MASK", "INTAKE", "INTAKE ROD", "INTAKE FRAME", "BUMPER", "BUMPER LAMP PANEL", "JOINT BACK", "CORNER RETURN", "ENGINE SHIELD", "AIR BELLOWS",
           "CAB FRONT BRACKET", "CAB LOCK HOUSING"}


def test_a_tilting_cab_goes_through_nothing_it_did_not_lie_against(moved):
    """(A spring's foot under the site cab's door sill, which nobody sees, may be brushed.)"""
    kind, c, parts, doors, springs = moved
    if not c.tilt:
        assert kind == "old_bonnet"
        return
    cab, fixed = [p for p in parts if p.node not in ("body", "cab_links", "hatch")], [p for p in parts if p.node == "body"]
    F = [(p.name, *tree(p)) for p in fixed]
    n = np.cumsum([0, *(len(p.V) for p in cab[:-1])])
    X, tri = np.concatenate([p.V for p in cab]), np.concatenate([p.T + k for p, k in zip(cab, n)]).tolist()
    at_rest = BVHTree.FromPolygons(X.tolist(), tri)
    assert {f[0] for f in F if at_rest.overlap(f[2])} <= TOUCHES
    F = [f for f in F if not at_rest.overlap(f[2]) and f[0] != "CAB FRONT SPRING SEAT"]
    for a in np.linspace(0, c.tilt, 7)[1:]:
        M = V.turn_about(np.array(doors["cab"].pivot), np.array([0, 1.0, 0]), math.radians(a))
        W = X @ M[:3, :3].T + M[:3, 3]
        t = BVHTree.FromPolygons(W.tolist(), tri)
        assert [f[0] for f in F if t.overlap(f[2])] == [], f"{kind} at {a:.0f}°"
        assert W[:, 2].min() > .1


def stands(springs, pivot, tilt) -> list:
    """Every way a cab can stand: down and moved to its bump stops, and on its way over."""
    mid, up = np.array(springs["mid"]), np.array([0, 0, 1.0])
    out = [V.turn_about(np.array(pivot), np.array([0, 1.0, 0]), math.radians(a)) for a in np.linspace(0, tilt, 13)]
    for h in springs["up"]:
        for n in (-1, 1):
            for q in (-1, 1):
                out.append(V.shift(h * up) @ V.turn_about(mid, np.array([0, 1.0, 0]), n * math.radians(springs["nod"]))
                           @ V.turn_about(mid, np.array([1.0, 0, 0]), q * math.radians(springs["lean"])))
    return out


@pytest.mark.parametrize("kind, size", [("long_round", "sleeper"), ("long_square", "sleeper"), ("electric", "sleeper"), ("electric", "low_entry"), ("site", "day"), ("town", "day")])
def test_the_hoses_hang_in_a_loop_at_every_angle_and_touch_nothing(kind, size, monkeypatch):
    """In the whole truck: their ends stay clearly closer together than they are long, they keep that length, and lie against no part of truck or cab."""
    from fresing_render.core.vehicles import bake, spec as SP
    got = []
    split = CM.split
    monkeypatch.setattr(CM, "split", lambda c, kind: got.append((c, *split(c, kind))) or got[-1][1:])          # the cab as the truck itself makes it
    truck = bake.model(SP.change(SP.new("truck", design="truck_" + kind), cab=size), "near", split=True)
    c, parts, doors, springs = got[0]
    parts = [p.moved() if not hasattr(p, "tie") else p for p in parts]
    lines = CM.loom(c, doors["cab"].pivot, kind)
    ps = [p for p in parts if p.name == "CAB LOOM"]
    assert len(lines) == len(ps) == 5 and all(hasattr(p, "tie") for p in ps)
    dz = np.array(truck.doors["cab"].pivot) - np.array(doors["cab"].pivot)                        # the truck sets its cab on its own frame
    loom = ("CAB LOOM", "LOOM CLIP", "LOOM STAY")
    still = [p for p in truck.parts if p.node not in ("cab", "steer", "hatch", "cab_links", "door_fl", "door_fr", "mirror_l", "mirror_r") and p.name not in loom]
    goes = [p for p in truck.parts if p.node in ("cab", "steer") and p.name not in loom]

    def one(q):
        n = np.cumsum([0, *(len(p.V) for p in q[:-1])])
        return np.concatenate([p.V for p in q]).astype(float) - dz, np.concatenate([np.asarray(p.T) + k for p, k in zip(q, n)]), np.repeat([p.name for p in q], [len(p.T) for p in q])
    (F, FT, FN), (G, GT, GN) = one(still), one(goes)
    fixed, cab = BVHTree.FromPolygons(F.tolist(), FT.tolist()), BVHTree.FromPolygons(G.tolist(), GT.tolist())
    # Each clip is attached to its own side, directly or by a stay. Neither may catch the other side.
    supports = [p for p in parts if p.name in ("LOOM CLIP", "LOOM STAY")]
    for node, surface in (("body", fixed), ("cab", cab)):
        clip, = [tree(p)[1] for p in supports if p.node == node and p.name == "LOOM CLIP"]
        stays = [tree(p)[1] for p in supports if p.node == node and p.name == "LOOM STAY"]
        assert surface.overlap(clip) or any(clip.overlap(stay) and surface.overlap(stay) for stay in stays), (kind, size, node)
    share = np.linspace(0, 1, 101)  # include both ends beside the clips and brackets
    for M in stands(springs, doors["cab"].pivot, c.tilt):
        back = np.linalg.inv(M)                                                                   # the hose as the cab sees it
        for p in supports:
            surface, motion = (fixed, M) if p.node == "cab" else (cab, back)
            assert not surface.overlap(tree(p, motion)[1]), (kind, size, p.name, p.node)
        for a, b, length, r, _look in lines:
            head = M[:3, :3] @ b + M[:3, 3]
            assert np.linalg.norm(head - a) < .9 * length
            fine = CM.hang(a, head, length, np.linspace(0, 1, 200))[0]
            assert abs(np.linalg.norm(np.diff(fine, axis=0), axis=1).sum() / length - 1) < .08
            assert (a + (head - a) * np.linspace(0, 1, 200)[:, None] - fine)[:, 2].max() > .18    # no straight stay: it hangs well below the line between its ends
            X = CM.hang(a, head, length, share)[0]
            for t, names, at in ((fixed, FN, X), (cab, GN, X @ back[:3, :3].T + back[:3, 3])):
                for x in at:
                    _at, _n, k, far = t.find_nearest(x.tolist())
                    assert far > r + .008, f"{kind} {size}: {names[k]} {1000 * (far - r):.0f} mm"
    for p, (a, b, length, r, _look) in zip(ps, lines):                                            # what is drawn is that line, as thick as it was
        Q = CM.follow(p.V, p.tie, M)
        at = CM.hang(a, M[:3, :3] @ b + M[:3, 3], length, p.tie[:, 2, 1])[0]
        assert np.linalg.norm(Q - at, axis=1).max() < r * 1.25


# ------------------------------------------------------------------------------------------------ the text

def text(**more):
    w = {"wheel": {"parts": ["w"], "at": [0, 1, .5], "r": .5}}
    return {"format": 1, "axles": [{"steered": True, "suspension": "SIMPLE", "sides": {"L": w, "R": {"wheel": {"parts": ["v"], "at": [0, -1, .5], "r": .5}}}},
                                   {"suspension": "SIMPLE", "sides": {"L": {"wheel": {"parts": ["x"], "at": [-4, 1, .5], "r": .5}}}}],
            "steering_wheel": {"parts": ["s"], "at": [1, .5, 2], "axis": [0, 0, 1]}, **more}


CAB_TEXT = {**CAB, "parts": ["c"], "links": ["l"], "pivot": [1.4, 0, 1], "tilt": 1.0, "hatch": {"parts": ["h"], "at": [1.4, 0, 2], "far": 1.7},
            "mirrors": {"L": {"parts": ["m"], "at": [1, 1.2, 2], "on": "d"}}}


def test_a_vehicle_without_a_cab_on_springs_is_planned_as_before():
    keys = [j.key for j in V.plan(text())]
    assert not any(k.startswith("cab.") for k in keys)
    more = V.plan(text(cab=CAB_TEXT))
    assert [j.key for j in more if not j.key.startswith("cab.") and j.key != "steering_wheel"] == [k for k in keys if k != "steering_wheel"]
    assert next(j for j in more if j.key == "steering_wheel").base == "cab.tilt" and next(j for j in more if j.key == "cab.mirror.L").on == "d"
    seen = {""}
    for j in more:                                                                                # a base before what rides on it
        assert j.base in seen
        seen.add(j.key)


def test_signs_and_lists():
    sp = text(cab=CAB_TEXT)
    assert V.problems(sp) == [] and {"c", "l", "h", "m"} <= V.all_parts(sp) and "l" in V.springs(sp)
    at = lambda **v: V.place(V.plan(sp), {k.replace("_", "."): q for k, q in v.items()})          # noqa: E731
    nose, left = np.array([1.5, 0, 1, 1.0]), np.array([.3, 1.2, 1, 1.0])
    assert (at(cab_nod=.01)["cab.tilt"] @ nose)[2] < 1 and (at(cab_lean=.01)["cab.tilt"] @ left)[2] > 1 and (at(cab_up=.01)["steering_wheel"])[2, 3] == .01
    assert (at(cab_tilt=1.0)["cab.tilt"] @ np.array([-.8, 0, 1, 1]))[2] > 2


@pytest.mark.parametrize("bad", [{"up": [0.1, 0.2]}, {"nod": None}, {"parts": []}, {"pivot": [1]}, {"hatch": {"parts": ["h"], "at": [1, 2, 3]}}, {"mirrors": []}, {"mirrors": {"L": 3}}])
def test_a_broken_text_is_said_in_words(bad):
    got = V.problems(text(cab={**CAB_TEXT, **bad}))
    assert got == [] if bad == {"mirrors": []} else got and got[0].startswith("cab: ")


def test_square_front_hatch_clears_the_cowl_lip():
    from fresing_render.core.vehicles import kit, parts

    cab = cab_kit.cab("long_square", level="light", split=True)
    pieces, doors, _ = CM.split(cab, "long_square")
    lip, = [p for p in pieces if p.name == "COWL LIP"]
    _, fixed = tree(lip)
    hatch = kit.join([p for p in pieces if p.node == "hatch"])
    for share in np.linspace(0, 1, 51):
        _, moved = tree(parts._swung(hatch, doors["hatch"], share))
        assert not fixed.overlap(moved), share
