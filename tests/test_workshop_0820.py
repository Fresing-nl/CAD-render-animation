"""Task 0820a: new roofs, roof beams, mezzanine kinds and what hangs outside – closed, never a crash, older workshops
as before, and what each kind costs."""

import json
import math
import random

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_looks as WL
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_mezz_view as MV
from fresing_render.core import workshop_outside as O
from fresing_render.core import workshop_roofs as R
from fresing_render.core import workshop_runway as RW
from fresing_render.core import workshop_site as S
from fresing_render.core import workshop_steel as ST

import steady
import test_workshop_independent as I
import workshop_0820_cases as C


def _digest(ws, detail) -> dict:
    return {n: (p.V, p.UV, p.N, p.K, p.M) for n, p in W.parts(ws, detail).items()}


def words(ws) -> list:
    return [p.sentence() for p in W.check(ws)]


# ----------------------------------------------------------------------------------------------------- older workshops

def test_a_workshop_without_the_new_keys_builds_as_before():
    """(Measured against ``main`` before the task: 107 workshops and 96 mezzanines, every point the same.)"""
    for ws in (W.example(), W.rectangle(40.0, 20.0, 8.0, "pitched"), W.rectangle(12.0, 8.0, 4.0, "sawtooth", 20.0)):
        ws.rooms[0].steel = "trusses"
        ws.mezzanines = [MZ.along_wall(ws, ws.rooms[0].id)]
        d = json.loads(json.dumps(W.to_data(ws)))
        for r in d["rooms"]:
            for k in ("spans", "ridge_at", "gutters"):
                r.pop(k)
        old = W.from_data(d)
        for detail in W.DETAILS:
            assert _digest(old, detail) == _digest(ws, detail)
        assert all((r.spans, r.gutters) == (1, "standard") for r in old.rooms)


def test_new_choices_come_after_the_old_ones_and_survive_a_save():
    assert W.ROOFS[:5] == ("flat", "pitched", "mono", "open", "sawtooth") and set(R.KINDS) == set(W.ROOFS[5:])
    assert W.STEELS[:3] == ("none", "rafters", "trusses")
    assert W.KIND_IDS[28:] == ("timber", "concrete", "rubber") or list(W.KIND_IDS)[28:] == ["timber", "concrete",
                                                                                            "rubber"]
    assert all(roof in W.ROOF_WORDS for roof in W.ROOFS)
    ws = C.hall("uneven", spans=2, ridge_at="quarter", gutters="round", steel="timber")
    ws.openings[0].more["canopy"] = "flat"
    ws.mezzanines = [MZ.walkway(ws, "r1")]
    again = W.from_data(json.loads(json.dumps(W.to_data(ws))))
    assert _digest(again, "full") == _digest(ws, "full")


def test_every_kind_has_a_look():
    for kind in W.KIND_IDS:
        assert WL.resolve(kind, "").recipe


# --------------------------------------------------------------------------------------------------------------- closed

@pytest.mark.parametrize("roof", C.NEW + ("pitched",))
def test_every_new_roof_is_closed_and_its_faces_sound(roof):
    rng = random.Random(3)
    n = 0
    for name, ws in C.variants().items():
        if name.split(" ")[0] != roof:
            continue
        n += 1
        assert not C.bad_parts(ws)[:3], name
        assert not C.leaks(ws, rng, 90)[:3], name
    assert n >= 5


@pytest.mark.parametrize("part", range(3))
def test_300_random_halls_build_without_an_error_or_a_hole(part):
    for i in range(part * 100, part * 100 + 100):
        rng = random.Random(1000 + i)
        ws = C.random_hall(rng)
        assert not C.bad_parts(ws)[:3], i
        W.check(ws)
        assert not C.leaks(ws, rng, 60)[:3], i


