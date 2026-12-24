"""Task 0820a, the independent tester's file (written from the brief, not by the author of the code).

Part 1 holds what stood up. Part 2 holds one test per fault that was found (all put right since); each fails while its fault is there. A
fault may be put right by building it right or by a sentence in ``check`` – the tests take both where both make sense.
Clearances are judged on the built parts, never on the code's own numbers.
"""
import copy
import json
import math
import random

import numpy as np
import pytest

import test_workshop_independent as I
from fresing_render.core import workshop as W
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_outside as O
from fresing_render.core import workshop_site as S
from fresing_render.core import workshop_steel as ST

NEW_ROOFS = ("barrel", "hipped", "monitor", "butterfly", "uneven")
NEW_STEELS = ("truss_n", "truss_w", "truss_curved", "cellular", "timber", "concrete")
L_YARD = [(0, 0), (26, 0), (26, 8), (8, 8), (8, 26), (0, 26)]
BAD = ("abc", "", None, float("nan"), float("inf"), -5, 1e12, 0, True, [], {}, [1, "a"])


# ---------------------------------------------------------------------------------------------------------- helpers

def hall(ops=(), pts=((0, 0), (30, 0), (30, 15), (0, 15)), t=0.3, **room):
    ws = I.poly_ws(list(pts), t, **{**dict(roof="barrel", pitch=20.0, eaves=7.0), **room})
    ws.openings = list(ops)
    return ws


def dock(oid, wall, at, kind="ramp", width=3.0, **more):
    return W.Opening(oid, wall, at, width, 3.2, 0.0, "sectional", more={"dock": kind, **more})


def door(oid, wall, at, sill=0.0, **more):
    return W.Opening(oid, wall, at, 1.0, 2.1, sill, "door", more=dict(more))


def mezz(stairs=(), **k):
    return {**dict(id="m1", x=15.0, y=10.0, length=10.0, depth=6.0, turn=None, deck=3.2, stairs=list(stairs), rails="free",
                   deck_material="", steel_material=""), **k}


def words(ws):
    return [p.sentence() for p in W.check(ws)]


def tris(part):
    out, k = [], 0
    for n in part.N:
        out += [(part.V[k], part.V[k + i], part.V[k + i + 1]) for i in range(1, n - 1)]
        k += n
    return np.array(out, float).reshape(-1, 3, 3)


def surface(parts, *kinds):
    t = [tris(p) for n, p in parts.items() if n.split()[0] in kinds]
    return np.concatenate(t) if t else np.zeros((0, 3, 3))


def cast(T, o, d):
    """The distance to the first triangle for each ray (inf = none)."""
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    res = np.full(len(o), np.inf)
    for i in range(0, len(o), 128):
        oo, dd = np.asarray(o, float)[i:i + 128, None], np.asarray(d, float)[i:i + 128, None]
        h = np.cross(dd, e2[None])
        det = (e1[None] * h).sum(-1)
        with np.errstate(all="ignore"):
            s = oo - a[None]
            u = (s * h).sum(-1) / det
            q = np.cross(s, e1[None])
            v = (dd * q).sum(-1) / det
            t = (e2[None] * q).sum(-1) / det
            ok = (np.abs(det) > 1e-14) & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-6)
        res[i:i + 128] = np.where(ok, t, np.inf).min(1)
    return res


