"""Copy / Paste across projects (task 0524): Copy writes the copied set to the clipboard file every app on this PC
shares (``core/clip_file.py``); Paste in another project – or another app window – brings it from that file with task
0523's core (``copy.bring``): at its own coordinates, its joints, cables, drums and looks with it, Move / turn opens.
In the project it was copied in, Paste works as before (no file is read)."""

from __future__ import annotations

import atexit
import os
import time

import bpy

from ..core import clip_file as core
from . import copy

OWN = {"made": 0.0, "n": 0, "seconds": 0.0, "error": ""}   # this app's last Copy: when, which file, how long writing took


def _project_label() -> str:
    path = bpy.data.filepath
    return os.path.splitext(os.path.basename(path))[0] if path else copy.UNSAVED


def write(scene, objs, what: str = "", where: str | None = None, project: str = "") -> str:
    """Copy: write ``scene`` (with everything it needs) to a new clip file and the note naming the copied objects
    (``where``: another folder than the shared one – the tour, the PC check; ``project``: its name in the note).
    Returns '' or why it could not be written (Paste in this project works all the same)."""
    OWN["made"] = time.time()
    OWN["error"] = ""
    uids = [copy._uid(o) for o in objs]
    if not all(uids):
        OWN["error"] = "a copied object has no part ID: it can be pasted in this project only"
        return OWN["error"]
    where = where or core.folder()
    t0 = time.perf_counter()
    try:
        os.makedirs(where, exist_ok=True)
        OWN["n"] += 1
        name = core.blend_name(os.getpid(), OWN["n"])
        path = os.path.join(where, name)
        bpy.data.libraries.write(path, {scene}, path_remap="ABSOLUTE", compress=False)
        note = core.make_note(path, scene.name, uids, [o.name for o in objs], project or _project_label(), bpy.data.filepath,
                              what, made=OWN["made"])
        core.write_note(note, where)
    except (OSError, RuntimeError, ValueError) as exc:
        OWN["error"] = f"the copy could not be kept for another project ({exc})"
        return OWN["error"]
    finally:
        OWN["seconds"] = time.perf_counter() - t0
    for p in core.stale_files(where, name):     # earlier Copies (also another app's: only the newest counts)
        try:
            os.remove(p)
        except OSError:
            pass                                # (another app may be reading it this moment: it goes next time)
    return ""


def note_for(scene, in_memory: bool, where: str | None = None) -> dict | None:
    """The clipboard note when Paste in ``scene`` should bring from the file, else None."""
    note = core.read_note(where)
    return note if core.use_file(note, in_memory, OWN["made"]) else None


def can_paste(where: str | None = None) -> bool:
    return core.read_note(where) is not None


def paste(scene, note: dict, at=None, where: str | None = None) -> dict:
    """Bring the copied objects of the note into ``scene`` (``copy.bring``): at their own coordinates; in the project
    they were copied from (opened again) beside the originals; ``at`` = Paste here."""
    path = core.blend_path(note, where)
    if not os.path.isfile(path):
        raise RuntimeError("Nothing to paste: the copy is gone (the app that copied it was closed). Copy it again")
    same = bool(note.get("source")) and bpy.data.filepath and \
        os.path.normcase(os.path.abspath(note["source"])) == os.path.normcase(os.path.abspath(bpy.data.filepath))
    return copy.bring(scene, path, uids=list(note["uids"]), scene_name=note.get("scene", ""), beside=bool(same),
                      at=at, label=note.get("project") or "another project", pasted=True)


def _quit() -> None:
    try:
        core.remove_own()
    except Exception:  # noqa: BLE001 – never stop Blender from closing
        pass


atexit.unregister(_quit)                        # the app's quit takes this app's clipboard file away
atexit.register(_quit)

