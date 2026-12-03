"""Task 0477 (findings only): what Blender 5.2.3's theme holds of the app's accent, and whether a change survives.

    blender -b [--app-template fresing_render] --python tasks/0477/theme_probe.py -- <phase> <out.json>
phase "list": every user_interface widget colour that is blue-ish (the accent) + the panel greys.
phase "set": sets wcol_tool.inner_sel to green, saves nothing, reports is_dirty.
phase "save": sets it and saves the preferences (wm.save_userpref).
phase "read": reads it back.
"""
import json
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
phase, out = argv[0], argv[1]
th = bpy.context.preferences.themes[0]
ui = th.user_interface
res = {"template": bpy.context.preferences.app_template if hasattr(bpy.context.preferences, "app_template") else None,
       "userpref": bpy.utils.user_resource("CONFIG")}


def hexc(c):
    return "#" + "".join(f"{round(v * 255):02x}" for v in tuple(c)[:3])


if phase == "list":
    rows = {}
    for p in ui.bl_rna.properties:
        if p.identifier.startswith("wcol_"):
            w = getattr(ui, p.identifier)
            rows[p.identifier] = {q.identifier: hexc(getattr(w, q.identifier)) for q in w.bl_rna.properties
                                  if q.type == "FLOAT" and q.array_length in (3, 4)}
        elif p.type == "FLOAT" and getattr(p, "array_length", 0) in (3, 4):
            rows[p.identifier] = hexc(getattr(ui, p.identifier))
    res["ui"] = rows
    sp = {}
    for name in ("view_3d", "user_interface"):
        pass
    v3 = th.view_3d
    res["view_3d"] = {q.identifier: hexc(getattr(v3, q.identifier)) for q in v3.bl_rna.properties
                      if q.type == "FLOAT" and getattr(q, "array_length", 0) in (3, 4)}
    res["v3d_space"] = {q.identifier: hexc(getattr(v3.space, q.identifier)) for q in v3.space.bl_rna.properties
                        if q.type == "FLOAT" and getattr(q, "array_length", 0) in (3, 4)}
elif phase in ("set", "save"):
    res["before"] = hexc(ui.wcol_tool.inner_sel)
    res["dirty_before"] = bpy.context.preferences.is_dirty
    ui.wcol_tool.inner_sel = (0.278, 0.608, 0.161, 1.0)
    res["dirty_after"] = bpy.context.preferences.is_dirty
    res["autosave"] = bpy.context.preferences.use_preferences_save
    if phase == "save":
        bpy.ops.wm.save_userpref()
    res["after"] = hexc(ui.wcol_tool.inner_sel)
elif phase == "read":
    res["now"] = hexc(ui.wcol_tool.inner_sel)
with open(out, "w") as fh:
    json.dump(res, fh, indent=1)