def leaks(ws, rng, n=150):
    """Rays from inside a roofed room at the joints of its walls, floor and roof that hit nothing at all."""
    ws = copy.deepcopy(ws)
    ws.openings = []
    Tr, T, out = surface(W.parts(ws, "simple"), "wall", "node", "roof", "floor"), W._Topo(ws), []
    for sh in T.shapes:
        poly, lv, fr = sh.poly, T.room_level[sh.r.id], sh.frame
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        src = []
        for _ in range(500):
            x, y = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
            if I.point_in(poly, x, y) and I.poly_dist(poly, x, y) > 0.4:
                src.append((x, y, lv + rng.uniform(0.2, max(sh.r.eaves - 0.4, 0.3))))
            if len(src) == 6:
                break
        if not src:
            continue
        aim = []
        for _ in range(n):
            i = rng.randrange(len(poly))
            (ax, ay), (bx, by), k = poly[i], poly[(i + 1) % len(poly)], rng.choice((rng.random(), 0.0, 1.0))
            x, y, j = ax + (bx - ax) * k, ay + (by - ay) * k, rng.choice((0.002, 0.02, 0.2))
            if rng.random() < 0.25 and fr.breaks:
                v, u = rng.choice(fr.breaks), rng.uniform(fr.umin, fr.umax)
                x, y = u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy
            z = 0.0 if rng.random() < 0.2 else fr.under_at(x, y)
            aim.append((x + rng.gauss(0, j), y + rng.gauss(0, j), lv + z + rng.gauss(0, j)))
        o = np.array([rng.choice(src) for _ in aim])
        d = np.array(aim) - o
        d /= np.linalg.norm(d, axis=1)[:, None]
        out += [(sh.r.id, tuple(o[i]), aim[i]) for i in np.nonzero(~np.isfinite(cast(Tr, o, d)))[0]]
    return out


def ground(ws, pts, terrain=-0.15):
    """The ground under a workshop on a flat terrain (0.15 m under the floor)."""
    x, y = (np.array([p[i] for p in pts], float) for i in (0, 1))
    H = np.full(len(pts), float(terrain))
    for st in sorted(S.site_stamps(ws, 0.25).values(), key=lambda s: s.order):
        st.check()
        H = np.asarray(st.shape(x, y, H), float)
    return H


def floating(ws, step=0.1, eps=0.03):
    """Places along the outer walls where one looks in under the building: the ground lies lower than its foot."""
    T, pts, d, where = W._Topo(ws), [], [], []
    Tr = surface(W.parts(ws), "wall", "node", "flashings", "dock", "steps", "apron", "floor")
    for s in T.segs:
        L, R = T.cover((s.j, True)), T.cover((s.j, False))
        if (L is None) == (R is None):
            continue
        nx, ny = (-s.dy, s.dx) if L is None else (s.dy, -s.dx)
        for k in np.arange(-s.h, s.L + s.h, step):
            pts.append((s.ax + s.dx * k + nx * (s.h + eps), s.ay + s.dy * k + ny * (s.h + eps)))
            d.append((-nx, -ny, 0.0))
            where.append((s.wall.id, round(float(k), 2)))
    g = ground(ws, pts)
    t = cast(Tr, np.array([(x, y, z + 0.02) for (x, y), z in zip(pts, g)]), np.array(d))
    return [(w, round(float(z), 2)) for w, z, far in zip(where, g, t) if far > 0.5]


def pipes(ws, rid="r1"):
    """The upright pieces of a room's downpipes: (x, y, foot, top)."""
    p = W.parts(ws, "full", only={f"trim {rid}"})[f"trim {rid}"]
    V, k, out = np.array(p.V), 0, set()
    for n in p.N:
        f = V[k:k + n]
        k += n
        if np.ptp(f[:, 2]) > 1.0 and np.ptp(f[:, 0]) < 0.2 and np.ptp(f[:, 1]) < 0.2:
            out.add((round(float(f[:, 0].mean()), 1), round(float(f[:, 1].mean()), 1), round(float(f[:, 2].min()), 2),
                     round(float(f[:, 2].max()), 2)))
    return sorted(out)


def box(parts, name):
    V = np.array(parts[name].V)
    return V.min(0), V.max(0)