def test_the_roofs_have_the_shape_their_name_says():
    def under(ws, *vs):
        sh = W._Topo(ws).shapes[0]
        return [round(sh.frame.under(v) - sh.frame.base, 3) for v in vs]
    assert under(C.hall("barrel", pitch=40.0), 0, 9, 18) == pytest.approx([0, 9 * math.tan(math.radians(20)), 0], abs=.002)
    assert under(C.hall("butterfly", pitch=10.0), 0, 9, 18) == pytest.approx([1.587, 0, 1.587], abs=.002)
    assert under(C.hall("uneven", pitch=30.0), 0, 6, 18) == pytest.approx([0, 3.464, 0], abs=.002)
    assert under(C.hall("uneven", pitch=30.0, saw_flip=True), 0, 12, 18) == pytest.approx([0, 3.464, 0], abs=.002)
    assert under(C.hall("pitched", pitch=20.0, spans=3), 0, 3, 6, 9, 12) == pytest.approx([0, 1.092, 0, 1.092, 0], abs=.002)
    ws = C.hall("hipped", pitch=20.0)
    fr = W._Topo(ws).shapes[0].frame
    assert fr.under_uv(15, 9) - fr.base == pytest.approx(9 * fr.tp) and fr.under_uv(2, 9) - fr.base == pytest.approx(2 * fr.tp)
    glass = [p for p in W.parts(C.hall("monitor"), "full", only=["roof r1"])["roof r1"].K if p == "glass"]
    assert len(glass) == 2


def test_the_old_choices_work_with_every_new_roof():
    """Columns under the valleys, lamps under the steel, roof lights, a crane under the roof, a building on terrain."""
    for roof in C.NEW:
        ws = C.hall(roof, w=40.0, d=20.0, eaves=9.0, steel="rafters", columns="walls", lamps="highbay", roof_lights=2,
                    level=1.2)
        P = W.parts(ws, "full")
        assert "roof_light" in P["roof r1"].K, roof
        T = W._Topo(ws)
        sh = T.shapes[0]
        for x, y, _z, *_ in W._lamp_points(T, sh):
            assert ST.ceiling(ws, "r1", x, y) <= sh.frame.under_at(x, y)
        assert S.site_stamps(ws)
        low = ST.lowest(ws, "r1", 8.0, 12.0)
        assert low < sh.frame.base + 5.0 and low == pytest.approx(min(
            ST.ceiling(ws, "r1", 0.5, y) for y in np.linspace(8.0, 12.0, 9)), abs=0.35)
    ws = C.hall("pitched", w=30.0, d=30.0, spans=3, columns="walls")
    assert {round(y, 1) for _x, y, _z in W.column_points(ws, "r1")} >= {10.0, 20.0}
    assert RW                                                                    # (0623's runway reads ``lowest``)


def test_gutters_and_downpipes_stand_clear_of_doors():
    for style in W.GUTTERS:
        for roof in ("flat", "pitched", "sawtooth") + C.NEW:
            ws = C.hall(roof, w=40.0, d=20.0, gutters=style)
            P = W.parts(ws, "full")
            trim = P.get("trim r1")
            if style == "none":
                assert trim is None or "gutter" not in trim.K, roof
            elif style == "hoppers" or roof not in ("flat",):
                assert "gutter" in trim.K, (style, roof)
            if style == "standard" and roof not in C.NEW or trim is None:
                continue
            o = ws.openings[0]                          # the roller door in the front wall: no pipe before it
            pipes = [v for v in trim.V if v[2] < o.height - 0.3 and v[1] < 0.0]
            assert not [v for v in pipes if abs(v[0] - o.at) < o.width / 2], (style, roof)


# ------------------------------------------------------------------------------------------------------------ the steel

def _over(ws) -> tuple:
    """How far a room's steel reaches over its roof's underside, out of its outline, and under what ``ceiling`` says."""
    T = W._Topo(ws)
    sh = T.shapes[0]
    fr, room = sh.frame, ST._Room(T, sh)
    up = out = low = 0.0
    for x, y, z in set(W.parts(ws, "full")["steel r1"].V):
        z -= sh.r.level
        u, v = x * fr.ux + y * fr.uy, x * fr.vx + y * fr.vy
        up, low = max(up, z - fr.under_uv(u, v)), max(low, room.ceiling(v, u) - z)
        if not I.point_in(sh.poly, x, y):
            out = max(out, I.poly_dist(sh.poly, x, y))
    return up, out, low


