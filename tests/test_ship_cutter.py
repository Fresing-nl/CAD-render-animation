"""The dredger with a cutter (task 0890e3): whole at every length, up and digging; her ladder reaches the depth asked for; ladder, cutter, spuds, carriage, booms and crane move free.

Her files: ship_pontoon.py, cutter_gear.py, cutter_head.py, reeve.py, pontoon_hull.py, cutter_ladder.py, cutter_spuds.py, cutter_booms.py, cutter_house.py, cutter_deck.py, cutter_dredger.py (a lane run reads the names here)."""
import math

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import cutter_gear as CG, cutter_head as CH, dredge_gear as D, reeve as RV, ship_frame as F, ship_space
from fresing_render.core.boats.ship_parts import cutter_booms as CB, cutter_ladder as CL
from fresing_render.core.vehicles import kit
from test_ship_dredge import _drawn, _lay, _made, _meet, _pieces, _where

ME = "cutter_dredger"
LENGTHS = (16.5, 18, 19.8, 22, 24, 25.5, 27, 29, 29.9, 30, 31.5, 33, 36, 38, 39.9, 40, 42, 44.9, 45, 47, 49.3, 52, 55, 58.8, 60, 62)
TRY = (16.5, 25.5, 33, 41, 49.3, 58.8)
HAVE = {"pontoon", "cutter_ladder", "spuds", "cutter_house", "cutter_deck"}
DIG = {"ends": [["cutter_ladder", {"state": "dig"}], ["spuds", {"down": "work"}]]}
FREE = ("RAIL", "ROPE", "AERIAL", "WIRE", "STAIR")


def test_she_is_whole_at_every_length():
    for n in LENGTHS:
        for own in ({}, DIG):
            L = _lay(ME, length=n, **own)
            ids = {p.module.id for p in L.pieces()}
            assert not L.clashes, (n, own, [c.text for c in L.clashes])
            assert HAVE <= ids, (n, own, HAVE - ids)
            assert n < 45 or "anchor_booms" in ids, (n, "no booms")
            assert n < 30 or "pillar_jib" in ids, (n, "no crane")


@pytest.mark.parametrize("length", TRY)
def test_every_piece_stays_in_its_room_close_by(length):
    for own in ({}, {**DIG, "stands": [["floating_pipe", {}]] + ([["anchor_booms", {"state": "out"}]] if length > 45 else [])}, {"deck_kind": "housed" if length > 45 else "usual", "house_floors": 2}):
        for p in _lay(ME, length=length, **own).puts:
            for q in _made(p).parts:
                if any(w in q.name for w in FREE):
                    continue
                V = q.V
                out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .25 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
                assert out.max() < .2, (length, p.module.id, q.name, round(float(out.max()), 2), V[out.argmax()].round(1).tolist())


@pytest.mark.parametrize("length", (16.5, 25.5, 45, 58.8, 62))
def test_triangles(length):
    sp = B.new("offshore", design=ME, length=length)
    for level, most in (("close", 400000), ("near", 80000), ("light", 8000), ("far", 400)):
        assert 0 < kit.triangles(F.make(sp, level).parts) <= most, level


def test_nothing_of_a_cable_layer_on_her():
    for n in (25.5, 58.8):
        words = " ".join(f"{p.module.id} {p.module.label} " + " ".join(q.name for q in _made(p).parts) for p in _lay(ME, length=n).pieces()).lower()
        for w in ("carousel", "tensioner", "chute", "quadrant", "cable reel", "cable tank", "plough", "trench"):
            assert w not in words, w


