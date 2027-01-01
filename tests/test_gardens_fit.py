"""1015g. Exercise the real catalogues together, including the final contact planes."""

SECS = 61      # until a run has recorded it (task 1022)
import json

import bpy  # noqa: F401  the yard's lettering uses mathutils
import numpy as np
import pytest

from fresing_render.core import barrier_kinds as BK, extra_pieces as X
from fresing_render.core import garden_life as life, garden_things as G, yard_life, yard_things as Y

PLOT = [(0, 0), (8, 0), (8, 14), (0, 14)]


def test_two_shelves():
    assert not G.things("garden_things").keys() & Y.things().keys()
    assert sum(len(G.things(name)) for name in G.FOLDERS) == len(G.things())
    # These words name different things in the yard and on the street or land shelves.
    shared = G.things().keys() & Y.things().keys()
    assert shared == {"bollard", "shelter", "site_hut", "cone", "picnic_table"}
    for name in shared:
        assert G.things()[name].draw is not Y.things()[name].draw
        assert G.ask(name) != Y.ask(name)
    assert G.ask("hose_reel")["thing"] == "hose_reel"
    assert Y.ask("hose_reel")["thing"] == "quay_hose_reel"
    assert Y.info(Y.ask("quay_hose_reel")).height > .5
    for module in (G, Y):
        for name in module.things():
            assert module.info(module.ask(name)).outline
    for work in yard_life.WORK:
        plan = yard_life.yard([(0, 0), (100, 0), (100, 100), (0, 100)], work=work, available=Y)
        assert plan["things"] and all(t["ask"]["thing"] in Y.things() for t in plan["things"])


@pytest.mark.parametrize("level", ["near", "far", "close"])
def test_both_tyres_down_and_wall_touched(level):
    t = G.things()["bike"]
    for kind in t.choices["kind"]:
        for n in range(t.forms):
            ask = G.ask("bike", kind=kind, number=n, pose="lean")
            v = G.draw(ask, level)["V"]
            assert v[:, 1].max() == pytest.approx(G.info(ask).back, abs=1e-5), (kind, n)
            assert v[:, 1].min() >= G.info(ask).box[0][1] - 1e-5
            for sign in (-1, 1):
                assert abs(v[v[:, 0]*sign > .15, 2].min()) < 1e-5, (kind, n)


def test_fence_words():
    for name in BK.kinds():
        assert BK.of_word(name) == name
    assert BK.of_word("garden wall", .3) == "brick_english"
    assert BK.of_word("kerb", .3) in BK.kinds()
    assert BK.of_word("none") == ""
    with pytest.raises(ValueError, match="wattle"):
        BK.of_word("wattle")


def test_support_faces_gate_and_bikes():
    line = [(0, 0), (0, 14)]
    plan = life.garden(PLOT, fences=[line], available=G)
    assert any(t["kind"] == "wheelie_bin" for t in plan["things"])
    assert min(x for t in plan["things"] for x, y in t["outline"]) >= .3 - 1e-6
    fence = X.Barrier(points=tuple(line), width=.8, style="beech", season="winter",
                      gates=((7, 1.4, "swing", 1.),), number=237)
    plan = life.garden(PLOT, fences=[fence], way="teenagers", available=G)
    edge, = plan["fences"]
    assert edge["side"] == "right" and edge["style"] == "beech" and edge["season"] == "winter"
    assert edge["number"] == 237 and edge["width"] == .8 and edge["gates"] == fence.gates
    assert any(z["kind"] == "gate" and min(x for r in z["rings"] for x, y in r) == 0 for z in plan["zones"])
    bikes = [t for t in plan["things"] if t["kind"] == "bike"]
    assert bikes
    for b in bikes:
        assert b["ask"]["pose"] == "lean" and "lean" not in b
        v = G.draw(b["ask"])["V"]
        points = np.array([life._at(b["place"], b["turn"], x, y) for x, y, z in v])
        x, y = points.min(axis=0)
        assert x >= .4-1e-6 and y >= -1e-6
        assert min(x-.4, y) < 1e-6
    assert json.dumps(plan, allow_nan=False)


def test_shed_at_the_italian_window_and_a_mapped_one():
    ring = [(1, 12.8), (7.9, 12.8), (7.9, 26.8), (1, 26.8)]
    kw = dict(door=(6.025, 12.8), country="IT", home="row", street="it_old_town", available=G,
              windows=[((3.255, 12.8), (4.295, 12.8))], doors=[((1, 12.8), (2, 12.8))])
    styles = set()
    for n in [909135682, *range(40)]:
        for t in life.garden(ring, number=n, **kw)["things"]:
            if t["kind"] == "shed":
                x, y = np.array(t["outline"]).min(axis=0)
                assert y >= 14.3 or x >= 4.295
                styles.add(tuple(t["ask"][k] for k in ("wall", "roof", "door", "colour")))
    assert all(len(set(column)) > 1 for column in zip(*styles)) and styles
    real = [(1.24, 13.04), (3.4, 13.04), (3.4, 15.44), (1.24, 15.44)]
    p = life.garden(ring, buildings=[dict(id="s", outline=real, kind="shed")], **kw)
    shed, = (t for t in p["things"] if t["kind"] == "shed")
    assert shed["outline"] == real and shed["confidence"] == "sure"


def test_household_streams_and_colours():
    colours = set()
    for country, code in (("NL", "nl"), ("GB", "uk"), ("IT", "it"), ("IE", "uk")):
        groups = set()
        for n in range(16):
            p = life.garden(PLOT, country=country, number=n, available=G)
            if country == "IE":
                assert any("IE" in s and "UK" in s for s in p["notes"])
            bins = [t["ask"] for t in p["things"] if t["kind"] == "wheelie_bin"]
            assert all(b["country"] == code for b in bins)
            streams = tuple(b["waste"] for b in bins)
            assert len(set(streams)) == len(streams)
            groups.add(streams)
            colours.update(G.colour_of(b) for b in bins)
        assert len(groups) > 1 and max(map(len, groups)) >= 2
    assert len(colours) >= 6


