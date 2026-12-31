"""1018j–n. Context reaches both kinds of pieces without fragmenting unrelated caches."""
import pytest

from fresing_render.core import building_pieces as P


@pytest.mark.parametrize("single", [True, False])
def test_shared_close_context(monkeypatch, single):
    monkeypatch.setattr(P, "_kept", {})
    name = "kind/context"
    def get(level, number):
        kw = dict(level=level, number=number, care="old", frame="steel")
        return P.single(name, **kw) if single else P.opening("context", 1, 1, words={}, **kw)
    def draw(op):
        if op.close:
            assert (op.care, op.frame) == ("old", "steel")
            op.shared.box(0, 1, 0, 1, 0, 1+op.number, ("dark", ""))
    monkeypatch.setitem(P.pieces(), name, draw)
    assert [get(P.CLOSE, i)[1].shared.V[:, 2].max() for i in range(24)] == list(range(1, 13))*2
    for level in (P.BLOCK, P.LIGHT, P.FULL):
        assert get(level, 0) is get(level, 11)
    P._kept.clear()
    monkeypatch.setitem(P.pieces(), name, lambda op: op.shared.box(0, 1, 0, 1, 0, 1+op.close, ("dark", "")))
    assert get(P.CLOSE, 0) is get(P.CLOSE, 11)
