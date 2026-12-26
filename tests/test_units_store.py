"""Task 0536b: the user's units file (``core/units_store.py``) – no Blender (from prep P0536b)."""

from __future__ import annotations

import json
import os

from fresing_render.core import units as U
from fresing_render.core import units_store as S


def test_a_new_user_is_metric_and_has_no_file(tmp_path):
    p = str(tmp_path / S.FILE_NAME)
    st = S.read(p)
    assert st.label() == "Metric" and not st.changed() and st.notes == []
    S.write(p, st)
    assert not os.path.exists(p)                              # a new user's start writes nothing


def test_imperial_round_trip(tmp_path):
    p = str(tmp_path / S.FILE_NAME)
    st = S.Store()
    assert S.use(st, "Imperial") == ""
    S.write(p, st)
    back = S.read(p)
    assert back.label() == "Imperial" and back.working.units == U.IMPERIAL_UNITS
    assert back.choice().unit("size").key == "in"


def test_changing_one_kind_reads_changed_and_save_is_save_as_for_a_builtin():
    st = S.Store()
    S.set_unit(st, "distance", "ft")
    assert st.label() == "Metric (changed)" and st.changed()
    assert "Save as" in S.save(st)                           # Metric stays as it is
    assert S.save_as(st, "Offshore") == ""
    assert st.label() == "Offshore" and not st.changed()
    S.set_unit(st, "sea_speed", "m_s")
    assert st.label() == "Offshore (changed)"
    assert S.save(st) == "" and st.label() == "Offshore"
    assert S.find(st, "Offshore").units["sea_speed"] == "m_s"


def test_a_set_that_matches_a_preset_reads_as_it():
    st = S.Store()
    S.use(st, "Imperial")
    S.delete(st, "Imperial")                                   # not one of mine: refused, nothing changes
    assert st.label() == "Imperial"
    st.from_name = ""
    assert st.label() == "Imperial"                            # matched by its units
    S.set_unit(st, "size", "mm")
    assert st.label() == "Custom"


def test_names_are_checked():
    st = S.Store()
    assert S.save_as(st, "  ") == "Give the preset a name"
    assert "app uses" in S.save_as(st, "metric")
    assert "app uses" in S.save_as(st, "Thing (changed)")
    assert S.save_as(st, "Shop  floor ") == "" and st.mine[-1].name == "Shop floor"
    assert "already have" in S.save_as(st, "shop floor")
    assert S.rename(st, "Shop floor", "Yard") == "" and st.label() == "Yard"
    assert S.delete(st, "Yard") == "" and st.from_name == "" and st.label() == "Metric"


def test_changing_the_unit_drops_its_own_decimals():
    st = S.Store()
    S.set_decimals(st, "size", 3)
    assert st.working.decimals == {"size": 3} and st.label() == "Metric (changed)"
    S.set_decimals(st, "size", 1)                              # back to the unit's standard: no override kept
    assert st.working.decimals == {} and st.label() == "Metric"
    S.set_decimals(st, "size", 2)
    S.set_unit(st, "size", "in")
    assert "size" not in st.working.decimals


def test_sign_and_knot_are_the_users_own_and_not_part_of_the_label(tmp_path):
    p = str(tmp_path / S.FILE_NAME)
    st = S.Store(decimal=",", knot="kt")
    assert st.label() == "Metric"
    S.write(p, st)
    back = S.read(p)
    ch = back.choice(pc=".")
    assert ch.sign == "," and ch.knot_word == "kt"
    assert U.show(12.5, "sea_speed", stored="kn", choice=ch).endswith("kt")
    assert S.read(p).choice(organisation=".").sign == ","     # the user's own beats the organisation's
    assert S.Store().choice(organisation=",", pc=".").sign == ","   # not chosen: organisation, then PC


def test_a_broken_file_is_kept_aside(tmp_path):
    p = tmp_path / S.FILE_NAME
    p.write_text("{not json", encoding="utf-8")
    st = S.read(str(p))
    assert st.label() == "Metric" and "damaged" in st.notes[0]
    assert any(n.name.startswith("fresing_units.broken-") for n in tmp_path.iterdir())


def test_unknown_units_and_newer_files_are_read_as_far_as_known(tmp_path):
    p = tmp_path / S.FILE_NAME
    good = U.IMPERIAL.to_dict()
    good["units"]["size"] = "furlong"
    p.write_text(json.dumps({"format": S.FORMAT, "version": 9, "working": good, "from": "Imperial",
                             "mine": [dict(good, name="Yard"), dict(good, name="yard"), dict(good, name="Imperial"),
                                      "junk"], "decimal": ";", "knot": "kts"}), encoding="utf-8")
    st = S.read(str(p))
    assert st.working.units["size"] == "mm" and st.working.units["distance"] == "ft_in"     # Imperial's (task 0705)
    assert st.label() == "Imperial (changed)"
    assert [m.name for m in st.mine] == ["Yard"] and st.decimal is None and st.knot == "kn"
    assert any("newer" in n for n in st.notes) and any("furlong" in n for n in st.notes)


def test_blender_fields_follow_sizes():
    assert S.blender_units(U.METRIC)["length_unit"] == "MILLIMETERS"
    imp = S.blender_units(U.IMPERIAL)
    assert imp["system"] == "IMPERIAL" and imp["length_unit"] == "INCHES" and imp["mass_unit"] == "POUNDS"
    ftin = U.IMPERIAL.copy(units={**U.IMPERIAL_UNITS, "size": "ft_in", "mass": "sh_tn"})
    assert S.blender_units(ftin)["length_unit"] == "INCHES" and S.blender_units(ftin)["mass_unit"] == "POUNDS"
    rad = U.METRIC.copy(units={**U.METRIC_UNITS, "angle": "rad", "size": "m", "mass": "kg"})
    assert S.blender_units(rad) == {"system": "METRIC", "length_unit": "METERS", "mass_unit": "KILOGRAMS",
                                    "system_rotation": "RADIANS", "scale_length": 1.0, "use_separate": False}


def test_output_units_store_the_units_themselves():
    st = S.Store(decimal=",")
    S.use(st, "Imperial")
    S.save_as(st, "US client")
    text = S.output_text(st.choice())
    assert S.output_label(text) == "Imperial" and S.output_label("") == "As my units"
    # opened on a PC without that preset, by a metric user with a point: the outputs stay imperial with a comma
    other = S.Store().choice(pc=".")
    out = U.output_choice(S.output_units(text), other)
    assert out.unit("size").key == "in" and out.sign == ","
    assert S.output_units("{broken") is None and S.output_units(None) is None


def test_the_pc_check_header_says_metric_and_the_users_screen():
    from fresing_render.pccheck import core
    run = core.Run("0.2.999", "full", "12 Dec 2026", finished=True)
    first = core.text_block(run).splitlines()[0]
    assert first.endswith(" - numbers in metric") and first.startswith("Fresing Render PC check")
    run.screen_units = "Imperial (changed)"
    assert core.text_block(run).splitlines()[0].endswith(" - numbers in metric (your screen: Imperial (changed))")
