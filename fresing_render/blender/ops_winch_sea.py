"""The buttons of a crane's winch at sea (task 0858d): its mode and what the hook holds still against. What they do:
``winch_sea.py``."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty

from . import build, winch_sea as LS
from .ops_lifting_deck import _crane, _redraw

_ITEMS: list = []                 # (Blender keeps no copy of a dynamic list's words)
_KEYS: list = []                  # what each of them stores: (sea_on, its name)


def _decks(self, context):
    """The seabed, the other vessels of the scene, the part that is selected."""
    from . import vessel_sail as VS
    scene, c = context.scene, _crane(context)
    items, keys = [("0", "The seabed", "The hook keeps its height over the bottom of the sea")], [("", "")]
    if c is not None:
        j = LS.hoist(scene, c)
        mine = LS._ship_of_rig(scene, LS._stands(j)[0]) if j is not None else None
        for sh in VS.ships(scene):
            if mine is None or sh.uid != mine.uid:
                items.append((str(len(items)), sh.name, "The hook goes up and down with this vessel's deck"))
                keys.append((LS.SHIP + sh.uid, sh.name))
    ob = context.active_object
    if ob is not None and ob.select_get() and ob.type in {"MESH", "EMPTY"} and ob.get(build.PROP_KIND) != "joint":
        name = str(ob.get(build.PROP_NAME, ob.name))
        items.append((str(len(items)), f"Selected: {name}", "The hook keeps its height over this part: a quay, a platform, a deck"))
        keys.append((LS.key_of(ob), name))
    _ITEMS[:], _KEYS[:] = items, keys
    return _ITEMS


class _OnCrane:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _crane(context) is not None


class FRESING_OT_lifting_sea_mode(_OnCrane, bpy.types.Operator):
    """Picks what the winch does against the ship's motion. The hook in the view follows at once; after Build & play the film shows
    it. A mode this winch cannot do is grey: click it to read what is missing"""
    bl_idname = "fresing.lifting_sea_mode"
    bl_label = "Winch at sea"

    mode: EnumProperty(items=LS.MODES, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        tip = next(t for k, _w, t, _n in LS.MODES if k == properties.mode)
        c = _crane(context)
        why = LS.refusal(context.scene, c, properties.mode) if c is not None else ""
        return tip + (f".\nNot yet: {why}" if why else ". The hook in the view follows at once; Build & play puts it in the film")

    def execute(self, context):
        c = _crane(context)
        try:
            LS.set_mode(context.scene, c, self.mode)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_sea_against(_OnCrane, bpy.types.Operator):
    """Picks what the hook keeps its height over: the seabed, another vessel, or the part you selected (a quay, a platform). The
    view and the next Build follow it. Constant tension needs a deck here"""
    bl_idname = "fresing.lifting_sea_against"
    bl_label = "Holds still against"

    deck: EnumProperty(items=_decks, options={"SKIP_SAVE"})

    def execute(self, context):
        c = _crane(context)
        i = int(self.deck or 0)
        if not i < len(_KEYS):
            return {"CANCELLED"}
        from . import lifting_multi_sea as MS
        for one in [c] + [x for x, _j in MS.mates(context.scene, c)]:       # task 0858f: cranes of one vessel on one load
            one.sea_on_name = _KEYS[i][1]
            one.sea_on = _KEYS[i][0]
        why = LS.against(context.scene, c)[2]
        if why:
            self.report({"WARNING"}, why)
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_lifting_sea_mode, FRESING_OT_lifting_sea_against)
