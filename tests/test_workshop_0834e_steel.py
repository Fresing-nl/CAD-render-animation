"""Task 0834e: roof steel inside the room's outline, its inner corners carried, and steel in a door's way said
(findings B7 and B9 of 0829b, ``tasks/0829/b/workshop/s3_steel_L.py`` and ``s12_steel_doors.py``).

The steel is judged by its built mesh, never by ``workshop_steel``'s own arithmetic."""

import math
import random

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_doors as D
from fresing_render.core import workshop_presets as P
from fresing_render.core import workshop_roofs as R
from fresing_render.core import workshop_steel as ST

ROOFS = ("flat", "pitched", "mono", "sawtooth") + tuple(R.KINDS)
IN = 0.10      # m inside the walls' middle lines (30 cm thick): a truss's end post reaches 2.5 cm into a wall, unseen
SHAPES = {
    "L": [(0, 0), (30, 0), (30, 10), (12, 10), (12, 24), (0, 24)],
    "T": [(0, 0), (36, 0), (36, 11), (24, 11), (24, 26), (12, 26), (12, 11), (0, 11)],
    "U": [(0, 0), (36, 0), (36, 26), (25, 26), (25, 12), (11, 12), (11, 26), (0, 26)],
    "plus": [(12, 0), (24, 0), (24, 10), (36, 10), (36, 20), (24, 20), (24, 30), (12, 30), (12, 20), (0, 20), (0, 10),
             (12, 10)],
    "cut corner": [(0, 0), (30, 0), (30, 12), (22, 20), (0, 20)],
    "slanted notch": [(0, 0), (32, 0), (32, 20), (19, 20), (16, 12), (12, 20), (0, 20)],
}


def poly(points, roof="flat", steel="trusses", eaves=7.0, turn=0.0, columns="walls", pitch=None, **room):
    ws = W.Workshop(name="Hall")
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    n = [ws.add_node(c * x - s * y, s * x + c * y) for x, y in points]
    for i in range(len(n)):
        ws.add_wall(n[i], n[(i + 1) % len(n)], 0.3, sync=False)
    ws.sync_rooms()
    r = ws.rooms[0]
    lo, hi = W.PITCH_RANGE.get(roof, (6.0, 6.0))
    r.eaves, r.roof, r.columns, r.steel = eaves, roof, columns, steel
    r.pitch = min(max(12.0, lo), hi) if pitch is None else pitch
    for k, v in room.items():
        setattr(r, k, v)
    return ws


def points(part) -> np.ndarray:
    return np.asarray(part.arrays()["co"], float).reshape(-1, 3)


def outline(ws) -> list:
    return W.layout(ws)[0].outline


def depth_inside(line, x, y) -> float:
    """How far (x, y) lies inside the outline (less than 0: outside)."""
    d = min(W._seg_dist(x, y, *line[i], *line[(i + 1) % len(line)]) for i in range(len(line)))
    return d if W._point_in(line, x, y) else -d


def inner_corners(line) -> list:
    out = []
    for i in range(len(line)):
        (ax, ay), (bx, by), (cx, cy) = line[i - 1], line[i], line[(i + 1) % len(line)]
        if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) < -1e-6:
            out.append((bx, by))
    return out


def test_the_finding_an_l_shaped_hall_has_no_steel_outside():
    """B7: 720 of 2,472 points of the trusses up to 13.9 m outside the hall, nothing said."""
    for roof in ("flat", "pitched", "sawtooth"):
        ws = poly(SHAPES["L"], roof)
        ws.rooms[0].steel = ST.default_steel(ws, ws.rooms[0].id)
        line = outline(ws)
        co = points(W.parts(ws)["steel r1"])
        assert len(co) > 500 and min(depth_inside(line, x, y) for x, y, _z in co) > IN, roof


