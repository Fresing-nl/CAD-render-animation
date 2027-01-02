"""The tick Keep open (task 0927), drawn the same in every window and panel things are placed from (``keep_open``)."""
from __future__ import annotations


def tick(layout) -> None:
    from . import prefs
    p = prefs.get()
    if p is not None:
        layout.prop(p, "keep_placing")
