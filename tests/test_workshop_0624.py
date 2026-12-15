"""Task 0624a: the six new surface kinds, saving, older dicts and speed (core/workshop.py) – pure Python, no Blender."""
import json


from fresing_render.core import workshop as W
from workshop_0624_cases import shop


def test_the_new_kinds_are_all_made():
    ws = shop()
    used = {k for p in W.parts(ws).values() for k in p.K}
    assert {"steel", "deck", "deck_under", "handrail", "tread", "marking"} <= used


def test_round_trip_and_older_dicts():
    ws = shop()
    d = json.loads(json.dumps(W.to_data(ws)))
    assert W.to_data(W.from_data(d)) == d
    for r in d["rooms"]:                                 # a dict saved before 0624: no new keys = as before
        for k in ("teeth", "glazing", "saw_flip", "steel"):
            r.pop(k)
    old = W.from_data(d)
    assert all(r.steel == "none" for r in old.rooms)


def test_speed(capsys):
    import time
    ws = shop()
    t = time.perf_counter()
    P = W.parts(ws)
    full = time.perf_counter() - t
    t = time.perf_counter()
    W.parts(ws, only=W.changes(ws, mezzanine="m1"))
    one = time.perf_counter() - t
    with capsys.disabled():
        print(f"\n0624 shop: {len(P)} parts, {sum(p.tris() for p in P.values())} triangles, full {full:.3f} s, "
              f"one mezzanine {one:.3f} s")
    assert full < 2.0 and one < 0.5


def _digest(ws, detail) -> dict:
    return {n: (p.V, p.UV, p.N, p.K, p.M) for n, p in W.parts(ws, detail).items()}


def test_a_dict_without_the_new_keys_builds_as_before():
    """Before 0624 a workshop had no saw-tooth / steel settings and no mezzanines or markings: such a dict builds
    exactly as the same dict with the new keys at their defaults (task 0624a measured it against main: every case of
    tests/test_workshop.py, Shell and Full, the same parts, points, UVs, normals, kinds and choices)."""
    for ws in (W.example(), W.rectangle(40.0, 20.0, 8.0, "flat"), W.rectangle(12.0, 8.0, 4.0, "mono", 6.0)):
        d = json.loads(json.dumps(W.to_data(ws)))
        for key in ("mezzanines", "markings"):
            d.pop(key, None)
        for r in d["rooms"]:
            for k in ("teeth", "glazing", "saw_flip", "steel"):
                r.pop(k, None)
        old = W.from_data(d)
        for detail in W.DETAILS:
            assert _digest(old, detail) == _digest(ws, detail)
        assert all(r.steel == "none" for r in old.rooms)