def test_origin_and_map_position():
    def signature(dx, origin):
        plan = life.garden([(x+dx, y) for x, y in PLOT], house=[(dx, -5), (dx+8, -5), (dx+8, 0), (dx, 0)],
                           available=G, map_origin=origin)
        return plan["household"], [(t["id"], t["ask"]) for t in plan["things"]], [
            (f["number"], f["style"]) for f in plan["fences"]]
    assert signature(0, None) == signature(100, None)
    a = signature(0, (2000, 5000))
    assert a == signature(100, (1900, 5000))
    assert a != signature(100, (2000, 5000))


def test_street_both_sides_one_drawable_edge_and_one_work_yard():
    plots = [dict(outline=[(x+8*i, y) for x, y in PLOT], way="teenagers", number=i) for i in range(40)]
    yard = dict(outline=[(0, 20), (60, 20), (60, 65), (0, 65)], work="workshop")
    plan = life.street(plots, [yard], country="GB", season="winter")
    assert len(plan["gardens"]) == 40 and len(plan["fences"]) == 81
    assert len({p["number"] for p in plan["gardens"]}) == 40
    assert plan["fence_level"] == "NORMAL"
    for first, second in zip(plan["gardens"], plan["gardens"][1:]):
        left, right = first["fences"][0], second["fences"][-1]
        assert left["side"] == "left" and right["side"] == "right"
        assert left["style"] == right["style"] and left["number"] == right["number"]
        assert left["season"] == right["season"] == "winter"
        assert all(t["ask"]["thing"] in G.things() for t in first["things"])
    assert plan["yards"][0]["things"] and all(t["kind"] in Y.things() for t in plan["yards"][0]["things"])
    loaded = json.loads(json.dumps(plan, allow_nan=False))
    fence = life.barrier(loaded["fences"][1])
    assert fence.gates == ((4, 1.1, "swing", 0),)
    assert fence.thick == plan["fences"][1]["width"]


def test_shed_finish_survives_a_move():
    for n in range(20):
        plan = life.garden(PLOT, number=n, available=G)
        shed = next((t for t in plan["things"] if t["id"] == "shed"), None)
        if shed:
            break
    assert shed
    edit = dict(shed, place=(1.65, 7.), turn=0)
    again = life.garden(PLOT, number=n, available=G, edits=json.loads(json.dumps({"shed": edit})))
    moved, = [t for t in again["things"] if t["id"] == "shed"]
    assert moved["ask"] == shed["ask"] and moved["place"] == edit["place"]


def test_one_address_two_gardens_and_gates_on_a_bent_boundary():
    fences = [dict(points=PLOT[1:], style="garden wall", gates=[(5, 1.1, "swing", 0), (18, 1.1, "swing", 1)])]
    front = [(0, -6), (8, -6), (8, -10), (0, -10)]
    rows = [dict(outline=PLOT, number=27, address="a", fences=fences),
            dict(outline=front, address="a", number=28, covered=["shed"])]
    result = life.street(rows, country="GB")
    back, front = result["gardens"]
    assert back["household"] == front["household"] and back["number"] != front["number"]
    wall, = back["fences"]
    assert wall["style"] == "brick_english" and len(wall["gates"]) == 2
    clearance, = (z for z in back["zones"] if z["kind"] == "gate clearance")
    keep = life.Region(clearance["rings"], life.FillRule.EvenOdd)
    assert len(keep.decompose()) == 2
    for t in back["things"]:
        assert (keep ^ life._region(t["outline"])).area() < 1e-7


def test_window_at_an_otherwise_chosen_corner():
    options = dict(door=(4, 0), available=G, number=0, map_origin=(0, 0))
    plan = life.garden(PLOT, **options)
    shed, = (t for t in plan["things"] if t["id"] == "shed")
    assert min(y for x, y in shed["outline"]) > 9
    # Cover all three far sides, leaving only the entrance wall.
    blocked = life.garden(PLOT, windows=[PLOT[2:]], doors=[PLOT[1:3], PLOT[::3]], **options)
    assert not any(t["id"] == "shed" for t in blocked["things"])


def test_surveyed_shed_over_an_entrance_is_reported_in_place():
    ring = [(3, .1), (5, .1), (5, 2), (3, 2)]
    p = life.garden(PLOT, buildings=[dict(id="r", kind="shed", outline=ring)], paths=[([(4, 0), (4, 4)], .9)])
    shed, = (t for t in p["things"] if t["kind"] == "shed")
    assert shed["outline"] == ring
    assert any("obstructs door" in note for note in p["notes"])


def test_both_gardens_use_the_households_bin_streams():
    rows = [dict(outline=[(x+offset, y) for x, y in PLOT], address="same", number=3,
                 way="paved and empty") for offset in (0, 15)]
    plots = life.street(rows, country="IT")["gardens"]
    streams = [[t["ask"]["waste"] for t in p["things"] if t["kind"] == "wheelie_bin"] for p in plots]
    assert len(streams[0]) == 3 and streams[0] == streams[1]


def test_a_tidy_garden_keeps_its_small_lamp_when_street_lamps_are_available():
    plan = life.garden([(0, 0), (18, 0), (18, 20), (0, 20)], way="very tidy", number=0, available=G)
    lamp, = [t for t in plan["things"] if t["requested"] == "lamp"]
    assert lamp["ask"]["thing"] == "garden_lamp" and lamp["size"][2] < 1