def test_her_sizes_are_those_of_real_ones():
    """Hull, beam, how far the ladder stands out, weight: against six real ones (sheets linked in the task's report)."""
    for hull, beam, over, tonnes in ((16.5, 6.0, 26.0, 55), (19.8, 7.05, 30.8, 97), (25.5, 7.95, 38.5, 140), (33, 8.8, 49.0, 237), (49.3, 10.5, 61.2, 535), (58.8, 10.5, 70.0, 645)):
        L = _lay(ME, length=hull)
        parts, _m = _drawn(ME, hull)
        x = np.concatenate([q[3][:, 0] for q in parts])
        assert abs(L.beam - beam) < .05 and abs((x.max() - x.min()) - over) < .09 * over, (hull, L.beam, x.max() - x.min())
        assert .80 * tonnes < L.light < 1.2 * tonnes <= 1.25 * L.weight, (hull, L.light, L.weight, tonnes)


@pytest.mark.parametrize("length", TRY)
def test_the_cutter_reaches_the_depth_asked_for(length):
    deep = _lay(ME, length=length).form.plan.dig
    for d in (.5 * deep, deep):
        L = _lay(ME, length=length, ends=[["cutter_ladder", {"state": "dig", "depth": d}], ["spuds", {}]])
        p = _pieces(L, "cutter_ladder")[0]
        low = min(float(q.V[:, 2].min()) for q in _made(p).parts if q.name == "CUTTER BLADE") + p.at[2]
        assert abs(-low - d) < .12 * d and L.gm > .3, (length, d, low)


@pytest.mark.parametrize("length", TRY)
def test_the_ladder_swings_down_through_the_opening_without_touching(length):
    parts, moves = _drawn(ME, length, ends=[["cutter_ladder", {"wires": "no"}], ["spuds", {}]])
    mine = {"ladder", "cutter"}
    m = moves["ladder"]
    for f in (0, .1, .25, .5, .75, 1):
        Q = _where(parts, moves, {"ladder": m.lo + f * (m.hi - m.lo)})
        got = {g for g in _meet([q for q in Q if q[2] in mine], [q for q in Q if q[2] not in mine]) if not ("HINGE" in g[0] + g[1] or g[1] in ("SUCTION HOSE", "PIPE SOCKET") and g[0] in ("SUCTION PIPE", "PIPE BALL") or g == ("OIL PIPE", "OIL HOSE"))}
        assert not got, (length, f, got)
    for a in (0, 25, 50):                                               # the cutter goes round: only its shaft is held
        Q = _where(parts, moves, {"cutter": a})
        got = {g for g in _meet([q for q in Q if q[2] == "cutter"], [q for q in Q if q[2] == "ladder"]) if g[0] != "CUTTER SHAFT"}
        assert not got, (length, a, got)


@pytest.mark.parametrize("length", TRY)
def test_the_spuds_go_down_and_the_carriage_along(length):
    parts, moves = _drawn(ME, length)
    names = [n for n in ("spud_work", "spud_step") if n in moves]
    assert len(names) == 2 and ("spud_carriage" in moves) == (length >= 30)
    for f in (0, .3, .7, 1):
        pose = {n: moves[n].lo + f * (moves[n].hi - moves[n].lo) for n in names + [n for n in ("spud_carriage",) if n in moves]}
        pins = [n for n in moves if n.startswith("pin_")]
        assert len(pins) == 2, "towed: a pin holds each spud"
        pose.update({n: moves[n].hi for n in pins})                     # first the pins come out
        Q = _where(parts, moves, pose)
        for n in names:
            got = _meet([q for q in Q if q[2] == n], [q for q in Q if q[2] != n])
            assert not got, (length, f, n, got)
        got = {g for g in _meet([q for q in Q if q[2] == "spud_carriage"], [q for q in Q if q[2] not in ("spud_carriage", "spud_work")]) if "RAIL" not in g[1] and "WIRE" not in g[1]}
        assert not got, (length, f, got)
    low = _where(parts, moves, {n: moves[n].lo for n in names})
    deep = _lay(ME, length=length).form.plan.dig
    assert min(float(q[3][:, 2].min()) for q in low if q[2] == "spud_work") < -deep, "she can stand where she digs deepest"


