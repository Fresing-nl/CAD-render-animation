"""1017c1. The five front groups fit independently, with the lamp backs mirrored."""

SECS = 93      # until a run has recorded it (task 1022)

import json

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import cab_kit, cab_room as room, kit, spec, truck_frame

SLOTS = ("behind_engine_wall", "behind_hatch", "behind_grille", "behind_lamps", "behind_bumper")
SETS = ("work", "comfort", "show")


def mesh(parts, at):
    offsets = np.cumsum([0]+[len(q.V) for q in parts])
    vertices = np.concatenate([q.V for q in parts]) + at
    triangles = np.concatenate([q.T+k for q, k in zip(parts, offsets)])
    return BVHTree.FromPolygons(vertices.tolist(), triangles.tolist(), all_triangles=True)


def test_five_independent_choices():
    sp = spec.new("truck", design="truck_long_round", seed=3, quality="full")
    for i, slot in enumerate(SLOTS):
        sp = spec.change(sp, **{slot: slot + "_" + SETS[i % 3]})
    assert not spec.problems(sp)
    pieces = truck_frame.FRAME.layout(sp).full_pieces()
    for i, slot in enumerate(SLOTS):
        assert sum(p.module.id == slot + "_" + SETS[i % 3] for p in pieces) == (2 if slot == "behind_lamps" else 1)


CABS = [(c.id, s.id) for c in cab_kit.cabs().values() for s in c.sizes]


@pytest.mark.parametrize("kind,size", CABS[:6])
def test_front_sets(kind, size):
    check_front_sets(kind, size)


def check_front_sets(kind, size):
    for drive in ("left", "right"):
        r = room.room(kind, size, drive)
        places = room.places(r)
        for grade in SETS:
            total, groups = 0, {}
            for slot in SLOTS:
                place = places[slot]
                m, why = room.choose(place, slot+"_"+grade)
                assert m and not why
                v = room.values_at(m, place, r).at("full", True)
                model = m.make(v)
                faults = room.misplaced(m, place, r, v, model=model)
                assert not faults, (kind, size, grade, slot, faults)
                count = kit.triangles(model.parts)
                assert 0 < count <= 45000
                total += count * (2 if place.pair else 1)
                if grade == "show" and slot != "behind_engine_wall":
                    # The groups meet on the wall. Neither the cooler nor the
                    # release cable may cross its neighbour on the way there.
                    tree = mesh(model.parts, place.at)
                    for other, shape in groups.items():
                        assert not shape.overlap(tree), (kind, size, drive, other, slot)
                    groups[slot] = tree
                if slot == "behind_grille":
                    names = {q.name for q in model.parts}
                    for end in ("COOLER INLET", "COOLER OUTLET"):
                        assert {end, end+" UNION", end+" ELBOW"} <= names
                if slot == "behind_hatch":
                    cap = next(q for q in model.parts if q.name == "WASHER FILL CAP")
                    assert np.sign(cap.V[:, 1].mean()) == (1 if v.bay[1] else -1)
                    assert np.ptp(cap.V[:, 1]) == pytest.approx(.064)
                    def part(name):
                        return next(q for q in model.parts if q.name == name)
                    feed = mesh([part("WASHER FEED HOSE")], place.at)
                    for end in ("WASHER PUMP", "WASHER TEE"):
                        assert feed.overlap(mesh([part(end)], place.at))
                    assert sum(q.name == "WASHER JET" for q in model.parts) == 2
                    if v.outline:
                        assert model.doors["flap"].far == r.hatch[1]
                        assert np.allclose(np.add(model.doors["flap"].pivot, place.at), r.hatch[0], atol=.001)
            assert total <= 250000


def test_finish_and_moving_parts_reach_the_truck():
    sp = spec.new("truck", design="truck_long_round", seed=3, quality="full")
    sp = spec.change(sp, behind_hatch="behind_hatch_show")
    sp = spec.change(sp, behind_hatch_finish="body")
    pieces = truck_frame.FRAME.layout(sp).full_pieces()
    hatch = next(p for p in pieces if p.module.id == "behind_hatch_show")
    model = hatch.module.make(hatch.v.at("full", True))
    assert next(q for q in model.parts if q.name == "WIPER CHANNEL").mat == "body"
    assert {"fuses", "washer_lid", "filter", "catch", "flap", "crank", "link"} <= model.doors.keys()
    from fresing_render.core.vehicles.parts import opened
    for fraction in (0., .5, 1.):
        moved = opened(model.parts, model.doors, dict.fromkeys(model.doors, fraction))
        link = next(q for q in moved if q.name == "WIPER TIE ROD")
        pins = [q.V.mean(0) for q in moved if q.name == "LINK BALL PIN"]
        # The link stays parallel to its carrier and all three pins stay in it.
        assert len(pins) == 3
        assert np.allclose(np.array(pins)[:, 2], link.V[:, 2].mean(), atol=.0001)


def test_full_choices_do_not_change_automatic_trucks():
    usual = spec.new("truck", design="truck_long_round", seed=3)
    assert all(usual.get(k, "standard") == "standard" for k in SLOTS)
    assert not set(SLOTS).intersection(json.loads(spec.write(usual)))
    full = spec.change(usual, quality="full")
    assert set(SLOTS) <= {f.id for f in spec.fields(full)}
    picked = spec.change(full, behind_hatch="behind_hatch_show")
    picked = spec.change(picked, behind_hatch_finish="stainless")
    again = spec.change(spec.change(picked, quality=None), quality="full")
    assert again["behind_hatch"] == "behind_hatch_show"
    assert again["behind_hatch_finish"] == "stainless"
    for bad in ([], {}):
        issues = spec.problems({**full, "behind_hatch": bad})
        assert issues and all(isinstance(s, str) for s in issues)


def test_switching_quality_alone_changes_only_quality():
    from fresing_render.core.vehicles import page
    editor = page.Page(page.sample(spec.design("truck_town")))
    before = dict(editor.sp)
    assert editor.quality("full")
    assert editor.sp == {**before, "quality": "full"}
    assert editor.quality("")
    assert editor.sp == before


@pytest.mark.parametrize("kind", list(cab_kit.cabs()))
def test_front_choices_leave_frame_placements_alone(kind):
    def outside(sp):
        return [(p.kind, p.module.id, p.at, p.turn, p.node) for p in truck_frame.FRAME.layout(sp).pieces()]

    base = spec.new("truck", design="truck_"+kind, seed=3)
    # The truck calls the low site sleeper "sleeper" in its own list.
    sizes = spec.field_of(base, "cab").ids()
    assert len(sizes) == len(cab_kit.cabs()[kind].sizes)
    for size in sizes:
        usual = spec.change(base, cab=size)
        before = outside(usual)
        for grade in SETS:
            picked = spec.change(usual, **{k: k+"_"+grade for k in SLOTS})
            assert outside(picked) == before
            assert outside(spec.change(picked, quality="full")) == before