@pytest.mark.parametrize("shape", list(SHAPES))
def test_steel_stays_between_the_walls_in_every_shape(shape):
    """Every kind of steel under every roof: between the walls' faces and under the roof, on both sides of the room."""
    for k, roof in enumerate(ROOFS):
        for steel in W.STEELS[1:]:
            ws = poly(SHAPES[shape], roof, steel, turn=(0.0, 33.0)[k % 2])
            T = W._Topo(ws)
            fr, line = T.shapes[0].frame, outline(ws)
            co = points(W.parts(ws, only=["steel r1"])["steel r1"])
            assert min(depth_inside(line, x, y) for x, y, _z in co[::3]) > IN, (roof, steel)
            assert all(z <= fr.under_at(x, y) + 2e-3 for x, y, z in co[::3]), (roof, steel)


@pytest.mark.parametrize("steel", W.STEELS[1:])
def test_an_inner_corner_is_carried(steel):
    """Steel passes over each inner corner's place or ends right at it, and a column stands under it there."""
    for shape in ("L", "T", "U", "plus", "slanted notch"):
        for columns in ("walls", "grid", "none"):
            ws = poly(SHAPES[shape], "flat", steel, columns=columns)
            corners = inner_corners(outline(ws))
            assert len(corners) == {"L": 1, "T": 2, "U": 2, "plus": 4, "slanted notch": 1}[shape]
            parts = W.parts(ws)
            tri = parts["steel r1"]
            for c in corners:
                # sampled along the members' long edges: something of a member within half a metre of the corner
                assert near(tri, c, 0.55), (shape, columns, c)
                cols = [q for q in W.column_points(ws, "r1") if math.hypot(q[0] - c[0], q[1] - c[1]) < 0.75]
                assert len(cols) == (0 if columns == "none" else 1), (shape, columns, c, cols)
                if cols:
                    x, y, top = cols[0]
                    assert depth_inside(outline(ws), x, y) > 0.2
                    assert 7.0 - 2.6 < top < 7.0 - 0.3             # under the steel, not through it to the roof


def near(part, c, reach) -> bool:
    for pts, *_ in part.faces():
        for (ax, ay, _z), (bx, by, _z2) in zip(pts, pts[1:] + pts[:1]):
            if W._seg_dist(c[0], c[1], ax, ay, bx, by) < reach:
                return True
    return False


# ---------------------------------------------------------------------------------------------------------- the doors

def along_edges(part, step=0.04) -> np.ndarray:
    """Points every ``step`` along every edge of the mesh."""
    p, q = [], []
    for pts, *_ in part.faces():
        p += pts
        q += pts[1:] + pts[:1]
    p, q = np.asarray(p, float), np.asarray(q, float)
    n = np.maximum(np.ceil(np.linalg.norm(q - p, axis=1) / step).astype(int), 1)
    k = np.concatenate([np.arange(m) / m for m in n])
    return np.repeat(p, n, axis=0) + (np.repeat(q - p, n, axis=0) * k[:, None])


def in_doors(ws) -> dict:
    """{door: (the lowest steel in its way through over the sill or None, does steel stand in its gear's room)} – from
    the built mesh."""
    co = np.concatenate([along_edges(part) for n, part in W.parts(ws).items() if n.startswith("steel ")])
    out = {}
    for o in ws.openings:
        if o.kind not in D.KINDS:
            continue
        spec = W.opening_spec(ws, o.id)
        M = np.asarray(D.frame(spec))
        q = (co - M[:3, 3]) @ M[:3, :3]
        way, gear = None, False
        for k in D.room_taken(spec, D.door_of(o)):
            hit = q[np.all((q > np.asarray(k.lo) + 2e-3) & (q < np.asarray(k.hi) - 2e-3), axis=1)]
            if len(hit) and k.what == "way" and hit[:, 2].min() < k.hi[2] - 0.012:       # (a centimetre is not said)
                way = float(hit[:, 2].min())
            gear |= k.what != "way" and bool(len(hit)) and hit[:, 2].min() < k.hi[2] - 0.012
        out[o.id] = (way, gear)
    return out


