"""Study 0635 prototype: tests of the generators (workshops, the dock, outdoor areas).

    ~/venv/bin/python -m pytest tasks/0635/tests -q          (plain Python + NumPy, no Blender; ~1 min on 4 cores)
    ~/venv/bin/python tasks/0635/tests/test_gen.py --record   (writes golden.json again – only with a new RULES number)

Not part of the app's test suite (a study's prototype): nothing in tests/ or the CI names it.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.join(HERE, "..", "proto")
sys.path.insert(0, PROTO)

import area_gen as A  # noqa: E402
import build as B  # noqa: E402
import checks as C  # noqa: E402
import dock as K  # noqa: E402
import edit as E  # noqa: E402
import workshop_gen as G  # noqa: E402
from kinds import KINDS, ORDER  # noqa: E402

GOLDEN = os.path.join(HERE, "golden.json")
SEEDS = range(1, 31)


def sha(d) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:16]


def golden_now() -> dict:
    out = {"rules": {"workshop": G.RULES, "dock": K.RULES, "area": A.RULES}}
    for kind in ORDER:
        for size in "SML":
            out[f"workshop/{kind}/{size}/7"] = sha(G.generate(kind, size, 7))
    for size in "SML":
        out[f"dock/{size}/7"] = sha(K.generate(size, 7))
    for kind in A.KINDS:
        out[f"area/{kind}/M/7"] = sha(A.generate(kind, "M", 7))
    return out


# ---- the same seed gives the same workshop ---------------------------------------------------------------------------

@pytest.mark.parametrize("kind", ORDER)
def test_same_seed_same_dict(kind):
    for size in "SML":
        for seed in (1, 2, 99, 123456789):
            a, b = G.generate(kind, size, seed), G.generate(kind, size, seed)
            assert a == b
            assert json.dumps(a) == json.dumps(b)


def test_same_seed_in_another_process():
    """Nothing depends on Python's hash seed or on the run: a fresh process with another PYTHONHASHSEED agrees."""
    code = ("import sys, json, hashlib; sys.path.insert(0, %r); import workshop_gen as G, dock as K, area_gen as A;"
            "print(hashlib.sha256(json.dumps([G.generate('fabrication','M',5), K.generate('M',5),"
            " A.generate('field','M',5)], sort_keys=True).encode()).hexdigest())" % PROTO)
    outs = set()
    for hs in ("0", "1", "4242"):
        env = dict(os.environ, PYTHONHASHSEED=hs)
        outs.add(subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                                check=True).stdout.strip())
    here = hashlib.sha256(json.dumps([G.generate("fabrication", "M", 5), K.generate("M", 5),
                                      A.generate("field", "M", 5)], sort_keys=True).encode()).hexdigest()
    assert outs == {here}


def test_seeds_differ():
    for kind in ORDER:
        hashes = {sha(G.generate(kind, "M", s)) for s in range(1, 41)}
        assert len(hashes) >= 38, (kind, len(hashes))


def test_golden_or_a_new_rules_number():
    """A rule changed, so a seed gives another result: then RULES must go up (a saved workshop says which rules made
    it). Record again with --record after raising it."""
    with open(GOLDEN) as f:
        was = json.load(f)
    now = golden_now()
    if was["rules"] == now["rules"]:
        assert was == now, "a seed gives another result: raise RULES in the generator and record golden.json again"


# ---- every generated workshop passes the core's checks ---------------------------------------------------------------

@pytest.mark.parametrize("kind", ORDER)
def test_every_generated_dict_passes_the_checks(kind):
    for size in "SML":
        for seed in SEEDS:
            d = G.generate(kind, size, seed)
            assert C.problems(d) == [], (kind, size, seed, C.problems(d))
            g = d["generated"]
            assert (g["kind"], g["size"], g["seed"], g["rules"]) == (kind, size, seed, G.RULES)


