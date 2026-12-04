"""'In use by…' lock for projects on a shared folder.

While a saved project is open, a small file ``<project>.blend.inuse`` next to it says
who has it open (user, computer, since when) and is refreshed every few minutes.
Someone else opening the project sees a warning in the side panel. A lock that has
not been refreshed for a while (crash, computer off) is ignored.

Task 0419 (hunt 10 row 1): **a project someone else has open is never saved over.**

* The app's Save (Ctrl+S, File > Save, the Client view's Save – ``project_name.FRESING_OT_save``) asks
  ``refuse_save`` first: "In use by anna on WS-07 since 10:12 – not saved: use Save As… to keep your changes", with a
  Save As… button in the same small window.
* Every other save of Blender's own (the "Save changes?" question at File > Quit / the window's X – its blue Save –,
  a script, Save As onto that file) cannot be cancelled from ``save_pre``. ``_guard`` (``save_pre``) puts an empty
  folder at ``<file>@`` – the name Blender writes the new file under before it swaps it in – so Blender's write fails
  ("Cannot open file …@ for writing"), the file stays as it was and the quit question stays open (Blender quits only
  after a save that worked). ``save_post_fail`` / ``save_post`` take the folder away again (``_unguard``), and so does
  the next load or heartbeat if Blender never told us.
* A stale lock (15 minutes, ``STALE_SECONDS``) or this user's own crashed window keeps today's rules (0394):
  ``other_user`` is None, nothing is refused. Automatic backups write elsewhere and are left alone.
* ``in_use_text()`` = the line for the left panel's message row (task 0423), or None.
"""

from __future__ import annotations

import getpass
import json
import os
import platform
import time

import bpy
from bpy.app.handlers import persistent

HEARTBEAT_SECONDS = 120
STALE_SECONDS = 15 * 60
_STATE = {"path": "", "other": None}
GUARDS: list = []                       # the "<file>@" folders _guard made (taken away by _unguard)
REFUSED = [0]                           # saves refused (tests, the PC check)
GUARD_IN_BACKGROUND = [False]           # tests: guard a background Blender too


def lock_path(blend_path: str) -> str:
    return blend_path + ".inuse"


def me() -> dict:
    try:
        user = getpass.getuser()
    except Exception:
        user = os.environ.get("USERNAME") or os.environ.get("USER") or "someone"
    return {"user": user, "computer": platform.node(), "pid": os.getpid()}


def _same_place(info: dict) -> bool:
    m = me()
    return info.get("user") == m["user"] and info.get("computer") == m["computer"]


def _window_alive(pid: int) -> bool:
    """Is process ``pid`` (on this computer) still a running Blender? A crashed window's number may be reused by
    another program."""
    from .. import update_helper
    if not update_helper.pid_alive(pid):
        return False
    from .. import winexe
    return winexe.is_blender_program(update_helper.process_image(pid))   # (a window of this user can always be read)


def _is_me(info: dict) -> bool:
    """The lock is this window's own: same user, same computer, and this process, or a process of this user
    that has ended. The same user with the project open in a second window is someone else (0045 row 19b)."""
    if not _same_place(info):
        return False
    try:
        pid = int(info.get("pid") or 0)
    except (TypeError, ValueError):
        pid = 0
    return not pid or pid == os.getpid() or not _window_alive(pid)


def read(blend_path: str) -> dict | None:
    try:
        with open(lock_path(blend_path), encoding="utf-8") as fh:
            info = json.load(fh)
    except (OSError, ValueError):
        return None
    if time.time() - float(info.get("heartbeat", 0)) > STALE_SECONDS:
        return None
    return info


def other_user(blend_path: str) -> dict | None:
    """The lock of someone else (or this user on another computer), if fresh."""
    info = read(blend_path)
    if info is None or _is_me(info):
        return None
    return info


def write(blend_path: str, since: float | None = None) -> None:
    info = me()
    old = read(blend_path)
    info["since"] = since or (old.get("since") if old and _is_me(old) else None) or time.time()
    info["heartbeat"] = time.time()
    _write_whole(lock_path(blend_path), json.dumps(info))