def dressed(rng):
    """A hall of a random new kind with doors, windows, docks and a mezzanine."""
    w, d = rng.choice([(30, 15), (24, 24), (14, 9)])
    roof = rng.choice(NEW_ROOFS)
    lo, hi = W.PITCH_RANGE[roof]
    ws = hall(pts=((0, 0), (w, 0), (w, d), (0, d)), roof=roof, pitch=rng.uniform(lo, min(hi, 30)), eaves=rng.uniform(5, 9),
              steel=rng.choice(NEW_STEELS), ridge=rng.choice(("long", "short", rng.uniform(0, 180))),
              gutters=rng.choice(W.GUTTERS), spans=rng.randint(1, 3), overhang=rng.uniform(0, 1))
    ws.openings = [dock("d1", "wAB", 3.0, rng.choice(("ramp", "yard")), canopy="flat"),
                   door("p1", "wBC", 3.0, 1.2, steps=rng.choice(("front", "left", "right"))),
                   W.Opening("b1", "wCD", w / 2, w / 2, 1.2, 3.0, "window", more={"style": rng.choice(("band", "front"))})]
    ws.mezzanines = [mezz([dict(edge="front", at=0.0, width=1.0, run="out", kind=rng.choice(("quarter", "spiral", "ladder")),
                                side="left")], x=w / 2, y=d - 2.6, length=5.0, depth=2.5,
                          deck_kind=rng.choice(MZ.DECK_KINDS), rail_kind=rng.choice(MZ.RAIL_KINDS))]
    return ws


# ------------------------------------------------------------------------------------- part 1: what stood up

@pytest.mark.parametrize("roof", NEW_ROOFS)
def test_every_new_roof_is_closed_and_has_good_faces(roof):
    rng, lo, hi = random.Random(7), *W.PITCH_RANGE[roof]
    for pts in (I.L_SHAPE, I.T_SHAPE, [(0, 0), (2, 0), (2, 2), (0, 2)], [(0, 0), (200, 0), (200, 80), (0, 80)],
                [(0, 0), (13, 2), (5, 9)]):
        for pitch, spans, ridge in ((lo, 1, "long"), (hi, 3, 23.0)):
            ws = hall(pts=pts, roof=roof, pitch=float(pitch), spans=spans, ridge=ridge, eaves=rng.choice((2.5, 6.0, 30.0)))
            for name, part in W.parts(ws).items():
                assert np.isfinite(np.array(part.V, float)).all(), (name, pts)
                assert not I.bad_faces(part), (name, pts, pitch, spans)
            assert not leaks(ws, rng, 100), (pts, pitch, spans, ridge)


def test_new_roofs_beside_each_other_and_inside_each_other_are_closed():
    rng = random.Random(3)
    for a in NEW_ROOFS:
        b = rng.choice(NEW_ROOFS)
        assert not leaks(I.two_rooms(a, b, 5.0, 8.0), rng), (a, b)
        assert not leaks(I.island_ws(a, "flat"), rng), a


def test_steel_stays_under_every_new_roof_and_inside_the_walls():
    rng = random.Random(5)
    for roof in NEW_ROOFS:
        for steel in NEW_STEELS:
            ws = hall(roof=roof, pitch=20.0, steel=steel, spans=rng.randint(1, 2), ridge=rng.choice(("long", "short", 25.0)))
            P, sh = W.parts(ws, only={"steel r1"}), W._Topo(ws).shapes[0]
            for x, y, z in P["steel r1"].V[::5]:
                assert I.point_in(sh.poly, x, y), (roof, steel, x, y)
                assert z <= sh.frame.under_at(x, y) + 0.02, (roof, steel, x, y, z)


