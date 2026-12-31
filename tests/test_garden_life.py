"""1015e. All plots invented. Metres."""

SECS = 2      # until a run has recorded it (task 1022)
import json
import math

import pytest

from fresing_render.core import garden_life as life

PLOT = [(0, 0), (12, 0), (12, 18), (0, 18)]


def test_street_and_controls():
    def row(street, **kw):
        return [life.garden(PLOT, street=street, number=n, **kw) for n in range(40)]

    a = row("Lime")
    assert a == row("Lime")
    assert len({p["household"]["way"] for p in a}) >= 6
    assert len({p["household"]["mix"] for p in a}) >= 6
    assert all(0 <= p["household"][k] <= 1 for p in a for k in ("money", "tidy"))
    assert a[0]["household"] != row("Oak")[0]["household"]
    assert a[0]["household"] != life.garden(PLOT, street="Lime", country="DE")["household"]
    assert all(p["household"]["tidy"] > q["household"]["tidy"]
               for p, q in zip(row("Lime", tidy="Tidy"), row("Lime", tidy="Messy")))
    assert not any(p["things"] for p in row("Lime", amount=0))
    assert json.dumps(a, allow_nan=False)


def test_buildings():
    ring = [(2, 12), (4, 13), (3, 15), (1, 14)]
    p = life.garden(PLOT, buildings=[dict(id="r", kind="shed", outline=ring, source="register")])
    shed, = [t for t in p["things"] if t["kind"] == "shed"]
    assert shed["outline"] == ring
    assert shed["turn"] == pytest.approx(math.degrees(math.atan2(1, 2)))
    assert shed["confidence"] == "sure" and "register" in shed["why"]
    assert {"terrace", "lawn", "bed", "path"} <= {z["kind"] for z in p["zones"]}


def test_dining_and_play():
    p = life.garden(PLOT, way="small children", height=lambda x, y: -.01*x, number=12, amount=1.5)
    things = {t["kind"]: t for t in p["things"]}
    assert "worn" in {z["kind"] for z in p["zones"]}
    assert things["ball"]["place"][0] > things["ball"]["start"][0]
    table = things["table"]
    chairs = [t for t in p["things"] if t["kind"] == "chair"]
    assert len(chairs) >= 2
    for chair in chairs:
        a = math.radians(chair["turn"])
        dx, dy = (b-a for a, b in zip(chair["place"], table["place"]))
        assert dx*math.sin(a)-dy*math.cos(a) > .6
    for t in p["things"]:
        if t["kind"] == "bike":
            x, y = t["place"]
            a = math.radians(t["turn"])
            x, y = x-math.sin(a)*t["size"][1]/2, y+math.cos(a)*t["size"][1]/2
            faces = [abs(y)]  # the back wall of the house
            for f in p["fences"]:
                edge = f["points"]
                distance = math.dist((x, y), life._closest((x, y), edge))
                faces.append(abs(distance - f["width"]/2))
            assert min(faces) < .001
            assert "lean" not in t and t["choices"]["pose"] == "lean"


def test_rebuild_after_json_round_trip():
    original = life.garden(PLOT, way="very tidy")
    obj = next(t for t in original["things"] if t["kind"] == "pot")
    edits = {obj["id"]: dict(obj, place=(9, 8), turn=24), "table": None}
    p = life.garden(PLOT, way="very tidy", edits=json.loads(json.dumps(edits)))
    assert not any(t["kind"] in {"table", "chair"} for t in p["things"])
    moved, = [t for t in p["things"] if t["id"] == obj["id"]]
    assert moved["place"] == (9, 8) and moved["turn"] == 24 and moved["number"] == obj["number"]


def test_fallback_and_drive():
    p = life.garden(PLOT, available={"chair", "bench"}, way="very tidy")
    assert set(p["wanted"]) >= {"table", "pot"}
    assert all(t["kind"] in {"chair", "bench"} for t in p["things"])
    for n in range(25):
        assert not any(t["kind"] == "garage" for t in life.garden(PLOT, number=n)["things"])
        p = life.garden(PLOT, frontage=PLOT[:2], number=n)
        if any(t["kind"] == "garage" for t in p["things"]):
            assert any(z["kind"] == "drive" and min(y for r in z["rings"] for x, y in r) == 0 for z in p["zones"])
            break
    else:
        pytest.fail("No drives")