def _write_whole(path: str, text: str) -> None:
    """Write a temp file and swap it in (``os.replace``): a colleague reading the lock over the network never sees
    a half-written (empty) file and takes it as free (0068 row 19f). Windows refuses the swap while someone reads
    the file: try again a few times; the next heartbeat writes it anyway."""
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
    except OSError:
        return                                 # read-only share: no lock, no problem
    for _ in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
        except OSError:
            break
    try:
        os.remove(tmp)
    except OSError:
        pass


def release(blend_path: str) -> None:
    info = read(blend_path)
    if info is not None and _is_me(info) and info.get("pid") == os.getpid():
        try:
            os.remove(lock_path(blend_path))
        except OSError:
            pass


def describe(info: dict) -> str:
    since = time.strftime("%H:%M", time.localtime(float(info.get("since", time.time()))))
    day = time.strftime("%d %b", time.localtime(float(info.get("since", time.time()))))
    today = time.strftime("%d %b")
    when = since if day == today else f"{day} {since}"
    if _same_place(info):
        return f"you, in another Fresing Render window on this PC, since {when}"
    return f"{info.get('user', 'someone')} on {info.get('computer', '?')} since {when}"


def warning() -> str:
    info = _STATE.get("other")
    return describe(info) if info else ""


# ---------------------------------------------------------------------------
# task 0419: never save over a project someone else has open
# ---------------------------------------------------------------------------

def save_note(info: dict) -> str:
    return f"In use by {describe(info)} – not saved: use Save As… to keep your changes"


def in_use_text() -> str | None:
    """The left panel's message row (task 0423): "In use by anna on WS-07 since 10:12 – Save As… keeps your changes",
    or None when nobody else has the open project. Cheap (read at every redraw): the heartbeat keeps it current."""
    info = _STATE.get("other")
    if not info or not bpy.data.filepath:
        return None
    return f"In use by {describe(info)} – Save As… keeps your changes"


def blocker(target: str | None = None) -> dict | None:
    """Someone else's fresh lock on the file a save would write (default: the open project), or None."""
    target = target if target is not None else bpy.data.filepath
    if not target:
        return None
    try:
        return other_user(target)
    except Exception:  # noqa: BLE001 - a lock file must never break a save
        return None


def refuse_save(op=None, target: str | None = None) -> bool:
    """The app's Save: True (with the message and a Save As… button) when someone else has the file open."""
    info = blocker(target)
    if info is None:
        return False
    note = save_note(info)
    REFUSED[0] += 1
    if op is not None:
        try:
            op.report({"WARNING"}, note)
        except Exception:  # noqa: BLE001
            pass
    _say(note)
    _offer_save_as(note)
    return True


def _say(text: str) -> None:
    print("Fresing Render:", text)
    _STATE["said"] = text
    for sc in bpy.data.scenes:
        try:
            if sc.library is None and getattr(sc, "fresing", None) is not None:
                sc.fresing.last_message = text
        except Exception:  # noqa: BLE001
            pass


def clear_note(text: str = "Saved") -> None:
    """Task 0494 (row 4): after a good save while the lock is ours, the red "In use by … not saved" line goes
    (it says "Saved"). Only our own note is replaced: any other message stays."""
    said = _STATE.get("said")
    if not said:
        return
    _STATE["said"] = ""
    for sc in bpy.data.scenes:
        try:
            if sc.library is None and getattr(sc, "fresing", None) is not None and sc.fresing.last_message == said:
                sc.fresing.last_message = text
        except Exception:  # noqa: BLE001
            pass


def _offer_save_as(note: str) -> None:
    """A small window with the reason and Save As… (from a timer: also after Blender's own quit question)."""
    if bpy.app.background:
        return

    def show():
        try:
            wm = bpy.context.window_manager
            win = wm.windows[0] if wm and wm.windows else None
            if win is None:
                return None

            def draw(menu, _context):
                col = menu.layout.column()
                col.label(text=note.split(" – ")[0] + ".")
                col.label(text="Your changes are not saved over their project.")
                col.operator_context = "INVOKE_DEFAULT"
                col.operator("fresing.save_as", text="Save As…", icon="FILE_NEW")
            with bpy.context.temp_override(window=win, screen=win.screen):
                wm.popup_menu(draw, title="Not saved: someone has this project open", icon="ERROR")
        except Exception as exc:  # noqa: BLE001
            print(f"Fresing Render: {exc}")
        return None
    bpy.app.timers.register(show, first_interval=0.2)


