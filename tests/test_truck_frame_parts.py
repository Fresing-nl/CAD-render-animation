"""A site truck with and without moving parts."""

SECS = 148      # until a run has recorded it (task 1022)

from test_truck_frame import F, assembly, layout, truck

SPLIT_FROM = "test_truck_frame"


def test_a_truck_in_parts_is_the_same_truck(tmp_path):
    lay = layout(truck("site", axles="8x4", body="tipper"))
    args = (lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, str(tmp_path))
    whole, parts = assembly.put_together(*args), assembly.put_together(*args, split=True)
    assert set(parts.rows) >= {"body", "door_fl", "door_fr", "steer", *(w for a in lay.axle_list() for w in a.wheels.values())}
    assert set(parts.rows) == set(parts.meta["pivots"])
    for level in ("near", "light"):
        n = sum(len(whole.shapes[r.shape].data[level]["T"]) for r in whole.rows["body"] if level in whole.shapes[r.shape].data)
        k = 0
        for rows in parts.rows.values():
            for r in rows:
                a = parts.shapes[r.shape].data.get(f"{level}:{r.part}" if r.part else level)
                k += len(a["T"]) if a else 0
        assert k <= (64000 if level == "near" else 15000)
        assert abs(k - n) < .06 * n                                   # (thinned by themselves)
    names = [p.name for q in parts.lamps.values() for p in q]
    assert sorted(names) == sorted(p.name for p in whole.lamps["body"])