def test_wrong_values_never_stop_it_and_are_said_in_words():
    keys = [("more", k) for k in ("canopy", "dock", "steps", "style")] + \
           [("mezz", k) for k in ("deck_kind", "rail_kind", "support", "deck", "length", "turn", "stairs", "rails")] + \
           [("stair", k) for k in ("kind", "side", "width", "at", "run", "edge")]
    for what, key in keys:
        for bad in BAD:
            ws = hall([dock("a", "wAB", 5.0), door("b", "wAB", 15.0, 1.2, steps="left"),
                       W.Opening("c", "wCD", 9.0, 4.0, 1.2, 3.0, "window", more={"style": "band"})])
            ws.mezzanines = [mezz([dict(edge="front", at=0.0, width=1.0, run="out", kind="quarter", side="left")])]
            m = ws.mezzanines[0]
            for t in ws.openings if what == "more" else [m if what == "mezz" else m["stairs"][0]]:
                (t.more if what == "more" else t)[key] = bad
            problems = []
            P = W.parts(ws, problems=problems)
            assert all(np.isfinite(np.array(p.V, float)).all() for p in P.values()), (what, key, bad)
            said = words(ws)
            assert not problems and all(isinstance(s, str) and "Traceback" not in s for s in said), (what, key, bad)
            if isinstance(bad, str) and bad == "abc":
                assert said, (what, key, bad)
            W.changes(ws, was=W.topology(ws), **({"opening": "a"} if what == "more" else {"mezzanine": "m1"}))
            S.site_stamps(ws)


def test_saved_and_loaded_again_builds_the_same():
    for seed in range(6):
        ws = dressed(random.Random(seed))
        again = W.from_data(json.loads(json.dumps(W.to_data(ws))))
        assert not I.differing(W.parts(ws), W.parts(again)), seed


def test_changes_names_every_part_a_new_setting_touches():
    for seed in range(14):
        rng = random.Random(100 + seed)
        ws = dressed(rng)
        for _ in range(4):
            was, before, new = W.topology(ws), W.parts(ws), copy.deepcopy(ws)
            r, o, m = new.rooms[0], rng.choice(new.openings), new.mezzanines[0]
            kind = rng.choice(("roof", "spans", "steel", "gutters", "dock", "steps", "canopy", "at", "deck", "level", "node"))
            if kind in ("roof", "steel", "gutters", "spans"):
                setattr(r, kind, rng.choice({"roof": NEW_ROOFS, "steel": NEW_STEELS, "gutters": W.GUTTERS,
                                             "spans": (1, 2, 3)}[kind]))
                kw = {"room": r.id}
            elif kind in ("dock", "steps", "canopy"):
                o.more = {**o.more, kind: rng.choice({"dock": O.DOCKS, "steps": O.STEPS, "canopy": O.CANOPIES}[kind])}
                kw = {"opening": o.id}
            elif kind == "at":
                o.at += rng.uniform(-0.5, 2.0)
                kw = {"opening": o.id}
            elif kind == "deck":
                m["deck"], m["support"] = rng.uniform(2.6, 3.5), rng.choice(MZ.SUPPORTS)
                kw = {"mezzanine": "m1"}
            elif kind == "level":
                r.level = rng.choice((0.0, 1.0, -0.5))
                kw = {"level": r.id}
            else:
                x, y = new.nodes["C"]
                new.nodes["C"] = (x + rng.uniform(-0.5, 0.5), y + rng.uniform(-0.5, 0.5))
                kw = {"node": "C"}
            after = W.parts(new)
            both = set(W.part_names(ws)) & set(W.part_names(new))
            left_out = (I.differing(before, after) & both) - set(W.changes(new, was=was, **kw))
            assert not left_out, (seed, kind, kw, sorted(left_out))
            ws = new


def test_a_loading_dock_lowers_the_ground_and_nothing_floats_beside_a_ramp():
    for t in (0.2, 1.0):
        for at in (4.0, 15.0, 26.0):
            ws = hall([dock("d", "wAB", at)], t=t)
            half = t / 2
            z = ground(ws, [(at, -half - 0.1), (at, -half - 11.5), (at, 5.0)])
            assert z[0] == pytest.approx(-1.2, abs=0.05) and z[1] > -0.30 and z[2] <= 0.0
            assert not floating(ws), (t, at)


# ------------------------------------------------------------------------------------- part 2: the faults

def pipe_row(kind):
    return hall([dock(f"d{i}", "wAB", 5.0 + 6 * i, kind) for i in range(4)], eaves=6.0, gutters="hoppers", ridge="long")