def test_every_workshop_has_a_way_in():
    for kind in ORDER:
        for size in "SML":
            for seed in SEEDS:
                d = G.generate(kind, size, seed)
                doors = [o for o in d["openings"] if o["kind"] != "window"]
                assert doors, (kind, size, seed)
                if kind != "shed":
                    assert any(o["kind"] not in ("door",) for o in doors), (kind, size, seed)


def test_json_round_trip():
    for kind in ORDER:
        d = G.generate(kind, "M", 3)
        back = json.loads(json.dumps(d))
        assert C.problems(back) == []
        assert B.triangles(B.parts(back)) == B.triangles(B.parts(d))
        assert G.derive(back) == G.derive(json.loads(json.dumps(d)))


@pytest.mark.parametrize("kind", ORDER)
def test_builds_at_both_levels(kind):
    for size in "SML":
        d = G.generate(kind, size, 2)
        full, simple = B.parts(d, "full"), B.parts(d, "simple")
        assert B.triangles(simple) < B.triangles(full)
        for p in list(full.values()) + list(simple.values()):
            V = np.asarray(p.V, float) if len(p.V) else np.zeros((0, 3))
            assert np.isfinite(V).all()
            assert all(0 <= i < len(V) for f in p.F for i in f)
            assert len(p.F) == len(p.M)


# ---- what the user fixed stays fixed; "Again" ------------------------------------------------------------------------

def test_fixed_choices_are_kept():
    d = G.generate("fabrication", "M", 4, {"length": 48.0, "width": 21.0, "eaves": 9.0, "crane": True,
                                           "walls": "metal_green", "annex": False, "mezzanine": False})
    xs = [n[0] for n in d["nodes"].values()]
    ys = [n[1] for n in d["nodes"].values()]
    assert (max(xs), max(ys)) == (48.0, 21.0)
    assert d["rooms"][0]["eaves"] == 9.0 and len(d["rooms"]) == 1
    assert d["cranes"] and not d["mezzanines"]
    assert d["walls"][0]["material"] == "metal_green"
    assert C.problems(d) == []
    for seed in SEEDS:
        assert not G.generate("fabrication", "M", seed, {"crane": False})["cranes"]
        d = G.generate("machine", "L", seed, {"crane": True})
        assert d["cranes"] and C.problems(d) == []


def test_fixing_one_thing_leaves_the_rest_of_the_seed():
    """Every rule group draws from its own stream: with the crane fixed, the size, the looks and the annex of that
    seed stay what they were."""
    for seed in SEEDS:
        a = G.generate("fabrication", "M", seed)
        b = G.generate("fabrication", "M", seed, {"crane": not a["cranes"]})
        assert a["nodes"] == b["nodes"]
        assert [w["material"] for w in a["walls"]] == [w["material"] for w in b["walls"]]
        assert [(r["roof"], r["roof_material"], r["eaves"]) for r in a["rooms"]] == \
               [(r["roof"], r["roof_material"], r["eaves"]) for r in b["rooms"]]


def test_again_is_the_next_seed_with_the_same_choices():
    d = G.generate("machine", "S", 11, {"walls": "brick_red"})
    n = G.again(d)
    assert n["generated"]["seed"] == 12 and n["generated"]["fixed"] == {"walls": "brick_red"}
    assert n == G.generate("machine", "S", 12, {"walls": "brick_red"})
    assert n["walls"][0]["material"] == "brick_red"


# ---- a generated workshop stays a workshop: changed by hand afterwards -----------------------------------------------

