"""Task 0410: the material picker's labels – whole names, two lines, no two buttons alike (0328 row 19)."""
import json
import re

import pytest

from fresing_render.core import material_files as F
from fresing_render.core import material_labels as L
from fresing_render.core import materials_lib as ML


def _pack_names(tmp_path):
    from fresing_render.pccheck import assets_test_pack as T
    d = str(tmp_path / "pack")
    T.make(d)
    with open(d + "/pack.json", encoding="utf-8") as f:
        rows = json.load(f)["assets"]
    return [ML.MATERIALS[r["id"].split(":", 1)[1]]["label"] for r in rows
            if r["kind"] == "material" and r["id"].split(":", 1)[1] in ML.MATERIALS]


def _all_names(tmp_path):
    return [e.name for e in F.builtin_entries()] + _pack_names(tmp_path)


# the widths the picker really draws at: the 300 px side panel (3 Looks), a normal window, a 2560 px window
@pytest.mark.parametrize("width, wanted", [(300, 6), (900, 5), (2200, 12)])
def test_no_two_labels_alike(tmp_path, width, wanted):
    names = _all_names(tmp_path)
    n = L.columns_for(width, wanted, 1.0)
    out = L.unique(names, L.chars_for(width, n, 1.0))
    assert len(out) == len(names) and len(set(out)) == len(out)
    assert all(a and len(a) <= max(L.MIN_CHARS, L.chars_for(width, n, 1.0)) for a, _b in out)


def test_the_narrow_panel_takes_wide_cells():
    assert L.columns_for(300, 6, 1.0) == 2                     # 300 px: two cells of ~18 characters, not six of 9
    assert L.chars_for(300, 2, 1.0) >= L.MIN_CHARS


def test_names_that_fit_stay_whole_and_cut_ones_keep_their_end():
    assert L.lines("Chrome", 14) == ("Chrome", "")
    assert L.lines("Stainless, brushed", 14) == ("Stainless,", "brushed")
    a = L.lines("Paint RAL 7035 light grey", 14)
    b = L.lines("Paint RAL 7016 anthracite", 14)
    assert a != b and "grey" in a[1] and "anthracite" in b[1]


def test_equal_whole_names_are_numbered():
    out = L.unique(["Light / LED (glowing)", "Light / LED (glowing)"], 20)
    assert out[0] != out[1]


def test_picker_uses_the_labels():
    import inspect
    src = open(re.sub(r"tests.*", "", __file__) + "fresing_render/blender/ui_material_picker.py", encoding="utf-8").read()
    assert "_short(e.name" not in src and "name_buttons" in src
