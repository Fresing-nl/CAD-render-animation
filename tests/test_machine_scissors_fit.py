"""Scissor lifts and the mast lift, what has to fit together (task 0891d, round 2): the cable goes all the way and stays as long, the eyes keep out of the way of the end that slides,
rollers and pads touch what they run on, the ways into a basket."""
import types

import machine_hits as H
import numpy as np
import pytest
from test_machine_scissors import lay, most, new

from fresing_render.core.vehicles import machine_frame as F, modular as M
import test_machine_round2_tester as T
from fresing_render.core.vehicles.machine_parts import _lift as L, _people as P, scissor_cable as C

SPLIT_FROM = "test_machine_scissors"                                  # a lane run that picks that file picks this one too
SIZES = [("scissor", "6"), ("scissor", "8"), ("scissor", "10"), ("scissor", "12"), ("scissor_old", "8"), ("scissor_rough", "10"), ("scissor_rough", "13"), ("scissor_rough", "16"), ("mast_lift", "4"), ("mast_lift", "6")]


def poses(sp, steps=(0.0, .12, .5, 1.0), decks=(0.0, .5, 1.0)):
    q = lay(sp)
    hi = {m.id: m.hi for m in q.rig.moves if m.id in ("lift", "deck", "deck_rear")}
    for a in steps:
        for d in decks:
            yield a, d, lay(sp, **{k: v * (a if k == "lift" else d) for k, v in hi.items()}, **({"legs": 100.0} if any(m.id == "legs" for m in q.rig.moves) else {}))


def line(q, id_):
    ln = next(x for x in q.rig.lines if x.id == id_)
    return ln, np.array([np.asarray(p, float) for p in ln.path(q.state.at, q.pose)])


def world(q, node, pts):
    return np.array([q.state.at(node, p) for p in pts])


def shapes(q, words, close=True):
    """Every piece whose name begins with one of ``words``: (its node, its name, its points where they are now)."""
    out = []
    for pc in q.pieces():
        if pc.kind in ("arm", "body"):
            out += [(pc.node, p.name, p.V) for p in M.placed(M.model_of(pc, "close" if close else "near", False, F.BUDGET), pc).parts if p.name.startswith(words)]
    return out


def near(p, V):
    return float(np.linalg.norm(V - p, axis=1).min())


# --------------------------------------------------------------------------------------------- the cable
@pytest.mark.parametrize("n", (3, 4, 5, 6))
def test_the_way_goes_up_every_pair_whatever_their_number(n):
    way = C.way(n, 2.0)
    assert [w[0] for w in way if w[1] != "bar"] == list(range(1, n + 1)) and way[-1][1] == "b"       # it ends on an outer arm: at the end of the platform that stays where it is
    assert (way[1][1] == "bar") == (n % 2 == 1)
    for a, b in zip(way, way[1:]):                                                                   # from one arm to the next at a pin both of them have
        assert a[3] < .2 and b[2] < .2 or a[3] > 1.8 and b[2] > 1.8 or b[1] == "bar" and abs(a[3] - 1.0) < .2 and abs(b[2] - 1.0) < .2, (a, b)


@pytest.mark.parametrize("design,size", [s for s in SIZES if s[0] != "mast_lift"])
def test_the_cable_goes_all_the_way_and_stays_as_long(design, size):
    """Chassis, arm after arm, the platform's fixed side, the loop under the floor, the end that slides: every hose starts and ends in something held on that node, at every height and every slide."""
    sp = new(design, size=size)
    ids = [x.id for x in lay(sp).rig.lines if x.id.startswith("cable_")]
    order = ["cable_0"] + [i for i in ids if i.endswith("x")] + sorted((i for i in ids if i[6:].isdigit() and i != "cable_0"), key=lambda i: int(i[6:])) + ["cable_top", "cable_deck"]
    assert sorted(order) == sorted(ids)
    long = {}
    for a, d, q in poses(sp, (0.0, .06, .25, .6, 1.0), (0.0, .5, 1.0) if design != "scissor_rough" else (0.0, 1.0)):
        held = [(node, V) for node, _n, V in shapes(q, ("CABLE", "OIL", "VALVE", "LOWERING", "HOSE"))]
        for i in order:
            ln, p = line(q, i)
            w = world(q, ln.on, p)
            long.setdefault(i, []).append(float(np.linalg.norm(np.diff(w, axis=0), axis=1).sum()))
            for end in (w[0], w[-1]):
                assert min(near(end, V) for _node, V in held) < .020, (a, d, i, end)
        assert abs(w[0] - w[-1]).max() > .02
    for i, got in long.items():
        assert max(got) / min(got) < 1.02, (i, got)
    q = lay(sp)
    on = [n for i in order[:-1] for ln in q.rig.lines if ln.id == i for n in [ln.on]]
    assert on[-1] == "platform"


