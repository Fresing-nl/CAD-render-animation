"""Study 0755: the prototype's own checks (the brief's "Done when").

    python3 -m pytest -q tasks/0755/tests/test_proto.py      (plain Python, no Blender)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.join(HERE, "..", "proto")
sys.path.insert(0, PROTO)

import checks as C  # noqa: E402
import gen  # noqa: E402
import geom as G  # noqa: E402
import inside as I  # noqa: E402
import mesh as MS  # noqa: E402

KINDS3 = ("row", "detached", "shop")

# an invented outline of a real shape (no real address): an L-shaped corner house with a yard behind, metres
L_CORNER = [(0, 0), (14.2, 0), (14.2, 6.1), (8.6, 6.1), (8.6, 11.8), (0, 11.8)]
# an invented courtyard block: a ring with an inner yard
RING = [(0, 0), (32, 0), (32, 24), (0, 24)]
YARD = [(9, 8), (23, 8), (23, 16), (9, 16)]
# an invented slanted corner building (not right-angled), on two roads
SLANT = [(0, 0), (18.5, 0), (21.4, 9.2), (2.1, 11.0)]
ROADS = [[(-20, -6), (40, -6)], [(30, -10), (30, 40)]]


def test_three_kinds_three_seeds_pass_the_checks():
    for region in ("nl", "uk"):
        for kind in KINDS3:
            for seed in (1, 2, 3):
                d = gen.generate(kind, seed, region)
                assert C.check(d) == [], (region, kind, seed, C.check(d))
                for lv in MS.LEVELS:
                    assert MS.triangles(MS.build(d, lv)) > 0


def test_real_shaped_outlines_from_the_map_pass_the_checks():
    cases = [
        (L_CORNER, {"building": "house"}, ()),
        (L_CORNER, {"building": "yes", "building:levels": "3", "roof:shape": "flat"}, ()),
        (RING, {"building": "apartments", "building:levels": "4"}, (YARD,)),
        (SLANT, {"building": "retail", "height": "9.5"}, ()),
        (SLANT, {}, ()),                                    # the map knows nothing but the outline
    ]
    for pts, tags, holes in cases:
        d = gen.from_map(pts, tags, roads=ROADS, holes=holes)
        assert C.check(d) == [], (tags, C.check(d))
        assert any(e["role"] == "front" for e in d["edges"]), tags
        # every value says where it came from
        assert {"kind", "storeys", "roof"} <= set(d["generated"]["came"]), d["generated"]


def test_where_the_map_knows_nothing_the_values_are_marked_guessed():
    d = gen.from_map(SLANT, {}, roads=ROADS)
    came = d["generated"]["came"]
    assert all(not v.startswith("map") for v in came.values()), came


def test_same_place_and_seed_give_the_same_building():
    a = gen.from_map(L_CORNER, {"building": "house"}, roads=ROADS)
    b = gen.from_map(L_CORNER, {"building": "house"}, roads=ROADS)
    assert gen.fingerprint(a) == gen.fingerprint(b)
    s1 = gen.street([(0, 0), (120, 0)], 1, "nl", seed=9)
    s2 = gen.street([(0, 0), (120, 0)], 1, "nl", seed=9)
    assert [gen.fingerprint(d) for d in s1] == [gen.fingerprint(d) for d in s2]


def test_same_seed_in_a_fresh_process_with_another_hash_seed():
    code = ("import sys; sys.path.insert(0, %r); import gen, json; "
            "print(json.dumps([gen.fingerprint(gen.generate(k, s, 'nl')) for k in %r for s in (1, 2, 3)]))"
            % (PROTO, KINDS3))
    outs = []
    for hs in ("0", "12345"):
        env = dict(os.environ, PYTHONHASHSEED=hs)
        outs.append(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env).stdout)
    here = json.dumps([gen.fingerprint(gen.generate(k, s, "nl")) for k in KINDS3 for s in (1, 2, 3)])
    assert outs[0].strip() == outs[1].strip() == here


def test_golden_hashes_of_the_rules():
    """A change to the rules that changes a building must raise kinds.RULES (and these hashes)."""
    got = {f"{k}/{s}": gen.fingerprint(gen.generate(k, s, "nl")) for k in KINDS3 for s in (1, 2)}
    gold = json.load(open(os.path.join(HERE, "golden.json")))
    assert got == gold


def test_a_change_by_hand_survives_again():
    d = gen.generate("row", 2, "nl")
    d = gen.edit(d, "e0/s0/b0", "W")              # the front door's bay of the ground floor made a window …
    d = gen.edit(d, "e0/s0/b1", "D")              # … and the door moved one bay
    d = gen.edit(d, "walls", "brick yellow")
    for step in (1, 2, 3):
        n = gen.again(d, step)
        assert n["edges"][0]["lines"][0][:2] == "WD", n["edges"][0]["lines"][0]
        assert n["walls"] == "brick yellow"
        assert n["generated"]["edited"]
        assert n["generated"]["seed"] != d["generated"]["seed"]


def test_again_on_a_map_building_keeps_its_outline():
    d = gen.from_map(L_CORNER, {"building": "house"}, roads=ROADS)
    n = gen.again(d)
    assert n["outline"] == d["outline"] and n["at"] == d["at"] and n["turn"] == d["turn"]


def test_inside_of_a_dutch_house_with_the_product():
    product = {"name": "box", "w": 0.42, "d": 0.42, "h": 1.05, "rooms": ["living"], "keep": 0.8, "side": 0.3}
    ok = 0
    for kind in ("row", "semi", "detached"):
        for seed in range(1, 11):
            ins = I.plan(gen.generate(kind, seed, "nl", fixed={"storeys": 2}), product)
            ok += not ins["problems"] and ins["product"] is not None
    assert ok == 30
