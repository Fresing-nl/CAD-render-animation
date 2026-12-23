"""Task 0618: the workshop core (``core/workshop.py``) – the settings, the parts, what a change touches, the checks.

The first tests are study 0571's prototype numbers: its invented two-room workshop (hall 26 x 22 m, eaves 9 m, pitched;
shop 14 x 22 m, eaves 6 m, flat; the wall between them shared; 15 openings) must come out as it did there – rooms of
572 and 308 m², the shared wall as high as the hall, a filled corner at B and E, a parapet of 0.5 m round the shop.
"""

from __future__ import annotations

import json
import math
import time

import numpy as np
import pytest

from fresing_render.core import workshop as W


# ----------------------------------------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------------------------------------

def normal(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    L = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx / L, ny / L, nz / L, L / 2) if L > 1e-12 else (0.0, 0.0, 0.0, 0.0)


def faults(parts) -> list:
    """Every face: a known kind, flat, convex, not empty, its UVs in metres."""
    bad = []
    for name, p in parts.items():
        assert len(p.V) == len(p.UV) == sum(p.N) and len(p.N) == len(p.K) == len(p.M), name
        for pts, uvs, kind, choice in p.faces():
            n = len(pts)
            nx, ny, nz, area = normal(pts) if n >= 3 else (0, 0, 0, 0)
            if kind not in W.KIND_INDEX or not isinstance(choice, str):
                bad.append((name, kind, "kind"))
            if n < 3 or area < 1e-9:
                bad.append((name, kind, "empty"))
                continue
            d0 = nx * pts[0][0] + ny * pts[0][1] + nz * pts[0][2]
            if any(abs(nx * q[0] + ny * q[1] + nz * q[2] - d0) > 1e-6 for q in pts):
                bad.append((name, kind, "not flat"))
            for i in range(n):
                a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
                e1 = [b[k] - a[k] for k in range(3)]
                e2 = [c[k] - b[k] for k in range(3)]
                cr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
                if cr[0] * nx + cr[1] * ny + cr[2] * nz < -1e-9:
                    bad.append((name, kind, "not convex"))
                    break
            if any(abs(math.dist(pts[i], pts[j]) - math.dist(uvs[i], uvs[j])) > 1e-6 * max(1.0, math.dist(pts[i], pts[j]))
                   for i in range(n) for j in range(i + 1, n)):
                bad.append((name, kind, "uv not in metres"))
    return bad


def area_of(parts, kinds=None, names=None) -> float:
    return sum(normal(pts)[3] for name, p in parts.items() if names is None or name.startswith(names)
               for pts, _uv, k, _m in p.faces() if kinds is None or k in kinds)


def box(part) -> tuple:
    """A part's bounds as six numbers: x0, y0, z0, x1, y1, z1."""
    lo, hi = part.bounds()
    return (*lo, *hi)


def l_shape() -> W.Workshop:
    ws = W.Workshop(name="L")
    for k, p in {"A": (0, 0), "B": (20, 0), "C": (20, 8), "D": (10, 8), "E": (10, 18), "F": (0, 18)}.items():
        ws.nodes[k] = p
    for a, b in ("AB", "BC", "CD", "DE", "EF", "FA"):
        ws.walls.append(W.Wall("w" + a + b, a, b, 0.25))
    ws.rooms.append(W.Room("r", tuple("ABCDEF"), "L", 5.0, "pitched", 15.0, roof_lights=1, columns="grid",
                           lamps="line"))
    ws.add_opening("wAB", 5, "roller")
    ws.add_opening("wEF", 5, "window")
    return ws


def curved() -> W.Workshop:
    ws = W.Workshop(name="bow")
    for k, p in {"A": (0, 0), "B": (16, 0), "C": (16, 10), "D": (0, 10)}.items():
        ws.nodes[k] = p
    ws.walls += [W.Wall("wAB", "A", "B", 0.25), W.Wall("wBC", "B", "C", 0.25, bulge=0.5),
                 W.Wall("wCD", "C", "D", 0.25), W.Wall("wDA", "D", "A", 0.25)]
    ws.rooms.append(W.Room("r", tuple("ABCD"), "Bow", 4.0, "flat", lamps="line"))
    ws.add_opening("wAB", 4, "double")
    return ws


def island() -> W.Workshop:
    ws = W.rectangle(30, 20, 8.0, "pitched", 8.0)
    for k, p in {"P": (5, 5), "Q": (11, 5), "R": (11, 9), "S": (5, 9)}.items():
        ws.nodes[k] = p
    for a, b in ("PQ", "QR", "RS", "SP"):
        ws.walls.append(W.Wall("w" + a + b, a, b, 0.12))
    ws.rooms.append(W.Room("office", tuple("PQRS"), "Office", 2.8, "flat", lamps="line"))
    ws.add_opening("wPQ", 1.5, "door")
    ws.add_opening("wQR", 2, "window")
    return ws


def skew() -> W.Workshop:
    ws = W.Workshop(name="skew")
    for k, p in {"A": (0, 0), "B": (14, 2), "C": (22, 0), "D": (20, 12), "E": (12, 14), "F": (-2, 10),
                 "G": (13, 8)}.items():
        ws.nodes[k] = p
    for a, b, t in (("A", "B", .3), ("B", "C", .3), ("C", "D", .3), ("D", "E", .3), ("E", "F", .3), ("F", "A", .3),
                    ("B", "G", .2), ("G", "E", .2), ("G", "D", .15)):
        ws.walls.append(W.Wall("w" + a + b, a, b, t))
    ws.rooms.append(W.Room("r1", ("A", "B", "G", "E", "F"), "one", 7.0, "pitched", 12.0, roof_lights=1,
                           columns="walls", lamps="highbay"))
    ws.rooms.append(W.Room("r2", ("B", "C", "D", "G"), "two", 4.5, "mono", 5.0, lamps="line"))
    ws.rooms.append(W.Room("r3", ("G", "D", "E"), "three", 3.5, "flat"))
    ws.add_opening("wAB", 6, "sectional")
    ws.add_opening("wBG", 3, "double")
    ws.add_opening("wCD", 5, "window")
    ws.add_opening("wGD", 3, "door")
    return ws


def twelve() -> W.Workshop:
    """Twelve rooms on a 4 x 3 grid, an opening or two in every wall."""
    ws = W.Workshop(name="twelve")
    for i in range(5):
        for j in range(4):
            ws.nodes[f"n{i}{j}"] = (i * 12.0, j * 10.0)
    for i in range(5):
        for j in range(4):
            if i < 4:
                ws.walls.append(W.Wall(f"h{i}{j}", f"n{i}{j}", f"n{i + 1}{j}", 0.3 if j in (0, 3) else 0.2))
            if j < 3:
                ws.walls.append(W.Wall(f"v{i}{j}", f"n{i}{j}", f"n{i}{j + 1}", 0.3 if i in (0, 4) else 0.2))
    for k, r in enumerate(ws.sync_rooms()):
        r.eaves, r.roof, r.pitch = (6.0, 8.0, 4.5)[k % 3], ("flat", "pitched", "mono")[k % 3], 8.0
        r.lamps, r.columns, r.roof_lights = "highbay", "walls" if k % 2 else "none", 1
    for k, w in enumerate(list(ws.walls)):
        ws.add_opening(w.id, 5.0, ("door", "window", "roller", "double")[k % 4], height=2.0 if k % 4 != 1 else 1.2)
        ws.add_opening(w.id, 8.5, "window", width=1.5)
    return ws


CASES = {"example": W.example, "shed": lambda: W.rectangle(3, 4, 2.4), "hall": lambda: W.rectangle(120, 40, 12),
         "flat": lambda: W.rectangle(18, 10, 4.5, "flat"), "mono": lambda: W.rectangle(18, 10, 4.5, "mono", 6.0),
         "l_shape": l_shape, "curved": curved, "island": island, "skew": skew, "twelve": twelve}


# ----------------------------------------------------------------------------------------------------------------------
# every face of every workshop
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("case", sorted(CASES))
@pytest.mark.parametrize("detail", W.DETAILS)
def test_every_face_is_flat_convex_and_measured_in_metres(case, detail):
    ws = CASES[case]()
    parts = W.parts(ws, detail)
    assert parts and faults(parts) == []
    assert list(parts) == W.part_names(ws, detail)
    assert [p.sentence() for p in W.check(ws)] == []
    for name, p in parts.items():
        assert p.name == name and p.group in ("walls", "roof", "floor", "openings", "frame", "lamps", "trim")
        assert p.N, f"{name} is empty"


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_settings_are_one_plain_dict_both_ways(case):
    ws = CASES[case]()
    data = W.to_data(ws)
    assert data["format"] == W.FORMAT == 1
    back = W.from_data(json.loads(json.dumps(data)))
    assert back == ws
    assert W.to_data(back) == data
    before = {n: (p.V, p.UV, p.K, p.M) for n, p in W.parts(ws).items()}
    assert {n: (p.V, p.UV, p.K, p.M) for n, p in W.parts(back).items()} == before


