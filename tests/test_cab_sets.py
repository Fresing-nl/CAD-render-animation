"""1017r. The order that reaches the truck, including edits made after a refit."""
import bpy  # noqa: F401
import pytest

from fresing_render.core.vehicles import cab_kit, cab_sets as C, page, spec, truck_frame


def truck(kind="long_round", size="high", drive="standard"):
    return spec.new("truck", design="truck_"+kind, cab=size, quality="full", drive=drive, seed=3)


def test_steps_and_manual_changes():
    p = page.Page(truck())
    assert p.interior("pearl"), p.said
    assert p.choose("in_driver_seat", "low_seat")
    assert p.choose("in_driver_seat_material", "cab_basket")
    assert p.choose("cab_main", "#345678")
    assert p.choose("cab_load", "few")
    for step in range(1, 6):
        assert p.interior(step=step), p.said
        assert p.sp["in_driver_seat"] == "low_seat"
        assert p.sp["in_driver_seat_material"] == "cab_basket"
        assert p.sp["cab_main"] == "#345678" and p.sp["cab_load"] == "few"
    assert p.back() and p.sp["cab_step"] == "4"


@pytest.mark.parametrize("kind", list(cab_kit.cabs()))
def test_orders(kind):
    for size in cab_kit.cabs()[kind].sizes:
        for drive in ("standard", "right"):
            sp = truck(kind, "sleeper" if size.id == "sleeper_low" else size.id, drive)
            for key in C.SETS:
                new, said = C.apply(sp, key)
                assert not spec.problems(new), (key, spec.problems(new))
                assert new["cab"] == sp["cab"] and new["drive"] == drive
                assert not truck_frame.FRAME.layout(new).inner[1]
                assert spec.write(spec.read(spec.write(new))) == spec.write(new)
                if key == "pearl" and not truck_frame.FRAME.layout(sp).room.bunk:
                    assert said
