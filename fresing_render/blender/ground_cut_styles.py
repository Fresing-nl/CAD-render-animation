"""Ready-made grounds and styles of marks for the look into the ground (task 0869b, round 2): put on, recognised, saved, used again.

- ``use_ground`` fills the list of layers; ``ground_now`` says which ready-made ground the list still is.
- ``use_style`` / ``style_now`` the same for the marks (``core/ground_marks.STYLES``).
- ``save`` / ``load``: the user's own style as ``<name>.frmarks`` in a "Styles of marks" folder (Fresing Settings > Locations)."""

from __future__ import annotations

import contextlib
import os

import bpy

from ..core import ground_marks as GM
from . import ground_cut as C

KIND = "ground_marks"
TILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ground_tiles")
_ICONS: list = [None]


def tile(name: str) -> int:
    """The icon number of a picture (``data/ground_tiles``, drawn by ``tools/make_ground_tiles.py``); 0: none."""
    from bpy.utils import previews
    if _ICONS[0] is None:
        _ICONS[0] = previews.new()
    coll = _ICONS[0]
    if name not in coll:
        path = os.path.join(TILES, name + ".png")
        if not os.path.isfile(path):
            return 0
        coll.load(name, path, "IMAGE")
    return coll[name].icon_id


def unregister():
    if _ICONS[0] is not None:
        from bpy.utils import previews
        previews.remove(_ICONS[0])
        _ICONS[0] = None


@contextlib.contextmanager
def _at_once(scene):
    """Many settings, drawn once at the end."""
    was, C._STATE["guard"] = C._STATE["guard"], True
    try:
        yield
    finally:
        C._STATE["guard"] = was
    C.changed(scene, solve_again=False)


# ---------------------------------------------------------------------------------------------------- the ground

def use_ground(scene, ident: str) -> None:
    from .ops_ground_cut import add_layer
    g, s = C.G.GROUND_BY_ID[ident], C.settings(scene)
    with _at_once(scene):
        s.layers.clear()
        for kind, thick, name, colour in g.layers:
            it = add_layer(scene, kind, thick)
            it.name = name
            if colour is not None:
                it.own_colour, it.colour = True, colour
        s["layers_index"] = 0
        s.borders = g.borders


def ground_now(scene) -> str:
    """The ready-made ground the layers still are, or ""."""
    s = C.settings(scene)
    for g in C.G.GROUNDS:
        if len(g.layers) != len(s.layers) or s.borders != g.borders:
            continue
        if all(it.kind == k and abs(it.thick - t) < 1e-4 and it.name == n and it.own_colour == (c is not None)
               and (c is None or max(abs(a - b) for a, b in zip(it.colour, c)) < 2e-3)
               for it, (k, t, n, c) in zip(s.layers, g.layers)):
            return g.id
    return ""


# ---------------------------------------------------------------------------------------------------- the marks

def values(scene) -> dict:
    s = C.settings(scene)
    return {k: tuple(getattr(s, k)) if kind == "colour" else getattr(s, k) for k, kind in GM.ALL.items()}


def put(scene, new: dict) -> None:
    s = C.settings(scene)
    with _at_once(scene):
        for k, v in new.items():
            setattr(s, k, v)


def use_style(scene, ident: str) -> None:
    put(scene, GM.STYLES[ident][2])


def style_now(scene) -> str:
    now = values(scene)
    return next((k for k in GM.STYLES if GM.same(now, k)), "")


def saved() -> list:
    """[(key, name, path, Loc)] of every Styles of marks folder."""
    from . import locations
    return locations.items(KIND, (GM.EXT,))


def save(scene, name: str, where: str = "") -> str:
    """Writes the marks as ``<name>.frmarks``; the path. ValueError / OSError with words for the user."""
    from ..core import locations as L
    from . import locations
    name = (name or "").strip()
    if not name:
        raise ValueError("Give the style a name")
    bad = L._bad_name(name)
    if bad:
        raise ValueError(bad)
    folder = where or locations.save_folder(KIND)
    if not folder:
        raise ValueError(locations.no_folder_text(KIND))
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + GM.EXT)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(GM.text(name, values(scene)))
    os.replace(tmp, path)
    locations.made(folder)
    return path


def load(scene, path: str) -> list:
    """Puts a saved style on; what was left out, in words."""
    with open(path, encoding="utf-8") as f:
        new, notes = GM.read(f.read())
    put(scene, new)
    return notes


class FRESING_MT_ground_styles(bpy.types.Menu):
    """The styles of marks you saved, and those of your company"""
    bl_label = "Saved styles"
    bl_idname = "FRESING_MT_ground_styles"

    def draw(self, context):
        found = saved()
        if not found:
            self.layout.label(text="Nothing saved yet: press Save my style…", icon="INFO")
        for _key, name, path, loc in found:
            self.layout.operator("fresing.ground_style_use", text=f"{name}  ·  {loc.badge}").path = path


CLASSES = (FRESING_MT_ground_styles,)