def said(ws) -> dict:
    return {p.where[1]: p for p in W.check(ws) if p.code in ST.DOOR_CODES}


def test_the_finding_a_truss_in_front_of_a_tall_door_is_said():
    """B9: a door of 5.5 m, no word (the finding read the lattice's corners, 4.13 m; the chord's underside is at 4.00)."""
    for bid in P.BY_ID:
        ws = P.builtin(bid, size=(60, 40, 7))
        ws.rooms[0].steel = "trusses"
        p = said(ws)["o1"]
        assert p.code == "steel_door" and not p.stops
        text = p.sentence()
        assert "trusses" in text and "roller door" in text and "4.00 m of its 5.50 m stays free" in text, text
        ws.rooms[0].steel = "none"
        assert not said(ws)
    ws = W.rectangle(30, 20, eaves=9, roof="flat", doors=False)           # high enough: nothing is said
    ws.rooms[0].steel = "trusses"
    ws.add_opening(ws.walls[-1].id, 10.0, "sectional", width=4, height=4.6)
    assert not said(ws)


@pytest.mark.parametrize("part", range(4))
def test_random_halls_what_is_said_is_what_the_mesh_shows(part):
    """Doors of every kind in random halls: said exactly where the built steel hangs in the way through, at that height;
    the gear's room is judged by the steel's outer lines, so it may be said where a truss is open there, never less."""
    rng = random.Random(8340 + part)
    ways = gears = clear = 0
    for _ in range(45):
        shape = rng.choice(list(SHAPES) + ["box"])
        pts = SHAPES.get(shape) or [(0, 0), (30, 0), (30, 18), (0, 18)]
        roof = rng.choice(ROOFS)
        ws = poly(pts, roof, rng.choice(W.STEELS[1:]), rng.uniform(4.5, 8.0), rng.choice((0.0, 27.0)),
                  rng.choice(("walls", "none")), level=rng.choice((0.0, 1.5)))
        for w in list(ws.walls):
            L = ws.length(w.id)
            if L > 7.0:
                h = rng.uniform(2.0, ws.rooms[0].eaves - 0.3)
                ws.add_opening(w.id, L * rng.uniform(0.35, 0.65), rng.choice(("door", "roller", "sectional", "gate")),
                               width=rng.uniform(1.0, 5.0), height=h, flip=rng.random() < 0.2)
        got, words = in_doors(ws), said(ws)
        for oid, (way, gear) in got.items():
            p = words.get(oid)
            if way is not None:
                ways += 1
                assert p is not None and p.code == "steel_door", (shape, roof, ws.rooms[0].steel, oid, way)
                assert abs(p.values["free"][0] - max(way, 0.0)) < 0.05, (shape, roof, ws.rooms[0].steel, oid, way, p)
            else:
                assert p is None or p.code == "steel_door_open", (shape, roof, ws.rooms[0].steel, oid, p.sentence())
                assert p is not None or not gear, (shape, roof, ws.rooms[0].steel, oid)
                gears += p is not None
                clear += p is None
    assert ways > 10 and gears > 3 and clear > 40, (ways, gears, clear)


def test_a_cranes_runway_stands_on_the_rows_only():
    """The columns at inner corners are no row of a runway (``RoomFrame.columns``), but in the floor's list."""
    ws = poly(SHAPES["L"])
    rows = W.room_frame(ws, "r1").columns
    assert len(W.column_points(ws, "r1")) == len(rows) + 1
    fr = W.room_frame(ws, "r1")
    assert len({round(fr.uv(x, y)[1], 3) for x, y, _z in rows}) == 2


def test_a_check_is_quick():
    import steady
    ws = poly(SHAPES["plus"], "hipped", "trusses")
    for w in ws.walls:
        if ws.length(w.id) > 7.0:
            ws.add_opening(w.id, 5.0, "roller", width=3.0, height=4.0)
    assert steady.scaled(*steady.best(lambda: W.check(ws), 3)) < 0.15