def test_what_a_newer_version_stored_comes_back_out():
    data = W.to_data(W.example())
    data["snow_load"] = {"kN/m2": 0.7}                                # task 0621a: "weather" is a setting now
    data["walls"][0]["fire_rating"] = 60
    data["rooms"][1]["heating"] = "floor"
    data["mezzanines"] = [{"id": "m1", "room": "shop", "deck": 3.2}]
    data["plan"] = {"file": "plan.dxf", "layer": "A-WALL"}
    ws = W.from_data(data)
    assert ws.walls[0].more == {"fire_rating": 60} and ws.more == {"snow_load": {"kN/m2": 0.7}}
    assert W.to_data(ws) == data


@pytest.mark.parametrize("change, words", [
    (lambda d: d.update(format=2), "newer Fresing Render"),
    (lambda d: d["walls"][0].update(a="nowhere"), "names a corner that is not there"),
    (lambda d: d["openings"][0].update(wall="w?"), "names a wall that is not there"),
    (lambda d: d["openings"][0].update(kind="hatch"), "is not a kind of opening"),
    (lambda d: d["rooms"][0].update(roof="dome"), "is not a kind of roof"),
    (lambda d: d["walls"][0].update(thickness="thick"), "is not a number"),
    (lambda d: d["walls"][0].update(thickness=float("nan")), "is not a number"),
    (lambda d: d["nodes"].update(A=[1.0]), "has no place"),
    (lambda d: d["walls"][1].update(id=d["walls"][0]["id"]), "the same id"),
    (lambda d: d["walls"].append("a wall"), "without an id"),
    (lambda d: d.update(walls={"a": 1}), "cannot be read"),
    (lambda d: d["walls"][0].pop("a"), "misses a setting"),
])
def test_what_cannot_be_read_is_refused_in_words(change, words):
    data = W.to_data(W.example())
    change(data)
    with pytest.raises(W.WorkshopError) as e:
        W.from_data(data)
    assert words in str(e.value)


def test_not_a_workshop_is_refused_in_words():
    for junk in (None, [], "workshop", 5, {"format": "one"}, {"format": 1, "nodes": []}):
        with pytest.raises(W.WorkshopError):
            W.from_data(junk)
    assert W.from_data({}) == W.Workshop()


# ----------------------------------------------------------------------------------------------------------------------
# the prototype's workshop
# ----------------------------------------------------------------------------------------------------------------------

def test_the_prototypes_workshop_comes_out_as_it_did():
    ws = W.example()
    rooms = {i.room.id: i for i in W.layout(ws)}
    assert rooms["hall"].area == pytest.approx(572.0) and rooms["shop"].area == pytest.approx(308.0)
    assert rooms["hall"].walls == ["wAB", "wBE", "wEF", "wFA"] and rooms["shop"].walls == ["wBC", "wCD", "wDE", "wBE"]
    assert rooms["hall"].ridge == (1.0, 0.0) and all(i.synced for i in rooms.values())
    # a shared wall takes the higher room's height; the shop's walls carry its parapet
    assert W.wall_heights(ws) == {"wAB": 9.0, "wBC": 6.5, "wCD": 6.5, "wDE": 6.5, "wEF": 9.0, "wFA": 9.0, "wBE": 9.0}
    parts = W.parts(ws, "full")
    names = set(parts)
    assert {f"wall w{k}" for k in ("AB", "BC", "CD", "DE", "EF", "FA", "BE")} <= names
    assert {"node B", "node E", "floor hall", "floor shop", "roof hall", "roof shop", "trim hall", "columns hall",
            "lamps hall", "lamps shop"} <= names
    assert not any(n.startswith("node ") for n in names - {"node B", "node E"})   # only where three walls meet
    assert sum(n.endswith(" frame") for n in names) == 15 and sum(n.endswith(" leaf") for n in names) == 7
    # the mitred corner at A: the outer corner 0.15 out both ways, the inner one 0.15 in
    xs = {(round(x, 6), round(y, 6)) for x, y, _z in parts["wall wAB"].V}
    assert (-0.15, -0.15) in xs and (0.15, 0.15) in xs and (26.0, -0.15) in xs and (25.9, 0.15) in xs
    # the filled corner at B, between the hall's two walls (9 m) and the shop's (6.5 m)
    (x0, y0, z0), (x1, y1, z1) = parts["node B"].bounds()
    assert (x0, y0, x1, y1) == pytest.approx((25.9, -0.15, 26.1, 0.15)) and (z0, z1) == pytest.approx((6.5, 9.0))
    # the hall's roof: 6° both ways from the eaves, over the walls and 0.35 past them, the ridge over y = 11
    (x0, y0, z0), (x1, y1, z1) = parts["roof hall"].bounds()
    assert (x0, y0, x1, y1) == pytest.approx((-0.5, -0.5, 26.1, 22.5))
    rise = math.tan(math.radians(6.0))
    assert z0 == pytest.approx(9.0 - W.SINK - 0.5 * rise) and z1 == pytest.approx(9.0 - W.SINK + 11 * rise
                                                                                  + 0.15 / math.cos(math.radians(6)))
    # the shop's flat roof lies inside its parapet and against the hall's wall
    (x0, y0, z0), (x1, y1, z1) = parts["roof shop"].bounds()
    assert (x0, y0, x1, y1, z0, z1) == pytest.approx((26.1, 0.15, 39.85, 21.85, 6.0, 6.15))
    # the gable walls reach the underside of the roof at the ridge
    assert parts["wall wFA"].bounds()[1][2] == pytest.approx(9.0 - W.SINK + 11 * rise)
    assert parts["wall wBE"].bounds()[1][2] == pytest.approx(9.0 - W.SINK + 11 * rise)
    assert parts["wall wAB"].bounds()[1][2] == pytest.approx(9.0)
    # floors: to the outside of the outer walls, to the middle of the shared wall
    assert box(parts["floor hall"]) == pytest.approx((-0.15, -0.15, -0.2, 26.0, 22.15, 0.0))
    assert area_of(parts, {"floor"}, ("floor ",)) == pytest.approx(40.3 * 22.3)    # 0630a: not the aprons
    assert len(W.column_points(ws, "hall")) == 10 and len(W.lamp_points(ws, "hall")) == 12


def test_a_wall_is_cut_round_its_openings():
    ws = W.rectangle(20, 10, 6.0, "flat", doors=False)
    plain = W.parts(ws, "simple")
    # the outer face corner to corner, eaves + parapet; the parapet's inner face above the roof slab (0.15 thick)
    outer = 20.3 * 6.5 + 19.7 * 0.35
    assert area_of(plain, {"wall_out"}, "wall wAB") == pytest.approx(outer)
    assert area_of(plain, {"wall_in"}, "wall wAB") == pytest.approx(19.7 * 6.15)   # up to the top of the roof slab
    ws.add_opening("wAB", 6.0, "roller", width=4.0, height=4.5)
    ws.add_opening("wAB", 14.0, "window", width=3.0, height=1.5, sill=1.0)
    ws.add_opening("wAB", 14.0, "window", width=2.0, height=1.0, sill=3.5, id="top")     # above the other window
    assert W.check(ws) == []
    cut = W.parts(ws, "simple")
    holes = 4.0 * 4.5 + 3.0 * 1.5 + 2.0 * 1.0
    assert area_of(cut, {"wall_out"}, "wall wAB") == pytest.approx(outer - holes)
    assert area_of(cut, {"wall_in"}, "wall wAB") == pytest.approx(19.7 * 6.15 - holes)
    # the sides of the holes: the door has two jambs and a head, a window four sides – all 0.30 deep
    assert area_of(cut, {"reveal"}, "wall wAB") == pytest.approx(0.3 * ((4.5 * 2 + 4.0) + (1.5 * 2 + 3.0 * 2)
                                                                         + (1.0 * 2 + 2.0 * 2)))
    # a reveal looks into its hole
    for pts, _uv, kind, _m in cut["wall wAB"].faces():
        if kind == "reveal":
            nx, ny, nz, _a = normal(pts)
            cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[2] for p in pts) / len(pts)
            hole = min(((6.0, 2.25), (14.0, 1.75), (14.0, 4.0)), key=lambda h: abs(h[0] - cx) + abs(h[1] - cz) * 0.2)
            assert nx * (hole[0] - cx) + nz * (hole[1] - cz) > 0
    # full detail: the plinth and the dado are cut out of the same faces, nothing is added or lost
    full = W.parts(ws, "full")
    assert area_of(full, {"wall_out", "plinth"}, "wall wAB") == pytest.approx(outer - holes)
    assert area_of(full, {"wall_in", "dado"}, "wall wAB") == pytest.approx(19.7 * 6.15 - holes)
    assert area_of(full, {"plinth"}, "wall wAB") == pytest.approx((20.3 - 4.0) * 0.6)