def test_reference_and_register():
    assert life.RULES["countries"]["NL"]["weights"] == [20, 17, 12, 10, 8, 6, 17, 4, 5, 1]
    assert life.RULES["homes"]["row"]["shed"] == .55
    assert life.RULES["homes"]["semi"]["garage"] == .35
    for way, rule in life.RULES["ways"].items():
        h = life.garden(PLOT, way=way, street="Oak", number=4)["household"]
        assert rule["tidy"][0] <= h["tidy"] <= rule["tidy"][1]
    for i in range(10):
        p = life.garden(PLOT, number=i, frontage=PLOT[:2], covered=["unknown"])
        assert not {"shed", "garage", "carport"}.intersection(t["kind"] for t in p["things"])
    ring = [(1, 7), (4, 7), (4, 12), (1, 12)]
    p = life.garden(PLOT, amount=0, frontage=PLOT[:2], buildings=[dict(id="g", kind="garage", outline=ring)])
    assert [t["outline"] for t in p["things"]] == [ring]
    assert any(z["kind"] == "drive" for z in p["zones"])


def test_real_shed_takes_priority_over_guessed_gate():
    shed = [(4, 16), (7, 16), (7, 18), (4, 18)]
    p = life.garden(PLOT, buildings=[dict(id="s", kind="shed", outline=shed)])
    assert any(t["id"] == "map/s" for t in p["things"])
    assert not p["notes"]
    for z in p["zones"]:
        if z["kind"] in ("gate", "path"):
            assert (life.Region(z["rings"]) ^ life._region(shed)).is_empty()


def test_no_jump_through_a_thin_obstruction():
    p = life.garden(PLOT, blocked=[[(0, .1), (12, .1), (12, .15), (0, .15)]])
    assert not any(z["kind"] == "path" for z in p["zones"])
    assert any("No clear path" in s for s in p["notes"])


def test_moved_activity_keeps_clearance_and_companions():
    p = life.garden(PLOT, way="small children", number=12, amount=1.5)
    swing = next(t for t in p["things"] if t["kind"] == "swing")
    table = next(t for t in p["things"] if t["kind"] == "table")
    edits = {swing["id"]: dict(swing, place=(3, 9)), "table": dict(table, turn=5)}
    after = life.garden(PLOT, way="small children", number=12, amount=1.5, edits=edits)
    assert any(t["kind"] == "chair" for t in after["things"])
    assert any(t["kind"] == "worn" for t in after["zones"])
    for t in after["things"]:
        if t["kind"] != "swing":
            assert (life._region(t["outline"]) ^ life._box((3, 9), 0, 2.5, 5.7)).is_empty()


def test_garage_faces_drive_and_trampoline_has_room_for_ball():
    ring = [(1, 6), (4, 6), (4, 12), (1, 12)]
    p = life.garden(PLOT, frontage=PLOT[:2], buildings=[dict(id="g", kind="garage", outline=ring)])
    garage = p["things"][0]
    assert garage["turn"] % 360 == 0 and garage["size"][:2] == (3, 6)
    big = [(0, 0), (24, 0), (24, 20), (0, 20)]
    assert any({"trampoline", "ball"} <= {t["kind"] for t in life.garden(big, way="teenagers", number=i)["things"]}
               for i in range(30))


def test_catalogue_dimensions_heading_and_free_side():
    # Stand in for 1015c/d until the object branches land.
    class Catalogue:
        @staticmethod
        def things():
            return {"bench": object()}

        @staticmethod
        def nearest(name):
            return "bench"

        @staticmethod
        def ask(name, **options):
            return dict(thing=name, **options)

        @staticmethod
        def info(ask):
            from types import SimpleNamespace
            return SimpleNamespace(outline=[(-1, -.5), (1, -.5), (1, .5), (-1, .5)], height=.9,
                                   free=[[(-1, -.5), (1, -.5), (1, -1.5), (-1, -1.5)]])

    plot = life._Plot(PLOT, 1, [], [], None, Catalogue)
    assert plot.put("1", "seat", (3, 5), 90, (.5, .5, .5), "by wall", .2)
    item, = plot.out["things"]
    assert item["ask"]["thing"] == "bench" and plot.out["wanted"] == ["seat"]
    assert item["size"] == (2, 1, .9)
    assert not plot.put("2", "bench", (4.4, 5), 90, (.5, .5, .5), "second seat", .2)


