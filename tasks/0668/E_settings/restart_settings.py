"""0668 area E – real-app restart check of the new settings of 0525 / 0557 / 0520 / 0647 (independent reviewer).

Phase "set" (first start): picks the non-default value of each setting the way its button / page does, waits for the
settings file's timer, quits like a user (File > Quit: Blender saves changed preferences when it closes).
Phase "read" (second start, same settings folder): writes what it finds to $E_OUT.

    E=tasks/0668/E_settings; U=/tmp/claude-0/s/457734046528/scratchpad/fr_user_E
    for ph in set read; do E_PHASE=$ph E_OUT=$E/restart_$ph.json BLENDER_USER_RESOURCES=$U \\
      xvfb-run -a -s "-screen 0 1600x1000x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender \\
      --app-template fresing_render --enable-event-simulate -p 0 0 1600 1000 --python $E/restart_settings.py; done
"""

import importlib
import json
import os

import bpy

PHASE = os.environ.get("E_PHASE", "read")
OUT = os.environ.get("E_OUT", "/tmp/e_restart.json")
SHARE = "/tmp/claude-0/s/457734046528/scratchpad/E share é"
T = {"n": 0, "step": 0}


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def read() -> dict:
    p = mod("blender.prefs").get()
    prefs = bpy.context.preferences
    return {
        "app_template": prefs.app_template,
        "ui_scale": round(float(prefs.view.ui_scale), 3),
        "text_size_file": mod("blender.view_start").kept(),
        "use_zoom_to_mouse": bool(prefs.inputs.use_zoom_to_mouse),
        "use_online_access": bool(prefs.system.use_online_access),
        "view_pointer": bool(p.view_pointer),
        "backup_folder": p.backup_folder,
        "backup_minutes": int(p.backup_minutes),
        "blender_switch": bool(getattr(bpy.context.window_manager, "fresing_blender_switch", None)),
        "blender_switch_file": mod("blender.editors").load().get("switch"),
    }


def tick():
    T["n"] += 1
    if pkg() is None and T["n"] < 60:
        return 0.5
    try:
        if PHASE == "set":
            if T["step"] == 0:
                data = {"before": read()}
                mod("blender.view_start").set_text_size(1.25)                    # 0557: Settings > General > Text size
                bpy.context.preferences.inputs.use_zoom_to_mouse = not data["before"]["use_zoom_to_mouse"]  # 0525 switch
                p = mod("blender.prefs").get()
                p.view_pointer = False                                           # 0525 "Turn and zoom around …"
                os.makedirs(SHARE, exist_ok=True)
                p.backup_folder = SHARE                                          # 0525 Backup folder
                p.backup_minutes = 17
                bpy.context.window_manager.fresing_blender_switch = True         # 0647 Show the Blender switch
                try:                                                             # 0520 Allow online access
                    win = bpy.context.window_manager.windows[0]
                    with bpy.context.temp_override(window=win, screen=win.screen):
                        data["allow_online"] = list(bpy.ops.fresing.allow_online())
                except Exception as exc:  # noqa: BLE001
                    data["allow_online"] = repr(exc)
                data["after_set"] = read()
                json.dump(data, open(OUT, "w"), indent=1)
                T["step"] = 1
                return 3.0                                                       # the settings file's 1 s timer
            data = json.load(open(OUT))
            data["settings_file"] = json.load(open(mod("blender.settings_store").path()))
            json.dump(data, open(OUT, "w"), indent=1)
        else:
            json.dump({"after_restart": read()}, open(OUT, "w"), indent=1)
    except Exception as exc:  # noqa: BLE001
        json.dump({"error": repr(exc)}, open(OUT, "w"))
    win = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=win):
        bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=5.0, persistent=True)
