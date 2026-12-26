"""Task 0536c: company / department unit presets and the organisation's standard in the set-up file (no Blender) –
the ``units`` block read with plain-word notes, ``changes``, the order of the choice, Copy to mine, a removed
set-up keeps the user's units, and a save -> read round trip."""

from __future__ import annotations

import json
import zipfile

import pytest

from fresing_render.core import locations as L
from fresing_render.core import units as U
from fresing_render.core import units_store as S


def site(name="US site", **units):
    p = U.IMPERIAL.copy(name=name, level="company")
    p.units = dict(p.units, **units)
    return p


def block(sid="acme", level="company", presets=(), standard="", decimal=None, badge=None):
    return S.OrgBlock(sid, level, badge or level.title(), list(presets), standard, decimal)


def write(tmp_path, units, name="Acme", sid="acme", level="company", raw=False):
    path = str(tmp_path / f"{name}.frsetup")
    s = L.Setup(id=sid, name=name, level=level)
    if raw:                                         # a block as any writer may have made it
        data = s.to_data() | {"units": units}
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr(L.SETUP_JSON, json.dumps(data))
    else:
        s.units = units
        L.write_setup(path, s)
    return path


# ---------------------------------------------------------------------------------------------------------------------
# the block in the set-up file

def test_round_trip_save_read_gives_the_same_presets(tmp_path):
    a = site("US site", force="kip")
    b = U.METRIC.copy(name="Offshore", level="mine", units=dict(U.METRIC.units, distance="m", speed="kn"))
    path = write(tmp_path, {"presets": [a, b], "standard": "US site", "decimal": ","})
    s = L.read_setup(path)
    assert [p.name for p in s.units["presets"]] == ["US site", "Offshore"]
    assert all(p.level == "company" for p in s.units["presets"])          # the set-up's level, whatever was saved
    assert s.units["presets"][0].units == a.units and s.units["presets"][1].units == b.units
    assert s.units["standard"] == "US site" and s.units["decimal"] == "," and not s.notes


def test_a_set_up_without_units_has_no_block_and_writes_none(tmp_path):
    s = L.read_setup(write(tmp_path, {}))
    assert s.units == {} and "units" not in s.to_data()


def test_a_preset_with_an_unknown_unit_or_kind_is_left_out_and_named_never_the_file(tmp_path):
    good = site().to_dict()
    bad_unit = dict(site("Odd").to_dict(), units=dict(U.IMPERIAL.units, size="furlong"))
    bad_kind = dict(site("Newer").to_dict(), units=dict(U.IMPERIAL.units, luminance="nit"))
    s = L.read_setup(write(tmp_path, {"presets": [good, bad_unit, bad_kind, "junk", dict(good)],
                                      "standard": "Odd", "decimal": ";", "colours": 1}, raw=True))
    assert [p.name for p in s.units["presets"]] == ["US site"]
    text = " | ".join(s.notes)
    assert "Left out the unit preset 'Odd'" in text and "furlong" in text
    assert "Left out the unit preset 'Newer'" in text and "luminance" in text
    assert "second unit preset called 'US site'" in text
    assert "standard units 'Odd'" in text and "decimal sign ';'" in text and "Left out of 'units': colours" in text
    assert "standard" not in s.units and "decimal" not in s.units


def test_a_standard_may_be_a_built_in_and_names_are_matched_without_capitals(tmp_path):
    s = L.read_setup(write(tmp_path, {"presets": [site().to_dict()], "standard": "imperial"}, raw=True))
    assert s.units["standard"] == "Imperial"
    s = L.read_setup(write(tmp_path, {"presets": [site().to_dict()], "standard": "us SITE"}, raw=True))
    assert s.units["standard"] == "US site"


def test_units_not_a_dict_is_a_note():
    s = L.from_data({"format": L.FORMAT, "id": "x", "units": [1, 2]})
    assert s.units == {} and any("'units'" in n for n in s.notes)


def test_changes_list_presets_standard_and_sign():
    old = L.Setup(id="a", name="A", units={"presets": [site("One"), site("Two")], "standard": "One"})
    two = site("Two", mass="kg")
    new = L.Setup(id="a", name="A", units={"presets": [two, site("Three")], "standard": "Three", "decimal": ","})
    lines = L.changes(old, new)
    assert "Unit preset added: Three" in lines and "Unit preset removed: One" in lines
    assert "Unit preset changed: Two" in lines
    assert "Standard units: One → Three" in lines and "Decimal sign: not set → comma" in lines
    assert not [x for x in L.changes(old, old) if "nit" in x]


# ---------------------------------------------------------------------------------------------------------------------
# the order of the choice

@pytest.mark.parametrize("chosen, blocks, want", [
    (None, [], "Metric"),
    (None, [block(presets=[site()], standard="US site")], "US site"),
    (None, [block(standard="Imperial")], "Imperial"),
    (None, [block(presets=[site()], standard="US site"),
            block("dept", "department", [site("Yard", mass="t")], "Yard")], "Yard"),         # department first
    (None, [block("dept", "department", [site("Yard")]), block(standard="Imperial")], "Imperial"),  # dept sets none
    ("Metric", [block(presets=[site()], standard="US site")], "Metric"),                     # the user's own wins
    ("Imperial", [block("dept", "department", standard="Metric")], "Imperial"),
])
def test_order_of_the_choice(chosen, blocks, want):
    st = S.Store()
    if chosen:
        S.use(st, chosen)
    S.set_org(st, blocks)
    assert st.label() == want
    assert S.find(st, S.starting_key(st)).name == want


