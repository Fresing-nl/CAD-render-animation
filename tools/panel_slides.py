"""Which panels slide, and does a slide point at a panel that is gone (task 0821)? Read from Blender's memory, for tests.

A panel's slide hangs on the window and points at the panel (``handler_panel``). When the area is closed while a
sub-panel slides the panel is freed and the window still points at it: the next event stops Blender. That state can be
seen before it stops anything: ``state()["gone"]``. Read only, 64-bit Blender ``VERSION`` only (the offsets are
its own; ``available()`` says no in any other version). Never imported by the app.
"""

import ctypes

import bpy

VERSION = (5, 2, 3)
PTR = ctypes.c_uint64
WIN_RUNTIME, RUNTIME_MODAL, REGION_PANELS = 240, 64, 208
PANEL_NAME, PANEL_ACTIVE, PANEL_CHILDREN = 32, 144, 152
HANDLER_TYPE, HANDLER_FN, HANDLER_DATA, UI_HANDLER = 16, 32, 48, 2
_FN: set = set()                 # handler_panel's address, learned from the first slide that is seen alive


def available() -> bool:
    return tuple(bpy.app.version) == VERSION and ctypes.sizeof(ctypes.c_void_p) == 8


def _u64(address: int) -> int:
    return PTR.from_address(address).value


def _panels(region) -> list:
    out = []

    def walk(p, depth):
        while p:
            name = ctypes.string_at(p + PANEL_NAME, 64).split(b"\0")[0].decode("latin1")
            out.append((p, name, bool(_u64(p + PANEL_ACTIVE)), depth))
            walk(_u64(p + PANEL_CHILDREN), depth + 1)
            p = _u64(p)
    walk(_u64(region.as_pointer() + REGION_PANELS), 0)
    return out


def live() -> dict:
    """{panel address: (name, it slides, its depth, area type, region type)} of every region of every screen."""
    return {p: (name, slides, depth, a.type, r.type) for sc in bpy.data.screens for a in sc.areas for r in a.regions
            for p, name, slides, depth in _panels(r)}


def _handlers() -> list:
    out = []
    for win in bpy.context.window_manager.windows:
        h = _u64(_u64(win.as_pointer() + WIN_RUNTIME) + RUNTIME_MODAL)
        while h:
            if ctypes.c_int.from_address(h + HANDLER_TYPE).value == UI_HANDLER:
                out.append((_u64(h + HANDLER_FN), _u64(h + HANDLER_DATA)))
            h = _u64(h)
    return out


def state() -> dict:
    """{"sliding": [(name, …)], "gone": how many slides point at a panel no region holds}. A panel of an editor type an
    area showed before is kept by Blender out of sight: it counts as gone too until its slide has ended."""
    panels, handlers = live(), _handlers()
    _FN.update(fn for fn, p in handlers if p in panels and panels[p][1])
    return {"sliding": [v for v in panels.values() if v[1]],
            "gone": sum(1 for fn, p in handlers if fn in _FN and p not in panels)}