def test_a_wall_moved_one_bay_and_a_door_added():
    d0 = G.generate("fabrication", "M", 3)
    before = copy.deepcopy(d0)
    d1 = E.move_wall(d0, "D", "A", 6.0)
    assert d0 == before                                     # the edit gives a new dict
    c0, c1 = E.counts(d0), E.counts(d1)
    assert c1["frames"] == c0["frames"] + 1 and c1["columns"] == c0["columns"] + 2
    assert c1["lamps"] > c0["lamps"]
    assert abs(c1["runway_m"] - c0["runway_m"] - 6.0) < 1e-6
    assert c1["things"] == c0["things"] and c1["problems"] == 0
    assert d1["generated"]["edited"] is True
    # doors and windows stayed where they stood in the world
    for o0, o1 in zip(d0["openings"], d1["openings"]):
        if not all(k in ("A", "D") for k in o0["wall"]):
            assert np.allclose(E._world(d0, o0), E._world(d1, o1), atol=1e-6)
    at = E.free_bay_spot(d1, "A", "B", 4.5, near=3.0)
    assert at is not None
    d2 = E.add_opening(d1, "A", "B", at, 4.5, 5.0, 0.0, "sectional")
    assert C.problems(d2) == [] and len(d2["openings"]) == len(d0["openings"]) + 1
    assert B.triangles(B.parts(d2)) > B.triangles(B.parts(d0))
    assert len(E.diff(d0, d2)) < 30                          # a handful of settings, not a new workshop


def test_an_edit_that_does_not_fit_is_said_in_plain_words():
    d = E.move_wall(G.generate("fabrication", "M", 3), "D", "A", 2.5)
    pr = C.problems(d)
    assert pr and all(isinstance(p, str) and p.endswith(".") for p in pr)
    d = E.add_opening(G.generate("machine", "M", 1), "A", "B", 0.2, 3.0, 3.0)
    assert any("leaves its wall" in p or "wall" in p for p in C.problems(d))


def test_edits_on_every_kind():
    for kind in ORDER:
        d = G.generate(kind, "M", 5)
        bay = KINDS[kind]["bay"] or 1.0
        d1 = E.move_wall(d, "D", "A", bay)
        assert C.problems(d1) == [], (kind, C.problems(d1))
        d2 = E.set_room(d1, d1["rooms"][0]["name"], eaves=d1["rooms"][0]["eaves"] + 1.0)
        assert [p for p in C.problems(d2) if "lamp" not in p] == [], (kind, C.problems(d2))
        B.parts(d2)


# ---- the dock ---------------------------------------------------------------------------------------------------------

def test_dock_same_seed_checks_and_shapes():
    for size in "SML":
        for seed in SEEDS:
            d = K.generate(size, seed)
            assert d == K.generate(size, seed)
            assert K.problems(d) == [], (size, seed, K.problems(d))
            assert C.problems(d["pump_house"]["workshop"]) == []
            v, b = d["vessel"], d["basin"]
            assert v["beam"] < d["gate"]["entrance"] and v["length"] < b["length"]
        d = K.generate(size, 2)
        full, simple = K.parts(d, "full"), K.parts(d, "simple")
        assert K.triangles(simple) < K.triangles(full)
        hull = K.vessel_part(d["vessel"])
        V = np.asarray(hull.V)
        assert np.isfinite(V).all() and abs(V[:, 1].max() - v_half(d)) < 0.05 * d["vessel"]["beam"] + 1.0
    assert len({sha(K.generate("M", s)) for s in SEEDS}) == len(SEEDS)


def v_half(d):
    return d["vessel"]["beam"] / 2


def test_dock_fixed_and_refused():
    d = K.generate("M", 3, {"walls": "straight", "gate": "caisson", "cranes": 1})
    assert d["basin"]["walls"] == "straight" and d["basin"]["steps"] == 0
    assert d["gate"]["kind"] == "caisson" and len(d["cranes"]) == 1 and K.problems(d) == []
    bad = copy.deepcopy(d)
    bad["vessel"]["beam"] = bad["gate"]["entrance"] + 2.0
    assert any("does not pass the entrance" in p for p in K.problems(bad))
    bad = copy.deepcopy(d)
    bad["vessel"]["length"] = bad["basin"]["length"] + 5.0
    assert any("longer than the room" in p for p in K.problems(bad))


