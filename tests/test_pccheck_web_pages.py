"""Task 0430 (0414 point 22a, 0062's follow-up): the web 3D PC-check lines judge the page strictly – a browser that gives
no answer, a page without WebGL, with an error or still loading fails the line with a plain reason instead of passing
"not counted"."""

import pytest

pytest.importorskip("bpy")

from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.pccheck import checks  # noqa: E402


def _answer(monkeypatch, got=None, exc=None):
    def read(path, browser, query, seconds=90.0):
        if exc:
            raise RuntimeError(exc)
        return dict(got)
    monkeypatch.setattr(env, "read_page", read)


@pytest.mark.parametrize("got, exc, words", [
    (None, "the browser did not finish in 90 s", "gave no answer: the browser did not finish"),
    ({"state": "error: WebGL context could not be created"}, None, "has no WebGL"),
    ({"state": "error: the model could not be read"}, None, "the page reports an error"),
    ({"state": "loading"}, None, "still loading"),
])
def test_a_page_that_gives_nothing_fails(monkeypatch, got, exc, words):
    _answer(monkeypatch, got, exc)
    with pytest.raises(RuntimeError, match=words):
        checks._web_page("page.html", "/x/msedge.exe", "auto=0")


def test_a_ready_page_is_handed_back(monkeypatch):
    _answer(monkeypatch, {"state": "ready BALANCED frames 3", "tries": 1})
    assert checks._web_page("page.html", "/x/chrome", "auto=0")["state"].startswith("ready")


def test_no_line_passes_a_page_as_not_counted():
    import inspect
    text = inspect.getsource(checks)
    assert "; not counted" not in text and ": not counted" not in text
    assert "for _try in range(2)" not in text                # the player is opened once (read_page retries itself)
