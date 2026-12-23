"""The lifting gear's meshes and materials in Blender (task 0825a): one writer for every piece of gear drawn from
``core/lifting_shapes`` – its own normals (flat faces flat, round ones round) and a material per thing it is made of
(``core/gear_hardware.BODY`` …: the painted body, bright bolts and pins, the weld, the rated-load plate, its letters)."""
from __future__ import annotations

import numpy as np

from ..core import gear_hardware as HW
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


def mats(kind: str) -> list:
    """The materials of a piece of the kind ``kind`` (``lifting_rig._mat``), one per look of ``core/gear_hardware``."""
    from . import lifting_rig as RG
    body = RG._mat(kind)
    return [body, fitting, body, lambda: _made("Gear rated-load plate", "aluminium_anodized"),
            lambda: _made("Gear lettering", "paint_satin", "RAL 9005")]


def by_slot(parts, slot_of) -> list:
    """[(level, slot, Mesh)] with every piece that has looks taken apart: its body keeps its slot, its bolts and pins go
    to the slot "fittings"."""
    out = []
    for lv, s, m in parts:
        s = slot_of(s)
        for look, piece in HW.by_look(m):
            out.append((lv, slot_of("fittings") if look == HW.FITTING else s, piece))
    return out


def mesh(name: str, m: SH.Mesh, M, kind_or_mat):
    """A Blender mesh of one shape moved by ``M``, its materials on it (``kind_or_mat``: a kind, or one material)."""
    from . import lifting_wrap
    rows = HW.by_look(m)
    have = mats(kind_or_mat) if isinstance(kind_or_mat, str) else [kind_or_mat] * 5
    me = lifting_wrap.mesh_of(name, [(1, i, p) for i, (_k, p) in enumerate(rows)], M)
    for k, _p in rows:
        x = have[k]
        me.materials.append(x() if callable(x) else x)
    return me
