"""Task 0821: areas are split and closed in one place (``blender/areas.py``), never while a panel in them may slide, and
the pages of the app's windows follow a resize (``blender/page_fit.py``). The rules on a made-up window; Blender itself:
``tools/ui_test_window_areas.py`` (real app)."""

from __future__ import annotations

import contextlib
import os
import re

import pytest

pytest.importorskip("bpy")
from fresing_render.blender import areas, page_fit  # noqa: E402

BLENDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "blender")


def test_no_other_file_splits_or_closes_an_area():
    """A new window that calls Blender's own operators brings the crash back."""
    call = re.compile(r"\bscreen\.area_(split|close|join)\b")
    found = []
    for name in sorted(os.listdir(BLENDER)):
        if name.endswith(".py") and name != "areas.py":
            with open(os.path.join(BLENDER, name), encoding="utf-8") as fh:
                for n, line in enumerate(fh, 1):
                    code = re.sub(r"``.*?``", "", line.split("#")[0])
                    if call.search(code):
                        found.append(f"{name}:{n}")
    assert not found, f"use areas.split / split_off / close (CLAUDE.md 8, task 0821): {found}"


def test_side_regions_and_headers_are_switched_in_one_place():
    """A timer sometimes runs without a window in the context, and Blender stops when a region is switched then."""
    direct = re.compile(r"\.show_region_\w+ *=[^=]")
    loop = re.compile(r"setattr\((sp|space|area\.spaces\.active), *name")
    found = []
    for name in sorted(os.listdir(BLENDER)):
        if name.endswith(".py") and name != "areas.py":
            with open(os.path.join(BLENDER, name), encoding="utf-8") as fh:
                text = fh.read()
            found += [f"{name}:{text[:m.start()].count(chr(10)) + 1}" for m in direct.finditer(text)]
            for m in loop.finditer(text):                            # … or by name, from a list above
                head = text[:m.start()]
                if "show_region_" in head[head.rfind("for name"):]:
                    found.append(f"{name}:{head.count(chr(10)) + 1}")
    assert not found, f"use areas.set_regions (CLAUDE.md 8, task 0821): {found}"


# ---------------------------------------------------------------------------
# a made-up window
# ---------------------------------------------------------------------------

class Space:
    def __init__(self):
        self.show_region_ui = self.show_region_toolbar = self.show_gizmo = True
        self.read_only = ()

    def is_property_readonly(self, name):
        return name in self.read_only


class Area:
    n = 0

    def __init__(self, name, x=0, y=0, width=1000, height=800, kind="VIEW_3D"):
        Area.n += 1
        self.key, self.name, self.type = Area.n, name, kind
        self.x, self.y, self.width, self.height = x, y, width, height
        self.regions = []
        self.spaces = type("Spaces", (), {})()
        self.spaces.active = Space()

    def as_pointer(self):
        return self.key


class Win:
    def __init__(self, *found):
        self.screen = type("Screen", (dict,), {"__eq__": object.__eq__, "__ne__": object.__ne__,
                                           "__hash__": object.__hash__})()
        # (a Blender ID keeps custom properties like a dict)
        self.screen.areas = list(found)
        Area.n += 1
        self.screen.session_uid = Area.n