def test_register_footprint_with_map_use_and_obsolete_record():
    ring = [(1, 13), (3, 13), (3, 15), (1, 15)]
    records = [dict(id="m", source="map", kind="shed", outline=[(x+.1, y) for x, y in ring]),
               dict(id="old", status="demolished", kind="garage", outline=ring),
               dict(id="r", source="BAG", kind="yes", outline=ring)]
    for order in (records, records[::-1]):
        p = life.garden(PLOT, buildings=order, amount=0)
        t, = p["things"]
        assert t["kind"] == "shed" and t["outline"] == ring
        assert t["height_confidence"] == "guess"
        assert not p["notes"]


def test_legacy_shed_roof_is_kept_clear():
    from types import SimpleNamespace
    from fresing_render.core.extra_pieces import Garden
    house = SimpleNamespace(thing=SimpleNamespace(tags={}, what="house"), ring=[(1, -3), (11, -3), (11, 0), (1, 0)])
    piece = Garden(outline=PLOT, shed=(2, 15, 20, 2.5, 1.8))
    roof = life._box((2, 15), 20, 2.8, 2.1)
    for i in range(10):
        p = life.from_piece(piece, house, number=i)
        for t in p["things"]:
            assert t["kind"] != "shed" and (life._region(t["outline"]) ^ roof).area() < 1e-7


def test_household_traces_and_services():
    for way, mark in [("half finished", "unfinished"), ("animals", "worn"), ("neglected", "overgrown")]:
        p = life.garden(PLOT, way=way, number=12)
        assert any(z["kind"] == mark for z in p["zones"])
    p = life.garden(PLOT, way="garden lover", tap=(2, 0), downpipe=(10, 0))
    assert any(t["kind"] == "hose_reel" and math.dist(t["place"], (2, 0)) <= .6 for t in p["things"])
    assert any(t["kind"] == "water_butt" and math.dist(t["place"], (10, 0)) <= .6 for t in p["things"])
    p = life.garden(PLOT, way="garden lover")
    assert not any(t["kind"] in {"hose_reel", "water_butt"} for t in p["things"])


def test_collection_and_access():
    p = life.garden(PLOT, collection=True, way="very tidy", number=4)
    due, = [t for t in p["things"] if t["why"] == "collection at gate"]
    assert .86 < math.dist(due["place"], (6, 18)) < 2.5
    for z in p["zones"]:
        if z["kind"] in ("door", "gate", "path", "drive"):
            reserved = life.Region(z["rings"], life.FillRule.EvenOdd)
            for t in p["things"]:
                assert (life._region(t["outline"]) ^ reserved).area() < 1e-7


def benchmark(available=None):
    """Run separately from pytest so the speed check has the machine to itself."""
    from time import perf_counter
    start = perf_counter()
    plans = []
    ways = []
    for i in range(1000):
        x = i*13
        ring = [(x, 0), (x+12, 0), (x+12, 18), (x, 16+i%3)]
        p = life.garden(ring, number=i, street="Oak", previous=ways, frontage=ring[:2], available=available,
                        door=(x+4, 0), gate=(x+12, 14))
        ways.append(p["household"]["way"])
        plans.append(p)
    elapsed = perf_counter()-start
    print(f'{len(plans)} gardens, {sum(len(p["things"]) for p in plans)} objects, {elapsed:.3f} s')
    assert elapsed < 5


def test_corner_sliver_does_not_count_as_contact():
    # A rotated boundary can cut a deep but tiny triangle from a rolling ball's box.
    diamond = life._region([(0, -2), (2, 0), (0, 2), (-2, 0)])
    assert life._contains(diamond, life._box((.89, .89), 0, .22, .22))
    assert not life._contains(diamond, life._box((.8901, .8901), 0, .22, .22))


def test_real_catalogue_aliases_and_bike_choices():
    from types import SimpleNamespace

    class Catalogue:
        @staticmethod
        def things():
            return {"bike": SimpleNamespace(choices={"pose": ["lean", "stand"], "kind": ["town", "sport", "old"]}),
                    "bucket_spade": object(), "pot": object()}

        @staticmethod
        def nearest(name):
            return "pot"

        @staticmethod
        def ask(name, **options):
            return dict(thing=name, **options)

        @staticmethod
        def info(ask):
            return SimpleNamespace(outline=[(-.3, -.2), (.3, -.2), (.3, .2), (-.3, .2)], height=.4, free=[])

    p = life.garden(PLOT, way="teenagers", available=Catalogue)
    sport = next(t for t in p["things"] if t["requested"] == "sport_bike")
    assert sport["kind"] == "bike"
    assert sport["ask"]["kind"] == "sport" and sport["ask"]["pose"] == "lean"
    assert "sport_bike" not in p["wanted"]