def test_fault_a_downpipe_runs_through_a_dock_shelter():
    ws = pipe_row("ramp")
    P = W.parts(ws)
    hit = []
    for x, y, z0, z1 in pipes(ws):
        for o in ws.openings:
            lo, hi = box(P, f"dock {o.id}")
            if y < 0 and o.at - 1.5 - 0.55 < x < o.at + 1.5 + 0.55 and z0 < 3.0:
                hit.append((o.id, x))
    assert not hit or any("pipe" in s for s in words(ws)), hit


def test_fault_a_downpipe_runs_through_a_canopy():
    ws = hall([W.Opening(f"d{i}", "wAB", 5.0 + 6 * i, 3.0, 3.2, 0.0, "sectional", more={"canopy": "flat"}) for i in range(4)],
              eaves=6.0, gutters="hoppers", ridge="long")
    P = W.parts(ws)
    hit = [(o.id, x) for x, y, z0, z1 in pipes(ws) for o in ws.openings
           if y < 0 and box(P, f"canopy {o.id}")[0][0] < x < box(P, f"canopy {o.id}")[1][0] and z0 < 3.5 < z1]
    assert not hit or any("pipe" in s for s in words(ws)), hit


@pytest.mark.parametrize("kind", ("yard", "ramp"))
def test_fault_downpipes_end_in_the_air_over_a_dock(kind):
    ws = pipe_row(kind)
    front = [p for p in pipes(ws) if p[1] < 0]
    z = ground(ws, [(x, y) for x, y, _a, _b in front])
    hang = [(x, foot, round(float(g), 2)) for (x, _y, foot, _t), g in zip(front, z) if foot - g > 0.3]
    assert not hang, hang


def test_fault_a_door_beside_a_ramp_fills_the_ramp_in_front_of_the_dock():
    """The door's own apron lifts the ground again: the truck bay in front of the dock door is half full of ground."""
    ws = hall([dock("d", "wAB", 15.0), W.Opening("p", "wAB", 18.6, 3.0, 3.0, 0.0, "roller")])
    z = ground(ws, [(x, -1.0) for x in (13.7, 15.0, 16.3)])
    assert z.max() < -0.9 or words(ws), z.round(2).tolist()


def test_fault_a_personnel_door_between_two_docks_makes_a_hump_in_their_ramp():
    ws = hall([dock("d", "wAB", 15.0), dock("e", "wAB", 20.0), door("p", "wAB", 17.5)])
    z = ground(ws, [(x, -1.0) for x in (15.0, 16.3, 17.5, 18.7)])
    assert z.max() < -0.9 or words(ws), z.round(2).tolist()


def test_fault_a_paved_yard_lies_as_a_lid_over_the_ramp_of_a_dock():
    ws = hall([dock("d", "wAB", 15.0)])
    ws.yards = [{"id": "y1", "points": [(0, -14), (30, -14), (30, -0.2), (0, -0.2)], "plane": (-0.12, 0, 0),
                 "surface": "concrete"}]
    at = np.array([(15.0, -3.0)])
    slab = 5.0 - cast(tris(W.parts(ws)["yard y1"]), np.c_[at, [5.0]], np.array([(0.0, 0.0, -1.0)]))[0]
    under = ground(ws, at)[0]
    assert slab < under + 0.3 or words(ws), f"the yard's slab lies at {slab:.2f} m, the ramp under it at {under:.2f} m"


def test_fault_outside_steps_hang_over_the_ramp_beside_them():
    ws = hall([dock("d", "wAB", 15.0), door("p", "wAB", 18.8, 1.2, steps="left")])
    lo, hi = box(W.parts(ws), "steps p")
    foot = ground(ws, [(lo[0] + 0.2, -0.85)])[0]
    assert lo[2] - foot < 0.3 or words(ws), (round(float(lo[2]), 2), round(float(foot), 2))


