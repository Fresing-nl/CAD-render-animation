"""Task 0357: the words of Fresing Settings > Assets (``core/assets_view.py``) – plain texts, no Blender."""

import pytest

from fresing_render.core import assets_pack as ap
from fresing_render.core import assets_view as view
from fresing_render.pccheck import assets_test_pack as tp


@pytest.fixture(scope="module")
def found(tmp_path_factory):
    folder = str(tmp_path_factory.mktemp("view") / ap.FOLDER)
    tp.make(folder, "1.0.0")
    f = ap.read(folder, "99.0.0")
    assert f.pack is not None
    return f


def test_the_facts_of_a_pack(found):
    rows = dict(view.facts(found))
    assert rows["Version"] == "1.0.0"
    assert rows["Items"].endswith("looks") and rows["Items"].split()[0] == str(len(found.pack.assets))
    assert rows["Place"] == found.pack.root
    assert rows["Licence"] == found.pack.licence_id
    assert rows["Size"].split()[1] in ("bytes", "kB", "MB")


def test_no_pack_says_so_and_has_no_facts():
    f = ap.Found()
    assert view.facts(f) == [] and view.state_text(f) == view.NO_PACK
    assert "built-in looks" in view.NO_PACK_MORE


def test_a_pack_that_cannot_be_used_gives_its_own_note():
    f = ap.Found(state="damaged", note=ap.NOTE_DAMAGED)
    assert view.state_text(f) == ap.NOTE_DAMAGED


def test_the_licence_is_a_file_inside_the_pack(found):
    import os
    path = view.licence_path(found)
    assert path and os.path.isfile(path) and path.startswith(found.pack.root)
    assert view.licence_path(ap.Found()) == ""


def test_the_switch_words_never_speak_of_paying_or_licences():
    for text in (view.SWITCH_NAME, view.SWITCH_TIP, view.OPENED_KEEP, view.switch_note(True, True),
                 view.switch_note(True, False), view.switch_note(False, True)):
        low = text.lower()
        for word in ("pay", "buy", "licen", "price", "free", "cost"):
            assert word not in low, (word, text)
    assert "slow PC" in view.SWITCH_TIP and "testing" in view.SWITCH_TIP
    assert "keep the looks they were made with" in view.SWITCH_TIP


def test_the_switch_note_follows_the_switch():
    assert view.switch_note(True, True).startswith("New projects use the pack's looks")
    assert view.switch_note(True, False).startswith("New projects use the app's built-in looks")
    assert "no pack" in view.switch_note(False, True)


def test_the_project_line():
    assert view.source_text("pack", "1.0.0") == "This project uses the Fresing assets pack 1.0.0."
    assert view.source_text("code") == "This project uses the app's built-in looks."
    assert view.source_text("") == "This project uses the app's built-in looks."


def test_the_check_text():
    assert view.check_text(ap.Verified(True, [], 3, 5_000_000), 0.4) == \
        "Checked 3 files (5 MB) in 0.4 s: all there and unchanged."
    bad = ap.Verified(False, ["a.blend is missing", "b is 3 bytes, the list says 4", "c x", "d y"], 4, 0)
    t = view.check_text(bad)
    assert "4 problems" in t and "a.blend is missing" in t and "and 1 more" in t and "d y" not in t
    assert "1 problem:" in view.check_text(ap.Verified(False, ["x"], 1, 0))