@pytest.mark.parametrize("design,size", SIZES)
def test_the_loop_under_the_floor_follows_the_slide(design, size):
    """One end stays on the platform, the other goes out with the floor; its bend goes half as far as the floor, and it lies between the two floors all the time."""
    sp = new(design, size=size)
    S = most(lay(sp), "deck")
    first, last = (line(lay(sp, deck=x), "cable_deck")[1] for x in (0.0, S))
    k = 0 if np.allclose(first[0], last[0], atol=1e-6) else -1                                       # the end that stays
    for d in np.linspace(0, 1, 7):
        _ln, p = line(lay(sp, deck=S * d), "cable_deck")
        assert np.allclose(p[k], first[k], atol=1e-6) and abs(p[-1 - k][0] - first[-1 - k][0] - S * d) < 1e-6
        assert abs(p[:, 0].max() - first[:, 0].max() - S * d / 2) < .012 and np.ptp(p[:, 2]) < .002, d


# --------------------------------------------------------------------------------------------- the eyes
@pytest.mark.parametrize("design,size", SIZES)
def test_the_eyes_are_held_and_never_in_the_way_of_the_slide(design, size):
    """Each stands on something of its own node, is bolted through to a strip under it, and nothing of an end that slides comes into it, wherever that end is."""
    sp = new(design, size=size)
    q = lay(sp)
    parts = [(pc.node, p) for pc in q.pieces() if pc.kind in ("arm", "body") for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts]
    eyes, strips = ([(n, p) for n, p in parts if p.name == name] for name in ("HARNESS EYE", "EYE STRIP"))
    assert strips and len(eyes) == 3 * len(strips)                                                  # the saddle and its two feet
    for n, p in strips:
        a, b = p.V.min(0) - .0015, p.V.max(0) + .0015
        held = [o.name for m, o in parts if m == n and not o.name.startswith(("EYE", "HARNESS")) and (o.V.min(0) < b).all() and (o.V.max(0) > a).all()]
        assert held, (n, p.V.mean(0))
    S = [{m.id: m.hi * d for m in q.rig.moves if m.id in ("deck", "deck_rear")} for d in np.linspace(0, 1, 9)]
    for pose in S:
        at = lay(sp, **pose)
        now = [(pc.node, p) for pc in at.pieces() if pc.kind == "arm" and pc.node in ("platform", "deck_out", "deck_back") for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts]
        for n, e in now:
            if not e.name.startswith(("HARNESS EYE", "EYE")):
                continue
            lo, hi, so = e.V.min(0), e.V.max(0), H.solid(e)
            for m, o in now:
                if m != n and (o.V.min(0) < hi).all() and (o.V.max(0) > lo).all():
                    assert (so ^ H.solid(o)).volume() < 1e-9, (pose, e.name, o.name)


