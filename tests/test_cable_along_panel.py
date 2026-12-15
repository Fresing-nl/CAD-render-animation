"""Task 0532d piece D: the fold "Along the cable", the red ring, Go to frame and the cable joint's arrow label.

Drawn on the public test model of tools/make_test_paths.py (see tests/test_paths_panel.py, whose helpers it uses).
"""

import json
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)

import test_paths_panel as P  # noqa: E402,F401  (its fixtures: addon, folder, model, added)
from test_paths_panel import addon, folder, model, added, cable, draw_panel  # noqa: E402,F401
import test_paths as T  # noqa: E402
from fresing_render.blender import cable_mark, joint_show, joints, lay_stations, ui as _ui, ui_paths  # noqa: E402


@pytest.fixture()
def open_fold(monkeypatch):
    monkeypatch.setattr(_ui, "_OPEN_FOLDS", True)
    cable_mark.forget()


def along_texts(texts):
    """The texts of the fold: from 'Tightest bend' to its grey hint."""
    i = next(k for k, t in enumerate(texts) if t.startswith("Tightest bend"))
    return texts[i:]


def test_fold_rows_stay_the_same_when_the_frame_moves(added, open_fold):
    sc = added
    first = along_texts(draw_panel()[0])
    assert "Tightest bend: R 0.18 m at 'SHEAVE 2'" in " ".join(first)
    assert "Go to frame" in draw_panel()[0] and "Along the cable" in draw_panel()[0]
    assert "'SHEAVE 1'" in first and "'CHUTE'" in first and "the start of the line" in first
    n = len(first)
    for frame in (1, 5, 12):
        sc.frame_set(frame)
        assert len(along_texts(draw_panel()[0])) == n, frame
    assert "smallest bend (MBR)" in " ".join(first)


def test_a_bend_under_the_mbr_is_red_and_named_first(added, open_fold):
    sc = added
    it = cable(sc)
    it.mbr = 0.25                       # SHEAVE 2 (R 0.18 m) is tighter than that
    T.update()
    v = ui_paths.along_view(sc, it)
    assert v["first"][1] is True and "'SHEAVE 2'" in v["first"][0]
    red = [r[0] for r in v["rows"] if r[3]]
    assert red == ["'SHEAVE 2'"]
    assert [r[0] for r in v["rows"]].count("'SHEAVE 2'") == 1
    it.mbr = 0.1
    T.update()
    assert not any(r[3] for r in ui_paths.along_view(sc, it)["rows"]) and not ui_paths.along_view(sc, it)["first"][1]


def test_no_pull_column_on_deck(added):
    v = ui_paths.along_view(added, cable(added))
    assert v["pulls"] is False


def test_go_to_frame_sets_the_frame(added):
    sc = added
    it = cable(sc)
    assert not bpy.ops.fresing.cable_tightest_frame.poll()      # nothing built: no frame known
    info = lay_stations.along_info(it)
    info["tightest"]["frame"] = 7
    it.along_info = json.dumps(info)
    assert bpy.ops.fresing.cable_tightest_frame.poll()
    assert bpy.ops.fresing.cable_tightest_frame() == {"FINISHED"}
    assert sc.frame_current == 7
    assert bpy.ops.fresing.cable_tightest_frame.get_rna_type().description.startswith("Moves the playhead")


def test_the_ring_is_wanted_only_under_the_mbr_with_the_fold_open(added, open_fold):
    sc = added
    it = cable(sc)
    it.mbr = 0.25
    T.update()
    draw_panel()                        # the fold hands the station's place along the cable to the mark
    assert [c.name for c in cable_mark.wanted(sc)] == [it.name]
    it.show_tightest = False
    assert cable_mark.wanted(sc) == []
    it.show_tightest = True
    it.mbr = 0.1
    T.update()
    draw_panel()
    assert cable_mark.wanted(sc) == []
    cable_mark._draw()                  # never raises, also with nothing to draw


def test_the_cable_joint_label_reads_metres_paid_out(added, monkeypatch):
    sc = added
    it = cable(sc)
    j = joints.find(sc, it.joint)
    joints.set_value(j, 2.0)
    monkeypatch.setattr(joint_show, "shown_joint", lambda: j)
    text = joint_show.label()
    assert text.startswith(f"{j.name} · ") and text.endswith(" paid out") and "2.00" in text, text
    other = next(x for x in sc.fresing.joints if x.name != j.name)
    monkeypatch.setattr(joint_show, "shown_joint", lambda: other)
    assert "paid out" not in joint_show.label()
