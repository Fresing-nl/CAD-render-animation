"""Task 0549 (findings only): dump every colour field of Blender 5.2.3's theme – default (Dark), Blender Light and a
mid-grey test theme – to JSON, so the study can compare grounds, texts and the fields the app sets.

    ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -b --factory-startup --python tasks/0549/theme_probe.py -- <out.json>

The mid-grey test theme = Blender Light with every ground (inner, back, panel, header, gradient) mixed halfway to Dark:
a theme a user could make that is neither, to check the app's colours do not assume one of the two.
"""
import json
import os
import sys

import bpy

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/theme_probe.json"
PRESETS = os.path.join(bpy.utils.resource_path("LOCAL"), "scripts", "presets", "interface_theme")


def walk(obj, path, out, depth=0):
    if depth > 5:
        return
    for p in obj.bl_rna.properties:
        if p.identifier in ("rna_type", "name", "filepath"):
            continue
        try:
            v = getattr(obj, p.identifier)
        except Exception:  # noqa: BLE001
            continue
        key = f"{path}.{p.identifier}" if path else p.identifier
        if p.type == "POINTER" and v is not None:
            walk(v, key, out, depth + 1)
        elif p.type == "FLOAT" and p.subtype in ("COLOR_GAMMA", "COLOR") and p.array_length in (3, 4):
            out[key] = [round(x, 4) for x in v]
    return out


def dump():
    return walk(bpy.context.preferences.themes[0], "", {})


def load(name):
    path = os.path.join(PRESETS, name)
    bpy.ops.script.execute_preset(filepath=path, menu_idname="USERPREF_MT_interface_theme_presets")


res = {"blender": bpy.app.version_string, "presets": sorted(os.listdir(PRESETS))}
res["dark"] = dump()
load("Blender_Light.xml")
res["light"] = dump()
load("Blender_Dark.xml")
res["dark_again"] = dump()
res["dark_again_same"] = res["dark_again"] == res["dark"]
with open(OUT, "w") as fh:
    json.dump(res, fh, indent=0)
print("PROBE", len(res["dark"]), "fields;", sum(1 for k in res["dark"] if res["dark"][k] != res["light"].get(k)),
      "differ; dark again same:", res["dark_again_same"])
