"""What the independent tester of task 0887a found: what is chosen stays, the real shapes keep out of each other, damaged texts, sentences."""
import json
import random
import re

import pytest

bpy = pytest.importorskip("bpy")                                      # (first: it brings mathutils)
import numpy as np  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import modular as M, van_frame as F  # noqa: E402

VANS = ("van_city", "van_medium", "van_large", "van_electric", "van_large_old", "van_old")
_KEPT = {}


def van(design, **first):
    sp = V.new("van", design=design)
    return V.change(sp, **first) if first else sp


def pieces(sp):
    """[(piece, {part name: [(V, T, material)]})] in its place, near."""
    out = []
    for p in F.FRAME.layout(sp).pieces():
        if p.key not in _KEPT:
            _KEPT[p.key] = M.model_of(p, "near", False, F.BUDGET)
        parts = {}
        for q in M.placed(_KEPT[p.key], p).parts:
            parts.setdefault(q.name, []).append((q.V, q.T, q.mat))
        out.append((p, parts))
    return out


def tree(rows):
    V_, T, o = [], [], 0
    for v, t, _m in rows:
        V_.append(v), T.append(t + o)
        o += len(v)
    return BVHTree.FromPolygons(np.concatenate(V_).tolist(), np.concatenate(T).tolist())


def cuts(a, b):
    """How deep two parts' boxes reach into each other (the least of three ways), 0 when their faces do not cross."""
    if not tree(a).overlap(tree(b)):
        return 0.0
    A, B = np.concatenate([v for v, _t, _m in a]), np.concatenate([v for v, _t, _m in b])
    return float((np.minimum(A.max(0), B.max(0)) - np.maximum(A.min(0), B.min(0))).min())


def part(sp, kind, name):
    return [r for p, parts in pieces(sp) if p.kind == kind for r in parts.get(name, [])]


# ---------------------------------------------------------------------------------------------- what is chosen stays
@pytest.mark.parametrize("design,first,choice", [
    ("van_large", {"length": "l5"}, {"floor": ["seats"]}),
    ("van_large", {}, {"on_roof": ["beacon"]}),
])
def test_what_was_chosen_is_there(design, first, choice):
    try:
        got, said = V.change_said(van(design, **first), **choice)
    except ValueError:
        return                                                   # (a refusal is honest)
    for k, v in choice.items():
        assert got.get(k) == v, (got["form"], got.get(k), said)


def test_random_changes_keep_what_was_chosen():
    r, bad = random.Random(77), []
    for s in range(110):
        sp = V.random_spec(s, {"kind": "van", "design": VANS})
        for _ in range(12):
            lists = [f for f in V.fields(sp) if f.sort == "several" and f.options]
            f = r.choice(lists)
            new = r.choice(f.options).id
            want = [*(sp.get(f.id) or ()), new] if r.random() < .4 else [new]
            try:
                got, said = V.change_said(sp, **{f.id: want})
            except ValueError:
                continue
            if new not in [e if isinstance(e, str) else e[0] for e in got.get(f.id) or ()]:
                bad.append((V.write(sp), f.id, want, got["form"], got.get(f.id), said))
            assert V.problems(got) == [] and V.write(V.read(V.write(got))) == V.write(got)
            sp = got
    assert not bad, (len(bad), bad[:2])


def test_a_beacon_does_not_turn_a_flat_bed_into_a_closed_van():
    sp = van("van_large", form="chassis", body="tipper")
    got, said = V.change_said(sp, on_roof=["beacon"])
    assert got["form"] == "chassis" and got["body"] == "tipper", said


def test_rear_lamps_do_not_throw_the_van_away():
    sp = van("van_large", left=["shelves"], floor=["pallet"])
    try:
        got, said = V.change_said(sp, at_rear=["lamps"])
    except ValueError:
        return
    assert got["form"] == "closed" and got.get("left") == ["shelves"], said


def test_what_goes_with_another_build_is_said():
    sp = van("van_large", left=["shelves"], floor=["pallet"])
    _got, said = V.change_said(sp, form="chassis")
    assert said, "shelves and pallet went, nothing was said"


def test_seats_go_into_a_new_large_van():
    """With windows and without the wall it takes them."""
    other = van("van_large", form="glazed", wall="none")
    assert V.change(other, floor=["seats"])["floor"] == ["seats"]
    assert V.change(van("van_large"), floor=["seats"])["floor"] == ["seats"]


# ---------------------------------------------------------------------------------------------- the real shapes
@pytest.mark.parametrize("design", ["van_city", "van_electric"])
def test_the_second_row_stays_under_the_roof(design):
    sp = van(design, form="crew")
    _p, cab = next(x for x in pieces(sp) if x[0].kind == "cab")
    roof = tree([r for rows in cab.values() for r in rows if r[2] == "body"])
    worst, back = -9.0, F.FRAME.layout(sp).seam.back
    for v, _t, _m in cab["SEAT"]:
        if v[:, 0].max() > back + 1.0:                                                     # (the front row)
            continue
        for q in v[v[:, 2] > v[:, 2].max() - .05]:
            hit = roof.ray_cast((q[0], q[1], 4.0), (0, 0, -1))[0]
            worst = max(worst, q[2] - hit.z) if hit is not None else worst
    assert worst < 0, f"seats {worst:.3f} m above the outside of the roof"


