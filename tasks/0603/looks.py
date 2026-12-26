"""Task 0603: the app's own sling looks for the pictures – a library material built by ``materials.build_nodes``
(the same call a group's material gets), in the sling's WLL colour."""

from __future__ import annotations

import bpy

from fresing_render.core import lifting_shapes as LS
from fresing_render.core import ral


def _srgb(c: float) -> float:
    c = max(0.0, min(1.0, float(c)))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _hex(lin):
    return "#" + "".join(f"{int(round(_srgb(c) * 255)):02X}" for c in lin)


def sling(name: str, path: dict):
    from fresing_render.blender import materials
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    lib = "sling_web" if path["kind"] == "web_sling" else "sling_round"
    materials.build_nodes(m, lib, _hex(LS.sling_colour(path)))
    return m