def test_faces_look_the_right_way():
    ws = W.rectangle(20, 10, 6.0, "pitched", 10.0)
    cx, cy = 10.0, 5.0
    seen = set()
    for name, p in W.parts(ws, "full").items():
        for pts, _uv, kind, _m in p.faces():
            nx, ny, nz, _a = normal(pts)
            mx, my = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
            out = nx * (mx - cx) + ny * (my - cy)
            if name.startswith("wall ") and kind in ("wall_out", "plinth") and abs(nz) < 1e-9:
                # an outer face looks away from the middle of the building (the mitred ends aside)
                assert out > 0, (name, kind)
                seen.add(kind)
            elif name.startswith("wall ") and kind in ("wall_in", "dado"):
                assert out < 0, (name, kind)
                seen.add(kind)
            elif kind in ("floor", "wall_top", "roof_out"):
                assert nz > 0.5, (name, kind)
                seen.add(kind)
            elif kind == "roof_in":
                assert nz < -0.5
                seen.add(kind)
    assert seen == {"wall_out", "plinth", "wall_in", "dado", "floor", "wall_top", "roof_out", "roof_in"}


def test_a_material_choice_rides_on_its_faces():
    ws = W.example()
    ws.wall("wAB").material, ws.wall("wAB").lining = "blue panel", "white board"
    ws.room("hall").roof_material, ws.room("shop").floor = "green roof", "epoxy grey"
    ws.opening("o1").material = "red door"
    parts = W.parts(ws, "full")
    got = {(k, m) for _p, _u, k, m in parts["wall wAB"].faces()}
    assert ("wall_out", "blue panel") in got and ("wall_in", "white board") in got and ("dado", "white board") in got
    assert ("plinth", "") in got and ("wall_out", "") not in got and ("wall_in", "") not in got
    assert {m for _p, _u, k, m in parts["roof hall"].faces()} == {"green roof"}
    assert {(k, m) for _p, _u, k, m in parts["floor shop"].faces()} == {("floor", "epoxy grey"), ("slab", "")}
    assert ("leaf", "red door") in {(k, m) for _p, _u, k, m in parts["opening o1 leaf"].faces()}
    assert {m for _p, _u, _k, m in parts["wall wCD"].faces()} == {""}
    # … and as slots in the arrays Blender takes
    a = parts["wall wAB"].arrays()
    assert a["co"].dtype == np.float32 and a["co"].shape == (len(parts["wall wAB"].V), 3) and a["uv"].shape[1] == 2
    assert a["loop_total"].sum() == len(a["co"]) and a["loop_start"][0] == 0
    assert (a["loop_start"][1:] == np.cumsum(a["loop_total"])[:-1]).all()
    assert ("wall_out", "blue panel") in a["slots"] and len(a["slot"]) == len(a["kind"]) == len(parts["wall wAB"].N)
    assert [W.KIND_IDS[k] for k in a["kind"]] == parts["wall wAB"].K
    assert [a["slots"][s] for s in a["slot"]] == list(zip(parts["wall wAB"].K, parts["wall wAB"].M))


def test_uvs_run_along_the_wall_and_up_it():
    ws = W.rectangle(20, 10, 6.0, "flat", doors=False)
    for pts, uvs, kind, _m in W.parts(ws, "simple")["wall wBC"].faces():       # B (20, 0) -> C (20, 10)
        if kind in ("wall_out", "wall_in"):
            for (x, y, z), (u, v) in zip(pts, uvs):
                assert u == pytest.approx(y) and v == pytest.approx(z)
    for pts, uvs, kind, _m in W.parts(ws, "simple")["floor r1"].faces():
        if kind == "floor":
            assert all((u, v) == pytest.approx((x, y)) for (x, y, _z), (u, v) in zip(pts, uvs))
    # along a curved wall u goes on from piece to piece
    us = sorted({round(u, 4) for pts, uvs, kind, _m in W.parts(curved(), "simple")["wall wBC"].faces()
                 if kind == "wall_in" for u, _v in uvs})
    assert len(us) > 10 and us[-1] - us[0] == pytest.approx(curved().length("wBC"), abs=0.4)
    assert max(b - a for a, b in zip(us[:-1], us[1:])) < 1.0


def test_simple_is_the_shell_and_full_adds_the_rest():
    ws = W.example()
    simple, full = W.parts(ws, "simple"), W.parts(ws, "full")
    assert set(simple) < set(full)
    assert {n.split()[0] for n in simple} == {"wall", "node", "floor", "roof", "apron"}      # 0630a: + aprons
    assert {n.split()[0] for n in full} == {"wall", "node", "floor", "roof", "trim", "columns", "lamps", "opening",
                                                    "flashings", "apron"}       # task 0621a, 0630a
    assert not {"plinth", "dado", "trim", "frame", "column"} & {k for p in simple.values() for k in p.K}
    for name in simple:
        if not name.startswith("wall "):
            assert (simple[name].V, simple[name].K) == (full[name].V, full[name].K)
        else:                                               # the same shape; the full one has its plinth and coping
            b0, b1 = simple[name].bounds(), full[name].bounds()
            assert b0[0] == pytest.approx(b1[0], abs=0.021) and b0[1] == pytest.approx(b1[1], abs=0.031)
    assert sum(p.tris() for p in simple.values()) < 0.3 * sum(p.tris() for p in full.values())
    with pytest.raises(W.WorkshopError, match="simple"):
        W.parts(ws, "medium")


# ----------------------------------------------------------------------------------------------------------------------
# sizes: a shed and a big hall
# ----------------------------------------------------------------------------------------------------------------------

def test_a_shed_of_3_by_4_m():
    ws = W.rectangle(3, 4, 2.4)
    assert W.check(ws) == []
    assert all(w.thickness == 0.12 for w in ws.walls)
    parts = W.parts(ws, "full")
    assert not any(n.startswith("columns") for n in parts)              # a shed stands on its walls
    assert len(W.lamp_points(ws, "r1")) == 2 and ws.room("r1").lamps == "line"
    shell = [p for n, p in parts.items() if not n.startswith("apron ")]       # 0630a: the door's apron lies outside
    lo, hi = np.min([p.bounds()[0] for p in shell], axis=0), np.max([p.bounds()[1] for p in shell], axis=0)
    assert hi[2] < 3.0 and lo[2] == pytest.approx(-0.2)                 # a 10° roof over 3 m
    assert hi[0] - lo[0] < 3.0 + 2 * 0.06 + 2 * 0.2 + 0.4 and hi[1] - lo[1] < 4.0 + 2 * 0.06 + 2 * 0.2 + 0.01
    door = ws.openings[0]
    assert door.kind == "door" and door.width <= 0.9 and door.height <= 2.1
    assert area_of(parts, {"plinth"}) == pytest.approx(0.15 * (2 * 3.12 + 2 * 4.12 - door.width), rel=1e-6)
    assert max(p.tris() for p in parts.values()) < 400


