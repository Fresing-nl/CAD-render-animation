"""Task 0852f: small stops at the start – the workspace question fits the search window, a lesson says "Not yet:"
once, and the lesson's mark leaves a + a +."""

from types import SimpleNamespace

import pytest

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module", autouse=True)
def addon():
    import fresing_render
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_the_workspace_question_fits_the_search_window(monkeypatch):
    from fresing_render.blender import search_window as SW
    asked = {}

    class Op:
        how, fid, switch, lesson = "GO", "animation.clash", False, ""
        _ask = SW.FRESING_OT_search_do._ask

        def execute(self, context):
            return {"FINISHED"}

    wm = SimpleNamespace(invoke_props_dialog=lambda op, **kw: asked.update(kw) or {"RUNNING_MODAL"})
    ctx = SimpleNamespace(window_manager=wm, scene=None)
    monkeypatch.setattr(SW, "shown", lambda c, f: False)
    monkeypatch.setattr(SW, "locked", lambda c: False)
    monkeypatch.setattr(SW, "workspace_of", lambda c: "Essentials")
    monkeypatch.setitem(SW.F.FUNCTIONS, "animation.clash", SimpleNamespace(title="Clash check " * 8))
    op = Op()
    assert SW.FRESING_OT_search_do.invoke(op, ctx, None) == {"RUNNING_MODAL"}
    assert op.switch and asked["width"] < SW.WIDTH and asked["title"].startswith("Switch to the workspace")
    lines = []
    layout = SimpleNamespace(column=lambda **kw: SimpleNamespace(label=lambda text: lines.append(text)))
    SW.FRESING_OT_search_do.draw(SimpleNamespace(layout=layout, ask=op.ask), ctx)
    assert len(lines) > 1 and max(map(len, lines)) <= SW.ASK_LETTERS
    assert " ".join(lines) == op.ask and "Essentials" in op.ask


def test_a_lesson_says_not_yet_once():
    from fresing_render.blender import lesson
    st = SimpleNamespace(why=lambda sc: "Not yet: no stop is named Up – type Up.")
    why = lesson.why_of(st, None)
    assert why == "no stop is named Up – type Up."
    step = SimpleNamespace(title="Stop", say="Add a stop.", more="", read=False)
    card = " ".join(t for t, _k in lesson.card_lines(step, False, "wait", "BUILD", 1, 3, why=why))
    assert card.count("Not yet:") == 1
    assert lesson.why_of(SimpleNamespace(why=lambda sc: None), None) == ""


@pytest.mark.parametrize("kwargs, plus", [({"text": "", "icon": "ADD"}, True), ({"icon": "ADD"}, True),
                                          ({"text": "Add selected", "icon": "ADD"}, False),
                                          ({"text": "", "icon": "PLAY"}, False)])
def test_the_mark_on_a_plus_button_stays_a_plus(monkeypatch, kwargs, plus):
    from fresing_render.blender import highlight as H
    monkeypatch.setitem(H._S, "icons", {"button": SimpleNamespace(icon_id=7)})
    monkeypatch.setitem(H._S, "plus", False)
    monkeypatch.setitem(H._S, "marked", False)
    proxy = next(v for v in vars(H).values() if isinstance(v, type) and "_marked" in vars(v))
    assert proxy._marked(kwargs)["icon_value"] == 7 and H._S["plus"] is plus
    drawn = []
    monkeypatch.setattr(H, "_rect", lambda *a: drawn.append("bar"))
    monkeypatch.setattr(H, "_tris2d", lambda *a: drawn.append("arrow"))
    H._sign((0, 0, 9, 9), (1.0, 0.0, 0.0))
    assert drawn == (["bar", "bar"] if plus else ["arrow"])
