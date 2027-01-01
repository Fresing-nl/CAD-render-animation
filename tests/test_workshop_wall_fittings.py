"""Task 0860c: the small things outside a workshop (``core/workshop_wall_fittings.py``). Pure Python + NumPy, no Blender. The main
check does not trust the module's own boxes: every triangle it draws must lie in the box it says it takes, and no
triangle of the rest of the workshop – walls, roofs, gutters, doors, canopies, docks, steps, solar panels – may reach into
one, over 210 generated halls.

    ~/venv/bin/python -m pytest -q tests/test_workshop_wall_fittings.py
"""

from __future__ import annotations

SECS = 95      # until a run has recorded it (task 1022)

import itertools

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_gen as G
from fresing_render.core import workshop_outside as OUT
from fresing_render.core import workshop_sets as WS
from fresing_render.core import workshop_wall_fittings as S

KINDS = ("shed", "small", "machine", "fabrication", "assembly", "warehouse", "shipyard")
GROUND = ("floor ", "apron ", "yard ", "small ", "lamps ", "markings")


def hall(kind="machine", size="M", n=3, amount="many", **kw):
    ws = G.make(kind, size, n).ws
    S.put(ws, amount, **kw)
    return ws


def triangles(part):
    out = []
    for V, *_ in part.faces():
        out += [(V[0], V[i], V[i + 1]) for i in range(1, len(V) - 1)]
    return np.asarray(out, float).reshape(-1, 3, 3)


def in_box(tris, ring, z0, z1, shrink=0.006):
    """Which triangles reach into the upright box over ``ring`` (made ``shrink`` smaller)? Separating axes."""
    ring = np.asarray(ring, float)
    c = np.array([*ring.mean(axis=0), (z0 + z1) / 2])
    a, b = ring[1] - ring[0], ring[2] - ring[1]
    la, lb = np.linalg.norm(a), np.linalg.norm(b)
    M = np.array([[*(a / la), 0.0], [*(b / lb), 0.0], [0.0, 0.0, 1.0]])
    h = np.maximum(np.array([la, lb, z1 - z0]) / 2 - shrink, 1e-4)
    P = (tris - c) @ M.T
    lo, hi = P.min(axis=1), P.max(axis=1)
    hit = ((lo < h) & (hi > -h)).all(axis=1)
    if not hit.any():
        return hit
    idx = np.nonzero(hit)[0]
    Q = P[idx]
    E = np.stack([Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 1], Q[:, 0] - Q[:, 2]], axis=1)
    N = np.cross(E[:, 0], E[:, 1])
    ok = np.abs((N * Q[:, 0]).sum(1)) <= (np.abs(N) * h).sum(1)
    for e, k in itertools.product(range(3), range(3)):
        ax = np.cross(np.eye(3)[k], E[:, e])
        d = np.einsum("nij,nj->ni", Q, ax)
        r = (np.abs(ax) * h).sum(1)
        ok &= (d.min(1) <= r + 1e-12) & (d.max(1) >= -r - 1e-12)
    hit[idx] = ok
    return hit


