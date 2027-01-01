"""The large van's own parts (task 0903c): what a slot offers, what goes with what, what a part brings, one drawing per part."""

SECS = 307      # until a run has recorded it (task 1022)
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                              # noqa: E402
from fresing_render.core.vehicles import modular, slots as SL, van_frame as VF  # noqa: E402

LARGE = {
    "bumper": {"bumper_grey", "bumper_painted", "bumper_step", "bumper_four"}, "headlamps": {"lamps_halogen", "lamps_led", "lamps_strip"},
    "grille": {"grille_plain", "grille_bars", "grille_chrome", "grille_closed"}, "foglamps": {"fog_round", "fog_corner", "fog_blank"},
    "mirrors": {"mirrors_painted", "mirrors_long", "mirrors_camera"}, "handles": {"handles_painted", "handles_chrome", "handles_lock"}, "steps": {"step_board", "step_tubes", "step_alu"},
    "strips": {"strips_none", "strips_narrow", "strips_painted"}, "arches": {"arches_black", "arches_wide", "arches_painted"}, "railcover": {"rail_painted", "rail_black"},
    "rearbumper": {"rear_plain", "rear_painted", "rear_step", "rear_tow"}, "taillamps": {"tail_bulbs", "tail_led"}, "plateholder": {"plate_high"}}


def new(**ch):
    return V.change(V.new("van", design="van_large"), **ch)


def lay(sp):
    return VF.FRAME.layout(sp)


def shape(sp, slot, level="near"):
    """One part's own drawing."""
    from fresing_render.core.vehicles.modular import Piece, model_of
    f = lay(sp).parts.fits[slot]
    return model_of(Piece(f.part, f.v, (0, 0, 0), kind="part"), level, False, VF.BUDGET)


def test_what_the_large_van_offers():
    sp = new()
    got = {f.id: {o.id for o in f.options} - {SL.STANDARD, SL.NONE} for f in V.fields(sp) if f.id in SL.SLOTS}
    assert got == LARGE
    assert not [p.id for p in VF.modules("part") if p.id.startswith("plain_")]               # those stand in the tests


def test_the_small_van_gets_what_fits_any_van():
    got = {f.id: {o.id for o in f.options} - {SL.STANDARD, SL.NONE} for f in V.fields(V.new("van", design="van_city")) if f.id in SL.SLOTS}
    assert got["foglamps"] == LARGE["foglamps"] and got["steps"] == LARGE["steps"] and got["handles"] == {"handles_painted", "handles_chrome"}
    assert not {p for ps in got.values() for p in ps} & (LARGE["bumper"] | LARGE["headlamps"] | LARGE["rearbumper"])


@pytest.mark.parametrize("form,length", (("chassis", None), ("crew", None), ("van", "l5")))
def test_every_form_and_length_says_what_it_takes(form, length):
    """Behind the cab a chassis has nothing to change; the front's choices are the same on all."""
    ch = {k: v for k, v in (("form", form), ("length", length)) if v and v in {o.id for f in V.fields(new()) if f.id == k for o in f.options}}
    sp = new(**ch)
    for slot in ("bumper", "headlamps", "grille", "mirrors"):
        for p in LARGE[slot]:
            assert V.why_not(sp, slot, p) == "", (ch, slot, p)
    got = {f.id for f in V.fields(sp)}
    assert ("rearbumper" in got) == (form != "chassis")


def test_a_step_with_a_ball_can_pull_and_takes_the_place():
    sp = new(rearbumper="rear_tow")
    a, b = lay(sp).coupling(), lay(new()).coupling()
    assert a and not b
    assert "taken" in V.why_not(sp, "at_rear", "towbar") or lay(V.read({**sp, "at_rear": [V.spec.entry("towbar")]})).clashes
    assert lay(new(rearbumper="rear_plain", at_rear=["towbar"])).clashes == []
    deep = new(rearbumper="rear_step")
    assert lay(deep).size().rear < lay(new()).size().rear - .10                                     # the van is that much longer


