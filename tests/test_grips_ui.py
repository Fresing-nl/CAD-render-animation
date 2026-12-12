"""Task 0532c piece D: the GRIP row in the cable panel, its Switch side button, the track's grip line."""
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fresing_render  # noqa: E402
from fresing_render.blender import flex, ops_paths, paths, ui_paths, ui_tracks  # noqa: E402

STEP = os.path.join(HERE, "data", "test_lay.step")


def test_dict_entries_and_operator_text():
    icons = {i.identifier for i in bpy.types.UILayout.bl_rna.functions["prop"].parameters["icon"].enum_items}
    assert ui_paths.KIND_ICONS["GRIP"] in icons
    assert ui_paths.KIND_SAYS["GRIP"].startswith("Grip: a tensioner whose pads hold the cable")
    assert ops_paths.KIND_WORDS["GRIP"] == "grip"
    assert "GRIP" not in ops_paths.FLIPS
    assert ops_paths.FRESING_OT_cable_grip_closes in ops_paths.CLASSES
    d = ops_paths.FRESING_OT_cable_grip_closes.__doc__
    assert "\n" not in d and d.startswith("The other track's pads close")


class _Lay:
    """A stand-in layout that records what is drawn."""

    def __init__(self, log=None):
        self.log = [] if log is None else log

    def __getattr__(self, name):
        if name in ("label", "prop", "operator", "prop_search"):
            return lambda *a, **k: self.log.append((name, k.get("text", "")))
        return lambda *a, **k: self

    def __setattr__(self, k, v):
        if k != "log":
            return
        object.__setattr__(self, k, v)


@pytest.fixture(scope="module")
def lay(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("grips_ui"))
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    made = paths.set_up_lay_line(sc, sea=True, tracks=True)
    yield sc, paths.find(sc, made["cable"])
    fresing_render.unregister()


def test_grip_lines_and_track_text(lay):
    sc, cb = lay
    gs = [c for c in cb.contacts if c.kind == "GRIP"]
    assert gs
    d = ui_paths.grip_lines(sc, cb, gs[0])
    assert d["pads"].startswith("Pads closed") or d["pads"].startswith("Pads: gap")
    assert d["tracks"] and d["tension"]
    from fresing_render.blender import grips, tracks
    key = grips.track_keys(gs[0])[0]
    tr = grips._track(sc, key)
    assert ui_tracks.grip_text(sc, tr).startswith(f"Grips '{paths.label(cb)}'")
    other = next(t for t in tracks.items(sc) if tracks.key_of(t) not in
                 {k for g in gs for k in grips.track_keys(g)}) if len(tracks.items(sc)) > 0 and any(
        tracks.key_of(t) not in {k for g in gs for k in grips.track_keys(g)} for t in tracks.items(sc)) else None
    if other is not None:
        assert ui_tracks.grip_text(sc, other) == ""


def test_contact_details_draws_a_grip(lay):
    sc, cb = lay
    idx = next(i for i, c in enumerate(cb.contacts) if c.kind == "GRIP")

    class Ctx:
        scene = sc
        region = None

    log = []
    ui_paths._grip_details(_Lay(log), Ctx, cb, cb.contacts[idx])
    texts = [t for _, t in log]
    assert any(t.startswith("Closes:") for t in texts)
    assert any(t.startswith("Tension:") or t.startswith("Holds") for t in texts)