def test_a_hall_of_120_by_40_m():
    ws = W.rectangle(120, 40, 12.0)
    assert W.check(ws) == []
    assert all(w.thickness == 0.30 for w in ws.walls) and ws.room("r1").columns == "walls"
    parts = W.parts(ws, "full")
    cols = W.column_points(ws, "r1")
    assert len(cols) == 2 * 21 and ws.room("r1").column_section == ""       # HEA 300 every 6 m along both long walls
    xs = sorted({round(x, 3) for x, _y, _h in cols})
    assert all(b - a == pytest.approx(5.964, abs=0.01) for a, b in zip(xs[:-1], xs[1:]))
    assert len(W.lamp_points(ws, "r1")) == 17 * 6
    assert parts["roof r1"].bounds()[1][2] == pytest.approx(12 - W.SINK + 20 * math.tan(math.radians(10))
                                                            + 0.15 / math.cos(math.radians(10)))
    assert area_of(parts, {"floor"}, ("floor ",)) == pytest.approx(120.3 * 40.3)   # 0630a: not the aprons
    assert area_of(parts, {"roof_light"}) > 2 * 4 * 100                  # two strips on each slope, top and bottom skin
    assert sum(p.tris() for p in parts.values()) < 20000
    assert W.sizes(2.4).column == "HEA 120" and W.sizes(12.0).column == "HEA 300" and W.sizes(40).column == "HEA 500"
    for name, (h, b, tw, tf) in W.SECTIONS.items():
        assert 0.09 < h < 0.5 and 0.09 < b <= 0.3 and tw < tf < 0.03, name


# ----------------------------------------------------------------------------------------------------------------------
# rooms follow the walls
# ----------------------------------------------------------------------------------------------------------------------

def test_a_wall_across_a_room_makes_two_rooms_and_back():
    ws = W.rectangle(20, 10, 6.0, "pitched", doors=False)
    ws.room("r1").floor = "epoxy"
    m, n = ws.split_wall("wAB", 8.0), ws.split_wall("wCD", 12.0)
    assert ws.nodes[m] == (8.0, 0.0) and ws.nodes[n] == (8.0, 10.0) and len(ws.rooms) == 1
    wall = ws.add_wall(m, n, 0.2)
    assert sorted(r.id for r in ws.rooms) == ["r1", "r2"] and len({id(r) for r in ws.rooms}) == 2
    assert sorted(round(i.area) for i in W.layout(ws)) == [80, 120]
    assert all(r.floor == "epoxy" and r.eaves == 6.0 and r.roof == "pitched" for r in ws.rooms)
    assert W.check(ws) == [] and faults(W.parts(ws)) == []
    assert "node " + m in W.parts(ws)                                    # three walls meet there now
    ws.remove_wall(wall.id)
    assert len(ws.rooms) == 1 and ws.rooms[0].floor == "epoxy" and W.layout(ws)[0].area == pytest.approx(200)


def test_rooms_that_are_not_synced_yet_are_built_all_the_same():
    ws = W.example()
    ws.rooms = [r for r in ws.rooms if r.id == "hall"]
    before = W.to_data(ws)
    info = {i.room.id: i for i in W.layout(ws)}
    assert len(info) == 2 and [i.synced for i in info.values()] == [True, False]
    parts = W.parts(ws)
    made = next(k for k in info if k != "hall")
    assert f"roof {made}" in parts and W.to_data(ws) == before             # nothing was written into the settings
    assert info[made].room.eaves == 9.0                                   # a new face starts like its neighbour
    ws.sync_rooms()
    assert [r.id for r in ws.rooms] == ["hall", "r1"] and ws.rooms[1].nodes == ("B", "C", "D", "E")


def test_openings_stay_where_they_are_when_their_wall_is_split():
    ws = W.example()
    where = [W.opening_spec(ws, o.id)["centre"] for o in ws.openings]
    ws.split_wall("wAB", 15.0)
    assert np.allclose([W.opening_spec(ws, o.id)["centre"] for o in ws.openings], where, atol=1e-9)
    assert ws.opening("o1").wall == "wAB" and ws.opening("o2").wall != "wAB" and ws.opening("o2").at == 5.5
    assert W.check(ws) == []
    with pytest.raises(W.WorkshopError, match="too close to an end"):
        ws.split_wall("wAB", 0.05)


def test_a_room_inside_a_room():
    ws = island()
    info = {i.room.id: i for i in W.layout(ws)}
    assert info["office"].inside == "r1" and info["r1"].inside is None
    parts = W.parts(ws, "full")
    assert area_of(parts, {"floor"}, "floor r1") == pytest.approx(30.3 * 20.3 - 6.0 * 4.0)   # cut round the office
    assert area_of(parts, {"floor"}, "floor office") == pytest.approx(6.0 * 4.0)
    kinds = {k for n in ("wall wPQ", "wall wQR") for k in parts[n].K}
    assert "wall_in" in kinds and "wall_out" not in kinds and "plinth" not in kinds        # both sides are indoors
    assert W.wall_heights(ws)["wPQ"] == 2.8 and parts["roof office"].bounds()[1][2] < 3.0   # no parapet indoors
    assert "floor r1" in W.changes(ws, room="office") and "roof office" in W.changes(ws, room="r1")


def test_a_curved_wall_is_built_from_straight_pieces():
    ws = curved()
    assert W.check(ws) == []
    assert ws.length("wBC") == pytest.approx(10.0 / (2 * math.sin(math.atan(0.5) * 2)) * 4 * math.atan(0.5))
    parts = W.parts(ws, "full")
    pts = np.array([(x, y) for x, y, _z in parts["wall wBC"].V])
    assert pts[:, 0].max() == pytest.approx(16.0 + 2.5 + 0.125, abs=0.03)      # bulge 0.5 on a 10 m chord: 2.5 m out
    r = np.hypot(pts[:, 0] - (16.0 - 3.75), pts[:, 1] - 5.0)                   # the arc's centre and radius 6.25
    assert r.min() > 6.25 - 0.125 - 0.03 and r.max() < 6.25 + 0.125 + 0.03
    assert W.layout(ws)[0].area == pytest.approx(160 + 6.25 ** 2 * (2 * math.atan2(5, 3.75) - math.sin(
        2 * math.atan2(5, 3.75))) / 2, rel=2e-3)
    assert not any(n.startswith("node (") for n in parts)                      # the pieces are mitred, not filled
    # an opening in it is refused in words, and left out of the build
    ws.add_opening("wBC", 3.0, "window")
    assert [p.code for p in W.check(ws)] == ["curved_opening"]
    assert "cannot take an opening yet" in W.check(ws)[0].sentence()
    assert not any(n.startswith("opening o2") for n in W.parts(ws, "full", problems=[]))
    with pytest.raises(W.WorkshopError, match="curved wall"):
        W.opening_spec(ws, "o2")
    with pytest.raises(W.WorkshopError, match="curved wall cannot be split"):
        ws.split_wall("wBC", 3.0)


# ----------------------------------------------------------------------------------------------------------------------
# what a change touches
# ----------------------------------------------------------------------------------------------------------------------

def snapshot(ws, detail="full"):
    return {n: (p.V, p.UV, p.K, p.M) for n, p in W.parts(ws, detail).items()}


def changed(before, after) -> set:
    return {n for n in set(before) | set(after) if before.get(n) != after.get(n)}


@pytest.mark.parametrize("case", ["example", "skew", "island", "twelve", "l_shape", "curved"])
def test_a_change_names_every_part_it_touches(case):
    ws = CASES[case]()
    edits = []
    for nid in list(ws.nodes)[:4]:
        x, y = ws.nodes[nid]
        edits.append((lambda nid=nid, x=x, y=y: ws.move_node(nid, x + 0.31, y - 0.17), {"node": nid}))
    w = ws.walls[0]
    edits.append((lambda: setattr(w, "thickness", w.thickness + 0.05), {"wall": w.id}))
    edits.append((lambda: setattr(w, "height", 7.7), {"wall": w.id}))
    edits.append((lambda: setattr(ws.walls[-1], "material", "red"), {"wall": ws.walls[-1].id}))
    r = ws.rooms[0]
    edits.append((lambda: setattr(r, "eaves", r.eaves + 0.6), {"room": r.id}))
    edits.append((lambda: setattr(r, "roof", "mono" if r.roof != "mono" else "flat"), {"room": r.id}))
    edits.append((lambda: setattr(ws.rooms[-1], "floor", "tiles"), {"room": ws.rooms[-1].id}))
    edits.append((lambda: setattr(ws.rooms[-1], "lamps", "line" if ws.rooms[-1].lamps != "line" else "highbay"),
                  {"room": ws.rooms[-1].id}))
    o = ws.openings[0]
    edits.append((lambda: setattr(o, "at", o.at + 0.4), {"opening": o.id}))
    edits.append((lambda: setattr(o, "open", 0.5), {"opening": o.id}))
    for edit, what in edits:
        before = snapshot(ws)
        edit()
        after = snapshot(ws)
        names = W.changes(ws, **what)
        touched = changed(before, after)
        assert touched & set(after) <= names, (what, sorted(touched - names))
        assert touched, what
        only = W.parts(ws, only=names)
        assert set(only) == names and {n: (p.V, p.UV, p.K, p.M) for n, p in only.items()} == {n: after[n] for n in names}