def test_a_step_ahead_carries_the_things_at_the_front_with_it():
    from fresing_render.core.vehicles.chassis._kit import Bench
    from fresing_render.core.vehicles.kit import rbox

    def make(v):
        b = Bench(v)
        b.add(rbox("BULL BAR", "black", (.05, .8, .05), (.05, 0, .1), .004, 1))
        return b.done()
    VF.add(VF.Thing("test_bar", "Test bar", make, where="front", mount="bumper", slots=("bar",), room=lambda v: .10))
    try:
        at = lambda sp: next(p.at[0] for p in lay(sp).pieces() if p.module.id == "test_bar")               # noqa: E731
        first = at(new(at_front=["test_bar"]))
        assert first + .01 < at(new(bumper="bumper_step", at_front=["test_bar"])) < first + .04
        for b in sorted(LARGE["bumper"]):
            assert lay(new(bumper=b, at_front=["test_bar"])).clashes == [], b
    finally:
        VF.drop("thing", "test_bar")


@pytest.mark.parametrize("slot,kinds", (("headlamps", {"dipped", "main", "front_position", "indicator"}), ("taillamps", {"tail", "stop", "indicator", "reversing", "rear_fog"}), ("plateholder", {"plate"})))
def test_lamps_a_part_brings(slot, kinds):
    for p in sorted(LARGE[slot]):
        m = shape(new(**{slot: p}), slot)
        assert kinds <= {l.kind for l in m.lamps}, p
        lit = {q.lamp.rpartition(":")[0] for q in m.parts if q.lamp}
        assert {l.name for l in m.lamps} == lit, p


def test_the_side_markers_stay_whatever_the_strips():
    for p in sorted(LARGE["strips"]):
        assert "side_marker" in {l.kind for l in shape(new(strips=p), "strips").lamps}, p


def test_blank_covers_have_no_lamp_and_fit_every_bumper():
    assert not shape(new(foglamps="fog_blank"), "foglamps").lamps
    for b in sorted(LARGE["bumper"]):
        for f in sorted(LARGE["foglamps"]):
            assert V.why_not(new(bumper=b), "foglamps", f) == ""


def test_painted_and_grey_are_told_by_the_material():
    """What is called painted carries the van's colour, what is called grey or black does not."""
    looks = lambda slot, p: {q.mat for q in shape(new(**{slot: p}), slot).parts}                               # noqa: E731
    assert "body" in looks("bumper", "bumper_painted") and "body" not in looks("bumper", "bumper_grey")
    assert "body" in looks("rearbumper", "rear_painted") and "body" not in looks("rearbumper", "rear_plain")
    assert "body" in looks("handles", "handles_painted") and "body" in looks("mirrors", "mirrors_painted")
    assert "body" in looks("arches", "arches_painted") and "body" not in looks("arches", "arches_black")
    assert "body" in looks("railcover", "rail_painted") and "body" not in looks("railcover", "rail_black")


def test_twelve_fronts_go_together():
    from tools.van_parts_sheet import FRONTS
    assert len(FRONTS) == 12 and len({tuple(sorted(p.items())) for _n, _c, _s, p in FRONTS}) >= 11
    from tools.van_sheet import spec_of
    for name, _c, size, picks in FRONTS:
        sp, said = V.change_said(spec_of("large", size), **picks)
        assert not said and lay(sp).clashes == [] and V.problems(sp) == [], (name, said)
        assert all(sp[k] == v for k, v in picks.items()), name


@pytest.mark.parametrize("ch", (dict(length="l4"), dict(length="l5"), dict(length="l4", form="crew"), dict(length="l5", drive="four")), ids=lambda c: " ".join(c.values()))
def test_a_longer_van_takes_every_part_too(ch):
    """The side draws in over its last metre, wherever the rear end is."""
    sp, n = new(**ch), 0
    for slot in ("strips", "steps", "arches", "railcover", "rearbumper", "taillamps", "plateholder"):
        for p in sorted(LARGE[slot]):
            if V.why_not(sp, slot, p):
                continue
            a = lay(new(**ch, **{slot: p}))
            f = a.parts.fits[slot]
            assert SL.check_part(f.part, f.slot, f.v, VF.BUDGET, rear=getattr(a, "rear", None)) == [], (slot, p)
            n += 1
    assert n >= 14