def test_fault_outside_steps_from_a_yard_end_on_higher_ground_past_the_corner():
    ws = hall([dock("d", "wAB", 15.0, "yard"), door("p", "wAB", 28.5, steps="right")])
    lo, hi = box(W.parts(ws), "steps p")
    g = ground(ws, [(hi[0] - 0.2, -0.85)])[0]
    assert g - lo[2] < 0.3 or words(ws), "the lower steps lie in the ground"


def test_fault_outside_steps_run_across_another_door():
    ws = hall([door("a", "wAB", 10.0, 1.2, steps="left"), door("b", "wAB", 8.0)])
    lo, hi = box(W.parts(ws), "steps a")
    assert hi[0] < 7.5 or lo[0] > 8.5 or words(ws), (lo[0], hi[0])


@pytest.mark.parametrize("t", (0.3, 1.0))
def test_fault_a_loading_yard_lays_bare_the_ground_under_the_hall_round_its_corners(t):
    ws = hall([dock("d", "wAB", 15.0, "yard")], t=t)
    assert not floating(ws)


def test_fault_a_ramp_at_a_corner_lays_bare_the_ground_under_the_hall():
    ws = hall([dock("d", "wAB", 1.8)])
    assert not floating(ws)


def test_fault_two_ramps_run_through_each_other_in_an_inner_corner():
    ws = hall([dock("d", "wCD", 9.0), dock("e", "wDE", 9.0)], pts=L_YARD)
    P = W.parts(ws)
    (a0, a1), (b0, b1) = box(P, "dock d"), box(P, "dock e")
    over = np.minimum(a1, b1) - np.maximum(a0, b0)
    assert (over[:2] <= 0.0).any() or words(ws), over.round(2).tolist()


@pytest.mark.parametrize("roof", ("pitched", "hipped"))
def test_fault_the_ceiling_under_a_curved_truss_promises_more_than_the_steel_leaves(roof):
    ws = hall(pts=((0, 0), (26, 0), (26, 6), (0, 6)), roof=roof, pitch=45.0, eaves=6.0, steel="truss_curved", ridge="long")
    T = tris(W.parts(ws, only={"steel r1"})["steel r1"])
    T = T[T[:, :, 2].min(1) > 4.0]
    g = np.random.default_rng(0)
    k, a = g.integers(0, len(T), 12000), np.sort(g.random((12000, 2)), 1)
    X = T[k, 0] * a[:, :1] + T[k, 1] * (a[:, 1:] - a[:, :1]) + T[k, 2] * (1 - a[:, 1:])
    topo = W._Topo(ws)
    room, fr = ST._Room(topo, topo.shapes[0]), topo.shapes[0].frame
    lie = [(room.ceiling(x * fr.vx + y * fr.vy, x * fr.ux + y * fr.uy) - z, x, y, z) for x, y, z in X]
    worst = max(lie)
    assert worst[0] < 0.02, [round(float(v), 3) for v in worst]
    x, y = float(worst[1]), float(worst[2])
    assert ST.ceiling(ws, "r1", x, y) <= worst[3] + 0.02


@pytest.mark.parametrize("run, side", (("left", "right"), ("right", "left")))
def test_fault_the_second_flight_of_a_quarter_stair_runs_under_its_own_deck(run, side):
    ws = hall(pts=((0, 0), (30, 0), (30, 20), (0, 20)), roof="pitched", eaves=8.0)
    ws.mezzanines = [mezz([dict(edge="front", at=0.0, width=1.0, run=run, kind="quarter", side=side)])]
    m = MZ._read(ws)[0]
    P = MZ._Placed(W._Topo(ws), m)
    (ta, tb), (ra, rb), (sa, sb), z, _treads, length, _foot = MZ.quarter(P, m.stairs[0])[0][1]
    flight = [P.p(ta + ra * t + sa * k, tb + rb * t + sb * k)[:2] for t, k in ((0, -0.5), (length, -0.5), (length, 0.5), (0, 0.5))]
    room = m.deck - m.thick - MZ.beam_depth(m) - z
    assert not MZ._overlap(P.corners(), flight) or room >= 2.1 or words(ws), f"{room:.2f} m of head room, no sentence"


