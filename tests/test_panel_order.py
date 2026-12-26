"""Task 0448 (0455 row 22): Full access after a second import showed the side panel's sections 5–8 above 1–4.

Cause (reproduced in the real app): Blender puts a panel drawn for the first time in a region BELOW every panel it has
there already, and keeps that place – a project that started in Sales (sections 3–7 only) got 1, 2 and 8 at the bottom
once Full access showed them. ``panels.fix_order`` hands Blender's sort numbers out again in the app's order after a
draw (``_after_draw``). Here: on stand-ins laid out like Blender 5.2's ``Panel`` (name at 32, ofsy at 108, sortorder
at 140); the real app: ``tools/ui_test_workspaces2.py``.
"""

import ctypes

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import panels  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


def fake_panel(name: str, sortorder: int, ofsy: int):
    buf = ctypes.create_string_buffer(200)
    ctypes.memmove(ctypes.addressof(buf) + panels.P_NAME, name.encode(), len(name))
    ctypes.c_int.from_address(ctypes.addressof(buf) + panels.P_SORT).value = sortorder
    ctypes.c_int.from_address(ctypes.addressof(buf) + panels.P_OFSY).value = ofsy
    return buf


def sort_of(buf) -> int:
    return ctypes.c_int.from_address(ctypes.addressof(buf) + panels.P_SORT).value


def test_sections_drawn_late_are_put_back_in_their_order():
    secs = list(panels.SECTIONS)
    assert all(s in panels.ORDER for s in secs), "every section is known in the registration order"
    # Blender's numbers after Sales -> Full access: 3..7 first (2..6), then 8, 1, 2 at the bottom (7, 8, 9)
    numbers = {secs[2]: 2, secs[3]: 3, secs[4]: 4, secs[5]: 5, secs[6]: 6, secs[7]: 7, secs[0]: 8, secs[1]: 9}
    bufs = {n: fake_panel(n, v, -50 * v) for n, v in numbers.items()}
    drawn = {n: ctypes.addressof(b) for n, b in bufs.items()}
    assert panels.shown_order(drawn) == [secs[i] for i in (2, 3, 4, 5, 6, 7, 0, 1)], "the fault, as Blender shows it"
    was = panels.ORDERED[0]
    assert panels.fix_order(drawn)
    assert [sort_of(bufs[n]) for n in secs] == list(range(2, 10)), "1 … 8, with Blender's own numbers"
    assert panels.ORDERED[0] == was + 1
    assert not panels.fix_order(drawn), "in order: nothing to do"
    assert panels._last_top(drawn) == secs[7]


def test_a_panel_that_is_not_what_it_seems_is_left_alone():
    secs = list(panels.SECTIONS)
    a, b = fake_panel(secs[1], 1, 0), fake_panel("SOMETHING_ELSE", 0, 0)
    drawn = {secs[1]: ctypes.addressof(a), secs[0]: ctypes.addressof(b)}
    assert not panels.fix_order(drawn) and sort_of(a) == 1 and sort_of(b) == 0
    assert panels.shown_order(drawn) == []


def test_sub_panels_are_put_right_among_their_siblings_only():
    kids = [n for n in panels.ORDER if panels.PARENT.get(n) == panels.SECTIONS[2]][:3]
    assert len(kids) == 3
    bufs = [fake_panel(kids[0], 5, 0), fake_panel(kids[1], 4, 0), fake_panel(kids[2], 6, 0)]
    top = fake_panel(panels.SECTIONS[0], 0, 0)
    drawn = {n: ctypes.addressof(b) for n, b in zip(kids, bufs)}
    drawn[panels.SECTIONS[0]] = ctypes.addressof(top)
    assert panels.fix_order(drawn)
    assert [sort_of(b) for b in bufs] == [4, 5, 6] and sort_of(top) == 0


class _Count:
    """A layout that counts what is put straight into it (rows, boxes, labels …); what goes inside those is not
    counted. ``layout.panel`` gives a folded fold (body None), as in a new project."""

    def __init__(self, top=None):
        object.__setattr__(self, "n", [])
        object.__setattr__(self, "top", top)

    def _child(self, kind):
        if self.top is None:
            self.n.append(kind)
        return _Count(top=self)

    def __getattr__(self, name):
        if name == "panel":
            return lambda *a, **k: (_Count(top=self), None)
        return lambda *a, **k: self._child(name)

    def __setattr__(self, k, v):
        pass


def test_the_rule_set_rows_do_not_grow_when_a_material_changes_the_rule_set(monkeypatch):
    """Task 0448 (0441 row 17): a material choice made the project differ from its rule set, and a box of 3–4 lines
    appeared above the groups – the side panel jumped under the mouse (reproduced in the real app: ~70 px). The state
    is now one row that is always there."""
    from fresing_render.blender import rule_sets, ui
    bpy.ops.wm.read_factory_settings(use_empty=False)
    counts = {}
    for name, diff in (("same", {}), ("changed", {"looks": ["Covers"]})):
        monkeypatch.setattr(rule_sets, "differences", lambda s, d=diff: d)
        monkeypatch.setattr(rule_sets, "folder", lambda: ("/x", False, ""))
        monkeypatch.setattr(rule_sets, "library_differs", lambda s: False)
        lay = _Count()
        ui.draw_rule_set(lay, bpy.context)
        counts[name] = list(lay.n)
    assert len(counts["same"]) == len(counts["changed"]), counts