def test_keel_blocks_carry_the_keel():
    d = K.generate("M", 1)
    p = K.blocks_part(d)
    V = np.asarray(p.V)
    _xs, zk = K.vessel_place(d)
    assert abs(V[np.abs(V[:, 1]) < 0.5][:, 2].max() - zk) < 0.6   # the caps reach the keel line (it rises aft)
    assert V[:, 2].min() == pytest.approx(-d["basin"]["depth"])


# ---- outdoor areas ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", list(A.KINDS))
def test_area_same_seed_and_checks(kind):
    for seed in range(1, 9):
        a = A.generate(kind, "M", seed)
        assert a == A.generate(kind, "M", seed)
        T, info = A.replay(a)
        assert A.problems(a, T, info) == [], (kind, seed, A.problems(a, T, info))
        T2, _ = A.replay(json.loads(json.dumps(a)))
        assert np.array_equal(T.h, T2.h)                     # the same list of strokes gives the same ground
        for b, bi in zip(a["buildings"], info["buildings"]):
            assert C.problems(b["workshop"]) == []
            x0, x1, y0, y1 = bi["box"]
            hh = T.h[slice(*np.searchsorted(T.xs, (y0, y1))), slice(*np.searchsorted(T.xs, (x0, x1)))]
            assert hh.max() - hh.min() < 0.25                # it stands on a flat pad
    assert len({sha(A.generate(kind, "M", s)) for s in range(1, 21)}) == 20


def test_area_is_a_list_of_strokes_that_can_be_gone_on_with():
    a = A.generate("field", "M", 2)
    T0, _ = A.replay(a)
    more = copy.deepcopy(a)
    more["strokes"].insert(-1, {"op": "dabs", "kind": "raise", "path": [[60.0, 80.0], [80.0, 90.0]], "r": 14.0,
                                "strength": 0.4, "spacing": 4.0})
    T1, info = A.replay(more)
    assert T1.h.max() > T0.h.max() - 1e-9 and not np.array_equal(T0.h, T1.h)
    assert A.problems(more, T1, info) == []


def test_area_building_door_faces_its_road():
    a = A.generate("field", "M", 2)
    b = a["buildings"][0]
    dx, dy = A.door_point(b, 2.0)
    x0, x1, y0, y1 = A.world_box(b)
    assert dy < y0                                           # the door looks south, to the road
    track = next(s for s in a["strokes"] if s["op"] == "track")
    assert track["path"][0] == [G.r3(dx), G.r3(dy)]


# ----------------------------------------------------------------------------------------------------------------------
# task 0618's real core (read from git; skipped where no ref holds it)
# ----------------------------------------------------------------------------------------------------------------------

def _core():
    import to_core
    try:
        return to_core, to_core.load_core()
    except SystemExit:
        pytest.skip("task 0618's core/workshop.py is on no git ref here")


def test_real_core_reads_and_passes_generated_workshops():
    to_core, core = _core()
    for kind in ORDER:
        for size in "SML":
            for seed in range(1, 6):
                d = G.generate(kind, size, seed)
                ws = core.from_data(to_core.convert(d))
                assert [p.sentence() for p in core.check(ws)] == [], (kind, size, seed)
                assert len(core.layout(ws)) == len(d["rooms"])
                back = core.to_data(ws)
                assert back["generated"] == d["generated"]           # the recipe rides along as an unknown key
                assert back.get("things") == d.get("things")


def test_real_core_builds_generated_workshops_at_both_levels():
    to_core, core = _core()
    for kind in ORDER:
        ws = core.from_data(to_core.convert(G.generate(kind, "M", 2)))
        for detail in ("simple", "full"):
            probs = []
            ps = core.parts(ws, detail, problems=probs)
            assert probs == [] and sum(p.tris() for p in ps.values()) > 50


if __name__ == "__main__":
    if "--record" in sys.argv:
        with open(GOLDEN, "w") as f:
            json.dump(golden_now(), f, indent=1, sort_keys=True)
        print("recorded", GOLDEN)