def test_fault_two_spiral_stairs_stand_in_each_other():
    ws = hall(pts=((0, 0), (30, 0), (30, 20), (0, 20)), roof="pitched", eaves=8.0)
    st = dict(edge="front", at=0.0, width=1.0, run="out", kind="spiral", side="left")
    ws.mezzanines = [mezz([st, {**st, "at": 0.3}])]
    assert words(ws)


def test_fault_columns_stick_out_through_a_monitor_roof_beside_its_windows():
    ws = hall(roof="monitor", pitch=12.0, eaves=6.0, spans=3, ridge="short", columns="grid")
    P = W.parts(ws)
    V = np.array(P["columns r1"].V)
    top = 60.0 - cast(surface(P, "roof"), np.c_[V[:, 0] + 1e-4, V[:, 1] + 1e-4, np.full(len(V), 60.0)],
                      np.tile([0.0, 0.0, -1.0], (len(V), 1)))
    over = np.where(np.isfinite(top), V[:, 2] - top, -9.0)
    assert over.max() < 0.02, (round(float(over.max()), 2), V[over.argmax()].round(2).tolist())


@pytest.mark.parametrize("ridge", ("long", "short", 30.0))
def test_fault_turning_a_building_half_round_swaps_the_sides_of_an_uneven_roof(ridge):
    """(Rewritten by the author: turned the way the app does it, ``move_building`` – two halls whose corners are only
    listed from another start are one and the same building, and their roofs are the same.)"""
    for turn in (35.0, 100.0, 180.0, 250.0):
        ws = hall(roof="uneven", pitch=20.0, ridge=ridge)
        b = S.buildings(ws)[0]
        mx, my = b.middle
        at = [(15, 1), (15, 5), (15, 14), (4, 9)]
        was = [W._Topo(ws).shapes[0].frame.under_at(x, y) for x, y in at]
        S.move_building(ws, b, 0.0, 0.0, turn)
        c, s, fr = math.cos(math.radians(turn)), math.sin(math.radians(turn)), W._Topo(ws).shapes[0].frame
        for (x, y), z in zip(at, was):
            q = (mx + (x - mx) * c - (y - my) * s, my + (x - mx) * s + (y - my) * c)
            assert fr.under_at(*q) == pytest.approx(z, abs=0.01), (turn, x, y)


def test_fault_a_refused_annex_leaves_its_walls_behind():
    ws = hall(pts=[(0, 0), (20, 0), (20, 8), (8, 8), (8, 20), (0, 20)])
    before = W.to_data(ws)
    try:
        O.add_annex(ws, "wCD", depth=3.0)
    except W.WorkshopError:
        assert W.to_data(ws) == before, "2 corners and 3 walls are left standing after the refusal"


def test_fault_an_annex_takes_the_daylight_of_a_window_without_a_word():
    """A window behind the annex's roof looks into its roof void / the annex: the roof meets the wall at 3.4 m."""
    ws = hall([W.Opening("w", "wAB", 15.0, 6.0, 1.5, 2.7, "window")])
    try:
        O.add_annex(ws, "wAB")
    except W.WorkshopError:
        return
    annex = next(s for s in W._Topo(ws).shapes if s.r.name == "Annex")
    meets = annex.frame.under_at(15.0, -0.16)
    assert not 2.7 < meets < 4.2 or words(ws), f"the annex's roof cuts the window at {meets:.2f} m"


@pytest.mark.parametrize("call", ("height", "pitch"))
def test_fault_a_helper_given_a_word_for_a_number_refuses_in_words(call):
    ws = hall()
    with pytest.raises(W.WorkshopError):
        O.along(ws, "wAB", "band", height="tall") if call == "height" else O.add_annex(ws, "wAB", pitch="steep")
