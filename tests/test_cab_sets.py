"""1017r. The order that reaches the truck, including edits made after a refit."""
import bpy  # noqa: F401
import pytest

from fresing_render.core.vehicles import cab_kit, cab_sets as C, page, spec, truck_frame


SECS = 105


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


@pytest.mark.parametrize("key,slot,value", [("bonnet", "in_driver_seat_arm", "pod"),
                                            ("crew", "in_levers_console", "cups"),
                                            ("quarry", "in_levers_console", "stack")])
def test_keep_a_manual_subchoice(key, slot, value):
    p = page.Page(truck())
    assert p.interior(key, step=1)
    if "seat" in slot:
        assert p.choose("in_driver_seat", "low_seat")
    assert p.choose(slot, value), p.said
    assert p.interior(step=4), p.said
    assert p.sp[slot] == value and not spec.problems(p.sp)


def test_save_transfer_and_random(tmp_path):
    from fresing_render.core.vehicles import own
    p = page.Page(truck("long_square"))
    assert p.interior("pearl")
    assert p.choose("in_wheel_dye", "#AB2300")
    assert p.choose("cab_plates", [["driver", {"name": "TEST NAME"}]])
    assert p.choose("cab_load", "few")
    path = own.save(p.sp, str(tmp_path), "Custom")
    assert "TEST NAME" not in open(path, encoding="utf8").read()
    assert p.interior(step=5, seed=7)
    assert "TEST NAME" not in spec.write(p.sp)
    assert p.sp["in_wheel_dye"] == "#AB2300"
    assert p.back() and "TEST NAME" in spec.write(p.sp)
    q = page.Page(truck("electric", "day", "right"))
    assert q.interior(saved=own.load(path)), q.said
    assert q.sp["in_wheel_dye"] == "#AB2300" and q.sp["cab_load"] == "few"
    assert q.sp["drive"] == "right" and q.sp["cab"] == "day" and q.said
    assert "TEST NAME" not in spec.write(q.sp)


def test_accessory_cannot_silently_replace_a_cab():
    p = page.Page(truck("long_square"))
    assert p.interior("pearl", step=1)
    before = spec.write(p.sp)
    assert not p.choose("cab_items", [["atlas", {"place": "bunk"}]])
    assert p.said and spec.write(p.sp) == before


def test_piece_colours_survive_step_and_follow_the_accent():
    p = page.Page(truck())
    assert p.interior("pearl")
    for key, value in (("second", "#664433"), ("accent", "#341230")):
        assert p.choose("in_driver_seat_"+key+"_dye", value)
    assert p.interior(step=2)
    assert C.piece_palette(p.sp, "in_driver_seat")[1:] == ("#664433", "#341230", "#341230")
    assert C.piece_palette(p.sp, "in_passenger_seat") == C.palette(p.sp)
    assert p.choose("in_driver_seat_thread_dye", "#DD2233")
    assert C.piece_palette(spec.read(spec.write(p.sp)), "in_driver_seat")[3] == "#DD2233"
    assert p.choose("in_driver_seat_thread_dye", None)
    assert C.piece_palette(p.sp, "in_driver_seat")[3] == "#341230"