# --------------------------------------------------------------------------------------------- the mast
@pytest.mark.parametrize("size", ("4", "6"))
def test_the_mast_s_sections_hold_each_other(size):
    """Every section and the carriage runs on rollers of the one behind it: they press on its steel strip (less than 1 mm free) and an angle reaches round behind them; at every height
    rollers sit at two heights that are at least 0.25 m apart, or a roller above and a shoe below: that pair takes the moment of the platform slid out."""
    sp = new("mast_lift", size=size)
    top = most(lay(sp), "lift")
    for share in (0.0, .4, 1.0):
        q = lay(sp, lift=top * share, deck=most(lay(sp), "deck"))
        by = {}
        for node, name, V in shapes(q, ("MAST ROLLER", "GUIDE STRIP", "GUIDE ANGLE", "HEEL SHOE", "MAST SECTION")):
            by.setdefault(node, []).append((name, V.min(0), V.max(0)))
        order = ["body"] + sorted(n for n in by if n.startswith("mast_")) + ["platform"]
        for a, b in zip(order, order[1:]):
            rollers = [(lo, hi) for name, lo, hi in by[a] if name == "MAST ROLLER" and lo[1] > 0]
            strip = next((lo, hi) for name, lo, hi in by[b] if name == "GUIDE STRIP" and lo[1] > 0)
            angle = next((lo, hi) for name, lo, hi in by[b] if name == "GUIDE ANGLE" and lo[1] > 0)
            on = [(lo, hi) for lo, hi in rollers if strip[0][2] <= lo[2] and hi[2] <= strip[1][2]]
            assert on, (share, a, b)
            for lo, hi in on:
                assert -.0002 < strip[0][0] - hi[0] < .001, (a, b, strip[0][0] - hi[0])              # on its front the strip
                assert 0 < lo[0] - angle[0][0] < .012 and min(hi[1], strip[1][1]) - max(lo[1], strip[0][1]) > .02
            z = [(lo[2] + hi[2]) / 2 for lo, hi in on] + [(lo[2] + hi[2]) / 2 for name, lo, hi in by[b] if name == "HEEL SHOE"]
            assert max(z) - min(z) > .25, (share, a, b, z)


# --------------------------------------------------------------------------------------------- the platform
@pytest.mark.parametrize("design,size", SIZES)
def test_the_pedal_s_dog_finds_a_hole_at_three_places(design, size):
    sp = new(design, size=size)
    S = most(lay(sp), "deck")
    for d in (0.0, .5, 1.0):
        q = lay(sp, deck=S * d)
        dogs = [(V.min(0) + V.max(0)) / 2 for n, _name, V in shapes(q, ("LOCK DOG",)) if n == "deck_out"]
        holes = [(V.min(0) + V.max(0)) / 2 for n, _name, V in shapes(q, ("LOCK HOLE",)) if n == "platform"]
        assert dogs and holes
        for c in dogs:
            assert min(np.linalg.norm(h[:2] - c[:2]) for h in holes) < .003, (d, c)


def basket(**kw):
    @L.drawn("arm", limits=(90000, 40000, 3000))
    def one(m, v):
        P.basket(m, 1.8, .9, **kw)
    return one(types.SimpleNamespace(level="close", close=True, near=True, part=0, key=lambda: str(kw))).parts


def test_ways_into_a_basket():
    """The plain one is as it was; under the unbroken rail a bar that has room to slide up; through a gap in the rail a door that opens inwards only."""
    rail = lambda ps: [p for p in ps if p.name == "RAIL" or p.name.startswith("RAIL")]                                        # noqa: E731
    was, bar, shut, wide = basket(), basket(gate="bar"), basket(gate="swing"), basket(gate="swing", open_=85.0)
    assert not [p for p in was if p.name.startswith(("GATE ROD", "GATE HINGE"))] and rail(was)
    b = next(p for p in bar if p.name == "BASKET GATE")
    rod = [p for p in bar if p.name == "GATE ROD"]
    assert len(rod) == 2 and all(p.V[:, 2].min() < b.V[:, 2].min() and p.V[:, 2].max() > b.V[:, 2].max() + .25 for p in rod)
    assert b.V[:, 1].max() < max(p.V[:, 1].max() for p in rail(bar)) - .03                            # inside the rail over it
    door = [p for p in shut if p.name in ("BASKET GATE", "GATE TOE PLATE")]
    side = max(p.V[:, 1].max() for p in was)
    assert max(p.V[:, 1].max() for p in wide if p.name in ("BASKET GATE", "GATE TOE PLATE")) <= side + .02
    assert min(p.V[:, 1].min() for p in wide if p.name == "BASKET GATE") < min(p.V[:, 1].min() for p in door) - .35
    assert .48 < max(p.V[:, 0].max() for p in door) - min(p.V[:, 0].min() for p in door) < .62


