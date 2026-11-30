"""The small looks ask the Fresing assets pack first (task 0363, study 0344 P10).

Marine looks, tool marks, the weld materials and the chips each have a code look that works without the pack. Each asks
here whether the project has a pack look under the same id (``assets.get`` – the project's own copy, else the pack when
the project's source is "pack", else nobody) and builds today's code look when the answer is "code", when the group does
not fit its contract (``core/assets_small.missing_sockets``) or when anything goes wrong. Never raises. Nothing here
changes a stamp, ``LOOK_VERSION`` or a load handler: a project keeps its looks until "Use the new Fresing looks" (0359).

* ``group(full_id)`` – the pack's node group for ``full_id`` or None.
* ``through(b, grp, color, x, y)`` – put a material-style group into the material that is being built: ``Colour`` in
  (what the code look worked out), ``(Colour, Metallic, Roughness, Normal)`` sockets out.
"""

from __future__ import annotations

import bpy

from ..core import assets_small as core
from . import assets

_ONCE: set = set()


def _scene(scene=None):
    return scene if scene is not None else getattr(bpy.context, "scene", None) or (
        bpy.data.scenes[0] if len(bpy.data.scenes) else None)


def _names(ng) -> tuple:
    ins, outs = [], []
    for it in ng.interface.items_tree:
        if it.item_type == "SOCKET":
            (ins if it.in_out == "INPUT" else outs).append(it.name)
    return ins, outs


def group(full_id: str, scene=None):
    """The pack's node group for ``full_id`` ("effect:toolmarks", "material:paint_marine_growth" …) – the project's own
    copy or one brought now (use it at once: a copy has no users until a material holds it) – or None: the code look
    builds. Without a pack this is one dictionary look-up."""
    try:
        sc = _scene(scene)
        if sc is None:
            return None
        ans = assets.get(sc, full_id)
        if ans.source == "code" or ans.datablock is None:
            return None
        ng = ans.datablock
        if not isinstance(ng, bpy.types.ShaderNodeTree):
            return None
        bad = core.missing_sockets(full_id, *_names(ng))
        if bad:
            if (full_id, ng.name) not in _ONCE:
                _ONCE.add((full_id, ng.name))
                print(f"Fresing Render (assets): {full_id} is not used – {core.NOTE_NOT_USED} Missing: {', '.join(bad)}")
            return None
        return ng
    except Exception as exc:  # noqa: BLE001 - the code look always works
        print("Fresing Render (assets): small look", full_id, "–", exc)
        return None


def through(b, grp, color, x: float = 0.0, y: float = 0.0, name: str = ""):
    """A group node of the pack's look in the builder's tree: ``color`` (a socket or a colour) goes into ``Colour``.
    Returns the group's ``(Colour, Metallic, Roughness, Normal)`` sockets."""
    g = b.node("ShaderNodeGroup", x, y)
    g.node_tree = grp
    g.label = "Fresing look"
    if name:
        g.name = name                       # the code look's node name: what finds "this material has that look" still does
    g.width = 220
    if "Colour" in g.inputs and color is not None:
        b.put(g.inputs["Colour"], color)
    return g.outputs["Colour"], g.outputs["Metallic"], g.outputs["Roughness"], g.outputs["Normal"]


def forget() -> None:
    _ONCE.clear()
