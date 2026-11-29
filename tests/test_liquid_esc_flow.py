"""Task 0392 (hunt 9, rows 18 and 26): Esc stops the playback, not the liquid's work-out; Flow acts like the other
liquid settings (a changed Flow starts the work-out again), and Cancel says what happens when a setting changes."""

import types

import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("manifold3d")

from test_coolant_liquid import addon, make_scene  # noqa: E402,F401  (the module fixture + the set-up)

from fresing_render.blender import liquid, ops_liquid  # noqa: E402


def _modal(event_type, stopped):
    gen = (x for x in ())
    op = types.SimpleNamespace(_gen=gen, _timer=None, _notes=[], report=lambda *a, **k: None,
                               _stop=lambda ctx: stopped.append(1), _status=lambda ctx: None)
    ctx = types.SimpleNamespace(scene=bpy.context.scene, window_manager=bpy.context.window_manager)
    ev = types.SimpleNamespace(type=event_type, value="PRESS", ctrl=False, shift=False, alt=False, oskey=False)
    return ops_liquid.FRESING_OT_liquid_bake.modal(op, ctx, ev)


def test_esc_does_not_stop_the_work_out(addon):
    stopped = []
    liquid._STATE.update(cancel=False)
    assert _modal("ESC", stopped) == {"PASS_THROUGH"}
    assert not stopped, "Esc must reach the playback and leave the liquid working"
    liquid._STATE.update(cancel=True)                  # only Cancel stops it
    try:
        assert _modal("MOUSEMOVE", stopped) == {"CANCELLED"}
        assert stopped
    finally:
        liquid._STATE.update(cancel=False, running=False)


def test_a_changed_flow_starts_the_work_out_again(addon, tmp_path, monkeypatch):
    sc, _a = make_scene(tmp_path)
    c = sc.fresing.coolant
    asked = []
    monkeypatch.setattr(liquid, "request", lambda scene=None: asked.append(1))
    liquid.settings_changed(sc)                        # (a shown bake would not ask; none here)
    base = len(asked)
    c.flow = 0.3
    assert len(asked) > base, "Flow's update must go through liquid.settings_changed like Detail's"


def test_cancel_tooltip_names_a_changed_setting():
    doc = ops_liquid.FRESING_OT_liquid_cancel.__doc__
    assert "change a setting" in doc
