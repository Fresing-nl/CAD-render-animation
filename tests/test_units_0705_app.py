"""Task 0705 in Blender (bpy module): a queued render takes the user's units (review 0668 A 1, user tests 0663 S-b 1),
the screen's size row (S-b 11), "Units for outputs" pushes an undo step (A 13)."""

from __future__ import annotations

import os
import re
import subprocess
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import units as U  # noqa: E402
from fresing_render.core import units_store as S  # noqa: E402
from fresing_render.core import measure as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
CHILD = os.path.join(HERE, "units_job_child.py")
FT_IN = re.compile(r"\d′ \d")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("units 0705")
    os.environ["FRESING_UNITS_FILE"] = str(d / S.FILE_NAME)
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    from fresing_render.blender import units_choice as UC
    UC._S["store"] = None
    U.set_current(U.Choice(U.METRIC))
    fresing_render.unregister()
    for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def _label(sc):
    from fresing_render.blender import measure
    col = bpy.data.collections.get(measure.COLLECTION)
    return next(o for o in col.objects if o.type == "FONT").data.body


def test_a_queued_render_takes_the_users_units(tmp_path):
    from fresing_render.blender import build, measure, queue, units_choice as UC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    UC._S["store"] = None
    UC.refresh()
    assert bpy.ops.fresing.units_use(name="Imperial") == {"FINISHED"}
    ob = next(o for o in sc.objects if o.get(build.PROP_NAME) == "BASE")
    a, b = core.point((0.0, 0.0, 0.0)), core.point((1.61, 0.0, 0.0))
    measure.add(sc, "DISTANCE", [(ob, measure.to_local(ob, a)), (ob, measure.to_local(ob, b))])
    st = measure.settings(sc)
    assert st.units == "MINE"
    st.in_renders = True
    assert FT_IN.search(_label(sc)), _label(sc)                       # on the screen: 5′ 3 3/8″
    out = os.environ.get("FRESING_0705_PICTURE", "")
    if out:
        sc.render.resolution_x, sc.render.resolution_y = 480, 270
        sc.render.resolution_percentage = 100
        sc.cycles.samples, sc.cycles.use_denoising = 8, False
    blend = str(tmp_path / "job é.blend")
    queue.save_copy(sc, blend)
    assert UC.JOB_KEY not in sc                                         # the project itself never keeps it
    env = {k: v for k, v in os.environ.items() if k != "FRESING_UNITS_FILE"}
    env["PYTHONPATH"] = os.path.dirname(HERE)
    res = subprocess.run([sys.executable, CHILD, blend, str(sc.frame_current)] + ([out] if out else []),
                         capture_output=True, text=True, env=env, timeout=600)
    labels = [ln[6:] for ln in res.stdout.splitlines() if ln.startswith("LABEL ")]
    assert labels and all(FT_IN.search(t) for t in labels), res.stdout[-2000:] + res.stderr[-2000:]
    assert "m" not in labels[0].split()                                 # never "1.61 m" (0663 S-b 1)
    st.in_renders = False
    st.items.clear()
    bpy.ops.fresing.units_use(name="Metric")


def test_a_job_choice_only_in_the_background(monkeypatch):
    from fresing_render.blender import units_choice as UC
    sc = bpy.context.scene
    sc[UC.JOB_KEY] = S.output_text(U.Choice(U.IMPERIAL))
    try:
        ch = UC.job_choice()                     # the bpy module runs in the background: the job's units are read
        assert ch is not None and ch.unit("distance").key == "ft_in"
        undo = UC.stamp_job()
        UC.unstamp_job(undo)
        assert S.output_units(sc[UC.JOB_KEY])                          # an old value is put back as it was
    finally:
        del sc[UC.JOB_KEY]
    assert UC.job_choice() is None


def test_the_screen_size_row_follows_the_units():
    from fresing_render.blender import ui_screens
    assert ui_screens.size_text(0.302, 0.17, U.Choice(U.METRIC)) == "302 × 170 mm"
    imp = U.Choice(U.IMPERIAL)
    assert ui_screens.size_text(0.302, 0.17, imp) == "11.9 × 6.7 in"


def test_units_for_outputs_pushes_an_undo_step(monkeypatch):
    from fresing_render.blender import units_choice as UC
    steps = []
    monkeypatch.setattr(UC, "_undo_step", steps.append)
    UC._output_set(None, 0)                    # "As my units"
    assert steps == ["Units for outputs"]


def test_the_crane_dialogs_lists_read_back_exactly():
    """Review 0668 A 4 / A 5: a list in feet + inches had the last piece's inches as its "word" ("118′ 1 5/16″ 3 3/8″",
    36.085 m read back); a value given back unchanged in ft moved (34.0 m → "111.5 ft" → 33.985 m)."""
    from fresing_render.blender import ui_lifting_make as M
    from fresing_render.lifting_model import params as P
    f = next(x for fs in P.FIELDS.values() for x in fs if x.is_list and x.unit == "m")
    ft_in = U.Choice(U.IMPERIAL)
    text = M.field_text(f, (24.0, 30.5, 36.0), ft_in)
    assert "″ " not in text and text.count("′") == 3, text
    back = [float(v) for v in M.field_read(f, text, ft_in, old=(24.0, 30.5, 36.0)).replace(";", ",").split(",")]
    assert back == [24.0, 30.5, 36.0]
    back = [float(v) for v in M.field_read(f, text, ft_in).replace(";", ",").split(",")]
    assert all(abs(a - b) < 0.002 for a, b in zip(back, (24.0, 30.5, 36.0))), back
    feet = U.Choice(U.Preset("Imperial", "builtin", dict(U.IMPERIAL_UNITS, distance="ft")))
    g = next(x for fs in P.FIELDS.values() for x in fs if not x.is_list and x.unit == "m")
    assert M.field_read(g, M.field_text(g, 34.0, feet), feet, old=34.0) == 34.0
