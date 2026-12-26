"""The words of Fresing Settings > Assets (task 0357): what the pack is, what a check found, what the switch says.

Plain functions without Blender, so the texts are tested as texts (``tests/test_assets_view.py``). The drawing is
``blender/ui_assets.py``, the check button ``blender/ops_assets.py``, the rules about the pack ``core/assets_pack.py``.

The switch (study 0344, owner's pick 8): "Use the Fresing assets pack for new projects" is for a slow PC or for
testing. Its words say what happens – never anything about paying or licences. The licence has its own button.
"""

from __future__ import annotations

from . import assets_pack as ap
from .backups import size_text
from .words import plural

SWITCH_NAME = "Use the Fresing assets pack for new projects"
SWITCH_TIP = ("Use the Fresing assets pack for new projects: new projects get Fresing's own looks from the pack. "
              "Untick it for a slow PC or for testing – new projects then use the app's built-in looks. "
              "Projects you open keep the looks they were made with")
CHECK_TIP = ("Reads every file of the pack and compares its size and checksum with the pack's own list. "
             "Takes a few seconds for a big pack. It changes nothing")
NO_PACK = "No Fresing assets pack was found on this PC."
NO_PACK_MORE = "The app works without it: it uses its built-in looks, and everything in it is there."
OPENED_KEEP = ("A project you open keeps the looks it was made with; this switch only decides what a project made "
               "from now on starts with.")
CLIENT = "Client view: you can read this page; Workspace > Full access lets you change or check."


def state_text(found: ap.Found) -> str:
    """ONE line: what was found (a pack that is used, one that is not and why, none)."""
    if found.pack is not None:
        return f"Found: {found.pack.title or 'Fresing assets'} {found.pack.version}"
    if found.state == "none":
        return NO_PACK
    return found.note or "A pack was found but cannot be used."


def facts(found: ap.Found) -> list[tuple[str, str]]:
    """(label, value) rows for a pack that is used: version, items, size, place, licence."""
    p = found.pack
    if p is None:
        return []
    rows = [("Version", p.version),
            ("Items", plural(len(p.assets), "look") if p.assets else "none yet"),
            ("Size", size_text(p.bytes)),
            ("Place", p.root)]
    if p.licence_id or p.licence:
        rows.append(("Licence", p.licence_id or p.licence))
    else:
        rows.append(("Licence", "no licence text in the pack"))
    return rows


def licence_path(found: ap.Found) -> str:
    """The licence file of the pack, or "" when there is none (or it is not inside the pack folder)."""
    p = found.pack
    if p is None or not p.licence:
        return ""
    return p.path(p.licence)


def switch_note(has_pack: bool, on: bool, source_text: str = "") -> str:
    """The line under the switch."""
    if not has_pack:
        return "There is no pack on this PC, so there is nothing to switch."
    head = ("New projects use the pack's looks." if on else
            "New projects use the app's built-in looks.")
    return head + (" " + source_text if source_text else "")


def source_text(source: str, version: str = "") -> str:
    """What the open project uses (``assets.source``: pack · code)."""
    if source == "pack":
        return f"This project uses the Fresing assets pack{(' ' + version) if version else ''}."
    return "This project uses the app's built-in looks."


def check_text(v: ap.Verified, seconds: float = 0.0) -> str:
    """The result line of Check the pack."""
    took = f" in {seconds:.1f} s" if seconds else ""
    if v.ok:
        return f"Checked {plural(v.files, 'file')} ({size_text(v.bytes)}){took}: all there and unchanged."
    n = len(v.problems)
    first = "; ".join(v.problems[:3])
    more = f" … and {n - 3} more" if n > 3 else ""
    return f"The pack is not in order – {plural(n, 'problem')}: {first}{more}. Install the pack again."