def test_a_door_touches_three_parts_and_a_corner_is_quick():
    ws = W.example()
    assert W.changes(ws, opening="o2") == {"wall wAB", "flashings wAB", "opening o2 frame", "opening o2 leaf",
                                           "apron o2"}                       # 0630a: a door to the outside's apron
    assert W.changes(ws, opening="o5") == {"wall wCD", "flashings wCD", "opening o5 frame"}             # a window has no leaf
    assert W.changes(ws, opening="nothing") == set() and W.changes(ws, wall="nothing") == set()
    # the shop's far corner: the hall's roof, floor, columns and lamps stay; so do the doors in walls that do not move
    names = W.changes(ws, node="C")
    assert "roof shop" in names and "wall wBE" in names and "opening o3 leaf" in names
    assert not {"roof hall", "floor hall", "columns hall", "lamps hall", "opening o1 leaf", "opening o15 leaf"} & names
    assert W.parts_of_node(ws, "B") == W.changes(ws, node="B")
    assert len(W.changes(ws, node="B", detail="simple")) == 13 + 6          # 0630a: + the 6 doors' aprons
    # the brief's number: a corner of the two-room workshop in 0.05 s of geometry (the prototype took 0.026–0.038 s)
    best = 9.0
    for k in range(5):
        ws.move_node("B", 26.0 + 0.1 * k, 0.0)
        t = time.perf_counter()
        W.parts(ws, only=W.changes(ws, node="B"))
        best = min(best, time.perf_counter() - t)
    assert best < 0.05, f"a corner change took {best:.3f} s"


def test_a_change_that_makes_other_rooms_names_every_part():
    ws = W.example()
    was = W.topology(ws)
    ws.move_node("C", 41.0, 1.0)
    assert W.topology(ws) == was and W.changes(ws, node="C", was=was) == W.changes(ws, node="C")
    # the wall between the rooms goes: one room where there were two
    ws.remove_wall("wBE", sync=False)
    assert W.topology(ws) != was and W.changes(ws, node="B", was=was) == set(W.part_names(ws))
    ws.sync_rooms()
    assert [r.id for r in ws.rooms] == ["hall"] and W.layout(ws)[0].area == pytest.approx(884.0)
    # a wall out in the yard is part of it too
    was = W.topology(ws)
    ws.add_wall(ws.add_node(50, 0), ws.add_node(50, 9), 0.2)
    assert W.topology(ws) != was and len(W.topology(ws)) == 2


# ----------------------------------------------------------------------------------------------------------------------
# openings
# ----------------------------------------------------------------------------------------------------------------------

def test_every_kind_of_opening_has_its_parts():
    ws = W.rectangle(40, 12, 7.0, "flat", doors=False)
    for k, kind in enumerate(W.OPENINGS):
        ws.add_opening("wAB", 4.0 + 6.5 * k, kind, id=kind)
    assert W.check(ws) == []
    parts = W.parts(ws, "full")
    assert faults(parts) == []
    kinds = {kind: {k for n in parts if n.startswith(f"opening {kind} ") for k in parts[n].K} for kind in W.OPENINGS}
    assert kinds["door"] == {"frame", "leaf", "hardware"} and kinds["double"] == kinds["gate"] == kinds["door"]
    assert kinds["roller"] == {"leaf", "hardware"} and kinds["sectional"] == {"leaf", "hardware"}
    assert kinds["window"] == {"frame", "glass"} and "opening window leaf" not in parts
    for kind, o in W.OPENINGS.items():
        assert o.widths[0] <= o.width <= o.widths[1] and o.heights[0] <= o.height <= o.heights[1] and o.words
        sp = W.opening_spec(ws, kind)
        assert sp["along"] == (1.0, 0.0) and sp["inner"] == (0.0, 1.0) and sp["thickness"] == 0.3    # the leaf is indoors
        assert sp["centre"] == pytest.approx((ws.opening(kind).at, 0.0)) and sp["wall_height"] == 7.5
        assert len(sp["hinges"]) == (o.leaves if kind in ("door", "double", "gate") else 0)
        # a still leaf fills its hole when shut: within the opening's width (a roller's curtain: a little past it)
        (x0, _y0, z0), (x1, _y1, z1) = parts[f"opening {kind} leaf"].bounds() if kind != "window" else ((0,) * 3,) * 2
        if kind != "window":
            assert x1 - x0 == pytest.approx(ws.opening(kind).width, abs=0.15) and z1 > ws.opening(kind).height - 0.2
    # open: a door's leaf swings into the room, a roller's curtain goes up, a sectional door's panels run back
    shut = {k: parts[f"opening {k} leaf"].bounds() for k in ("door", "roller", "sectional")}
    for o in ws.openings:
        o.open = 1.0
    wide = {k: W.parts(ws, "full")[f"opening {k} leaf"].bounds() for k in ("door", "roller", "sectional")}
    assert wide["door"][1][1] > shut["door"][1][1] + 0.8 and wide["door"][1][0] - wide["door"][0][0] < 0.3
    assert wide["roller"][0][2] > shut["roller"][0][2] + 3.5
    assert wide["sectional"][0][2] > 4.0 and wide["sectional"][1][1] > 4.0
    assert faults(W.parts(ws, "full")) == []
    # flip: the leaf and its gear on the other side of the wall
    ws.opening("roller").flip = True
    assert W.opening_spec(ws, "roller")["inner"] == (0.0, -1.0)
    assert W.parts(ws, "full")["opening roller frame"].bounds()[0][1] < -0.5


def test_a_doors_inside_is_the_higher_room():
    ws = W.example()
    for oid, out in (("o5", (1.0, 0.0)), ("o8", (0.0, 1.0)), ("o11", (0.0, 1.0))):       # a window's pane looks outdoors
        glass = [normal(pts)[:2] for pts, _uv, k, _m in W.parts(ws)[f"opening {oid} frame"].faces() if k == "glass"]
        assert glass == [pytest.approx(out)]
    assert W.opening_spec(ws, "o15")["inner"] == (-1.0, 0.0)        # the double door between the rooms: on the hall's side
    assert W.opening_spec(ws, "o1")["inner"] == (0.0, 1.0) and W.opening_spec(ws, "o14")["inner"] == (1.0, 0.0)
    assert W.opening_spec(ws, "o3")["centre"] == (33.0, 0.0) and W.opening_spec(ws, "o3")["hinges"] == []
    with pytest.raises(W.WorkshopError, match="There is no opening"):
        W.opening_spec(ws, "o99")


# ----------------------------------------------------------------------------------------------------------------------
# checks in plain words
# ----------------------------------------------------------------------------------------------------------------------

def said(ws, code) -> list:
    return [p.sentence() for p in W.check(ws) if p.code == code]


def open_u() -> W.Workshop:
    ws = W.Workshop()
    for k, p in {"A": (0, 0), "B": (10, 0), "C": (10, 8), "D": (0.2, 8.1)}.items():
        ws.nodes[k] = p
    for a, b in ("AB", "BC", "CD"):
        ws.walls.append(W.Wall("w" + a + b, a, b))
    return ws


def test_a_room_that_is_not_closed():
    ws = open_u()
    assert said(ws, "no_room") == ["The walls do not close a room yet. A room is closed when its last wall ends on a "
                                   "corner that is already there."]
    assert W.layout(ws) == [] and set(W.parts(ws)) >= {"wall wAB", "wall wBC", "wall wCD"}     # the walls still stand
    assert W.wall_heights(ws)["wAB"] == W.FREE_WALL
    # the last wall misses the first corner by a little: say where
    ws.nodes["Z"] = (0.0, 7.7)
    ws.walls.append(W.Wall("wAZ", "A", "Z"))
    gaps = said(ws, "gap")
    assert gaps == ["The wall from C to D ends 0.45 m from the corner Z – they do not meet, so no room is closed "
                    "there. Drag its end onto it.",
                    "The wall from A to Z ends 0.45 m from the corner D – they do not meet, so no room is closed "
                    "there. Drag its end onto it."]
    ws.walls[-1].b = "D"
    del ws.nodes["Z"]
    assert W.check(ws) == [] and len(W.layout(ws)) == 1
    # a wall that ends on another wall without a corner there
    ws.nodes["P"], ws.nodes["Q"] = (5.0, 0.0), (5.0, 4.0)
    ws.walls.append(W.Wall("wPQ", "P", "Q", 0.1))
    assert said(ws, "gap") == ["The wall from P to Q ends on the wall from A to B without a corner there. Put a "
                               "corner where they meet."]
    assert said(ws, "open_wall") == [] and W.wall_heights(ws)["wPQ"] == W.FREE_WALL      # a screen in the room
    assert W.parts(ws)["wall wPQ"].kinds() == {"wall_in", "dado", "wall_top"}
    # … and a wall out in the yard
    ws.nodes["R"], ws.nodes["S"] = (15.0, 0.0), (15.0, 6.0)
    ws.walls.append(W.Wall("wRS", "R", "S", 0.1))
    assert said(ws, "open_wall") == ["The wall from R to S is not part of a closed room. It is built as a wall on "
                                     "its own."]
    assert not [p for p in W.check(ws) if p.code == "open_wall"][0].stops
    assert W.parts(ws)["wall wRS"].kinds() == {"wall_out", "plinth", "wall_top"}