class Bpy:
    """What ``areas`` uses of bpy: the windows, an override, split and close (Blender's rule: the smaller half is the
    new area), the timers."""

    def __init__(self, *wins, handlers=()):
        me = self
        self.closed, self.timers, self._at = [], [], None

        class Ctx:
            window = None
            window_manager = type("WM", (), {"windows": list(wins)})()

            @staticmethod
            @contextlib.contextmanager
            def temp_override(window=None, area=None, region=None):
                me._at = (window.screen, area)
                yield

        def area_split(direction, factor):
            screen, a = me._at
            side, size = ("x", "width") if direction == "VERTICAL" else ("y", "height")
            low = int(getattr(a, size) * factor)
            new = Area(a.name + "+", a.x, a.y, a.width, a.height, a.type)
            if factor > 0.5:                                        # new = right / top
                setattr(new, side, getattr(a, side) + low)
                setattr(new, size, getattr(a, size) - low)
                setattr(a, size, low)
            else:                                                   # new = left / bottom
                setattr(new, size, low)
                setattr(a, side, getattr(a, side) + low)
                setattr(a, size, getattr(a, size) - low)
            screen.areas.append(new)
            return {"FINISHED"}

        def area_close():
            screen, a = me._at
            screen.areas.remove(a)
            me.closed.append(a.name)
            return {"FINISHED"}

        self.context = Ctx()
        self.data = type("Data", (), {"screens": [w.screen for w in wins]})()
        self.ops = type("Ops", (), {"screen": type("S", (), {"area_split": staticmethod(area_split),
                                                             "area_close": staticmethod(area_close)})()})()
        self.app = type("App", (), {"timers": type("T", (), {
            "register": staticmethod(lambda f, first_interval=0, persistent=False: me.timers.append(f))})()})()


@pytest.fixture
def clock(monkeypatch):
    t = type("Clock", (), {"now": 100.0})()
    monkeypatch.setattr(areas.time, "monotonic", lambda: t.now)
    areas.forget()
    yield t
    areas.forget()


def _use(monkeypatch, *wins):
    fake = Bpy(*wins)
    monkeypatch.setattr(areas, "bpy", fake)
    return fake


