"""Study 0562: the drafts pass their check, today's modes show the two findings (``python -m pytest tasks/0562``)."""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("cad_modes", os.path.join(HERE, "cad_modes.py"))
M = importlib.util.module_from_spec(_spec)
sys.modules["cad_modes"] = M
_spec.loader.exec_module(M)
B = M.bases()


def red(d):
    return [w for w, _v, _n, ok in M.check(M.theme_of(d, B)) if not ok]


def test_every_draft_passes():
    for d in M.DRAFTS:
        assert red(d) == [], (d.name, red(d))


def test_todays_orange_selection_is_near_clash_red():
    ref = {d.key: d for d in M.REFERENCE}
    assert any("clash red" in w for w in red(ref["dark"]))
    assert any("3D view" in w for w in red(ref["fresing_light"]))      # orange on Blender Light's mid grey: 1.7


def test_gradient_fields_and_rules():
    th = M.theme_of(M.DRAFTS[0], B)
    assert th["view_3d.space.gradients.background_type"] == "LINEAR"
    assert th["view_3d.space.gradients.high_gradient"] == "#B7C4D3"           # the top
    assert M.C.luminance(th["view_3d.object_active"]) < M.C.luminance(th["view_3d.object_selected"])  # light view
    dark = M.theme_of(M.DRAFTS[2], B)
    assert M.C.luminance(dark["view_3d.object_active"]) > M.C.luminance(dark["view_3d.object_selected"])


def test_mode_file_shape():
    d = M.DRAFTS[0].to_dict()
    assert d["kind"] == "fresing-mode" and d["gradient"] == "LINEAR" and d["changed"]["selection"] == "#1F5FD1"
