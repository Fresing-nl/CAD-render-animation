"""Copy / Paste across projects (task 0524): Copy writes the copied set to the clipboard file every app on this PC
shares (``core/clip_file.py``); Paste in another project – or another app window – brings it from that file with task
0523's core (``copy.bring``): at its own coordinates, its joints, cables, drums and looks with it, Move / turn opens.
In the project it was copied in, Paste works as before (no file is read).

Task 0708 (review 0668 H 6): Copy writes only the note (``"pending"``); the project file is written when it is needed –
when this app opens another project (``load_pre``: the copied project is still in memory then) or when another app
asks for it (a request file ``<clip file>.want`` beside the note, looked for twice a second while a Copy waits; the
other app waits for the answer). Writing it at every Ctrl+C cost 1.2 s and 72 MB on a project of 25,000 objects, also
for a Paste in the same project. Blender gives no cheaper write: the scene is written with all it uses, and a scene
made for the copied models alone costs more – adding or removing any datablock, linking an object anywhere, makes
Blender work out every object's relations again (1.5–1.8 s at 25,000 objects, measured)."""

from __future__ import annotations

import atexit
import os
import time

import bpy

from ..core import clip_file as core
from . import copy

OWN = {"made": 0.0, "n": 0, "seconds": 0.0, "error": ""}   # this app's last Copy: when, which file, how long writing took
PENDING: dict = {}          # this app's Copy whose file is not written yet: scene, object names, note, folder
WAIT = 20.0                 # seconds a Paste waits for another app to write its Copy
POLL = 0.5                  # how often a waiting Copy looks for a request


def _project_label() -> str:
    path = bpy.data.filepath
    return os.path.splitext(os.path.basename(path))[0] if path else copy.UNSAVED


def write(scene, objs, what: str = "", where: str | None = None, project: str = "", lazy: bool | None = None) -> str:
    """Copy: the note naming the copied objects, and the project file Paste in another project reads (``where``:
    another folder than the shared one – the tour, the PC check; ``project``: its name in the note). ``lazy`` (default:
    for the shared folder): the file is written when it is needed (``flush``), not now. Returns '' or why it could not
    be kept (Paste in this project works all the same)."""
    OWN["made"] = time.time()
    OWN["error"] = ""
    PENDING.clear()
    uids = [copy._uid(o) for o in objs]
    if not all(uids):
        OWN["error"] = "a copied object has no part ID: it can be pasted in this project only"
        return OWN["error"]
    if lazy is None:
        lazy = where is None
    where = where or core.folder()
    t0 = time.perf_counter()
    OWN["n"] += 1
    name = core.blend_name(os.getpid(), OWN["n"])
    path = os.path.join(where, name)
    note = core.make_note(path, scene.name, uids, [o.name for o in objs], project or _project_label(), bpy.data.filepath,
                          what, made=OWN["made"])
    try:
        os.makedirs(where, exist_ok=True)
        if lazy:
            note["pending"] = True
            _drop(_want(where, note))
            core.write_note(note, where)
            PENDING.update({"scene": scene.name, "names": [o.name for o in objs], "note": note, "where": where})
            _start_poll()
        else:
            _write_blend(scene, objs, note, where)
    except (OSError, RuntimeError, ValueError) as exc:
        PENDING.clear()
        OWN["error"] = f"the copy could not be kept for another project ({exc})"
        return OWN["error"]
    finally:
        OWN["seconds"] = time.perf_counter() - t0
    for p in core.stale_files(where, name):     # earlier Copies (also another app's: only the newest counts)
        _drop(p)                                # (another app may be reading it this moment: it goes next time)
    return ""