def faults(ws):
    """[(kind, what it meets)] – by the triangles as drawn."""
    T = W._Topo(ws)
    out = []
    parts = {n: triangles(p) for n, p in W.parts(ws).items() if not n.startswith(GROUND) and p.N}
    for key, _rid in S._wanted(T):
        S.build(T, key)
        B = S.layout(T, key)
        for it in B.items:
            pts = np.asarray(S._draw(B, it).V)
            held = np.zeros(len(pts), bool)
            for ring, z0, z1 in it.solid:                   # what it draws lies in what it says it takes
                r = np.asarray(ring)
                a, b = r[1] - r[0], r[3] - r[0]
                q = pts[:, :2] - r[0]
                s, t = q @ a / (a @ a), q @ b / (b @ b)
                e = 0.012
                held |= (s > -e / np.linalg.norm(a)) & (s < 1 + e / np.linalg.norm(a)) & (t > -e / np.linalg.norm(b)) \
                    & (t < 1 + e / np.linalg.norm(b)) & (pts[:, 2] > z0 - e) & (pts[:, 2] < z1 + e)
            if not held.all():
                p = pts[~held][0]
                out.append((it.kind, f"draws outside its box at {p.round(3)} of {it.where}"))
            for name, tris in parts.items():
                if it.kind == "pipe_feet" and name.startswith(("trim ", "flashings ")) or \
                        it.kind == "corners" and name.startswith("flashings "):
                    continue                                # they stand round their own pipe, over the corner's flashing
                if len(it.solid) == 1 and it.where in T.shape_of and name.startswith(("roof ", "trim ", "steel ")):
                    if name.split()[1] == it.where:
                        continue                            # it stands on this roof (its box is level, the roof slopes)
                for ring, z0, z1 in it.solid:
                    if in_box(tris, ring, z0, z1).any():
                        out.append((it.kind, f"{name} at {np.mean(ring, axis=0).round(1)} {z0:.1f}–{z1:.1f}"))
                        break
        for a, b in itertools.combinations(B.items, 2):     # nor two of them
            if {a.kind, b.kind} == {"corners"}:
                continue
            for (r0, l0, h0), (r1, l1, h1) in itertools.product(a.solid, b.solid):
                if l0 < h1 - 1e-6 and l1 < h0 - 1e-6 and OUT.MZ._overlap(r0, r1):
                    out.append((a.kind, f"meets {b.kind} in {a.where}"))
        for o in T.openings:                                # the way out of every door, as wide as the door
            P = OUT.place(T, o)
            if P is None or o.kind == "window":
                continue
            deep, h = S.WAY[o.kind], o.width / 2
            way = [P.p(x, y)[:2] for x, y in ((-h, 0.01), (h, 0.01), (h, deep), (-h, deep))]
            for it in B.items:
                if any(z0 < P.level + P.sill + P.high - 0.01 and z1 > P.level + 0.06 and OUT.MZ._overlap(way, ring)
                       for ring, z0, z1 in it.solid):
                    out.append((it.kind, f"stands in the way of {o.id}"))
    return out


def check_thirty_halls(kind):
    wrong, most = [], 0
    for n in range(30):
        ws = hall(kind, "SML"[n % 3], n + 1, "many" if n % 2 else "some")
        wrong += [(n + 1, *f) for f in faults(ws)]
        p = W.parts(ws, only=[x for x in W.part_names(ws) if x.startswith("small ")])
        most = max(most, sum(q.tris() for q in p.values()) + S.LAMP_TRIS * sum(map(len, S.lamps(ws).values())))
    assert not wrong, wrong[:12]
    assert 0 < most <= S.MOST_TRIS


@pytest.mark.parametrize("kind", KINDS[:4])
def test_thirty_halls_of_a_kind_nothing_in_a_way_nothing_through_anything(kind):
    check_thirty_halls(kind)


def small(ws):
    return W.parts(ws, only=[n for n in W.part_names(ws) if n.startswith("small ")])


def rectangle(**kw):
    ws = W.rectangle(24.0, 14.0, eaves=kw.pop("eaves", 6.0), roof=kw.pop("roof", "pitched"), doors=False)
    ws.add_opening("wAB", 6.0, "roller", width=4.0, height=4.2)
    ws.add_opening("wAB", 15.0, "door")
    S.put(ws, "many", **kw)
    return ws


@pytest.mark.parametrize("roof", ["flat", "pitched", "mono", "sawtooth", "barrel", "hipped", "monitor", "butterfly", "uneven"])
@pytest.mark.parametrize("gutters", W.GUTTERS)
def test_every_roof_with_canopies_docks_and_steps(roof, gutters):
    ws = rectangle(roof=roof)
    r = ws.rooms[0]
    r.gutters, r.level, r.roof_lights = gutters, 0.4, 2
    ws.openings[0].more = {"dock": "ramp"}
    ws.openings[1].more = {"canopy": "flat", "steps": "front"}
    S.put(ws, "many")
    assert small(ws) and not faults(ws)


def test_a_door_that_opens_outwards_and_a_second_building_close_by():
    ws = rectangle()
    ws.openings[1].flip = True
    ws.openings[1].more = {"swing": 170.0}
    a = [ws.add_node(x, y) for x, y in ((6.0, -4.5), (18.0, -4.5), (18.0, -1.2), (6.0, -1.2))]
    for i in range(4):
        ws.add_wall(a[i], a[(i + 1) % 4], 0.3)
    S.put(ws, "many")
    assert len(small(ws)) == 2 and not faults(ws)


