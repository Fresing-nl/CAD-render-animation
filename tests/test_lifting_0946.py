"""Task 0946 – the library must keep the warnings and settings of the charts the plan uses."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import lifting, ops_lifting_make as make, ui_lifting  # noqa: E402
from fresing_render.core import lifting as calc, lifting_frame as frame, lifting_library as library  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def sample(tmp_path):
    item = library.read_item(str(Path(library.BUILTIN_DIR).parent / "deck_cranes" / "TEST A-FRAME"))
    item.data["sample"] = True
    return library.copy_item(item, str(tmp_path), "My frame")


def test_frame_uses_load_per_tilt_in_the_library(sample, monkeypatch):
    monkeypatch.setattr(lifting, "library", lambda: [sample])
    monkeypatch.setattr(lifting, "user_folder", lambda: sample.folder)
    layout = MagicMock()
    layout.row.return_value = layout.column.return_value = layout
    ui_lifting._draw_library(layout, bpy.context, SimpleNamespace(pick=sample.path))
    ops = [call.args[0] for call in layout.operator.call_args_list]
    assert "fresing.lifting_chart_template" not in ops and "fresing.lifting_chart_csv" not in ops
    assert "Load per tilt" in str(layout.label.call_args_list)


@pytest.mark.parametrize("op", ["lifting_chart_template", "lifting_chart_csv"])
def test_radius_buttons_refuse_an_a_frame_even_when_called_directly(sample, tmp_path, op):
    path = tmp_path / "radius.csv"
    if op == "lifting_chart_csv":
        example = library.chart_template()
        path.write_text(example.replace(";\r\n", ";1\r\n"), encoding="utf-8")
    result = getattr(bpy.ops.fresing, op)(item=sample.path, filepath=str(path))
    again = library.read_item(sample.path)
    assert frame.rated(frame.tables_of(again.data), 0).capacity == 20000
    assert again.sample
    assert result == {"CANCELLED"}
    if op == "lifting_chart_template":
        assert not path.exists()


def test_only_the_rating_in_use_can_clear_the_frame_sample_mark(sample):
    data = sample.data
    entry = library.chart_csv("3;1\n4;1\n")
    data["charts"] = entry.dicts()
    data["wll"] = 1
    data["tilt_charts"][0]["comment"] = "unchanged loads"
    with pytest.raises(library.LibraryError, match="still the sample"):
        library.clear_sample(data)
    with pytest.raises(library.LibraryError, match="Load per tilt"):
        library.set_charts(data, entry)
    data["tilt_charts"][0]["still"][1] = 19
    library.clear_sample(data)
    assert not sample.sample


def _crane(tmp_path, *charts):
    data = library.new_item("mobile_crane", "Test", "My crane", charts=list(charts))
    return library.write_item(data, str(tmp_path)).path


BOOM = {"config": {"boom": 10.8}, "radius": [3, 4], "capacity": [10, 9],
        "includes_hook_block": True, "wind_max": 9.8}
LONG = {"config": {"boom": 20}, "radius": [3, 4], "capacity": [8, 7], "wind_max": 7.5}


def test_csv_round_trip_keeps_the_hook_block_and_wind(tmp_path):
    path = _crane(tmp_path, BOOM)
    csv = tmp_path / "chart.csv"
    text = library.chart_template(library.charts_of(library.read_item(path)))
    csv.write_text(text.replace("3;\r\n4;\r\n", "3;10\r\n4;9\r\n"), encoding="utf-8")
    assert bpy.ops.fresing.lifting_chart_csv(item=path, filepath=str(csv)) == {"FINISHED"}
    chart, = library.charts_of(library.read_item(path))
    assert chart.capacity == [10000, 9000]
    assert calc.crane_use(8500, 3, chart, hook_block=450).use == pytest.approx(0.85)
    assert chart.includes_hook_block and chart.wind_max == 9.8


@pytest.mark.parametrize("old", [(), (LONG,), (LONG, BOOM)])
def test_csv_waits_for_settings_before_writing(tmp_path, old):
    path = _crane(tmp_path, *old)
    before = Path(path).read_bytes()
    csv = tmp_path / "chart.csv"
    csv.write_text("boom 10.8 m\n3;10\n4;9\nboom 20 m\n3;8\n4;7\n", encoding="utf-8")
    with pytest.raises(library.LibraryError, match="hook block"):
        make.enter_chart(path, str(csv))
    assert Path(path).read_bytes() == before


def test_csv_settings_follow_the_configuration_in_si_even_when_reordered():
    data = library.new_item("mobile_crane", "Test", "Metric", length_unit="mm", charts=[
        dict(LONG, config={"boom": 20000}, radius=[3000, 4000]),
        dict(BOOM, config={"boom": 10800}, radius=[3000, 4000])])
    entry = library.chart_csv("boom 10.8 m\n3;9\n4;8\nboom 20 m\n3;7\n4;6\n")
    library.set_charts(data, entry)
    a, b = library.charts_of(data)
    assert a.includes_hook_block and a.wind_max == 9.8 and a.capacity == [9000, 8000]
    assert not b.includes_hook_block and b.wind_max == 7.5 and b.capacity == [7000, 6000]


def test_chart_question_keeps_matching_settings_and_asks_for_new_ones(tmp_path):
    path = _crane(tmp_path, LONG)
    before = Path(path).read_bytes()
    csv = tmp_path / "chart.csv"
    contents = "boom 10.8 m\n3;10\n4;9\nboom 20 m\n3;8\n4;7\n"
    csv.write_text(contents, encoding="utf-8")
    assert bpy.ops.fresing.lifting_chart_csv(item=path, filepath=str(csv)) == {"CANCELLED"}

    props = bpy.context.window_manager.operator_properties_last("fresing.lifting_chart_settings")
    props.rows.clear()
    context = SimpleNamespace(window_manager=MagicMock())
    context.window_manager.invoke_props_dialog.return_value = {"RUNNING_MODAL"}
    op = SimpleNamespace(item=path, filepath=str(csv), rows=props.rows, report=MagicMock(),
                         layout=MagicMock(), index=0)
    popup = make.FRESING_OT_lifting_chart_settings
    assert popup.invoke(op, context, None) == {"RUNNING_MODAL"}
    popup.draw(op, context)
    assert Path(path).read_bytes() == before
    a, b = op.rows
    assert not a.matched and b.matched and b.wind == 7.5 and not b.hook
    a.hook, a.wind = True, 9.8
    csv.write_text(contents.replace("3;10", "3;11"), encoding="utf-8")
    assert popup.execute(op, context) == {"CANCELLED"}
    assert Path(path).read_bytes() == before
    csv.write_text(contents, encoding="utf-8")
    assert popup.execute(op, context) == {"FINISHED"}
    new, kept = library.charts_of(library.read_item(path))
    assert new.includes_hook_block and new.wind_max == 9.8 and new.capacity == [10000, 9000]
    assert not kept.includes_hook_block and kept.wind_max == 7.5 and kept.capacity == [8000, 7000]
