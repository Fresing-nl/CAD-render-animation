"""Task 0672 (findings only): Blender 5.2.3's own default keys that a view-key set could clash with, and its navigation
preferences. Run in the real Blender (keyconfigs are empty in a background Blender):

    xvfb-run -a blender --factory-startup --python tasks/0672/keymap_dump.py -- <out.json>
"""
import json
import sys

import bpy

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/keymap_0672.json"
MAPS = ("Object Mode", "Object Non-modal", "3D View", "3D View Generic", "Screen", "Window", "Frames", "User Interface")
KEYS = {"ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "ACCENT_GRAVE", "HOME", "END",
        "PAGE_UP", "PAGE_DOWN", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10", "F11", "F12",
        "NUMPAD_0", "NUMPAD_1", "NUMPAD_2", "NUMPAD_3", "NUMPAD_4", "NUMPAD_5", "NUMPAD_6", "NUMPAD_7", "NUMPAD_8",
        "NUMPAD_9", "NUMPAD_PERIOD", "NUMPAD_SLASH", "NUMPAD_PLUS", "NUMPAD_MINUS", "LEFT_ARROW", "RIGHT_ARROW",
        "UP_ARROW", "DOWN_ARROW", "MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE",
        "RIGHTMOUSE", "LEFTMOUSE", "Q", "V", "F", "SPACE", "TRACKPADPAN", "TRACKPADZOOM"}


def run():
    kc = bpy.context.window_manager.keyconfigs.default
    rows = []
    for name in MAPS:
        km = kc.keymaps.get(name)
        if km is None:
            continue
        for kmi in km.keymap_items:
            if kmi.type not in KEYS or not kmi.active:
                continue
            mods = "any" if kmi.any else "+".join(m for m in ("ctrl", "shift", "alt", "oskey") if getattr(kmi, m) == 1)
            props = {}
            try:
                for p in kmi.properties.bl_rna.properties:
                    if p.identifier != "rna_type" and kmi.properties.is_property_set(p.identifier):
                        v = getattr(kmi.properties, p.identifier)
                        props[p.identifier] = v if isinstance(v, (int, float, str, bool)) else str(v)
            except Exception:  # noqa: BLE001
                pass
            rows.append({"keymap": name, "key": kmi.type, "value": kmi.value, "mods": mods, "op": kmi.idname,
                         "props": props})
    inp = bpy.context.preferences.inputs
    view = bpy.context.preferences.view
    prefs = {k: str(getattr(inp, k)) for k in (
        "view_rotate_method", "view_rotate_sensitivity_turntable", "view_rotate_sensitivity_trackball",
        "use_rotate_around_active", "use_mouse_depth_navigate", "use_zoom_to_mouse", "invert_mouse_zoom",
        "invert_zoom_wheel", "view_zoom_method", "view_zoom_axis", "use_auto_perspective", "use_emulate_numpad",
        "use_emulate_3_button_mouse", "use_mouse_emulate_3_button", "ndof_sensitivity") if hasattr(inp, k)}
    prefs.update({k: str(getattr(view, k)) for k in ("mini_axis_type", "mini_axis_size", "mini_axis_brightness",
                                                     "gizmo_size_navigate_v3d", "smooth_view", "rotation_angle",
                                                     "show_navigate_ui") if hasattr(view, k)})
    json.dump({"blender": bpy.app.version_string, "rows": rows, "prefs": prefs}, open(OUT, "w"), indent=1)
    print("[0672] wrote", OUT, len(rows), "rows")
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(run, first_interval=1.0)