@pytest.mark.parametrize("user, blocks, pc, want", [
    (None, [], None, "."),
    (None, [], ",", ","),
    (None, [block(decimal=",")], ".", ","),                                                # organisation before PC
    (None, [block(decimal=","), block("d", "department", decimal=".")], ",", "."),         # department first
    (".", [block(decimal=",")], ",", "."),                                                 # the user's own wins
])
def test_order_of_the_decimal_sign(user, blocks, pc, want):
    st = S.Store()
    st.decimal = user
    S.set_org(st, blocks)
    assert st.choice(pc=pc).sign == want


def test_a_user_who_never_chose_follows_a_changed_standard_and_writes_no_file():
    st = S.Store()
    S.set_org(st, [block(presets=[site()], standard="US site")])
    assert st.label() == "US site" and st.badge() == "Company" and not st.chosen
    assert S.is_default(st)
    S.set_org(st, [block(standard="Metric")])
    assert st.label() == "Metric"


def test_a_chosen_metric_is_written_when_there_is_a_standard(tmp_path):
    st = S.Store()
    S.set_org(st, [block(presets=[site()], standard="US site")])
    S.use(st, "Metric")
    f = str(tmp_path / S.FILE_NAME)
    S.write(f, st)
    back = S.read(f)
    S.set_org(back, [block(presets=[site()], standard="US site")])
    assert back.label() == "Metric" and back.chosen


def test_a_chosen_organisation_preset_reads_back_after_a_restart(tmp_path):
    blocks = [block(presets=[site()])]
    st = S.Store()
    S.set_org(st, blocks)
    assert not S.use(st, S.org_key("acme", "US site"))
    f = str(tmp_path / S.FILE_NAME)
    S.write(f, st)
    back = S.read(f)                                  # the set-ups are not there yet: the key is kept
    assert back.from_name == S.org_key("acme", "US site")
    S.set_org(back, blocks, {"acme"}, {"acme"})
    assert back.label() == "US site" and back.badge() == "Company"


def test_same_name_in_two_set_ups_shows_twice():
    st = S.Store()
    S.set_org(st, [block("a", presets=[site()]), block("b", "department", [site()])])
    assert [o.key for o in st.org] == [S.org_key("a", "US site"), S.org_key("b", "US site")]
    assert [o.badge for o in st.org] == ["Company", "Department"]


# ---------------------------------------------------------------------------------------------------------------------
# read-only, Copy to mine, a removed set-up

def test_an_organisation_preset_is_read_only_and_copied_to_mine():
    st = S.Store()
    S.set_org(st, [block(presets=[site()], standard="US site")])
    S.set_unit(st, "mass", "kg")
    assert st.label() == "US site (changed)"
    assert "Copy to mine first" in S.save(st)
    assert not S.copy_to_mine(st, st.from_name)
    assert st.label() == "US site (copy) (changed)" and st.mine[-1].level == "mine"
    assert not S.save(st) and st.label() == "US site (copy)"
    assert st.org[0].preset.units["mass"] == "lb"                    # the company's own stays as it was
    assert not S.copy_to_mine(st, S.org_key("acme", "US site")) and st.mine[-1].name == "US site (copy) 2"
    assert S.copy_to_mine(st, "org:nobody:X")


def test_a_removed_set_up_keeps_the_users_units_as_kept():
    st = S.Store()
    S.set_org(st, [block(presets=[site()])], {"acme"}, {"acme"})
    S.use(st, S.org_key("acme", "US site"))
    lines = S.set_org(st, [], set(), set())
    assert st.label() == "US site (kept)" and st.working.units["size"] == "in" and st.chosen
    assert len(lines) == 1 and "kept as your own preset 'US site (kept)'" in lines[0]


def test_a_preset_taken_out_of_a_newer_set_up_is_kept_too():
    st = S.Store()
    S.set_org(st, [block(presets=[site()])], {"acme"}, {"acme"})
    S.use(st, S.org_key("acme", "US site"))
    S.set_org(st, [block(presets=[site("Other")])], {"acme"}, {"acme"})
    assert st.label() == "US site (kept)"


def test_an_unreadable_set_up_changes_nothing():
    st = S.Store()
    S.set_org(st, [block(presets=[site()])], {"acme"}, {"acme"})
    S.use(st, S.org_key("acme", "US site"))
    assert S.set_org(st, [], {"acme"}, set()) == []                  # added but not readable just now
    assert st.from_name == S.org_key("acme", "US site") and not st.mine and st.working.units["size"] == "in"


def test_a_user_who_followed_the_standard_keeps_it_when_the_set_up_goes():
    st = S.Store()
    S.set_org(st, [block(presets=[site()], standard="US site")], {"acme"}, {"acme"})
    S.set_org(st, [], set(), set())
    assert st.label() == "US site (kept)"