# --------------------------------------------------------------------------------------------- the front wheels
YOKED = [("scissor", "6", {}), ("scissor", "10", {}), ("scissor", "12", {"width": 1.05, "wheelbase": 1.7}), ("scissor_old", "8", {}), ("scissor_old", "8", {"width": 1.08, "wheelbase": 1.56}), ("mast_lift", "4", {}), ("mast_lift", "6", {})]


@pytest.mark.parametrize("design,size,own", YOKED)
def test_a_cylinder_and_its_rods_turn_the_yokes(design, size, own):
    """Both tie rods end on the balls of the yokes (3 mm at most beside them) wherever the wheels are turned, the rod stays in its cylinder and never comes out of its other end's gland."""
    sp = new(design, size=size, **own)
    q = lay(sp)
    move = next(m for m in q.rig.moves if m.id == "steer")
    puts = {p.shape: p for p in q.rig.puts if p.shape.startswith("scissor_steer_")}
    tie, half, end = puts["scissor_steer_tie"].v, puts["scissor_steer_barrel"].v["half"], puts["scissor_steer_rod"].v["end"]
    yoke = next(p for p in q.rig.puts if p.shape == "scissor_yoke")
    far = (tie["ahead"], np.sqrt(tie["long"] ** 2 - tie["ahead"] ** 2))
    seen = []
    for a in np.linspace(move.lo, move.hi, 13):
        now = lay(sp, steer=float(a))
        for s, i in ((1, "l"), (-1, "r")):
            (rx, ry, rz), (x, y, _z) = now.rig.nodes[f"steer_link_f{i}"].at, now.rig.nodes[f"yoke_{i}"].at
            at_rod = now.state.at(f"steer_link_f{i}", (rx + far[0], ry + s * far[1], rz))
            at_yoke = now.state.at(f"yoke_{i}", (x + yoke.v["ahead"], y + s * yoke.v["over"], rz))
            assert np.linalg.norm(at_rod - at_yoke) < .003, (a, i)
            assert abs(now.state.value[f"yoke_{i}"] - now.state.value[f"wheel_f{i}"]) < .01
        seen.append(now.state.value["steer_rod_f"])
        assert end - abs(seen[-1]) > half + .025, a
    assert max(seen) > .04 and min(seen) < -.04 and all(b > a for a, b in zip(seen, seen[1:])) or all(b < a for a, b in zip(seen, seen[1:]))


@pytest.mark.parametrize("design,size", SIZES)
def test_only_what_rolls_hangs_on_a_wheel(design, size):
    """What steers hangs on ``yoke_l`` / ``yoke_r``: set up to drive, a wheel's own node rolls."""
    q = lay(new(design, size=size))
    assert {"yoke_l", "yoke_r"} <= set(q.rig.nodes)
    mine = [p.shape for p in q.rig.puts if p.on.startswith("wheel_") and p.kind != "wheel" and p.shape != "spindle"]
    assert not mine and not [r.id for r in q.rig.rams if r.a[0].startswith("wheel_") or r.b[0].startswith("wheel_")]


STAND = {"scissor_6m": ("CHASSIS", "CHASSIS SIDE", "FRONT PLATE"), "mast_6m": ("BASE SIDE", "BASE TOP", "BASE FRAME", "BASE FRONT", "BASE TUB")}


@pytest.mark.parametrize("start", sorted(STAND))
def test_what_steers_goes_through_nothing(start):
    for names, nodes in ((("STEERING CYLINDER ROD", "STEERING ROD END"), "steer_rod_f"), (("TIE ROD", "TIE ROD END"), "steer_link_f"), (("STEERING ARM", "BALL BOOT"), "yoke_")):
        T.clear(start, (names, nodes), (STAND[start] + ("YOKE BUSH", "STEERING CYLINDER FOOT", "STEERING CYLINDER"), "body"), T.LOCKS)