def test_none_and_simple_draw_nothing_and_an_older_workshop_stays_as_it_was():
    ws = G.make("machine", "M", 3).ws
    assert not small(ws) and not S.lamps(ws)
    S.put(ws, "many")
    assert small(ws)
    assert not [n for n in W.part_names(ws, "simple") if n.startswith("small ")]
    S.put(ws, "none")
    assert not small(ws) and all(S.KEY not in r.more for r in ws.rooms)
    for rubbish in (5, "many", {"amount": 3}, {"amount": "some", "off": 4, "sign": "x"}, {"amount": "some", "sign": {"logo": "a"}}):
        ws.rooms[0].more[S.KEY] = rubbish
        W.parts(ws)
    with pytest.raises(W.WorkshopError):
        S.put(ws, "lots")
    with pytest.raises(W.WorkshopError):
        S.put(ws, off=("doors",))


def test_ticks_amounts_and_the_same_every_time():
    def kinds(ws):
        T = W._Topo(ws)
        return [it.kind for it in S.layout(T, S._wanted(T)[0][0]).items]
    ws = hall("assembly", "L", 4)
    many = kinds(ws)
    assert set(many) >= set(S.KINDS) - {"trays", "hatch", "pipe_feet"}      # (this roof has no downpipes)
    again = W.from_data(W.to_data(ws))
    assert small(again).popitem()[1].V == small(ws).popitem()[1].V
    S.put(ws, "some")
    assert len(kinds(ws)) < len(many)
    for k in S.KINDS:
        S.put(ws, "many", off=(k,))
        assert k not in kinds(ws)
    S.put(ws, off=())
    assert kinds(ws) == many
    assert all(r.more[S.KEY] == ws.rooms[0].more[S.KEY] for r in ws.rooms)      # one choice per building


def test_a_lamp_over_every_door_that_has_room():
    for kind in KINDS:
        ws = hall(kind, "M", 5, "some")
        T = W._Topo(ws)
        out = [o for o in T.openings if o.kind != "window" and OUT.place(T, o) is not None]
        lamps = [it for it in S.layout(T, S._wanted(T)[0][0]).items if it.kind == "door_lamps"]
        assert len(lamps) == len(out)


def test_a_keep_out_is_kept_clear():
    ws = rectangle()
    zone = [(-3.0, -3.0), (12.0, -3.0), (12.0, 17.0), (-3.0, 17.0)]
    S.KEEP_OUT.append(lambda T: [(zone, 0.0, 9.0)])
    try:
        T = W._Topo(ws)
        items = S.layout(T, S._wanted(T)[0][0]).items
        assert items and not any(OUT.MZ._overlap(zone, ring) for it in items for ring, *_ in it.solid)
    finally:
        S.KEEP_OUT.pop()


def test_changes_name_every_part_that_differs():
    ws = hall("machine", "M", 6)
    for step in ("door", "corner", "eaves", "door more"):
        before = W.parts(ws)
        was = W.topology(ws)
        if step.startswith("door"):
            o = next(o for o in ws.openings if o.kind == "door")
            o.at += 0.8
            if step == "door more":
                o.more = {"canopy": "flat"}
            named = W.changes(ws, opening=o.id, was=was)
        elif step == "corner":
            n = ws.rooms[0].nodes[0]
            ws.nodes[n] = (ws.nodes[n][0] - 0.7, ws.nodes[n][1])
            named = W.changes(ws, node=n, was=was)
        else:
            ws.rooms[0].eaves += 0.5
            named = W.changes(ws, room=ws.rooms[0].id, was=was)
        now = W.parts(ws)
        differ = {n for n in now if n not in before or before[n].V != now[n].V or before[n].K != now[n].K}
        assert differ <= named, (step, differ - named)
        assert any(n.startswith("small ") for n in named)


def test_the_letters_read_from_outside():
    """The first letter stands left of the last one, seen from outside, on every wall."""
    ws = rectangle()
    T = W._Topo(ws)
    for F in S.layout(T, S._wanted(T)[0][0]).faces:
        a, b = F.p(0.0, 0.0), F.p(1.0, 0.0)
        right = (-F.n[1], F.n[0])                           # looking at the wall from outside (along -n), z up
        assert (b[0] - a[0]) * right[0] + (b[1] - a[1]) * right[1] > 0.99
        part = W.Part()
        S.Pen(part, F).text("L", 1.0, 1.0, 0.5, 0.05, "")
        for V, *_ in part.faces():
            n = np.cross(np.subtract(V[1], V[0]), np.subtract(V[2], V[0]))
            assert n[0] * F.n[0] + n[1] * F.n[1] > 0        # its faces look out