def _guard(target: str) -> bool:
    """``save_pre``: when someone else has ``target`` open, make Blender's write fail (an empty folder at its temporary
    name ``<target>@``). True when the save will be refused."""
    if bpy.app.background and not GUARD_IN_BACKGROUND[0]:
        return False
    from . import backups
    if backups.saving():
        return False
    info = blocker(target)
    if info is None:
        return False
    tmp = target + "@"
    if not os.path.exists(tmp):
        try:
            os.mkdir(tmp)
        except OSError as exc:
            print(f"Fresing Render: could not stop the save over {os.path.basename(target)}: {exc}")
            return False
        GUARDS.append(tmp)
    elif not os.path.isdir(tmp):
        return False                                 # Blender's own leftover: it writes over that
    REFUSED[0] += 1
    note = save_note(info)
    _say(note)
    _offer_save_as(note)
    return True


def _unguard() -> None:
    while GUARDS:
        tmp = GUARDS.pop()
        try:
            os.rmdir(tmp)                            # only an empty folder: never anything else
        except OSError:
            pass


@persistent
def _before_save(filepath=None, *_args):
    _unguard()
    try:
        _guard(filepath if isinstance(filepath, str) and filepath else bpy.data.filepath)
    except Exception as exc:  # noqa: BLE001 - never break a save by accident
        print(f"Fresing Render: in-use check before saving: {exc}")


@persistent
def _after_save_fail(_dummy=None, *_args):
    _unguard()


def _take(path: str) -> None:
    if not path or bpy.app.background:
        return
    _STATE["other"] = other_user(path)
    if _STATE["other"] is None:
        write(path)
    _STATE["path"] = path


def _heartbeat():
    _unguard()
    path = _STATE.get("path")
    if path and bpy.data.filepath == path:
        other = other_user(path)
        _STATE["other"] = other
        if other is None:
            write(path)
            clear_note("")                  # the colleague is gone: the old "not saved" line is stale
    return HEARTBEAT_SECONDS


@persistent
def _after_load(_dummy=None):
    _unguard()
    _take(bpy.data.filepath)


@persistent
def _before_load(_dummy=None):
    if _STATE.get("path"):
        release(_STATE["path"])
    _STATE.update(path="", other=None)


@persistent
def _after_save(_dummy=None):
    _unguard()
    from . import backups
    if backups.saving():                    # task 0246: an automatic backup leaves the "in use" file alone
        return
    path = bpy.data.filepath
    if path and _STATE.get("said") and blocker(path) is None:
        clear_note()                        # task 0494 (row 4): a good save – the "not saved" line goes
    if not path or bpy.app.background:      # unsaved project (e.g. a copy for the render queue)
        return
    if path != _STATE.get("path"):
        if _STATE.get("path"):
            release(_STATE["path"])         # "Save as": the old file is free again
        _take(path)
    elif _STATE.get("other") is None:
        write(path)


def _let_go() -> None:
    """Take this window's "in use" file away and forget the project (never raises)."""
    path = _STATE.get("path")
    _STATE.update(path="", other=None)
    if path:
        try:
            release(path)
        except Exception:  # noqa: BLE001 - a lock file must never stop the app from closing
            pass


def _at_exit():
    _let_go()


def _handlers():
    h = bpy.app.handlers
    return ((h.load_post, _after_load), (h.load_pre, _before_load), (h.save_post, _after_save),
            (h.save_pre, _before_save), (h.save_post_fail, _after_save_fail))


def register():
    import atexit
    for lst, fn in _handlers():
        if fn not in lst:
            lst.append(fn)
    if not bpy.app.background and not bpy.app.timers.is_registered(_heartbeat):
        bpy.app.timers.register(_heartbeat, first_interval=HEARTBEAT_SECONDS, persistent=True)
    atexit.register(_at_exit)


def unregister():
    """Blender switches the add-on off at File > Quit (and the window's X) and only afterwards runs the ``atexit``
    handlers - which this function takes away. So the lock goes here, not only at exit (task 0394, hunt 9 row 9).
    A crash never gets here: the 15-minute rule (``STALE_SECONDS``) covers that."""
    import atexit
    _let_go()
    _unguard()
    for lst, fn in _handlers():
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_heartbeat):
        bpy.app.timers.unregister(_heartbeat)
    atexit.unregister(_at_exit)