def _write_blend(scene, objs, note: dict, where: str) -> None:
    from . import ai_level, close_up, review_try, round_edges
    ai_level.spread()                           # task 0781: the scene that is written says what the project says
    close_up.outside_write()                    # task 0918: no fine shape of the view goes along
    if not bpy.app.is_job_running("RENDER"):
        round_edges.off()
    path = core.blend_path(note, where)
    with review_try.taken_out():                # task 0835h: written later than Copy – a value tried since stays here
        # (task 0881d: the own Blender materials are kept by name only – named here, or the file leaves them out)
        mats = {bpy.data.materials.get(pm.blend_mat) for pm in scene.fresing.project_materials if pm.blend_mat}
        bpy.data.libraries.write(path, {scene} | (mats - {None}), path_remap="ABSOLUTE", compress=False)
    note = {k: v for k, v in note.items() if k != "pending"}
    note["uids"] = [copy._uid(o) for o in objs]
    core.write_note(note, where)


def _want(where: str, note: dict) -> str:
    return core.blend_path(note, where) + ".want"


def _drop(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def _ours(note: dict | None) -> bool:
    mine = PENDING.get("note")
    return bool(note and mine and note.get("blend") == mine.get("blend") and note.get("pid") == os.getpid())


def flush() -> str:
    """This app's waiting Copy written now (another project is opened, or another app asked for it). '' or why not –
    the copied objects are gone: the note goes, Paste then says there is nothing to paste."""
    if not PENDING:
        return ""
    where, note = PENDING["where"], PENDING["note"]
    if not _ours(core.read_note(where)):
        PENDING.clear()                         # (another app copied later, or the note is gone: nothing to write)
        return ""
    pend = dict(PENDING)
    PENDING.clear()
    t0 = time.perf_counter()
    why = ""
    sc = bpy.data.scenes.get(pend["scene"])
    objs = [sc.objects.get(n) for n in pend["names"]] if sc is not None else [None]
    if sc is None or any(o is None for o in objs):
        why = "what was copied is no longer in the project"
    else:
        try:
            _write_blend(sc, objs, note, where)
        except (OSError, RuntimeError, ValueError) as exc:
            why = f"the copy could not be kept for another project ({exc})"
    if why:
        OWN["error"] = why
        _drop(os.path.join(where, core.NOTE))  # (the note is this Copy's: checked above)
    _drop(_want(where, note))
    OWN["seconds"] = time.perf_counter() - t0
    return why


def _poll():
    if not PENDING:
        return None
    try:
        if os.path.exists(_want(PENDING["where"], PENDING["note"])):
            flush()
            return None
    except Exception:  # noqa: BLE001 – a timer never raises
        return None
    return POLL


def _start_poll() -> None:
    if not bpy.app.timers.is_registered(_poll):
        bpy.app.timers.register(_poll, first_interval=POLL, persistent=True)


@bpy.app.handlers.persistent
def _before_load(*_args):
    """Another project is opened (or a new one): the waiting Copy is written while its project is still here."""
    try:
        flush()
    except Exception as exc:  # noqa: BLE001 – never stop a load
        print("Fresing Render: the copy was not kept for another project:", exc)


def register():
    if _before_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_before_load)


def unregister():
    while _before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_before_load)
    if bpy.app.timers.is_registered(_poll):
        bpy.app.timers.unregister(_poll)


def _wait_for(note: dict, where: str | None) -> None:
    """Paste: the note names a Copy whose file is not written yet – this app's own: written now; another app's:
    asked for, and waited for (``WAIT`` seconds)."""
    where = where or core.folder()
    if _ours(note):
        flush()
        return
    try:
        with open(_want(where, note), "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except OSError:
        return
    end = time.time() + WAIT
    while time.time() < end:
        if os.path.isfile(core.blend_path(note, where)):
            cur = core.read_note(where)
            if cur is not None and not cur.get("pending"):
                return
        time.sleep(0.1)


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
    asked = False
    if not os.path.isfile(path):
        cur = core.read_note(where)             # (the note as it stands: still waiting for this Copy's file?)
        if cur is not None and cur.get("pending") and cur.get("blend") == note.get("blend"):
            _wait_for(cur, where)
            asked = True
            note = core.read_note(where) or note
    if not os.path.isfile(path):
        if asked:
            raise RuntimeError("Nothing to paste: the app that copied it did not answer (busy, or closed). Try Paste "
                               "again in a moment, or Copy it again")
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

