"""Task 0520 (owner's pick P8): the "Allow online access" button where Updates and Assets say it is off.

``draw(layout, context)`` draws the row (texts in ``core/online.py``): nothing while Blender's online access is on;
else one grey line and the button – or, when the organisation's set-up keeps the app off line, who decides (no
button). The button (``fresing.allow_online``) switches on Blender's own setting, saves Blender's preferences so the
next start keeps it, and starts the update and pack checks at once.
"""

from __future__ import annotations

import bpy

from ..core import online as core

SAVE_ENV = "FRESING_ONLINE_NO_SAVE"          # tests and the PC check: switch it on, never write the preferences


def started_offline() -> bool:
    """Blender started with ``--offline-mode``: its preference cannot switch it on for this run."""
    return bool(getattr(bpy.app, "online_access_override", False))


def company() -> list[str]:
    """The set-ups that keep the app off line ([] = none): the company switch of task 0507."""
    try:
        from . import libraries
        if libraries.policy()["user_addresses"]:
            return []
    except Exception:  # noqa: BLE001 - a set-up that cannot be read never hides the button
        return []
    try:
        from . import locations
        names = core.deciders(locations.setups())
    except Exception:  # noqa: BLE001
        names = []
    return names or ["your organisation"]


def state() -> dict:
    on = bool(bpy.app.online_access)
    return core.row(on, started_offline(), company() if not on else [])


def draw(layout, context, s: dict | None = None) -> bool:
    """The row under a box that says online access is off. True when it drew something."""
    from . import lock, ui
    s = state() if s is None else s
    if not s["show"]:
        return False
    first, *rest = s["lines"]
    ui.wrap(layout, context, first, icon="INFO")
    if s["button"]:
        row = layout.row()
        row.enabled = not lock.scene_locked(context)
        row.operator("fresing.allow_online", text=core.BUTTON, icon="URL")
    for line in rest:
        ui.hint(layout, context, line)
    return True


def allow(save: bool = True) -> str:
    """Switch Blender's online access on (and keep it); '' or what went wrong with keeping it."""
    prefs = bpy.context.preferences
    prefs.system.use_online_access = True
    why = ""
    if save and not bpy.app.background:
        try:
            bpy.ops.wm.save_userpref()
        except Exception as exc:  # noqa: BLE001
            why = str(exc)
    elif save:
        prefs.is_dirty = True
    return why


class FRESING_OT_allow_online(bpy.types.Operator):
    """Lets the app go on line: it switches on Blender's own setting "Allow Online Access" (Preferences > System >
    Network) and keeps it for the next start. The app then checks for updates and may fetch libraries"""

    bl_idname = "fresing.allow_online"
    bl_label = "Allow online access"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return not bpy.app.online_access and not started_offline() and not company()

    def execute(self, context):
        import os
        why = allow(save=not os.environ.get(SAVE_ENV))
        if not bpy.app.online_access:
            self.report({"ERROR"}, core.STARTED_OFFLINE)
            return {"CANCELLED"}
        try:
            from . import prefs, updates
            p = prefs.get()
            if p is None or p.check_updates:
                updates.check_in_background()
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: no update check after switching online access on:", exc)
        try:
            from . import assets_install
            if not assets_install.blocked():
                assets_install.check_in_background()
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: no pack check after switching online access on:", exc)
        if why:
            self.report({"WARNING"}, core.SAVE_FAILED.format(why=why))
        else:
            self.report({"INFO"}, core.DONE)
        for win in context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_allow_online,)