def test_a_wall_that_is_too_short_or_too_thick():
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.nodes["B"] = (0.1, 0.0)
    assert said(ws, "short_wall") == ["The wall from A to B is only 0.10 m long – shorter than it is thick (0.20 m). "
                                      "Remove it or move one of its corners."]
    ws.nodes["B"] = (0.0, 0.0)
    assert said(ws, "short_wall") == ["The wall from A to B has no length. Remove it or move one of its corners."]
    assert "wall wAB" not in W.parts(ws, problems=[])
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.wall("wAB").thickness = 1.5
    assert said(ws, "thickness") == ["The wall from A to B is 1.50 m thick – use 0.05 m to 1.00 m."]
    ws.wall("wAB").thickness = 0.0
    assert said(ws, "thickness") == ["The wall from A to B has no thickness."]
    ws.wall("wAB").thickness, ws.wall("wBC").bulge = 0.2, 5.0
    assert said(ws, "curve") == ["The wall from B to C is curved further than a wall can be built. Make its curve "
                                 "flatter."]


def test_openings_that_overlap_or_leave_their_wall():
    ws = W.rectangle(10, 8, 6.0, "flat", doors=False)
    ws.add_opening("wAB", 8.8, "roller", id="big")
    ws.add_opening("wAB", 6.5, "door", id="small")
    ws.add_opening("wBC", 3.0, "window", height=9.0, id="tall")
    ws.add_opening("wCD", 4.0, "window", sill=-0.2, id="low")
    assert said(ws, "off_wall") == ["The roller door in the wall from A to B reaches 0.95 m past the end of the wall. "
                                    "Move it or make it narrower.",
                                    "The window in the wall from C to D starts 0.20 m under the floor."]
    assert said(ws, "overlap") == ["The roller door and the personnel door in the wall from A to B overlap by 0.20 m. "
                                   "Move one of them."]
    assert said(ws, "too_high") == ["The window in the wall from B to C reaches 10.00 m high, but its wall is 6.50 m "
                                    "high. Leave at least 0.05 m of wall above it."]
    assert {p.where for p in W.check(ws)} == {("opening", "big"), ("opening", "small"), ("opening", "tall"),
                                              ("opening", "low")}
    assert faults(W.parts(ws)) == []                               # still built: each hole cut down to its wall
    # a door under a window is fine; the same two side by side with a hand's width between them too
    ws = W.rectangle(10, 8, 6.0, "flat", doors=False)
    ws.add_opening("wAB", 5.0, "door")
    ws.add_opening("wAB", 5.0, "window", sill=2.6)
    ws.add_opening("wAB", 6.6, "window", width=2.0)
    assert W.check(ws) == []
    ws.openings[-1].at = 6.4
    assert [p.code for p in W.check(ws)] == ["overlap"]
    ws.openings[-1].width = 0.0
    assert said(ws, "opening_size") == ["The window in the wall from A to B has no size."]


def test_a_roof_angle_out_of_range_and_other_room_settings():
    ws = W.rectangle(10, 8, 6.0, "pitched", 60.0, name="Hall", doors=False)
    assert said(ws, "roof_angle") == ["\"Hall\": the roof angle is 60° – a pitched roof takes 2° to 45°."]
    assert faults(W.parts(ws)) == []                              # built at the nearest angle that is allowed
    assert W.parts(ws)["roof r1"].bounds()[1][2] < 6.0 + 4.3 + 0.3
    ws.room("r1").roof, ws.room("r1").pitch = "mono", 0.5
    assert said(ws, "roof_angle") == ["\"Hall\": the roof angle is 0° – a mono-pitch roof takes 1° to 30°."]
    ws.room("r1").roof = "flat"
    assert W.check(ws) == []                                      # a flat roof has no angle to be wrong
    ws.room("r1").eaves = 80.0
    assert said(ws, "eaves") == ["\"Hall\": the eaves are 80.00 m high – use 1.80 m to 60.00 m."]
    ws.room("r1").eaves, ws.room("r1").columns, ws.room("r1").lamps = 6.0, "everywhere", "candles"
    assert [p.code for p in W.check(ws)] == ["columns", "lamps"] and faults(W.parts(ws)) == []


def test_walls_that_cross_lie_on_each_other_or_meet_too_sharply():
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.nodes["P"], ws.nodes["Q"] = (5.0, -2.0), (5.0, 3.0)
    ws.walls.append(W.Wall("wPQ", "P", "Q", 0.1))
    assert said(ws, "crossing") == ["The wall from A to B and the wall from P to Q cross without a corner. Put a "
                                    "corner where they cross."]
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.walls.append(W.Wall("again", "B", "A", 0.2))
    assert said(ws, "double_wall") == ["Two walls lie on top of each other between B and A. Remove one of them."]
    ws = W.Workshop()
    for k, p in {"A": (0, 0), "B": (10, 0), "C": (10, 1.0)}.items():
        ws.nodes[k] = p
    for a, b in ("AB", "BC", "CA"):
        ws.walls.append(W.Wall("w" + a + b, a, b, 0.2))
    sharp = [p for p in W.check(ws) if p.code == "sharp"]
    assert len(sharp) == 1 and not sharp[0].stops and sharp[0].where == ("node", "A")
    assert sharp[0].sentence() == ("The wall from A to B and the wall from C to A meet at a very sharp angle (6°) at "
                                   "A: their ends are cut square.")
    assert faults(W.parts(ws)) == [] and len(W.layout(ws)) == 1


def test_a_sentence_takes_the_windows_units():
    ws = W.rectangle(10, 8, 6.0, "pitched", 60.0, name="Hall", doors=False)
    ws.add_opening("wBC", 3.0, "window", height=9.0)
    problems = {p.code: p for p in W.check(ws)}

    def show(value, kind):
        return f"{value * 1000:.0f} mm" if kind in ("distance", "size") else f"{value:.1f} deg"
    assert problems["too_high"].values == {"top": (10.0, "distance"), "wall": (6.0, "distance"),
                                           "lintel": (0.05, "size")}
    assert problems["too_high"].sentence(show) == ("The window in the wall from B to C reaches 10000 mm high, but its "
                                                   "wall is 6000 mm high. Leave at least 50 mm of wall above it.")
    assert problems["roof_angle"].sentence(show) == ("\"Hall\": the roof angle is 60.0 deg – a pitched roof takes "
                                                     "2.0 deg to 45.0 deg.")
    assert all(p.where[0] in ("wall", "room", "opening", "node", "part", "workshop") for p in problems.values())


def test_what_names_something_that_is_not_there():
    ws = W.rectangle(10, 8, 4.0, "flat")
    ws.walls.append(W.Wall("ghost", "A", "nowhere"))
    ws.openings.append(W.Opening("lost", "no wall", 1.0))
    ws.rooms.append(W.Room("old", ("X", "Y", "Z"), "Old room"))
    said_ = [p.sentence() for p in W.check(ws)]
    assert "Wall \"ghost\" names a corner that is not there." in said_
    assert "Personnel door \"lost\" names a wall that is not there." in said_
    assert "\"Old room\" has no closed walls round it any more." in said_
    assert faults(W.parts(ws)) == []
    for edit in (lambda: ws.add_wall("A", "A"), lambda: ws.add_wall("A", "nowhere"), lambda: ws.wall("w?"),
                 lambda: ws.add_opening("wAB", 2.0, "hatch"), lambda: ws.add_node(1, 1, "A"), lambda: ws.room("r?"),
                 lambda: ws.move_node("nowhere", 0, 0), lambda: W.rectangle(0, 5)):
        with pytest.raises(W.WorkshopError):
            edit()


