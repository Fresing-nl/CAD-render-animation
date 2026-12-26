"""Task 0557: the text size is kept in the app's own file and put back at the start; the first-start window fits."""
import json

import pytest




@pytest.fixture
def store(tmp_path, monkeypatch):
    f = tmp_path / "fresing_text_size.json"
    monkeypatch.setenv("FRESING_TEXT_SIZE_STORE", str(f))
    from fresing_render.blender import view_start as vs
    yield vs, f
    vs.set_text_size(1.0, save=False)
    vs._RUN["applied"] = False


def test_size_is_written_and_comes_back_after_a_restart(store):
    vs, f = store
    assert vs.kept() is None
    assert vs.set_text_size(1.5)
    assert json.loads(f.read_text())["scale"] == 1.5
    vs.set_text_size(1.0, save=False)           # "restart": Blender gives its default back
    vs._RUN["applied"] = False
    assert vs.apply_kept() is True
    assert abs(vs.ui_scale() - 1.5) < 1e-4
    assert vs.apply_kept() is False             # once per session


@pytest.mark.parametrize("text", ["", "{", "[]", '{"scale": "big"}', '{"scale": 9}', '{"scale": true}'])
def test_a_broken_file_is_ignored(store, text):
    vs, f = store
    f.write_text(text)
    assert vs.kept() is None


def test_first_start_window_never_smaller_than_its_content(store):
    from fresing_render.blender import first_setup as fs
    w, h = fs.fit_size((200, 100))
    assert (w, h) == fs.SIZE            # no screen to measure here: never smaller than the content
    assert fs.fit_size(None) == fs.SIZE