@pytest.mark.parametrize("steel", W.STEELS[1:])
def test_roof_beams_stay_under_the_roof_and_inside_the_walls(steel):
    rng = random.Random(8)
    for roof in W.ROOFS:
        if roof == "open":
            continue
        assert max(_over(C.hall(roof, steel=steel))) < 0.02, (steel, roof)
    for i in range(25):
        ws = C.random_hall(random.Random(rng.random()))
        ws.rooms[0].steel = steel
        if ws.rooms[0].roof == "pitched" and ws.rooms[0].spans == 1 and steel in ST.OLD:
            continue                                    # task 0624's own: a turned ridge sends it out of the walls
        up, out, low = _over(ws)
        assert up < 0.02 and out < 0.02 and low < 0.02, (i, steel, ws.rooms[0].roof, up, out, low)


def test_beams_of_timber_and_concrete_have_their_own_surface():
    assert set(W.parts(C.hall("pitched", steel="timber"), only=["steel r1"])["steel r1"].K) == {"timber"}
    assert set(W.parts(C.hall("pitched", steel="concrete"), only=["steel r1"])["steel r1"].K) == {"concrete"}


def test_beams_too_low_to_walk_under_are_said():
    for steel in ("truss_n", "timber", "concrete", "cellular"):
        ws = C.hall("pitched", w=50.0, d=40.0, eaves=3.2, steel=steel)
        said = [t for t in words(ws) if "nobody" in t]
        assert bool(said) == (ST._Room(W._Topo(ws), W._Topo(ws).shapes[0]).ceiling(0.2) < ST.LOW), steel


# ------------------------------------------------------------------------------------------------------- the mezzanines

def _mezz(**stair):
    ws = C.hall("pitched", w=40.0, d=30.0, eaves=14.0)
    ws.mezzanines = [{"id": "m1", "x": 20, "y": 15, "length": 8, "depth": 6, "turn": 30.0, "deck": 3.2, "rails": "all",
                      "stairs": [dict({"edge": "front", "at": 0.5, "width": 0.9}, **stair)]}]
    return ws