def test_an_empty_workshop_and_a_single_wall():
    ws = W.Workshop()
    assert W.parts(ws) == {} and W.check(ws) == [] and W.layout(ws) == [] and W.part_names(ws) == []
    a, b = ws.add_node(0, 0), ws.add_node(5, 0)
    ws.add_wall(a, b, 0.2)
    parts = W.parts(ws)
    assert list(parts) == ["wall w1", "flashings w1"] and faults(parts) == []      # 0621a: its drip
    assert box(parts["wall w1"]) == pytest.approx((0.0, -0.1, 0.0, 5.0, 0.1, W.FREE_WALL))
    assert [p.code for p in W.check(ws)] == ["no_room"]
    assert ws.node_at(0.01, 0.02) == a and ws.node_at(3, 3) not in (a, b)
    ws.remove_node(a)
    assert ws.walls == [] and list(ws.nodes) == [ws.node_at(3, 3)]


def test_a_part_that_cannot_be_made_is_named_not_raised(monkeypatch):
    ws = W.example()

    def broken(*_a, **_k):
        raise ZeroDivisionError
    monkeypatch.setattr(W, "_build_floor", broken)
    with pytest.raises(ZeroDivisionError):
        W.parts(ws)
    problems = []
    parts = W.parts(ws, problems=problems)
    assert "floor hall" not in parts and "wall wAB" in parts and len(parts) == 49        # 0621a: + 6 flashings, 0630a: + 6 aprons
    assert [p.sentence() for p in problems] == ["The part \"floor hall\" could not be drawn (ZeroDivisionError).",
                                                "The part \"floor shop\" could not be drawn (ZeroDivisionError)."]


def test_values_that_do_not_fit_are_named_and_built_with_a_safe_value():
    # set straight on the objects (the helpers and from_data refuse them): check() names each, parts() never raises
    ws = W.example()
    ws.room("hall").eaves = float("nan")
    ws.room("hall").lamps, ws.room("hall").lamp_spacing = "highbay", 0.01
    ws.wall("wAB").height = 5000
    ws.wall("wBC").thickness = "thick"
    ws.openings[0].width = None
    got = {(q.code, q.sentence()) for q in W.check(ws)}
    assert {("eaves", "\"Hall\": the eaves height is not a number."),
            ("thickness", "Wall \"wBC\": its thickness is not a number."),
            ("opening_size", "Opening \"o1\": its width is not a number."),
            ("lamps", "\"Hall\": the lamps are set 0.01 m apart – use 0.50 m or more."),
            ("wall_height", "The wall from A to B is set to 5000.00 m high – use 0.05 m to 1000.00 m, or leave its "
                            "height to the rooms beside it.")} <= got
    assert not {c for c, _s in got} & {"lost_room", "open_wall", "broken", "build"}     # one fault, one sentence
    parts = W.parts(ws, "full")
    assert faults(parts) == [] and len(W.layout(ws)) == 2
    assert box(parts["wall wAB"])[5] == pytest.approx(W.HIGHEST)                    # not a wall to the moon
    assert "opening o1 frame" not in parts and "opening o2 frame" in parts
    ws.nodes["B"] = ("here", None)
    assert ("number", "The corner B has no place: it needs two numbers.") in {(q.code, q.sentence()) for q in W.check(ws)}
    W.parts(ws, "full")
    # lamps and columns typed far too close: at least 0.5 m apart, a few thousand at most, and quick
    ws = W.rectangle(120, 40, 12.0)
    r = ws.rooms[0]
    r.lamps, r.lamp_spacing, r.columns, r.column_bay, r.column_across = "highbay", 0.001, "grid", 0.01, 0.01
    t = time.perf_counter()
    lamps, columns = W.lamp_points(ws, r.id), W.column_points(ws, r.id)
    assert len(lamps) <= 1.1 * W.MOST and len(columns) <= 1.1 * W.MOST and time.perf_counter() - t < 0.5
    assert min(math.dist(a[:2], b[:2]) for a, b in zip(lamps, lamps[1:])) >= W.CLOSEST - 1e-9


@pytest.mark.parametrize("edit, words", [
    (lambda ws: ws.add_node(float("nan"), 0), "A corner needs a place: two numbers."),
    (lambda ws: ws.move_node("A", 1, None), "A corner needs a place: two numbers."),
    (lambda ws: ws.add_node(1, 1, "A"), "There is a \"A\" already."),
    (lambda ws: ws.add_wall("A", "B", "x"), "A wall: its thickness is not a number."),
    (lambda ws: ws.add_wall("A", "C", 0.3, colour=1), "A wall has no setting \"colour\"."),
    (lambda ws: ws.add_opening("wAB", float("inf")), "An opening: its place along the wall is not a number."),
    (lambda ws: ws.remove_node("Q"), "There is no corner \"Q\"."),
    (lambda ws: (ws.add_opening("wAB", 3.0, "door"), ws.split_wall("wAB", 3.2)),
     "The new corner would lie in the personnel door of this wall. Move the opening or pick another place."),
])
def test_the_editing_helpers_refuse_in_words(edit, words):
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    before = W.to_data(ws)
    with pytest.raises(W.WorkshopError) as e:
        edit(ws)
    assert str(e.value) == words
    if "personnel" not in words:
        assert W.to_data(ws) == before                       # a refused edit changes nothing


def test_a_name_with_braces_is_shown_as_typed():
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    ws.rooms[0].name, ws.rooms[0].eaves = "{eaves} {x", 100.0
    (q,) = W.check(ws)
    assert q.sentence() == "\"{eaves} {x\": the eaves are 100.00 m high – use 1.80 m to 60.00 m."
    assert q.sentence(lambda v, kind: f"{v * 1000:.0f} mm") == "\"{eaves} {x\": the eaves are 100000 mm high – use " \
                                                               "1800 mm to 60000 mm."


def _three_in_a_row(low_eaves=3.0) -> W.Workshop:
    """A yard (no roof), a flat room of 5 m and a flat room of ``low_eaves`` in a row, 10 x 8 m each."""
    ws = W.Workshop()
    ws.nodes.update({"A": (0, 0), "B": (10, 0), "C": (20, 0), "D": (30, 0), "E": (30, 8), "F": (20, 8), "G": (10, 8),
                     "H": (0, 8)})
    for a, b in ("AB", "BC", "CD", "DE", "EF", "FG", "GH", "HA", "BG", "CF"):
        ws.walls.append(W.Wall("w" + a + b, a, b, 0.2))
    ws.rooms += [W.Room("yard", tuple("ABGH"), "Yard", 3.0, "open"), W.Room("mid", tuple("BCFG"), "Mid", 5.0, "flat"),
                 W.Room("low", tuple("CDEF"), "Low", low_eaves, "flat")]
    return ws


def test_a_flat_roof_has_its_parapet_where_it_meets_the_open_air_a_yard_or_a_lower_room():
    ws = _three_in_a_row()
    assert W.check(ws) == [] and W.sizes(5.0).parapet == 0.3 and W.sizes(3.0).parapet == 0.2
    H = W.wall_heights(ws)
    assert H["wBC"] == H["wBG"] == H["wCF"] == pytest.approx(5.3)        # outdoors, the yard, the lower room
    assert H["wCD"] == pytest.approx(3.2) and H["wAB"] == pytest.approx(3.0)        # the yard's wall: no parapet
    parts = W.parts(ws, "full")
    assert faults(parts) == []
    for name in ("wall wBG", "wall wCF"):                                # a coping on both, and the far side weathers
        assert {"trim", "wall_out", "wall_in"} <= set(parts[name].K)
    assert "wall_in" not in parts["wall wAB"].K
    # beside a higher room there is no parapet: the wall is the higher room's
    ws = _three_in_a_row(low_eaves=7.0)
    H = W.wall_heights(ws)
    assert H["wCF"] == H["wCD"] == pytest.approx(7.0 + W.sizes(7.0).parapet) and H["wBC"] == pytest.approx(5.3)
    assert faults(W.parts(ws, "full")) == []


def test_a_room_in_a_hall_is_indoors_and_in_a_yard_it_is_a_building():
    ws = island()
    wall = W.parts(ws, "full")["wall wRS"]
    assert set(wall.K) == {"dado", "wall_in", "wall_top"} and box(wall)[5] == pytest.approx(2.8)   # no parapet inside
    ws.rooms[0].roof = "open"                                 # the hall becomes a yard: the office stands outdoors
    parts = W.parts(ws, "full")
    wall = parts["wall wRS"]
    assert {"plinth", "wall_out", "wall_in", "trim"} <= set(wall.K) and "dado" in wall.K
    assert box(wall)[5] == pytest.approx(2.8 + W.sizes(2.8).parapet + 0.03) and faults(parts) == []


