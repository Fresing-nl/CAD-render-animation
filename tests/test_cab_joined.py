"""1017j. One page choice, independent overrides, and contacts between different suppliers' parts."""

SECS = 270      # until a run has recorded it (task 1022)
import random

import bpy  # noqa: F401
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import cab_kit, cab_room as R, kit, modular, page, parts, spec, truck_frame as F


def test_whole_cab_then_its_pieces():
    p = page.Page(spec.new("truck", design="truck_long_round", cab="high", seed=3))
    before = spec.write(p.sp)
    assert p.quality("full") and p.quality("") and spec.write(p.sp) == before
    assert p.quality("full") and p.choose("cab_set", "comfort"), p.said
    assert p.choose("in_driver_seat", "show_seat") and p.choose("in_driver_seat_web", "red")
    assert p.quality("") and p.quality("full")
    lay = F.FRAME.layout(spec.read(spec.write(p.sp)))
    by_slot = {s.place.slot: s for s in lay.inner[0]}
    assert by_slot["in_driver_seat"].v.web == "red"
    assert by_slot["in_passenger_seat"].part.choice == "comfort_seat"
    assert by_slot["behind_hatch"].part.label == "Comfort"
    assert p.choose("cab_set", "work")
    assert all(st.part.label == "Work truck" for st in F.FRAME.layout(p.sp).inner[0])
    assert "in_driver_seat_web" not in p.sp


@pytest.mark.parametrize("kind", list(cab_kit.cabs()))
def test_every_set_and_mixtures(kind):
    pairs = [(k.id, s.id, d) for k in cab_kit.cabs().values() for s in k.sizes for d in ("left", "right")]
    for index, (k, size, drive) in enumerate(pairs):
        if k != kind:
            continue
        r = R.room(k, size, drive)
        choices = {}
        for style, name in R.STYLES.items():
            stands, refused = R.filled(r, style=style)
            assert not refused and {s.part.label for s in stands} == {name}
            assert {s.place.slot for s in stands} == set(R.places(r))
            for s in stands:
                choices.setdefault(s.place.slot, set()).add(s.part.choice)
        for seed in range(index, 200, len(pairs)):
            rng = random.Random(seed)
            chosen = {slot: rng.choice(sorted(ids)) for slot, ids in choices.items()}
            stands, refused = R.filled(r, chosen)
            assert not refused and {s.place.slot: s.part.choice for s in stands} == chosen


def tree(ps, at):
    m = kit.join(ps)
    return BVHTree.FromPolygons(m.V + at, m.T, all_triangles=True)


@pytest.mark.parametrize("kind,size", [("electric", "low_entry"), ("town", "long_day"),
                                        ("long_square", "sleeper"), ("old_bonnet", "sleeper")])
def test_seat_controls_and_divider(kind, size):
    r = R.room(kind, size)
    st = {s.place.slot: s for s in R.filled(r, style="show")[0]}
    models = {k: s.part.make(s.v.at("full", True)) for k, s in st.items()
              if k in {"in_floor", "in_driver_seat", "in_pedals", "in_levers", "in_dashboard", "in_curtains", "in_under_bunk"}}

    def shape(slot, names, step=0.):
        m = models[slot]
        ps = [q for q in m.parts if q.name.startswith(names)]
        assert ps
        return tree(parts.opened(ps, m.doors, dict.fromkeys(m.doors, step)), st[slot].place.at)

    feet = shape("in_dashboard", ("DASH SUPPORT", "DASH FOOT"))
    mat = shape("in_floor", ("CLIPPED MAT", "MAT BINDING"))
    for step in (0., .5, 1.):
        pedals = shape("in_pedals", ("BRAKE", "ACCELERATOR"), step)
        assert not pedals.overlap(feet)
        arm = shape("in_driver_seat", "ARM ", step)
        assert not arm.overlap(shape("in_levers", ("PARK GRIP", "SELECTOR GRIP"), step))
        assert not mat.overlap(shape("in_driver_seat", "TRACK RELEASE", step))
        if "in_under_bunk" in models:
            assert not arm.overlap(shape("in_under_bunk", "DRAWER FACE", step))
            assert not shape("in_driver_seat", "HEAD REST", step).overlap(shape("in_curtains", "DIVIDER TRACK"))


def test_full_bearings_and_fan_are_unique():
    for k, size in (("electric", "low_entry"), ("old_bonnet", "day")):
        sp = spec.new("truck", design="truck_"+k, cab=size, quality="full")
        lay = F.FRAME.layout(sp)
        ps = [p for p in lay.full_pieces() if p.kind in ("rails", "cab")]
        names = [q.name for p in ps for q in modular.model_of(p, "full", True, F.BUDGET).parts]
        assert not {"CAB BEARING", "COOLER FAN", "ENGINE PIPE", "ENGINE BLOCK"}.intersection(names)
        if k == "electric":
            assert names.count("CAB HINGE") == 2
