"""Fresing Settings > Assets (task 0357): is the Fresing assets pack there, what it is, the switch for new projects.

Facts only in the Client view: the switch and Check the pack are greyed there (the button's own poll comes from
``panels.install``: ``fresing.assets_check`` is not in ``lock.ALLOWED``).
"""

from __future__ import annotations

import os

from ..core import assets_pack as ap
from ..core import assets_view as view
from . import assets, lock, ui


def _found() -> ap.Found:
    try:
        return assets.registry().found
    except Exception:  # noqa: BLE001 - never break the settings page
        return ap.Found()


def draw_assets(layout, context) -> None:
    from . import ops_assets, prefs
    found = _found()
    locked = lock.scene_locked(context)
    box = layout.box()
    box.label(text="Fresing assets pack", icon="ASSET_MANAGER")
    if found.pack is None:
        ui.wrap(box, context, view.state_text(found), icon="INFO" if found.state == "none" else "ERROR",
                alert=found.state != "none")
        if found.state == "none":
            ui.hint(box, context, view.NO_PACK_MORE)
    else:
        for label, value in view.facts(found):
            if label == "Place":                     # a long path: on lines of its own, never cut in the middle
                ui.wrap(box, context, f"{label}: {value}")
                continue
            row = box.row()
            row.label(text=label + ":")
            row.label(text=value)
        row = box.row(align=True)
        if os.path.isdir(found.pack.root):
            op = row.operator("fresing.open_file", text="Open the folder", icon="FILE_FOLDER")
            op.path = found.pack.root
        lic = view.licence_path(found)
        if lic and os.path.isfile(lic):
            op = row.operator("fresing.open_file", text="Open the licence", icon="TEXT")
            op.path = lic
        try:
            note = assets.registry().note
        except Exception:  # noqa: BLE001
            note = ""
        if note:
            ui.wrap(box, context, note, icon="ERROR", alert=True)
        ui.gap(box)
        sub = box.column()
        sub.operator("fresing.assets_check", text="Check the pack", icon="CHECKMARK")
        st = ops_assets.STATE
        if st["state"] == "running":
            total = st["total"] or 1
            ui.hint(box, context, f"Checking … {100 * st['done'] // total} %")
        elif st["text"]:
            ui.wrap(box, context, st["text"], icon="CHECKMARK" if st["ok"] else "ERROR", alert=not st["ok"])

    from . import assets_install
    assets_install.draw(layout, context)             # task 0358: a newer pack, Download (as in the tab Updates)

    box = layout.box()
    box.label(text="New projects", icon="FILE_NEW")
    p = prefs.get()
    if p is None:
        ui.wrap(box, context, "Fresing Render's settings are not there (is the extension switched on?)", icon="ERROR")
    else:
        row = box.row()
        row.enabled = found.pack is not None and not locked
        row.prop(p, "assets_use", text=view.SWITCH_NAME)
    if locked:
        ui.hint(box, context, view.CLIENT)
    scene = context.scene
    src = ""
    try:
        src = view.source_text(assets.source(scene), assets.version(scene))
    except Exception:  # noqa: BLE001
        pass
    ui.hint(box, context, view.switch_note(found.pack is not None, bool(p.assets_use) if p else True, src))
    ui.hint(box, context, view.OPENED_KEEP)

    box = layout.box()                               # task 0359: this project's looks
    box.label(text="This project", icon="MATERIAL")
    from . import ops_assets
    from ..core import assets_use as use
    row = box.row()
    row.enabled = not locked
    row.operator("fresing.assets_use_new", text=use.TITLE + "…", icon="MATERIAL")
    line = ops_assets.offered(scene) if not locked else ""
    ui.hint(box, context, line or use.SETTINGS_NOTE)

    draw_libraries(layout, context, locked)          # task 0506: last on the page – its lines that come and go
                                                     # (the last check's answer, offline) move nothing below them


NO_LIBRARIES = ("None yet. A company, a supplier or a partner can offer its own asset library on any web server: "
                "paste its address with + Add a library….")
COMPANY_ONLY = ("Your organisation's set-up allows only Fresing's assets and its own libraries: online sources and "
                "libraries you add yourself are off.")
OFFLINE = "Online access is off: nothing is fetched. The rows show what is on this PC."
ESSENTIALS_ON = ("Blender's own \"Online Essentials\" library is on: Blender fetches its list at every start (Blender's "
                 "Preferences > File Paths > Asset Libraries).")


def draw_libraries(layout, context, locked: bool) -> None:
    """Task 0506: the libraries by address – name, on / off, "N assets, listing of <date>" or "offline – N on this
    PC", Remove, + Add a library…; facts only in the Client view (the buttons are not in ``lock.ALLOWED``)."""
    from . import libraries, ops_libraries
    box = layout.box()
    box.label(text="Libraries by address", icon="URL")
    try:
        rows = libraries.rows()
    except Exception as exc:  # noqa: BLE001 - never break the settings page
        rows = []
        ui.wrap(box, context, f"The list of libraries could not be read: {exc}", icon="ERROR", alert=True)
    if not rows:
        ui.hint(box, context, NO_LIBRARIES)
    pol = libraries.policy()
    for r in rows:
        row = box.row(align=True)
        if r.get("fixed"):                           # task 0507: a set-up's own library – its badge, no switch or X
            row.label(text="", icon="LOCKED")
            row.label(text=f"{r['name']}  [{r['badge']}]")
            row.label(text=r["text"])
            ui.hint(box, context, r["url"], inset=1)
            continue
        sub = row.row(align=True)
        sub.enabled = not locked and not r.get("blocked")
        op = sub.operator("fresing.library_switch", text="", emboss=False,
                          icon="CHECKBOX_HLT" if r["on"] else "CHECKBOX_DEHLT")
        op.name, op.on = r["name"], not r["on"]
        row.label(text=r["name"])
        row.label(text=r["text"])
        sub = row.row(align=True)
        sub.enabled = not locked
        sub.operator("fresing.library_remove", text="", icon="X", emboss=False).name = r["name"]
        ui.hint(box, context, r["url"], inset=1)
    row = box.row()
    row.enabled = not locked and pol["user_addresses"]
    row.operator("fresing.library_add", text="+ Add a library…", icon="NONE")
    if not pol["user_addresses"]:
        ui.hint(box, context, COMPANY_ONLY)
    if not libraries.online():
        ui.hint(box, context, OFFLINE)
        from . import online                         # task 0520 (P8): the button, or who decides
        online.draw(box, context)
    try:
        if libraries.essentials_on():
            ui.hint(box, context, ESSENTIALS_ON)
    except Exception:  # noqa: BLE001
        pass
    st = ops_libraries.STATE
    if st["text"]:                                   # the last check's answer: at the bottom, nothing moves
        ui.wrap(box, context, st["text"], icon="ERROR" if st["ok"] is False else "INFO", alert=st["ok"] is False)