def test_a_small_piece_is_new_has_no_panels_and_closes_at_once(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    piece, rest = areas.split_off(win, view, "VERTICAL", 300)
    assert rest is view and piece.x == 0 and piece.width == 300
    assert not any(getattr(piece.spaces.active, n) for n in ("show_region_ui", "show_region_toolbar", "show_gizmo"))
    assert view.spaces.active.show_region_ui, "the user's own view keeps its panels"
    assert areas.close(win, piece) and fake.closed == ["view+"]


def test_a_big_piece_is_the_users_view_and_rests_first(monkeypatch, clock):
    """More than half of the view: Blender makes the REST the new area, and the piece still has the view's slides."""
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    piece, rest = areas.split_off(win, view, "VERTICAL", 800)
    assert piece is view and rest.x == 800 and rest.spaces.active.show_region_ui
    assert not view.spaces.active.show_region_ui
    assert not areas.close(win, view) and view.type == "VIEW_3D" and areas.waits(view)
    clock.now += areas.SLIDE_S
    assert not areas.close(win, view), "a tooltip's timer may still point at it"
    clock.now += areas.REST_S
    assert not areas.close(win, view), "one round of Blender's loop more"
    assert areas.close(win, view) and fake.closed == ["view"]


def test_the_top_piece_and_a_piece_halved_again(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    _use(monkeypatch, win)
    piece, _rest = areas.split_off(win, view, "VERTICAL", 300)
    top, low = areas.split_off(win, piece, "HORIZONTAL", 500)
    assert top.y == 300 and top.height == 500 and low.y == 0
    assert areas.close(win, top) and areas.close(win, low), "neither half was ever drawn with panels"


def test_a_properties_editor_is_blanked_first(monkeypatch, clock):
    """Blender's editors hidden while a panel in them slides."""
    view, prop = Area("view"), Area("prop", kind="PROPERTIES")
    win = Win(view, prop)
    fake = _use(monkeypatch, win)
    areas._DREW[prop.as_pointer()] = clock.now - 0.1
    assert not areas.close(win, prop) and prop.type == areas.BLANK and not fake.closed
    assert areas.BLANK_MARK in win.screen
    clock.now += areas.REST_EDITOR_S + 0.01
    assert not areas.close(win, prop)
    assert areas.close(win, prop) and fake.closed == ["prop"] and areas.BLANK_MARK not in win.screen
    quiet = Area("prop 2", kind="PROPERTIES")
    win.screen.areas.append(quiet)
    areas._DREW[quiet.as_pointer()] = clock.now - 5
    assert areas.close(win, quiet), "not drawn for a while: at once"


def test_another_project_opened_while_an_editor_rests(monkeypatch, clock):
    """The empty area came along with the screen and nobody closed it any more: 320 px of nothing beside the view."""
    from fresing_render.blender import editors
    view, prop = Area("view", width=1000), Area("prop", x=1002, width=300, kind="PROPERTIES")
    win = Win(view, prop)
    fake = _use(monkeypatch, win)
    areas._DREW[prop.as_pointer()] = clock.now
    assert not areas.close(win, prop) and not fake.closed
    areas.forget()                                                   # load_pre
    assert editors.column(win) == [prop], "it is still the column: the next look closes it"
    assert areas.close(win, prop) and fake.closed == ["prop"]
    win.screen.areas.append(Area("own", x=1002, width=300, kind="INFO"))
    assert editors.column(win) == [], "the user's own Info editor stays"


def test_an_unknown_area_is_never_closed_at_once(monkeypatch, clock):
    view, other = Area("view"), Area("other")
    win = Win(view, other)
    fake = _use(monkeypatch, win)
    assert not areas.close(win, other) and other.type == areas.BLANK and not fake.closed


def test_close_all_goes_on_from_a_timer_and_says_when_done(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    areas.split_off(win, view, "VERTICAL", 800)
    done = []
    assert not areas.close_all(win, [view], done=lambda: done.append(1))
    assert areas.busy() and len(fake.timers) == 1 and not done
    later = fake.timers[0]
    assert later() == 0.05
    clock.now += areas.REST_S + 0.01
    assert later() == 0.05 and later() is None
    assert done == [1] and not areas.busy() and fake.closed == ["view"]


def test_a_view_shown_full_screen_meanwhile(monkeypatch, clock):
    """Ctrl+Space while the piece rests: the pieces are not on the screen shown – and were forgotten, for good."""
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    areas.split_off(win, view, "VERTICAL", 800)
    done, own = [], win.screen
    assert not areas.close_all(win, [view], done=lambda: done.append(1))
    win.screen = Win(Area("full")).screen
    later = fake.timers[0]
    clock.now += 60
    for _ in range(200):
        assert later() == areas.AWAY_S
    assert not areas.busy() and not done, "other windows can open meanwhile"
    win.screen = own
    assert later() == 0.05 and later() is None and done == [1] and fake.closed == ["view"]


def test_the_screen_of_the_pieces_is_gone(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    areas.split_off(win, view, "VERTICAL", 800)
    areas.close_all(win, [view])
    win.screen = Win(Area("other")).screen
    fake.data.screens = [win.screen]
    areas.forget()
    assert fake.timers[0]() is None and not fake.closed


def test_a_region_is_switched_with_its_own_window_named(monkeypatch, clock):
    one, two = Area("one"), Area("two")
    a, b = Win(one), Win(two)
    fake = _use(monkeypatch, a, b)
    areas.set_regions(two, show_region_ui=False, show_region_toolbar=True)
    assert fake._at == (b.screen, two) and not two.spaces.active.show_region_ui
    areas.set_regions(Area("on another workspace"), show_region_ui=False)
    assert fake._at == (a.screen, None), "some window, never none"


def test_a_project_opened_without_its_layout_meanwhile(monkeypatch, clock):
    """The windows stay, and the piece in them: it is closed all the same."""
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    areas.split_off(win, view, "VERTICAL", 800)
    areas.close_all(win, [view])
    win.screen.session_uid += 1000                                  # Blender gives the same screen a new one
    areas.forget()
    assert areas.busy()
    clock.now += 60
    assert fake.timers[0]() == 0.05 and fake.timers[0]() is None and fake.closed == ["view"]


def test_a_second_window_waits_as_soon_as_the_view_is_back(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    fake = _use(monkeypatch, win)
    areas.split_off(win, view, "VERTICAL", 800)
    areas.close_all(win, [view])
    own, win.screen = win.screen, Win(Area("full")).screen
    fake.timers[0]()
    assert not areas.busy()
    win.screen = own
    assert areas.busy(), "at once, not at the timer's next look"


def test_a_region_that_cannot_be_switched_is_left_alone(monkeypatch, clock):
    view = Area("view")
    view.spaces.active.show_region_asset_shelf = True
    view.spaces.active.read_only = ("show_region_asset_shelf",)
    win = Win(view)
    _use(monkeypatch, win)
    piece, _rest = areas.split_off(win, view, "VERTICAL", 800)
    assert not piece.spaces.active.show_region_ui and piece.spaces.active.show_region_asset_shelf


def test_a_new_area_at_an_old_address_starts_clean(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    _use(monkeypatch, win)
    areas._PIECES[Area.n + 1] = {"since": areas.NEVER, "was": {}}
    new = areas.split(win, view, "VERTICAL", 0.3)
    assert new.as_pointer() not in areas._PIECES


def test_a_window_that_did_not_open_gives_the_view_its_panels_back(monkeypatch, clock):
    view = Area("view")
    win = Win(view)
    _use(monkeypatch, win)
    piece, rest = areas.split_off(win, view, "VERTICAL", 800)
    win.screen.areas.remove(rest)                                    # the other half closed instead
    areas.give_back(win)
    assert piece.spaces.active.show_region_ui and piece.spaces.active.show_gizmo


# ---------------------------------------------------------------------------
# the pages follow a resize
# ---------------------------------------------------------------------------

def _paged(width, tools):
    a = Area("page", width=width)
    a.regions = [type("R", (), {"type": "TOOLS", "width": tools})()]
    return a


@pytest.mark.parametrize("width, tools, off", [(600, 596, False), (600, 591, False), (600, 400, True),
                                               (600, 600, True),              # squeezed to the edge: drawn empty
                                               (1500, 596, True)])
def test_a_page_that_does_not_fill_its_window_is_seen(width, tools, off):
    a = _paged(width, tools)
    assert page_fit._off(a, a.width - 4) is off


def test_a_page_is_fitted_once_the_size_stands_still(monkeypatch):
    page_fit.forget()
    win = type("W", (), {"width": 900, "height": 700, "modal_operators": [], "screen": object(),
                         "as_pointer": lambda self: 7})()
    fake = type("B", (), {"context": type("C", (), {"window_manager": type("WM", (), {"windows": [win]})()})()})()
    monkeypatch.setattr(page_fit, "bpy", fake)
    monkeypatch.setattr(page_fit, "marked", lambda s: True)
    fits = []
    monkeypatch.setattr(page_fit, "fit", lambda w: fits.append((w.width, w.height)) or len(fits) > 1)
    page_fit._STATE[7] = {"size": (800, 700), "tries": 0, "on": True}
    assert page_fit._look(7) == page_fit.WAIT and not fits, "the border is still being dragged"
    assert page_fit._look(7) == page_fit.WAIT and fits == [(900, 700)]
    assert page_fit._look(7) is None and not page_fit._STATE[7]["on"]


def test_a_width_blender_refuses_never_becomes_a_loop(monkeypatch):
    page_fit.forget()
    win = type("W", (), {"width": 900, "height": 700, "modal_operators": [], "screen": object(),
                         "as_pointer": lambda self: 7})()
    fake = type("B", (), {"context": type("C", (), {"window_manager": type("WM", (), {"windows": [win]})()})()})()
    monkeypatch.setattr(page_fit, "bpy", fake)
    monkeypatch.setattr(page_fit, "marked", lambda s: True)
    monkeypatch.setattr(page_fit, "fit", lambda w: False)
    page_fit._STATE[7] = {"size": (900, 700), "tries": 0, "on": True}
    n = 0
    while page_fit._look(7) is not None:
        n += 1
        assert n < 50
    assert n == page_fit.TRIES - 1
