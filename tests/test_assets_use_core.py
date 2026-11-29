"""Task 0359: the plain rules and words of "Use the new Fresing looks" (``core/assets_use.py``) – no Blender."""

from fresing_render.core import assets_keep as K
from fresing_render.core import assets_use as use


def ch(aid, what="code", text="", old="", new="1.1.0"):
    return K.Change(aid, aid.split(":")[0], what, old, new, text)


def test_rows_by_part_in_a_fixed_order_with_counts_and_names():
    rows = use.rows([ch("light:PRODUCT", text="Light product studio"), ch("material:paint_marine_growth", text="Hull"),
                     ch("effect:toolmarks", text="Deck"), ch("material:paint_marine_growth", text="Hull"),
                     ch("prop:PALLET"), ch("environment:FACTORY"), ch("material:cast_iron", "newer", old="1.0.0"),
                     ch("material:paint_satin", "newer", old="1.0.0"), ch("decal:CE", text="CE mark")])
    assert [r.key for r in rows] == ["newer", "groups", "world", "environment", "props", "other"]
    assert rows[0].text == "Newer version (2): Cast iron, Paint satin"
    assert rows[1].text == "Groups (2): Hull, Deck"                 # each group once
    assert rows[2].text == "World (1): Light product studio"
    assert rows[4].text == "Props (1): Pallet"
    assert use.rows([]) == []


def test_the_newer_line_and_the_summary():
    newer = [ch(f"material:m{i}", "newer", old="1.0.0") for i in range(3)]
    assert use.newer_line(newer) == "3 looks have a newer version"
    assert use.newer_line(newer[:1]) == "1 look has a newer version"
    assert use.newer_line([ch("light:PRODUCT")]) == ""
    assert use.summary(newer + [ch("light:PRODUCT", text="Light")]) == \
        "3 looks have a newer version; 1 thing takes the pack's look"
    assert use.summary([]) == ""


def test_when_it_is_offered_and_the_one_line_why_not():
    assert use.offer(True, True, False) == ""
    assert use.offer(True, True, True) == use.CLIENT                # the Client view first
    assert use.offer(False, True, False) == use.NO_PACK
    assert use.offer(True, False, False) == use.SWITCH_OFF
    assert use.offer(True, True, False, "Made by a newer Fresing Render") == "Made by a newer Fresing Render"


def test_the_looks_hint():
    assert use.hint("code", True, True, "", "1.0.0", False) == use.HINT
    assert use.hint("code", False, True, "", "", False) == ""        # no pack: no hint
    assert use.hint("code", True, False, "", "1.0.0", False) == ""   # switched off
    assert use.hint("pack", True, True, "1.0.0", "1.0.0", False) == ""
    assert use.hint("pack", True, True, "1.0.0", "1.1.0", True) == use.HINT_NEWER


def test_names_and_picture_size():
    assert use.look_name("material:paint_satin") == "Paint satin"
    assert use.look_name("prop:PALLET") == "Pallet"
    assert use.preview_size(1920, 1080) == (320, 180)
    assert use.preview_size(1080, 1920) == (180, 320)
    assert use.preview_size(4000, 10) == (320, 16)
    for text in (use.HINT, use.HINT_NEWER, use.TITLE):
        assert len(text) <= 48                                       # fits the side panel at its default width