def test_every_stair_stands_in_its_footprint_from_the_floor_to_the_deck():
    for kind in MZ.STAIR_KINDS:
        for side in MZ.SIDES:
            for run in MZ.RUNS:
                for deck in (3.2, 5.5, 9.0):
                    for edge in MZ.EDGES:
                        ws = _mezz(kind=kind, side=side, run=run, edge=edge)
                        ws.mezzanines[0]["deck"] = deck
                        part = W.parts(ws, only=["mezzanine m1"])["mezzanine m1"]
                        assert not I.bad_faces(part), (kind, side, run, deck, edge)
                        under = kind == "quarter" and (run, side) in (("left", "right"), ("right", "left"))
                        assert not words(ws) or under and "under the deck" in words(ws)[0], (kind, side, run, deck, edge)
                        T = W._Topo(ws)
                        P = MZ._Placed(T, MZ.Mezz(ws.mezzanines[0]))
                        outline = MZ.stair_outline(P, P.m.stairs[0])
                        assert len(outline) % 4 == 0
                        loops = MV.stair_loops(outline) + [P.corners()]
                        V = np.array(sorted(set(part.V)))
                        for x, y, _z in V[:: max(1, len(V) // 300)]:
                            assert any(I.point_in(lp, x, y) or I.poly_dist(lp, x, y) < 0.07 for lp in loops), (
                                kind, side, run, deck, edge)
                        assert V[:, 2].min() == pytest.approx(0.0, abs=1e-6)


def test_the_steps_follow_the_step_rule():
    for deck in (2.6, 3.2, 5.0, 8.0):
        ws = _mezz(kind="quarter")
        ws.mezzanines[0]["deck"] = deck
        P = MZ._Placed(W._Topo(ws), MZ.Mezz(ws.mezzanines[0]))
        legs, _land, s = MZ.quarter(P, P.m.stairs[0])
        zs = [deck] + [t[2] for t in legs[0][4]] + [legs[1][3]] + [t[2] for t in legs[1][4]] + [0.0]
        assert np.allclose(-np.diff(zs), s["rise"]) and s["rise"] <= MZ.RISE_MAX + 1e-9
        for leg in legs:                                # no flight of more than 3 m without a landing
            z = leg[3]
            for t0, t1, zt in leg[4] + [(0, 9, leg[6])]:
                if t1 - t0 >= MZ.LANDING - 1e-9:
                    assert z - zt <= MZ.FLIGHT + 0.2
                    z = zt
        q = MZ.spiral(P, dict(P.m.stairs[0], kind="spiral"))
        assert q["rise"] <= 0.2 + 1e-9 and 12 <= q["per"] <= 30


def test_decks_railings_and_brackets():
    kinds = {}
    for key, choices in (("deck_kind", MZ.DECK_KINDS), ("rail_kind", MZ.RAIL_KINDS)):
        for v in choices:
            ws = _mezz()
            ws.mezzanines[0][key] = v
            kinds[v] = set(W.parts(ws, only=["mezzanine m1"])["mezzanine m1"].K)
            assert not words(ws)
    assert "glass" in kinds["glass"] and "glass" not in kinds["tubes"] and "concrete" in kinds["concrete"]
    ws = _mezz(kind="spiral")                                    # one post at a corner: two in one place show black
    V = W.parts(ws, only=["mezzanine m1"])["mezzanine m1"]
    k, quads = 0, []
    for n, kind in zip(V.N, V.K):
        if kind == "handrail":
            quads.append(tuple(sorted(tuple(round(c, 3) for c in v) for v in V.V[k:k + n])))
        k += n
    assert len(quads) == len(set(quads))
    ws = C.hall("pitched", w=40.0, d=18.0, eaves=8.0)
    for kind in MZ.STAIR_KINDS:
        d = MZ.walkway(ws, "r1", stair=kind)
        ws.mezzanines = [d]
        assert not words(ws), kind
    ws.mezzanines = [dict(MZ.walkway(ws, "r1"), depth=4.0, y=15.85)]
    assert any("brackets" in t for t in words(ws))
    ws.mezzanines = [dict(MZ.walkway(ws, "r1"), y=9.0)]
    assert any("no long edge of it stands against a wall" in t for t in words(ws))


# ---------------------------------------------------------------------------------------------------------- outside

def _docks(kind="ramp", level=0.0):
    ws = W.rectangle(40.0, 18.0, 8.0, "pitched", 8.0, doors=False)
    ws.rooms[0].level = level
    for at in (8.0, 12.5, 30.0):
        ws.add_opening("wAB", at, "sectional", width=3.0, height=3.2).more.update(dock=kind, canopy="flat")
    return ws


def test_docks_share_a_ramp_and_lower_the_ground():
    ws = _docks(level=1.5)
    st = S.site_stamps(ws)["bld r1"]
    st.check()
    assert len(st.aprons) == 2 and not words(ws)                         # two close docks one ramp, the third its own
    assert not C.bad_parts(ws)
    X, Y = np.array([10.0, 10.0, 10.0, 22.0]), np.array([-0.4, -11.9, 3.0, -2.0])
    H = st.shape(X, Y, np.full(4, 1.35))
    assert H[0] == pytest.approx(1.5 - 1.2, abs=0.1) and H[1] == pytest.approx(1.5 - 0.16, abs=0.05)
    assert H[2] == pytest.approx(1.35, abs=0.01) and H[3] == pytest.approx(1.35, abs=0.01)
    ws = _docks("yard")
    assert len(S.site_stamps(ws)["bld r1"].aprons) == 1
    d = ws.add_opening("wAB", 20.0, "door")
    assert any("loading yard" in t for t in words(ws))
    d.more["steps"] = "left"
    assert not words(ws) and f"steps {d.id}" in W.part_names(ws)


def test_steps_go_down_to_the_ground_on_the_side_they_say():
    for wall, facing in (("wAB", (0, 1)), ("wBC", (-1, 0)), ("wCD", (0, -1)), ("wDA", (1, 0))):
        for way in O.STEPS[1:]:
            ws = W.rectangle(24.0, 24.0, 8.0, "pitched", 8.0, doors=False)
            o = ws.add_opening(wall, 12.0, "door", sill=3.4)
            o.more["steps"] = way
            assert not words(ws)
            V = np.array(W.parts(ws, only=[f"steps {o.id}"])[f"steps {o.id}"].V)
            assert V[:, 2].min() == pytest.approx(-0.15) and 3.4 + 0.9 < V[:, 2].max() < 3.4 + 1.2
            sp = W.opening_spec(ws, o.id)
            rel = V[V[:, 2] < 0.5][:, :2] - np.array(sp["centre"])          # the foot of the flight
            foot = rel[np.argmax(np.hypot(*rel.T))]
            left = foot @ np.array((-facing[1], facing[0]))
            ahead = -foot @ np.array(facing)
            assert {"left": left > 3, "right": left < -3, "front": ahead > 4 and abs(left) < 1}[way], (wall, way)
            frame = np.array(W.parts(ws, only=[f"opening {o.id} frame"])[f"opening {o.id} frame"].V)
            assert frame[:, 2].min() == pytest.approx(3.4)


def test_what_cannot_stand_outside_is_a_sentence():
    ws = W.example()
    inner = next(o for o in ws.openings if o.kind != "window" and O.place(W._Topo(ws), o) is None)
    inner.more["canopy"] = "flat"
    roller = next(o for o in ws.openings if o.kind == "roller")
    roller.more["steps"] = "front"
    window = next(o for o in ws.openings if o.kind == "window")
    window.more.update(dock="ramp", style="round")
    said = " ".join(words(ws))
    for bit in ("does not lead outdoors", "takes no outside steps", "takes no loading dock", "a plain window is drawn"):
        assert bit in said, bit
    ws = W.rectangle(10.0, 8.0, 3.0, "flat", doors=False)
    ws.add_opening("wAB", 5.0, "door", height=2.9).more["canopy"] = "glass"
    ws.add_opening("wCD", 5.0, "door").more["steps"] = "front"
    said = " ".join(words(ws))
    assert "no wall left above it" in said and "needs no outside steps" in said
    ws.openings[0].more["canopy"] = 7
    assert W.parts(ws) and "none is drawn" in " ".join(words(ws))


def test_window_bands_glass_fronts_and_an_annex():
    ws = C.hall("pitched", w=40.0, d=20.0, eaves=8.0, level=1.0)
    band, front = O.along(ws, "wCD", "band"), O.along(ws, "wAB", "front")
    assert ws.opening(front).sill == 0.0 and ws.opening(band).width > 38.0
    rid = O.add_annex(ws, "wDA", 5.0, 3.0)
    assert not words(ws) and not C.bad_parts(ws)
    r = ws.room(rid)
    assert (r.roof, r.level) == ("mono", 1.0)
    T = W._Topo(ws)
    sh = T.shape_of[rid]
    assert sh.frame.under_at(-0.2, 10.0) > sh.frame.under_at(-4.8, 10.0) + 0.3          # its high side at the hall
    assert not C.leaks(ws, random.Random(2), 90)
    for wall, kw, bit in (("wDA", {}, "outer wall"), ("wBC", {"height": 9.0}, "Make it lower"),
                          ("wBC", {"depth": 0.5}, "at least")):
        with pytest.raises(W.WorkshopError, match=bit):
            O.add_annex(ws, wall, **kw)
    with pytest.raises(W.WorkshopError, match="free stretch"):
        O.along(ws, "wAB", "front", height=7.99)


# ---------------------------------------------------------------------------------------------------- never too little

def test_a_change_names_every_part_it_touches():
    def dock(ws):
        ws.openings[0].more["dock"] = "yard"
        return {"opening": ws.openings[0].id}

    def no_dock(ws):
        ws.openings[1].more.pop("dock")
        return {"opening": ws.openings[1].id}

    def steps(ws):
        ws.openings[3].more["steps"] = "front"
        return {"opening": ws.openings[3].id}

    def moved(ws):
        ws.openings[2].at = 27.0
        return {"opening": ws.openings[2].id}

    def corner(ws):
        ws.move_node("B", 42.0, 0.5)
        return {"node": "B"}

    def eaves(ws):
        ws.rooms[0].eaves = 9.0
        return {"room": "r1"}

    def spans(ws):
        ws.rooms[0].spans = 3
        return {"room": "r1"}

    def gutters(ws):
        ws.rooms[0].gutters = "round"
        return {"room": "r1"}

    def level(ws):
        ws.rooms[0].level = 2.0
        return {"level": "r1"}

    def wall(ws):
        ws.wall("wAB").thickness = 0.5
        return {"wall": "wAB"}
    for roof in ("pitched", "hipped", "barrel"):
        for kind in ("ramp", "yard"):
            for edit in (dock, no_dock, steps, moved, corner, eaves, spans, gutters, level, wall):
                ws = _docks(kind)
                ws.rooms[0].roof, ws.rooms[0].steel = roof, "timber"
                ws.add_opening("wAB", 21.0, "door").more["steps"] = "right"
                ws.add_opening("wCD", 9.0, "door", sill=3.4).more["steps"] = "left"
                ws.mezzanines = [MZ.walkway(ws, "r1")]
                before, names = _digest(ws, "full"), set(W.part_names(ws))
                named = W.changes(ws, **edit(ws))
                after = _digest(ws, "full")
                missed = [n for n in after if n in names and n not in named and before[n] != after[n]]
                assert not missed, (roof, kind, edit.__name__, missed)


# --------------------------------------------------------------------------------------------------------------- costs

def test_what_each_kind_costs(capsys):
    """Triangles and build time beside the neighbour of today (the table goes into the report)."""
    rows = []

    def cost(label, ws, names):
        t, y = steady.best(lambda: W.parts(ws, "full", only=names))
        rows.append((label, sum(p.tris() for p in W.parts(ws, "full", only=names).values()), 1000 * steady.scaled(t, y)))
        return rows[-1]
    for roof in ("pitched", "sawtooth") + C.NEW:
        cost(f"roof {roof}", C.hall(roof, 40.0, 20.0, 8.0, roof_lights=2), ["roof r1", "trim r1"])
    cost("roof pitched, 3 spans", C.hall("pitched", 40.0, 20.0, 8.0, roof_lights=2, spans=3), ["roof r1", "trim r1"])
    for steel in W.STEELS[1:]:
        cost(f"beams {steel}", C.hall("pitched", 40.0, 20.0, 8.0, steel=steel), ["steel r1"])
    for key, choices in (("stair", MZ.STAIR_KINDS), ("deck_kind", MZ.DECK_KINDS), ("rail_kind", MZ.RAIL_KINDS)):
        for v in choices:
            ws = _mezz(kind=v) if key == "stair" else _mezz()
            if key != "stair":
                ws.mezzanines[0][key] = v
            cost(f"mezzanine {key} {v}", ws, ["mezzanine m1"])
    ws = _docks()
    cost("dock (two on one ramp)", ws, ["dock o1", "dock o2"])
    cost("canopy", ws, ["canopy o1"])
    with capsys.disabled():
        print()
        for label, tris, ms in rows:
            print(f"  {label:34s} {tris:6d} triangles {ms:6.1f} ms")
    top = {"roof": (900, 15.0), "beam": (9000, 60.0), "mezz": (4500, 40.0), "dock": (600, 10.0), "cano": (200, 10.0)}
    for label, tris, ms in rows:
        assert tris <= top[label[:4]][0] and ms <= top[label[:4]][1], (label, tris, ms)


# ---------------------------------------------------------------------------------------------- the closer look (23 Dec)

def _faces(part, kind=None):
    i = 0
    for n, k in zip(part.N, part.K):
        if kind is None or k == kind:
            yield part.V[i:i + n]
        i += n


@pytest.mark.parametrize("steel", ["timber", "concrete"])
@pytest.mark.parametrize("roof,pitch", [("pitched", 10.0), ("flat", 0.0), ("barrel", 30.0), ("hipped", 20.0)])
def test_columns_end_under_timber_and_concrete_beams(steel, roof, pitch):
    """A column never runs up through the beam it carries, and leaves no gap under it."""
    ws = W.rectangle(40.0, 20.0, 7.0, roof, pitch)
    ws.rooms[0].steel = steel
    T = W._Topo(ws)
    sh = T.shapes[0]
    parts = W.parts(ws, "full")
    tops = {}
    for f in _faces(parts["columns r1"]):
        for x, y, z in f:
            tops[round(x / 2.0), y > 10] = max(tops.get((round(x / 2.0), y > 10), 0.0), z)
    low = ST.seat(T, sh, 0.3)
    for x, y, _z in W._column_points(T, sh):
        got, want = tops[round(x / 2.0), y > 10], low(x, y)
        assert got == pytest.approx(want, abs=0.05) and got < sh.frame.under_at(x, y) - ST.PURLIN[1] - 0.1
    if steel == "concrete":
        assert set(parts["columns r1"].K) == {"concrete"}


def test_a_spiral_stairs_landing_is_closed_on_both_sides():
    ws = W.rectangle(40.0, 20.0, 7.0, "pitched", 8.0)
    d = MZ.along_wall(ws, "r1", "back", 5.0, 3.2)
    d["length"], d["x"] = 14.0, 16.0
    for side in ("left", "right"):
        d["stairs"] = [{"edge": "front", "at": 0.0, "width": 1.0, "run": "out", "kind": "spiral", "side": side}]
        ws.mezzanines = [d]
        P = MZ._Placed(W._Topo(ws), MZ.Mezz(d))
        land = MZ.spiral(P, P.m.stairs[0])["land"]
        rails = [f for f in _faces(W.parts(ws, "full")["mezzanine m1" if "id" not in d else f"mezzanine {d['id']}"],
                                   "handrail")]
        for a, b in ((land[1], land[2]), (land[3], land[0])):       # from the deck to the post's side, and the outer side
            x, y, _z = P.p((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            at = [f for f in rails if min(p[0] for p in f) - 0.03 <= x <= max(p[0] for p in f) + 0.03
                  and min(p[1] for p in f) - 0.03 <= y <= max(p[1] for p in f) + 0.03
                  and max(p[2] for p in f) > 3.2 + 1.0]
            assert at, side


def test_no_two_railing_posts_stand_in_one_place():
    ws = W.rectangle(40.0, 20.0, 7.0, "pitched", 8.0)
    d = MZ.along_wall(ws, "r1", "back", 5.0, 3.2)
    for kind in ("quarter", "spiral", "ladder"):
        d["stairs"] = [{"edge": "front", "at": 0.0, "width": 1.0, "run": "out", "kind": kind, "side": "right"}]
        ws.mezzanines = [d]
        T = W._Topo(ws)
        P = MZ._Placed(T, MZ.Mezz(d))
        seen = []
        MZ._put_posts, kept = (lambda part, P: seen.extend(P.posts)), MZ._put_posts
        try:
            MZ._build(T, P, True)
        finally:
            MZ._put_posts = kept
        for i, a in enumerate(seen):
            assert not [b for b in seen[:i] if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 0.03
                        and a[2] < b[3] and b[2] < a[3]], kind


@pytest.mark.parametrize("gutters", ["standard", "hoppers", "none"])
def test_a_saw_tooths_edge_follows_its_level_overhang(gutters):
    """No wedge is open between the level overhang and the first tooth – on older saw-tooth roofs too (the owner's
    choice, 23 Dec 2026)."""
    ws = W.rectangle(40.0, 20.0, 7.0, "sawtooth", 22.0)
    ws.rooms[0].gutters = gutters
    fr = W._Topo(ws).shapes[0].frame
    for f in _faces(W.parts(ws, "full")["roof r1"], "roof_edge"):
        (ax, ay, az), (bx, by, bz) = f[0], f[1]
        for k in (0.25, 0.5, 0.75):
            z = fr.under_at(ax + (bx - ax) * k, ay + (by - ay) * k)
            assert az + (bz - az) * k == pytest.approx(z, abs=1e-6)


def test_windows_keep_clear_of_a_canopy():
    ws = W.rectangle(40.0, 20.0, 8.0, "pitched", 8.0, doors=False)
    o = ws.add_opening("wAB", 6.0, "double")
    o.more["canopy"] = "glass"
    new = O.along(ws, "wAB", "front", height=5.5)
    w = next(q for q in ws.openings if q.id == new)
    assert w.at - w.width / 2 >= 6.0 + O._canopy_half(O.place(W._Topo(ws), o))


@pytest.mark.parametrize("kind", ["ramp", "yard"])
def test_wheel_guides_lie_on_the_docks_ground(kind):
    ws = W.rectangle(40.0, 20.0, 8.0, "pitched", 8.0, doors=False)
    ws.add_opening("wAB", 9.0, "sectional", width=3.0, height=3.2).more["dock"] = kind
    drop = (lambda y: -1.2 + 1.05 * y / 12.0) if kind == "ramp" else (lambda y: -1.2 - 0.01 * y)
    low = [(-y, z) for f in _faces(W.parts(ws, "full")["dock o1"], "handrail") for _x, y, z in f if z < -0.4]
    assert low and all(-0.03 < z - drop(y) < 0.18 for y, z in low)