@pytest.mark.parametrize("length", (33, 41, 49.3, 58.8))
def test_booms_and_crane_turn_free(length):
    parts, moves = _drawn(ME, length)
    todo = [n for n in moves if n.startswith(("anchor_boom", "pillar_jib"))]
    assert len(todo) == (3 if length >= 45 else 1)
    for n in todo:
        m = moves[n]
        for a in np.linspace(m.lo, m.hi, 13):
            Q = _where(parts, moves, {n: float(a)})
            got = {g for g in _meet([q for q in Q if q[2] == n], [q for q in Q if q[2] != n]) if g[1] not in ("BOOM MAST", "PILLAR", "PILLAR RING")}
            assert not got, (length, n, round(float(a)), got)


@pytest.mark.parametrize("length", (25.5, 33, 49.3, 58.8))
def test_stairs_lead_through_openings(length):
    parts, _m = _drawn(ME, length)
    mine = [p for p in parts if p[0].startswith("cutter_house")]
    got = _meet([p for p in mine if p[1] == "STEP"], [p for p in parts if p[1] not in ("STEP", "STAIR", "STAIR RAIL")])
    assert not got, (length, got)


@pytest.mark.parametrize("length", TRY)
def test_nothing_of_one_piece_runs_through_another(length):
    """Rooms are boxes: here the shapes themselves. Only what is bolted on her touches her deck, and a pipe goes on where the next one ends."""
    parts, _m = _drawn(ME, length)
    who = sorted({p[0] for p in parts if not p[0].startswith("pontoon")})
    for i, a in enumerate(who):
        for b in who[i + 1:]:
            got = {g for g in _meet([p for p in parts if p[0] == a], [p for p in parts if p[0] == b]) if not (g[0] == g[1] == "DISCHARGE PIPE")}
            assert not got, (length, a, b, got)


def test_a_ladder_needs_an_opening():
    with pytest.raises(ValueError, match="opening"):
        B.new("offshore", design=ME, length=60, hull="one", house="none", deck="none", ends=[["cutter_ladder", {}]])
    p = _lay(ME, length=25.5).form.plan
    q = CL.sizes(_pieces(_lay(ME, length=25.5), "cutter_ladder")[0].v)["p"]
    assert q.cuts() == p.cuts() and abs(q.tall - p.tall) < 1e-6, "hull and ladder read the same plan"


# ------------------------------------------------------------------------------- what someone who did not build her found
@pytest.mark.parametrize("length", (16.5, 25.5, 33, 41, 58.8))
def test_no_pipe_is_bent_sharper_than_a_pipe_can_be(length, monkeypatch):
    got = []
    real = D.tube

    def tube(name, mat, P, r, *own, **more):
        if name in ("DISCHARGE PIPE", "SUCTION PIPE"):
            got.append((name, np.asarray(P, float), r))
        return real(name, mat, P, r, *own, **more)
    monkeypatch.setattr(D, "tube", tube)
    for own in ({}, {"deck_kind": "housed"}, {"deck_kind": "below"}):
        for p in _lay(ME, length=length, **own).puts:
            p.module.make(p.v)
    assert {g[0] for g in got} == {"DISCHARGE PIPE", "SUCTION PIPE"}
    for name, P, r in got:
        for a, b, c in zip(P, P[1:], P[2:]):
            area = np.linalg.norm(np.cross(b - a, c - a))
            if area > 1e-6:
                R = np.linalg.norm(b - a) * np.linalg.norm(c - b) * np.linalg.norm(c - a) / (2 * area)
                assert R > 1.4 * r, (length, name, round(float(R), 2), r)


@pytest.mark.parametrize("length", TRY)
def test_the_pipe_stays_on_when_the_ladder_swings(length):
    """The ball at the end of the ladder's pipe lies in the line of its hinge, in the mouth of the pipe that is fast to her."""
    parts, moves = _drawn(ME, length, ends=[["cutter_ladder", {"wires": "no"}], ["spuds", {}]])
    m = moves["ladder"]
    for a in (m.lo, m.hi):
        Q = _where(parts, moves, {"ladder": a})
        ball, mouth = (np.concatenate([q[3] for q in Q if q[1] == n]) for n in ("PIPE BALL", "PIPE SOCKET"))
        c = (ball.min(0) + ball.max(0)) / 2
        assert np.linalg.norm(c - np.array(m.at)) < .06 and 0 < c[0] - mouth[:, 0].max() < .5 and abs(c[2] - mouth[:, 2].mean()) < .06, (length, a)