@pytest.mark.parametrize("design,length", [("van_large_old", "l3"), ("van_city", "l2")])
def test_the_wall_is_drawn_where_the_layout_has_it(design, length):
    sp = van(design, length=length, form="crew")
    wall = min(v[:, 0].min() for v, _t, _m in part(sp, "cab", "BULKHEAD"))
    assert abs(wall - F.FRAME.layout(sp).seam.back) < .06, (wall, F.FRAME.layout(sp).seam.back)


def test_a_pallet_stands_behind_the_wall():
    sp = van("van_large_old", length="l3", form="crew", floor=["pallet"])
    assert cuts(part(sp, "cab", "BULKHEAD"), part(sp, "thing", "CARTONS")) == 0


def test_medium_glazed_all_round_has_rear_side_windows():
    n = {}
    for f in ("half", "glazed"):
        cab = next(p for p in F.FRAME.layout(van("van_medium", form=f)).pieces() if p.kind == "cab")
        n[f] = sum(q.name == "SIDE GLASS" for q in M.model_of(cab, "light", False, F.BUDGET).parts)
    assert n["glazed"] > n["half"], n


def test_the_load_space_has_a_floor():
    sp = van("van_large")
    lay = F.FRAME.layout(sp)
    _p, cab = next(x for x in pieces(sp) if x[0].kind == "cab")
    all_ = tree([r for rows in cab.values() for r in rows])
    hit = all_.ray_cast((sum(lay.space) / 2, .05, lay.floor + .5), (0, 0, -1))[0]
    assert hit is not None and abs(hit.z - lay.floor) < .06, (hit, lay.floor)


@pytest.mark.parametrize("design", ["van_medium", "van_large"])
def test_the_fuel_tank_is_not_in_the_wheel(design):
    sp = van(design, form="chassis_crew")
    got = pieces(sp)
    tank = [r for _p, parts in got for r in parts.get("FUEL TANK", [])]
    for p, parts in got:
        if p.kind == "wheel":
            assert cuts(parts["TYRE"], tank) < .01, p.node


def test_the_exhaust_is_not_in_a_twin_tyre():
    got = pieces(van("van_large", drive="twin"))
    pipe = [r for _p, parts in got for r in parts.get("EXHAUST", [])]
    for p, parts in got:
        if p.kind == "wheel":
            assert cuts(parts["TYRE"], pipe) < .01, p.node


def test_the_folded_lift_has_its_own_place():
    got = pieces(van("van_city", at_rear=["lift"]))
    lift = [r for p, parts in got if p.kind == "thing" for r in parts["LIFT BOX"]]
    bad = {n: round(cuts(rows, lift), 3) for p, parts in got if p.kind in ("under", "wheel") for n, rows in parts.items() if n in ("EXHAUST", "TYRE") and cuts(rows, lift) > .01}
    assert not bad, bad


def test_step_and_tow_bar_together():
    got = [(p.module.id, parts) for p, parts in pieces(van("van_large", at_rear=["step", "towbar"])) if p.kind == "thing"]
    a, b = (dict(got)[k] for k in ("step", "towbar"))
    bad = {(n, k): round(cuts(x, y), 3) for n, x in a.items() for k, y in b.items() if cuts(x, y) > .01}
    assert not bad, bad


# ---------------------------------------------------------------------------------------------- saved texts and sentences
@pytest.mark.parametrize("over", [{"form": []}, {"design": ["van_large"]}, {"dirt": 10 ** 400}])
def test_a_damaged_text_is_read(over):
    V.read(json.dumps({"kind": "van", "design": "van_large", **over}))


@pytest.mark.parametrize("over", [{"floor": 3}, {"length": ["l3"]}, {"outside": [[]]}, {"left": [["shelves", {"length": "a"}]]}])
def test_a_damaged_van_can_be_put_right_on_the_page(over):
    sp = V.read(json.dumps({**json.loads(V.write(van("van_large"))), **over}))
    assert V.problems(sp)
    assert V.problems(V.change(sp, rim="steel")) == []


def test_no_code_in_a_sentence_about_an_old_thing():
    sp = V.read(json.dumps({**json.loads(V.write(van("van_large"))), "floor": ["gone_thing", "pallet"]}))
    for s in V.problems(sp) + V.change_said(sp, rim="cover")[1]:
        assert "['" not in s and "_" not in s, s


@pytest.mark.parametrize("make", [
    lambda: V.change_said(van("van_large"), body="flat"),
    lambda: V.change_said(van("van_large", form="chassis"), side_door="none"),
])
def test_a_refusal_has_no_id(make):
    try:
        make()
    except ValueError as e:
        assert not re.search(r"'[a-z_]+'", str(e)), str(e)
