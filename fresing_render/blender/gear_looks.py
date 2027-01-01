"""The lifting gear's meshes and materials in Blender (task 0825a): one writer for every piece of gear drawn from
``core/lifting_shapes`` – its own normals (flat faces flat, round ones round) and a material per thing it is made of
(``core/gear_hardware.BODY`` …: the painted body, bright bolts and pins, the weld, the rated-load plate, its letters)."""
from __future__ import annotations

import numpy as np

from ..core import gear_hardware as HW
from ..core import gear_slings as GS
from ..core import lifting_shapes as SH


def _made(name: str, material: str, colour: str = ""):
    from . import materials
    try:
        return materials.ensure_material(name, material, colour)
    except Exception:  # noqa: BLE001 – the piece is drawn without its look rather than not at all
        return None


def fitting():
    """Bolts, nuts, pins: zinc plated steel."""
    return _made("Gear bolts and pins", "zinc_plated")


def ferrule():
    """A wire rope's pressed ferrules (task 0825b): bright drawn aluminium."""
    return _made("Gear ferrules", "aluminium_anodized")


def tag(colour: str = ""):
    """A sling set's tag, and a hook's rated-load plate. ``colour`` (task 0657e): a company's own tag colour, an EN 1492 name
    or "#RRGGBB"; "" = the plain plate."""
    from ..core import sling_standard as SS
    hexv = SS.screen_hex(colour)
    if hexv:
        return _made(f"Gear tag {hexv}", "paint_satin", hexv)
    return _made("Gear rated-load plate", "aluminium_anodized")


def ink():
    return _made("Gear lettering", "paint_satin", "RAL 9005")


def rope(ob, parts) -> None:
    """The wire rope's look on the object ``ob`` when ``parts`` [(level, slot, Mesh)] hold one: its strands' lay for its
    own thickness (``cable_looks``; the look reads it from the object)."""
    d = next((GS.rope_size(m) for _lv, _s, m in parts if GS.CABLE in m.attrs), 0.0)
    if d > 0:
        rope_look(ob, d)


def rope_look(ob, d: float) -> None:
    """The strands of a wire rope ``d`` thick on the object ``ob``."""
    from . import cable_looks as CL
    ob[CL.LOOK] = CL.look_values("ROPE", d, GS.LAY * d, -1.0)       # (a right-hand lay)
    ob[CL.PAY] = CL.PAY_BIAS


def weld(body):
    """A weld in the paint ``body``: the ripples of the app's own welds (``weld_looks``) show through it."""
    from . import weld_looks
    try:
        return weld_looks.painted(body, "STICK", {}, deep=1.4)
    except Exception:  # noqa: BLE001 – a smooth weld rather than none
        return body


def mats(kind: str) -> list:
    """The materials of a piece of the kind ``kind`` (``lifting_rig._mat``), one per look of ``core/gear_hardware``."""
    from . import lifting_rig as RG
    body = RG._mat(kind)
    return [body, fitting, lambda: weld(body), tag, ink]


def by_slot(parts, slot_of) -> list:
    """[(level, slot, Mesh)] with every piece that has looks taken apart: its body keeps its slot, its bolts and pins go
    to the slot "fittings", the weld of a lug ("pads") to "welds"."""
    out = []
    for lv, s, m in parts:
        s = slot_of(s)
        for look, piece in HW.by_look(m):
            out.append((lv, slot_of("fittings") if look == HW.FITTING else
                        slot_of("welds") if look == HW.WELD and s == slot_of("pads") else s, piece))
    return out


def mesh(name: str, m: SH.Mesh, M, kind_or_mat):
    """A Blender mesh of one shape moved by ``M``, its materials on it (``kind_or_mat``: a kind, or one material); a shape
    with a light form (``m.far``) goes in with both (``fr_lod`` 1 / 2: give its object ``two_levels``)."""
    from . import lifting_wrap
    rows = [(1, k, p) for k, p in HW.by_look(m)] + ([] if m.far is None else [(2, k, p) for k, p in HW.by_look(m.far)])
    have = mats(kind_or_mat) if isinstance(kind_or_mat, str) else [kind_or_mat] * 5
    used = sorted({k for _lv, k, _p in rows})
    me = lifting_wrap.mesh_of(name, [(lv, used.index(k), p) for lv, k, p in rows], M)
    for k in used:
        x = have[k]
        me.materials.append(x() if callable(x) else x)
    return me


def two_levels(ob, scene, m: SH.Mesh) -> None:
    """The object ``ob`` of ``mesh(…, m, …)`` shows one of its two forms: near, or light from far away (task 0825c)."""
    if m.far is not None:
        from . import props_scale
        props_scale.ensure_modifier(ob, scene)