def test_a_room_inside_a_room_has_to_fit_under_the_roof_over_it():
    ws = island()                                             # hall: eaves 8 m, pitched 8 degrees; office 2.8 m
    assert W.check(ws) == []
    ws.room("office").eaves = 9.0
    (q,) = [q for q in W.check(ws) if q.code == "inside_height"]
    low = 8.0 - W.SINK + math.tan(math.radians(8.0)) * 5.0   # the hall's roof over the office's lowest corner
    assert q.stops and q.where == ("room", "office") and q.values["roof"][0] == pytest.approx(low, abs=0.02)
    assert q.sentence(lambda v, kind: "N") == ("\"Office\" stands inside \"Workshop\" but is higher than the roof over "
                                               "it (N against N): that roof would run through it. Make the room lower.")
    ws.room("office").eaves = 8.2                             # under the slope it still fits
    assert W.check(ws) == []
    ws.rooms[0].roof = "open"                                 # in a yard nothing is over it
    ws.room("office").eaves = 20.0
    assert [q.code for q in W.check(ws)] == []


def test_a_very_sharp_corner_between_a_low_and_a_high_wall_is_closed():
    y = 10 * math.tan(math.radians(13))
    ws = W.Workshop()
    ws.nodes.update({"A": (0, 0), "B": (10, 0), "C": (10, y), "D": (10, 8), "E": (0, 8)})
    for a, b, t in (("A", "B", .3), ("B", "C", .3), ("C", "D", .3), ("D", "E", .3), ("E", "A", .3), ("A", "C", .2)):
        ws.walls.append(W.Wall("w" + a + b, a, b, t))
    for r in ws.sync_rooms():
        r.eaves, r.roof = (3.0 if "B" in r.nodes else 5.0), "flat"
    assert [(q.code, q.stops) for q in W.check(ws)] == [("sharp", False)]
    parts = W.parts(ws, "simple")
    assert faults(parts) == []
    # the high wall E-A ends at A with a face of its own, from the floor to its top: no look into the wall
    ends = [pts for pts, _uv, k, _m in parts["wall wEA"].faces()
            if all(abs(x) < 0.16 and y < 0.2 for x, y, _z in pts) and abs(normal(pts)[2]) < 1e-6
            and max(z for _x, _y, z in pts) > 5.0 and min(z for _x, _y, z in pts) < 0.01]
    assert len(ends) == 1


def test_what_is_no_wall_or_room_is_left_out_and_said():
    for spoil in (lambda ws: ws.walls.append(None), lambda ws: ws.rooms.append(2.5),
                  lambda ws: setattr(ws, "openings", None), lambda ws: setattr(ws.walls[0], "id", [])):
        ws = W.rectangle(10, 8, 4.0, "flat")
        spoil(ws)
        assert "This workshop holds something that is not a wall, a room, an opening or a column. It is left out." \
            in [q.sentence() for q in W.check(ws) if q.code == "broken"]
        assert set(W.part_names(ws)) == set(W.parts(ws)) and faults(W.parts(ws)) == []


def test_a_wall_that_ends_inside_a_room_is_a_wall_in_that_room():
    ws = W.rectangle(10, 8, 4.0, "flat", doors=False)
    m = ws.split_wall("wAB", 5.0)
    ws.nodes["S"] = (5.0, 4.0)
    ws.walls.append(W.Wall("spur", m, "S", 0.15))
    ws.sync_rooms()
    (q,) = W.check(ws)
    assert (q.code, q.stops) == ("open_wall", False)
    assert q.sentence() == (f"The wall from {m} to S ends in the middle of \"Workshop\": it closes no room of its own. "
                            "It is built as a wall inside that room.")
    parts = W.parts(ws, "full")
    assert len(W.layout(ws)) == 1 and faults(parts) == []
    assert set(parts["wall spur"].K) == {"dado", "wall_in", "wall_top"}
    assert box(parts["wall spur"]) == pytest.approx((4.925, 0.1, 0.0, 5.075, 4.0, 4.0))


def test_a_wall_goes_up_to_the_roof_on_both_its_sides():
    # a mono-pitch roof: the high wall and the two gables follow it; the inside lining goes up into the roof
    ws = W.rectangle(18, 10, 4.5, "mono", 6.0, doors=False)
    parts = W.parts(ws, "simple")
    rise = math.tan(math.radians(6.0))
    assert box(parts["wall wAB"])[5] == pytest.approx(4.5)
    for name in ("wall wBC", "wall wCD", "wall wDA"):
        assert box(parts[name])[5] == pytest.approx(4.5 + rise * 9.9, abs=0.02)
    top = max(z for pts, _uv, k, _m in parts["wall wCD"].faces() if k == "wall_in" for _x, _y, z in pts)
    assert top == pytest.approx(box(parts["wall wCD"])[5] - rise * 0.2, abs=1e-6)     # the wall's top at its inner face
    # two rooms with different roofs share a wall: it is closed up to the higher of the two at every point
    ws = skew()
    parts = W.parts(ws, "full")
    lay = {i.room.id: i for i in W.layout(ws)}
    assert faults(parts) == [] and set(lay) == {"r1", "r2", "r3"}
    assert box(parts["wall wBG"])[5] > 7.0 and box(parts["wall wGD"])[5] > 4.5      # above both rooms' eaves


# ----------------------------------------------------------------------------------------------------------------------
# kinds, sizes and speed
# ----------------------------------------------------------------------------------------------------------------------

def test_the_surface_kinds_the_owner_asked_for():
    assert len(set(W.KIND_IDS)) == len(W.KINDS) == 31            # prep 0624: +6 kinds, 0820a: +3
    assert {"wall_out", "wall_in", "plinth", "roof_out", "roof_in", "roof_light", "floor", "frame", "glass", "column",
            "lamp_body", "lamp_glow"} <= set(W.KIND_IDS)
    assert all(W.KIND_WORDS[k] and len(W.KIND_COLOUR[k]) == 3 for k in W.KIND_IDS)
    used = {k for case in ("example", "island", "curved") for p in W.parts(CASES[case](), "full").values() for k in p.K}
    new = {"steel", "deck", "deck_under", "handrail", "tread", "marking",      # prep 0624: made in test_workshop_0624.py
           "timber", "concrete", "rubber"}                                          # task 0820a: test_workshop_0820.py
    assert used == set(W.KIND_IDS) - new                                  # every kind is made by something


def test_speed_on_this_machine(capsys):
    """Full builds and a one-corner change: measured here, with generous limits (the numbers are in the report)."""
    rows = []
    for label, make, node in (("2 rooms", W.example, "B"), ("12 rooms", twelve, "n11"),
                              ("hall 120 x 40", lambda: W.rectangle(120, 40, 12), "B")):
        ws = make()
        full = min(_timed(lambda: W.parts(ws, "full")) for _ in range(3))
        simple = min(_timed(lambda: W.parts(ws, "simple")) for _ in range(3))
        x, y = ws.nodes[node]
        ws.move_node(node, x + 0.2, y)
        names = W.changes(ws, node=node)
        corner = min(_timed(lambda: W.parts(ws, only=W.changes(ws, node=node))) for _ in range(3))
        rows.append((label, full, simple, corner, len(names), len(W.part_names(ws))))
    with capsys.disabled():
        for label, full, simple, corner, n, total in rows:
            print(f"\n  workshop {label}: full {full * 1000:.1f} ms, simple {simple * 1000:.1f} ms, "
                  f"a corner {corner * 1000:.1f} ms ({n} of {total} parts)", end="")
    assert all(full < 0.5 and corner < 0.05 for _l, full, _s, corner, _n, _t in rows)


def _timed(call) -> float:
    t = time.perf_counter()
    call()
    return time.perf_counter() - t


def test_0726_unknown_column_section_and_wide_roof_lights_are_said():
    from fresing_render.core import workshop as W
    ws = W.example()
    r = ws.rooms[0]
    r.column_section = "HEB 300"
    r.roof, r.roof_lights, r.light_width = "pitched", 2, 50.0
    codes = {p.code: p.sentence() for p in W.check(ws)}
    assert "HEB 300" in codes["section"] and "HEA" in codes["section"]
    assert "light_width" in codes
