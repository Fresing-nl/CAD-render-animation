"""The app's modules, whatever Blender calls the package (installed extension, or this repository's source)."""
import importlib
import os
import sys

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def _name():
    for k in bpy.context.preferences.addons.keys():
        if k.split(".")[-1] == "fresing_render":
            return k
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    m = importlib.import_module("fresing_render")
    if not hasattr(bpy.types.Scene, "fresing"):
        m.register()
        for n in ("maker_terrain", "maker_water"):
            importlib.import_module("fresing_render.blender." + n).register()
    return "fresing_render"


APP = _name()


def mod(name):
    return importlib.import_module(APP + "." + name)
