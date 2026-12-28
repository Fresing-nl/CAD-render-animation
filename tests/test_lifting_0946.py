"""Task 0946 – the library must keep the warnings and settings of the charts the plan uses."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import lifting, ui_lifting  # noqa: E402
from fresing_render.core import lifting_frame as frame, lifting_library as library  # noqa: E402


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
