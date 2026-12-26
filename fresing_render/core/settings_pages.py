"""The Fresing Settings window's pages and sections, without Blender (task 0585f – study 0585 row I).

A **page** is one tab of the window (key, title, icon, ``order``); its body is the **sections** feature modules
declare, drawn in their ``order`` with the page's gap between them. A feature adds its rows to a page with one line
in its own module –

    SETTINGS_SECTIONS = (Section("general", "import", 40, draw_settings),)

– found by name (``blender/ui_settings.py`` asks ``registry.declaring`` for every module of ``blender/`` whose text has
a line ``SETTINGS_SECTIONS =``), so no task edits ``ui_settings.py`` or another feature's file to add a row. The draw
function is ``draw(layout, context, prefs)`` (``prefs`` None on a page with ``needs_prefs=False``). Orders are
numbers in steps of 10, a new section takes a free number between its neighbours; a new page is a ``Page`` in a
module's ``SETTINGS_PAGES``.

``problems`` is the check the tests (and the window, once at its first draw) run: a section on a page nobody declares,
two sections with one key or one order on a page, two pages with one key or order.
"""

from __future__ import annotations

from typing import Callable, NamedTuple


class Page(NamedTuple):
    key: str                   # kept in the settings file (``settings_tab``): never rename one
    title: str
    icon: str
    order: int
    gap: str = "separator"     # between sections: "separator" (layout.separator()) or "line" (ui.gap(line=True))
    needs_prefs: bool = True   # no preferences (extension off): the page shows one line instead of its sections


class Section(NamedTuple):
    page: str
    key: str
    order: int
    draw: Callable             # draw(layout, context, prefs) – prefs is None on a page with needs_prefs=False
    gap: str | None = None     # before this section: None = the page's gap, "" = none, "separator" / "line"


def ordered(items) -> list:
    return sorted(items, key=lambda x: (x.order, x.key))


def problems(pages, sections) -> list:
    """Plain sentences, empty when all is well."""
    out = []
    keys = {}
    orders = {}
    for p in pages:
        if p.key in keys:
            out.append(f"Two Settings pages have the key {p.key!r}")
        keys[p.key] = p
        if p.order in orders:
            out.append(f"Settings pages {orders[p.order].key!r} and {p.key!r} have the same order {p.order}")
        orders[p.order] = p
        if p.gap not in ("separator", "line"):
            out.append(f"Settings page {p.key!r}: gap {p.gap!r} is not 'separator' or 'line'")
    seen = {}
    for s in sections:
        if s.page not in keys:
            out.append(f"Settings section {s.key!r} is on a page nobody declares: {s.page!r}")
        if (s.page, s.key) in seen:
            out.append(f"Two Settings sections on page {s.page!r} have the key {s.key!r}")
        for other in seen.values():
            if other.page == s.page and other.order == s.order:
                out.append(f"Settings sections {other.key!r} and {s.key!r} on page {s.page!r} have the same order "
                           f"{s.order}: give one a free number between its neighbours")
        seen[(s.page, s.key)] = s
        if s.gap not in (None, "", "separator", "line"):
            out.append(f"Settings section {s.key!r}: gap {s.gap!r} is not None, '', 'separator' or 'line'")
        if not callable(s.draw):
            out.append(f"Settings section {s.key!r}: its draw is not a function")
    return out