# --------------------------------------------------------------------------------------------- round the joints
def bends(P):
    a, b, c = P[:-2], P[1:-1], P[2:]
    A, B, D = (np.linalg.norm(q, axis=1) for q in (b - a, c - b, c - a))
    return A * B * D / (2 * np.linalg.norm(np.cross(b - a, c - a), axis=1) + 1e-12)


LOOPS = [("scissor", dict(size="6")), ("scissor", dict(size="6", arm_height=3.0)), ("scissor", dict(size="10")), ("scissor", dict(size="10", arm_height=16.0)), ("scissor_old", dict(size="8")), ("scissor_old", dict(size="8", width=1.08, wheelbase=1.56)),
         ("scissor_rough", dict(size="16")), ("scissor_rough", dict(size="13", width=2.09, wheelbase=2.6))]


@pytest.mark.parametrize("design,own", LOOPS)
def test_a_loop_at_a_joint_keeps_its_length_and_its_bend(design, own):
    """At every height: as long as ever, never bent tighter than 3.8 times its radius (twice its own thickness), round the ends of the arms."""
    sp, long, seen = new(design, **own), {}, 0
    for _a, _d, q in poses(sp, np.linspace(0, 1, 9), (0.0,)):
        for ln in q.rig.lines:
            if ln.id.startswith(("cable_", "oil_")) and ln.id[-1] in "2345678x":
                _l, p = line(q, ln.id)
                long.setdefault(ln.id, []).append(float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()))
                assert bends(p).min() > 3.8 * ln.v["r"], (ln.id, _a, bends(p).min() / ln.v["r"])
                seen += 1
    assert seen >= 18 and all(max(v) / min(v) < 1.002 for v in long.values())


STEEL = ("LINK PIN", "LINK BOSS", "LINK EAR", "SCISSOR LINK", "LINK PIN KEEPER", "CABLE BAR", "LINK CROSS TUBE", "LINK RAM EAR", "HOOD")


@pytest.mark.parametrize("start,own", (("scissor_10m", {"arm_height": 16.0}), ("scissor_6m", {"arm_height": 3.0}), ("scissor_old_8m", {"width": 1.08, "wheelbase": 1.56}), ("scissor_rough_16m", {})))
def test_a_loop_at_a_joint_goes_through_nothing(start, own):
    up = [{"lift": a, **({"legs": 1.0} if "rough" in start else {})} for a in (0.0, .1, .25, .5, 1.0)]
    for i in ("cable_", "oil_"):
        T.clear(start, ("HOSE", i), (STEEL, ("scissor_", "raised")), up, own=tuple(own.items()), level="close")


# --------------------------------------------------------------------------------------------- held, with room
def test_the_rods_of_the_mast_s_pothole_plates_have_room():
    T.clear("mast_6m", ("POTHOLE ROD", "pothole"), (("BASE TUB", "BASE SIDE", "BASE TOP", "POTHOLE GUIDE"), "body"), ({"lift": 0.0}, {"lift": 1.0}))
    assert max(T.gap([b], T.bits(T.stood("mast_6m"), "POTHOLE GUIDE", "body")) for b in T.bits(T.stood("mast_6m"), "POTHOLE ROD", "pothole")) < .002


def test_the_bolts_of_the_rough_one_s_railing_sit_on_its_sockets():
    lays = T.stood("scissor_rough_13m")
    steel = T.bits(lays, ("RAIL SOCKET", "DECK BEAM", "TOE BOARD"), "platform", "close")
    y = max(b.hi[1] for b in steel)
    bolts = [b for b in T.bits(lays, "BOLT", "platform", "close") if b.hi[1] > y and b.lo[2] > lays.state.at("platform", (0, 0, 0))[2] - .3]
    assert bolts and max(T.gap([b], steel) for b in bolts) < .003
