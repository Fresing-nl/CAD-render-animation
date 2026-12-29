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
* Task 0983: a file already at ``<file>@`` (left by a save that stopped half way) does not let a refused save through any
  more: it is moved aside as "<name> (unfinished save <time>).blend" and named; where neither it can be moved nor a
  folder be made, the colleague's file is first copied beside itself. An empty ``<file>@`` folder left by an app that
  stopped (no save worked any more) is taken away.
* A stale lock (15 minutes, ``STALE_SECONDS``) or this user's own crashed window keeps today's rules (0394):
  ``other_user`` is None, nothing is refused. Automatic backups write elsewhere and are left alone.
* ``in_use_text()`` = the line for the left panel's message row (task 0423), or None.

Task 0522 (user tests F4): **Open read-only.** Opening a project someone else has open shows who and where in a small
window with **Open read-only** (also in the "In use by …" lines of the left panel and 1 Import). Read-only
(``open_read_only``, kept in memory for that file only): ``compat.blocked`` gives ``read_only_note`` – "Read-only – open
by jan on PC-7 since 10:12" –, so Save, backups, the queue and model updates are off; Blender's own save over the file
is refused even after the colleague closed it (``_guard``), and this window never takes the lock. Save As… to another
file ends it (the copy is yours). Opening another project ends it.
"""

from __future__ import annotations

import getpass
import json
import os
import platform
import sys
import time

import bpy
from bpy.app.handlers import persistent

HEARTBEAT_SECONDS = 120
STALE_SECONDS = 15 * 60
_STATE = {"path": "", "other": None, "read_only": None}   # read_only: {"path", "who"} (task 0522)
GUARDS: list = []                       # the "<file>@" folders _guard made (taken away by _unguard)
REFUSED = [0]                           # saves refused (tests, the PC check)
OFFERED = [0]                           # task 0522: "Open read-only" windows shown (real-app test)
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
    if "read_only" in info:
        return f"Opened read-only (open by {info['read_only']}) – not saved: use Save As… to keep your changes"
    return f"In use by {describe(info)} – not saved: use Save As… to keep your changes"


def in_use_text() -> str | None:
    """The left panel's message row (task 0423): "In use by anna on WS-07 since 10:12 – Save As… keeps your changes",
    or None when nobody else has the open project. Cheap (read at every redraw): the heartbeat keeps it current."""
    info = _STATE.get("other")
    if not info or not bpy.data.filepath:
        return None
    return f"In use by {describe(info)} – Save As… keeps your changes"


# ---------------------------------------------------------------------------
# task 0522 (user tests F4): Open read-only
# ---------------------------------------------------------------------------

def read_only() -> dict | None:
    """{"path", "who"} while the open project was opened read-only, else None (a Save As to another file ends it)."""
    st = _STATE.get("read_only")
    if not st:
        return None
    try:
        here = bpy.data.filepath
    except Exception:  # noqa: BLE001
        return None
    return st if here and _same_file(here, st["path"]) else None


def _same_file(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def read_only_title() -> str:
    """"Read-only – open by jan on PC-7 since 10:12" (the line at the top of the left panel and 1 Import), or ""."""
    st = read_only()
    return f"Read-only – open by {st['who']}" if st else ""


def read_only_note() -> str:
    """The plain reason a write must not happen while read-only ("" = not read-only)."""
    title = read_only_title()
    return f"{title}. Saving is off: Save As… makes your own copy to work on" if title else ""


def open_read_only(path: str | None = None) -> str:
    """Make the open project read-only while someone else has it open (the "In use by …" message's button). Returns
    the note ("" = nobody else has it: nothing changed)."""
    path = path if path is not None else bpy.data.filepath
    info = _STATE.get("other") if path and path == _STATE.get("path") else None
    if info is None and path:
        info = other_user(path)
    if not path or info is None:
        return ""
    _STATE["read_only"] = {"path": path, "who": describe(info)}
    note = read_only_note()
    _say(note)
    return note


def offer_read_only(info: dict) -> None:
    """When a project a colleague has open is opened: a small window with who and where, Open read-only and Keep
    working (Save As… later keeps your changes)."""
    if bpy.app.background or not info:
        return
    who = describe(info)

    def show():
        try:
            if read_only() or _STATE.get("other") is None:
                return None
            wm = bpy.context.window_manager
            win = wm.windows[0] if wm and wm.windows else None
            if win is None:
                return None

            def draw(menu, _context):
                col = menu.layout.column()
                col.label(text=f"{who[:1].upper()}{who[1:]} has this project open.")
                col.label(text="Open read-only to look without saving over their file,")
                col.label(text="or keep working and use Save As… for your changes.")
                col.operator_context = "EXEC_DEFAULT"
                col.operator("fresing.open_read_only", icon="LOCKED")
            with bpy.context.temp_override(window=win, screen=win.screen):
                wm.popup_menu(draw, title="In use by someone else", icon="ERROR")
            OFFERED[0] += 1
        except Exception as exc:  # noqa: BLE001
            print(f"Fresing Render: {exc}")
        return None
    try:
        bpy.app.timers.register(show, first_interval=1.2)
    except Exception:  # noqa: BLE001
        pass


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
    ro = read_only()
    if info is None and ro is not None and target and _same_file(target, ro["path"]):
        info = {"read_only": ro["who"]}            # task 0522: opened read-only – never saved over, whoever left
    if info is None:
        return False
    left = ""
    try:
        left = _stop_write(target + "@")
    except OSError as exc:
        print(f"Fresing Render: could not stop the save over {os.path.basename(target)}: {exc}")
        _hold(target)
        _keep_theirs(target, info)
        return False
    REFUSED[0] += 1
    note = save_note(info)
    if left:
        note += f". A save that stopped half way was left there: it is kept as {left}"
    _say(note)
    _offer_save_as(note)
    return True


HELD: list = []                         # the project files ``_hold`` keeps open (closed by _unguard)
STILL_SECONDS = 2.0                     # a "<file>@" that did not change for so long is no running save
PATIENCE = 60.0                         # … and so long a running save is waited for


def _hold(target: str) -> None:
    """Windows does not replace a file that is open: while this holds it, Blender's save fails at its last step (elsewhere
    this does nothing). Only where the save could not be stopped before it began."""
    if sys.platform != "win32":
        return
    try:
        HELD.append(open(target, "rb"))  # noqa: SIM115 - closed by _unguard
    except OSError:
        pass


LEFT_ALONE = 60.0                       # seconds: an empty "<file>@" folder older than this is no other window's guard


def _stop_write(tmp: str) -> str:
    """Make Blender's write to ``tmp`` fail: an empty folder there. A file that is there already is moved aside first –
    once it is still (a colleague's own save writes to this very name and is done in a moment). Returns the name it was
    given ("" = nothing was there); ``OSError`` when it could not be done."""
    left, until = "", time.time() + PATIENCE
    while time.time() < until:
        try:
            os.mkdir(tmp)
            GUARDS.append(tmp)
            return left
        except FileExistsError:
            if os.path.isdir(tmp):
                return left
        if _still(tmp):
            left = _move_aside(tmp) or left
    raise FileExistsError(f"{os.path.basename(tmp)} is in the way")


def _still(path: str) -> bool:
    """Is this file there and not being written? Watched for ``STILL_SECONDS`` (its own time says nothing: a file server's
    clock may be off)."""
    try:
        a = os.stat(path)
        until = time.time() + STILL_SECONDS
        while time.time() < until:
            time.sleep(0.25)
            b = os.stat(path)
            if (a.st_size, a.st_mtime_ns) != (b.st_size, b.st_mtime_ns):
                return False
    except OSError:
        return False
    return True


def _move_aside(tmp: str) -> str:
    """Give Blender's leftover ``<name>.blend@`` a name of its own beside the project. Returns that name ("" = it was
    gone before)."""
    base = tmp[:-1]
    stem = base[:-6] if base.lower().endswith(".blend") else base
    try:
        at = time.strftime("%Y-%m-%d %H-%M", time.localtime(os.path.getmtime(tmp)))
    except OSError:
        return ""
    n = 1
    while True:
        aside = f"{stem} (unfinished save {at}{f' {n}' if n > 1 else ''}).blend"
        if not os.path.lexists(aside):
            break
        n += 1
    try:
        os.rename(tmp, aside)
    except FileNotFoundError:
        return ""
    return os.path.basename(aside)


def _keep_theirs(target: str, info: dict) -> None:
    """The save cannot be stopped here (a share where no folder can be made): the file it writes over is copied beside
    itself first, and the message says where."""
    import datetime
    from ..core import backups as core
    if not os.path.isfile(target):
        return
    at = datetime.datetime.fromtimestamp(os.path.getmtime(target)).strftime("%Y-%m-%d %H-%M")
    stem, n = os.path.splitext(target)[0], 1
    while True:
        kept = f"{stem} (before your save {at}{f' {n}' if n > 1 else ''}).blend"
        if not os.path.lexists(kept):
            break
        n += 1
    who = f"open by {info['read_only']}" if "read_only" in info else f"in use by {describe(info)}"
    try:
        core.copy_new(target, kept)
        _say(f"This project is {who}, and your save could not be stopped: the file as it was is kept as "
             f"{os.path.basename(kept)}")
    except OSError as exc:
        _say(f"This project is {who}, and your save could not be stopped nor the file kept ({exc})")


def _clear_left(target: str) -> None:
    """An empty "<file>@" folder that an app left when it stopped: no save of this project would work any more."""
    tmp = (target or "") + "@"
    try:
        if target and tmp not in GUARDS and os.path.isdir(tmp) and time.time() - os.path.getmtime(tmp) > LEFT_ALONE:
            os.rmdir(tmp)                            # only an empty one
    except OSError:
        pass


def _refuse(target: str, note: str) -> None:
    """Make the save that is about to run fail, and say why."""
    try:
        _stop_write(target + "@")
    except OSError:
        _hold(target)
    REFUSED[0] += 1
    _say(note)
    _offer_save_as(note)


def _keep_changed(target: str) -> None:
    """Task 0983: someone saved this project since it was opened here, and is gone again: their version is kept as a backup
    before this save writes over it. Where it cannot be kept, the save is refused."""
    from . import backups
    try:
        backups.keep_changed(target)
    except Exception as exc:  # noqa: BLE001
        _refuse(target, f"Not saved: {os.path.basename(target)} was changed by someone else since you opened it, and "
                        f"their version could not be kept ({exc}) – use Save As… to keep your changes")


def _unguard() -> None:
    while HELD:
        HELD.pop().close()
    while GUARDS:
        tmp = GUARDS.pop()
        try:
            os.rmdir(tmp)                            # only an empty folder: never anything else
        except OSError:
            pass


@persistent
def _before_save(filepath=None, *_args):
    _unguard()
    target = filepath if isinstance(filepath, str) and filepath else bpy.data.filepath
    try:
        _clear_left(target)
        if not _guard(target):
            from . import backups
            why = backups.before_save(target)
            if why:
                _refuse(target, why)
            else:
                _keep_changed(target)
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
        if read_only() is None:            # task 0522: a read-only window never holds the lock
            write(path)
    else:
        offer_read_only(_STATE["other"])   # task 0522 (F4): who and where, Open read-only
    _STATE["path"] = path


def _heartbeat():
    _unguard()
    path = _STATE.get("path")
    if path and bpy.data.filepath == path:
        other = other_user(path)
        _STATE["other"] = other
        if other is None and read_only() is None:
            write(path)
            clear_note("")                  # the colleague is gone: the old "not saved" line is stale
    return HEARTBEAT_SECONDS


@persistent
def _after_load(_dummy=None):
    _unguard()
    _take(bpy.data.filepath)


@persistent
def _before_load(_dummy=None):
    _STATE["before_load"] = (_STATE.get("path"), _STATE.get("read_only"))
    if _STATE.get("path"):
        release(_STATE["path"])
    _STATE.update(path="", other=None, read_only=None)


@persistent
def _after_load_fail(_dummy=None, *_args):
    """Task 0983: the file did not open, so the project that was open still is: it is "in use" again (a colleague could
    open it and save over it), and one opened read-only stays read-only."""
    path, read_only_was = _STATE.pop("before_load", None) or ("", None)
    _STATE["read_only"] = read_only_was               # (read_only() asks whether it is still that file)
    if path and bpy.data.filepath == path:
        _take(path)


@persistent
def _after_save(_dummy=None):
    _unguard()
    from . import backups
    if backups.saving():                    # task 0246: an automatic backup leaves the "in use" file alone
        return
    path = bpy.data.filepath
    ro_state = _STATE.get("read_only")
    if path and ro_state and not _same_file(path, ro_state["path"]):
        # task 0560 (0550 row 15): Save As from a read-only project – my own file now: read-only ends, the red
        # strip, the "Read-only" line and the lock of the other file are let go
        _STATE.update(read_only=None, other=None)
        _STATE["said"] = ""
        for sc in bpy.data.scenes:
            try:
                msg = sc.fresing.last_message
                if sc.library is None and (msg.startswith("Read-only") or msg.startswith("Opened read-only")
                                           or msg.startswith("In use by")):
                    sc.fresing.last_message = f"Saved as {os.path.basename(path)}"
            except Exception:  # noqa: BLE001
                pass
        _redraw()
    elif path and _STATE.get("said") and blocker(path) is None:
        clear_note()                        # task 0494 (row 4): a good save – the "not saved" line goes
    if not path or bpy.app.background:      # unsaved project (e.g. a copy for the render queue)
        return
    if path != _STATE.get("path"):
        if _STATE.get("path"):
            release(_STATE["path"])         # "Save as": the old file is free again
        _take(path)
    elif _STATE.get("other") is None and read_only() is None:
        write(path)


def _redraw() -> None:
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    except Exception:  # noqa: BLE001
        pass


def _let_go() -> None:
    """Take this window's "in use" file away and forget the project (never raises)."""
    path = _STATE.get("path")
    _STATE.update(path="", other=None, read_only=None)
    if path:
        try:
            release(path)
        except Exception:  # noqa: BLE001 - a lock file must never stop the app from closing
            pass


def hand_over() -> None:
    """Task 0832: this window is about to close and another takes the open project over (the restart after a crash):
    take the "in use" file away now, not when Blender has finished closing."""
    path = _STATE.get("path", "")
    _let_go()
    _STATE["handed"] = path


def take_back() -> None:
    """The other window did not start: the project is this window's again."""
    path = _STATE.pop("handed", "")
    if path:
        _take(path)


def _at_exit():
    _let_go()


def _handlers():
    h = bpy.app.handlers
    return ((h.load_post, _after_load), (h.load_pre, _before_load), (h.load_post_fail, _after_load_fail),
            (h.save_post, _after_save),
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