@pytest.mark.parametrize("length", (16.5, 38, 58.8))
def test_everything_stands_on_the_same_ground(length):
    for d in (4, 8):
        L = _lay(ME, length=length, ends=[["cutter_ladder", {"state": "dig", "depth": d}], ["spuds", {"down": "work"}]])
        ladder, spuds = _pieces(L, "cutter_ladder")[0], _pieces(L, "spuds")[0]
        assert abs(spuds.v.ground - d) < 1e-6, "her spuds stand on the ground the ladder digs at"
        z = [float(q.V[:, 2].min()) + ladder.at[2] for q in _made(ladder).parts if q.name == "SIDE ANCHOR"]
        assert z and all(-d - 1.0 < q for q in z) and min(z) < -d + .1, (length, d, min(z))


@pytest.mark.parametrize("length", (16.5, 25.5, 31, 38, 45, 58.8))
def test_doors_open_and_the_crew_stands_in_nothing(length):
    for own in ({}, {"deck_kind": "housed"}):
        for i in ("cutter_house", "cutter_deck"):
            p = _pieces(_lay(ME, length=length, **own), i)[0]
            m = _made(p)
            rest = [q for q in m.parts if q.name not in ("WALL", "STEP", "STAIR", "STAIR RAIL", "HOUSING BAND")]
            for kind, _own, P in m.many:
                for x, y, z, a in np.asarray(P).reshape(-1, 4) if kind in ("door", "person") else ():
                    c, s = math.cos(a), math.sin(a)
                    box = (.06, .55, -.33, .33, .30, 1.85) if kind == "door" else (-.10, .10, -.17, .17, .20, 1.70)
                    for q in rest:
                        V = np.concatenate([q.V, q.V[q.T].mean(1)]) - (x, y, z)
                        V = np.column_stack([c * V[:, 0] + s * V[:, 1], -s * V[:, 0] + c * V[:, 1], V[:, 2]])
                        hit = np.all([V[:, k // 2] > box[k] if k % 2 == 0 else V[:, k // 2] < box[k] for k in range(6)], 0)
                        assert not hit.any(), (length, own, i, kind, q.name, (x, y, z), V[hit][0].round(2))


def test_a_house_too_tall_for_her_is_refused():
    with pytest.raises(ValueError, match="too tall"):
        B.new("offshore", design=ME, length=20, house_floors=3)
    assert not _lay(ME, length=33, house_floors=3).clashes


@pytest.mark.parametrize("length", (16.5, 41, 58.8))
def test_from_far_away_her_frame_is_a_frame(length):
    m = F.make(B.new("offshore", design=ME, length=length), "far")
    top = max(q.V[:, 2].max() for q in m.parts)
    assert kit.triangles(m.parts) <= 400 and {"workgear", "workpipe", "white"} <= {q.mat for q in m.parts}
    assert abs(top - max(q.V[:, 2].max() for q in F.make(B.new("offshore", design=ME, length=length), "near").parts)) < 1.0


def test_rails_stand_at_the_opening():
    parts, _m = _drawn(ME, 58.8)
    p = _lay(ME, length=58.8).form.plan
    P = np.concatenate([q[3] for q in parts if q[1] == "RAIL POST"])
    for y in (p.gap + .16, -p.gap - .16):
        near = P[np.abs(P[:, 1] - y) < .05]
        assert np.ptp(near[:, 0]) > .6 * p.slot, "along the opening for the ladder"
    a = p.carriage[0] - p.length / 2
    assert (np.abs(P[:, 0] - (a - .35)) < .05).any(), "round the spud's slot"


# ------------------------------------------------------------------------------------------------- round 2: what an engineer would see that cannot work
PUMPED = {"ends": [["cutter_ladder", {"state": "dig", "pump": "yes"}], ["spuds", {"down": "work"}]]}


def _ropes(monkeypatch, length, **own):
    """{name of a rope: [its points, …]} as they are laid."""
    got = {}
    real = RV.rope
    monkeypatch.setattr(RV, "rope", lambda name, P, *a, **b: got.setdefault(name, []).append(np.asarray(P, float)) or real(name, P, *a, **b))
    for p in _lay(ME, length=length, **own).puts:
        p.module.make(p.v)
    return got


@pytest.mark.parametrize("length", (16.5, 33, 49.3, 58.8))
def test_ropes_lie_round_their_wheels(length, monkeypatch):
    """No rope has a kink: it meets each wheel where it touches it. Four parts of one rope carry the ladder."""
    for own in ({}, PUMPED if length >= 40 else {"ends": [["cutter_ladder", {"state": "dig"}], ["spuds", {}]]}):
        got = _ropes(monkeypatch, length, **own)
        assert {"HOIST ROPE", "SIDE WIRE", "SPUD SLING"} <= set(got) and ("BOOM ROPE" in got) == (length >= 45)
        for name, all_ in got.items():
            for P in all_:
                d = np.diff(P, axis=0)
                d /= np.linalg.norm(d, axis=1)[:, None]
                if len(d) > 1:
                    turn = np.degrees(np.arccos(np.clip((d[:-1] * d[1:]).sum(1), -1, 1)))
                    assert turn.max() < 24, (length, name, float(turn.max()))
        P, = got["HOIST ROPE"]
        mid = (P[-1][2] + P[:, 2].min()) / 2
        falls = sum((a[2] - mid) * (b[2] - mid) < 0 for a, b in zip(P[1:], P[2:]))
        assert falls == 4, (length, falls)


def test_the_pump_in_the_ladder_takes_all_that_comes(monkeypatch):
    """The suction pipe ends at the pump's eye and another begins at its side: none runs through it. A small ladder has no room for a pump, and says so."""
    got = []
    real = D.tube
    monkeypatch.setattr(D, "tube", lambda name, mat, P, *a, **b: (name == "SUCTION PIPE" and got.append(np.asarray(P, float))) or real(name, mat, P, *a, **b))
    p = _lay(ME, length=58.8).form.plan
    for pumped, n in ((False, 1), (True, 2)):
        got.clear()
        names = {q.name for q in CG.ladder(p, "ladder", "cutter", pumped)[0]}
        assert len(got) == n and ("LADDER PUMP" in names) == pumped == ("PUMP MOTOR" in names)
    x = CH.pump_place(p)[0]
    fore, aft = sorted(got, key=lambda P: -P[:, 0].mean())
    assert fore[:, 0].min() > x + .2 and aft[:, 0].max() < x + .6
    with pytest.raises(ValueError, match="40 m or more"):
        _lay(ME, length=25.5, ends=[["cutter_ladder", {"pump": "yes"}], ["spuds", {}]])


@pytest.mark.parametrize("length", (49.3, 58.8))
def test_a_boom_leaves_its_rest_when_the_jaw_is_down(length):
    parts, moves = _drawn(ME, length)
    boom, jaw = moves["anchor_boom"], moves["boom_jaw"]
    own = [q for q in parts if q[0].startswith("anchor_booms") and q[0].endswith("p")]
    way = 1 if boom.hi > -boom.lo else -1
    hits = lambda a, j: {g for g in _meet(*[[q for q in _where(own, moves, {"anchor_boom": a, "boom_jaw": j}) if (q[2] == "anchor_boom") == b] for b in (True, False)]) if "MAST" not in g[1]}      # noqa: E731
    for a in np.arange(0, 12.1, .5):
        assert not hits(way * float(a), jaw.hi), (length, a, hits(way * float(a), jaw.hi))
    assert any(any("JAW" in h[1] for h in hits(way * float(a), 0)) for a in np.arange(.5, 6, .5)), "with the jaw up it is held"
    for j in np.linspace(0, jaw.hi, 8):
        assert not {h for h in hits(0.0, float(j))}, (length, j)


def test_wheels_run_on_the_rails_and_spuds_know_how_far_down():
    for length in (33, 41, 49.3, 58.8):
        lay = _lay(ME, length=length, ends=[["cutter_ladder", {}], ["spuds", {"down": "work", "ground": 32}]])
        p = next(q for q in lay.puts if q.module.id == "spuds")
        m = p.module.make(p.v)
        of = lambda n: np.concatenate([q.V for q in m.parts if q.name == n])                             # noqa: E731
        assert abs(of("CARRIAGE WHEEL")[:, 2].min() - of("CARRIAGE RAIL")[:, 2].max()) < .004, length
        assert abs(m.moves["spud_work"].lo) < 1e-6, "in the deepest ground it stands as low as it can be let down"


def test_the_floating_pipe_lies_in_the_water():
    lay = _lay(ME, length=49.3, stands=[["floating_pipe", {}]])
    p = next(q for q in lay.puts if q.module.id == "floating_pipe")
    P, _s = CB._float_line(p.v)
    plan = lay.form.plan
    assert abs(P[0, 2] - plan.outlet[2]) < 1e-6 and abs(P[-1, 2] + plan.tall + .02) < 1e-6
    d = P[1] - P[0]
    assert abs(d[2] / d[0]) < .05, "it leaves the joint in the joint's own line"


def test_who_cuts_sees_the_cut_the_depth_and_the_pump():
    names = [q[1] for q in _drawn(ME, 49.3)[0]]
    assert {"SCREEN FAN", "SCREEN GROUND", "SCREEN DIAL", "SCREEN LADDER"} <= set(names)


@pytest.mark.parametrize("length", (16.5, 25.5, 41, 58.8))
def test_what_moves_is_there_at_every_level(length):
    """A part that moves keeps something to move at Close-up, Normal and Light: else a film loses it when the level changes."""
    from test_ship_dredge import _lay as lay_
    for own in ({}, {"stands": [["floating_pipe", {}]]}, {"ends": [["cutter_ladder", {}], ["spuds", {"down": "none"}]]}):
        L = lay_(ME, length=length, **own)
        want = None
        for level in ("close", "near", "light"):
            m = F.make(L.sp, level)
            nodes = {q.node for q in m.parts}
            assert set(m.moves) <= nodes, (length, level, set(m.moves) - nodes)
            want = want or set(m.moves)
            assert set(m.moves) == want, (length, level, set(m.moves) ^ want)


@pytest.mark.parametrize("length", (16.5, 25.5, 41, 58.8))
def test_a_side_wire_stays_whole_while_the_ladder_swings(length, monkeypatch):
    """One piece of it is fast to her, the other to the ladder: at every slope they meet on the wheel in the line of the hinge."""
    got = []
    real = RV.rope
    monkeypatch.setattr(RV, "rope", lambda name, P, r, node="body", mat="steel": (name == "SIDE WIRE" and got.append((node, np.asarray(P, float)))) or real(name, P, r, node, mat))
    lay = _lay(ME, length=length)
    p = next(q for q in lay.puts if q.module.id == "cutter_ladder")
    mv = p.module.make(p.v).moves["ladder"]
    mine, hers = [P for n, P in got if n == "body"], [P for n, P in got if n == "ladder"]
    assert len(mine) == len(hers) == 2
    for a in np.linspace(mv.lo, mv.hi, 13):
        R = D.about((0, 1, 0), float(a))
        for A, B_ in zip(mine, hers):
            Q = (B_ - mv.at) @ R.T + mv.at
            t = np.linspace(0, 1, 40)[:, None]
            line = np.concatenate([u + (w - u) * t for u, w in zip(Q, Q[1:])])
            assert np.linalg.norm(line - A[-1], axis=1).min() < .02, (length, float(a))
