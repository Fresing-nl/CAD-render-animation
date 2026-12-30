"""Installs a downloaded update while Fresing Render is closed, then starts the app again.

The app (``blender/updates.py``) downloads and checks the new extension zip, copies this file
to a folder of its own (the extension folder itself is replaced during the update), writes a
plan next to it and starts it with Blender's own Python:

    python -I update_helper.py <plan.json>

Plan (JSON): blender (blender program), wait_pid (the app's process), zip, expected_version,
old_version, repo (extension repository the app is installed in, e.g. "user_default"),
ext_dir (installed extension folder), template_dir (installed app template, "" = none),
restart (command line to start the app again, [] = none), status_file, log_file, progress_file (task 0520: the
small progress file the update's own window follows, ``update_window.py``; "" = none).

Steps: wait until the app has closed, and every other Blender of the same install (a second window, a
queued render, the PC check) -> copy the installed extension and the app template to a backup (task 0944: no
backup, no update) and a note that says so (task 0973, ``not_put_back.json``) -> ``blender --command extension install-file`` (Blender's own installer: unpacks next to the
old version, then swaps) -> check the installed version: anything but the expected one (none, another, an
installer that stopped) puts the backup back, the app template too -> copy the app template that ships inside the
new extension, all of its files or none -> throw the backup away -> write the status file the app shows at its
next start -> start the app again (also when something failed: the old version still works).

The note (task 0973) stands from before the installer starts until the new version, or the old one put back, is proved
whole: every file of it with the content it should have. A helper that is stopped anywhere in between (power cut, Task
Manager) leaves it, and the next one to start reads it first and mends (``settle``): the next update, Install.bat
(``update_helper.py --here <folder> <extension> <app template>``), the app itself (``start_mend``: the app closes, a plan
with "mend" puts the whole version back, the app opens again) and, when the extension does not start any more, the app
template, which runs the copy of this file beside the note.

Plain Python, no Blender modules: it runs while Blender is closed.
"""

from __future__ import annotations

import datetime
import errno
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time

TEMPLATE_FILES_DIR = "app_template_files"     # inside the extension: the app template of that version
WAIT_SECONDS = 300                            # for the app to close
INSTALL_SECONDS = 900
RETRY_WAITS = (3.0, 5.0, 8.0)                 # seconds before each new try of Blender's installer
BUSY_FILE = "installing.json"                 # next to the status file while the helper works
BACKUP_DIR = "backup"                         # next to the status file: the old extension during the install
LAYOUT_BACKUP = "app_template"                # in the backup folder, beside the old extension: the old app template
NOT_PUT_BACK = "not_put_back.json"            # in the backup folder: a safety copy lies here, the installed version may be half
KEPT_DIR = "kept"                             # in the backup folder: a copy whose place another installer's version took
MEND_AGAIN_SECONDS = 600.0                    # the app closes itself for a repair once in this time at most
SYNC_SECONDS = 20.0                           # at most this long for writing a folder through to the disk
LOCK_OLD_SECONDS = 60.0                       # a lock of Blender's installer older than this is left over from a killed one
RESTORE_WAITS = (1.0, 3.0, 6.0)               # seconds before each new try to put the old version back
# a busy file older than this is left over from a helper that was killed (power cut, log-off): the longest a
# helper can take is the wait for other Blenders (before the backup, after it and before each new try), every try of
# the installer, the backup and a margin
BUSY_MAX_SECONDS = (len(RETRY_WAITS) + 3) * WAIT_SECONDS + INSTALL_SECONDS * (len(RETRY_WAITS) + 1) + sum(RETRY_WAITS) + 600
BLENDER_NAMES = ("blender.exe", "blender", "fresing render.exe")   # the programs a helper waits for (task 0177: the
#                                                                    app's own copy of blender.exe, winexe.py)

# Windows process flags
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def _log(plan: dict, text: str) -> None:
    """The log file is what counts (UTF-8). The console may not print every character (a hidden
    console's code page): printing never stops the update."""
    line = f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  {text}"
    try:
        print(line, flush=True)
    except Exception:  # noqa: BLE001 - UnicodeEncodeError, a closed stdout
        pass
    path = plan.get("log_file")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


# ---------------------------------------------------------------------------
# waiting for the app to close
# ---------------------------------------------------------------------------

_K32: list = []


def _kernel32():
    if _K32:
        return _K32[0]
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k.GetExitCodeProcess.restype = wintypes.BOOL
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.WaitForSingleObject.restype = wintypes.DWORD
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                             ctypes.POINTER(wintypes.DWORD)]
    k.QueryFullProcessImageNameW.restype = wintypes.BOOL
    k.K32EnumProcesses.argtypes = [ctypes.POINTER(wintypes.DWORD), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    k.K32EnumProcesses.restype = wintypes.BOOL
    _K32.append(k)
    return k


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        k = _kernel32()
        handle = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() != 87             # ERROR_INVALID_PARAMETER: no such process
        try:
            code = wintypes.DWORD()
            if not k.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259                         # STILL_ACTIVE
        finally:
            k.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    try:                                   # our own child that has ended (tests)
        done, _ = os.waitpid(pid, os.WNOHANG)
        return done == 0
    except ChildProcessError:
        pass
    except OSError:
        pass
    try:                                   # Linux: a zombie has ended
        with open(f"/proc/{pid}/stat", encoding="ascii", errors="replace") as fh:
            return fh.read().rsplit(")", 1)[-1].split()[0] != "Z"
    except (OSError, IndexError):
        return True


def process_image(pid: int) -> str:
    """The program file a running process was started from ('' when there is no such process or it cannot be
    read, e.g. another user's process)."""
    if pid <= 0:
        return ""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        try:
            k = _kernel32()
            handle = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
            if not handle:
                return ""
            try:
                buf = ctypes.create_unicode_buffer(32768)
                size = wintypes.DWORD(len(buf))
                if not k.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                    return ""
                return buf.value
            finally:
                k.CloseHandle(handle)
        except (OSError, AttributeError):
            return ""
    try:
        return os.readlink(f"/proc/{pid}/exe")
    except OSError:
        return ""


def _all_pids() -> list[int]:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        try:
            k = _kernel32()
            n = 4096
            while True:
                arr = (wintypes.DWORD * n)()
                got = wintypes.DWORD()
                if not k.K32EnumProcesses(arr, ctypes.sizeof(arr), ctypes.byref(got)):
                    return []
                count = got.value // ctypes.sizeof(wintypes.DWORD)
                if count < n:
                    return [int(p) for p in arr[:count]]
                n *= 2
        except (OSError, AttributeError):
            return []
    try:
        return [int(d) for d in os.listdir("/proc") if d.isdigit()]
    except OSError:
        return []


def _long_path(path: str) -> str:
    """Windows: the long spelling of a path (8.3 short names like PROGRA~1 written out), case as stored.
    Returns the path unchanged when it cannot be asked (Linux, a path that does not exist)."""
    if sys.platform != "win32":
        return path
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(32768)
        n = ctypes.windll.kernel32.GetLongPathNameW(path, buf, len(buf))
        return buf.value if 0 < n < len(buf) else path
    except (OSError, AttributeError):
        return path


def _norm(path: str) -> str:
    # Windows: the names as the system reports them, short 8.3 names written out (no realpath: it opens every
    # file); Linux: links resolved
    if sys.platform == "win32":
        return os.path.normcase(os.path.abspath(_long_path(os.path.abspath(path))))
    return os.path.normcase(os.path.realpath(path))


def _identity(path: str):
    """(volume, file index) of a file or folder: the same thing under any spelling, also a ``subst`` drive
    letter or a link. None when it cannot be asked."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (st.st_dev, st.st_ino) if st.st_ino else None


def same_place(a: str, b: str) -> bool:
    """Do two paths name the same file or folder: same normalised long spelling, or same file identity."""
    if not a or not b:
        return False
    if _norm(a) == _norm(b):
        return True
    ia, ib = _identity(a), _identity(b)
    return ia is not None and ia == ib


def is_inside(path: str, root: str, depth: int = 8) -> bool:
    """Is ``path`` inside the folder ``root`` (any spelling, also a ``subst`` drive): by the normalised names
    first, then by looking for ``root``'s identity among the first ``depth`` parent folders of ``path``."""
    if not path or not root:
        return False
    base = _norm(root).rstrip("\\/") + os.sep
    if _norm(path).startswith(base):
        return True
    want = _identity(root)
    if want is None:
        return False
    cur = os.path.dirname(os.path.abspath(path))
    for _ in range(depth):
        if _identity(cur) == want:
            return True
        up = os.path.dirname(cur)
        if up == cur:
            break
        cur = up
    return False


def other_blenders(install_dir: str, exclude=()) -> list[int]:
    """Running Blenders started from ``install_dir`` (the app's own Blender folder), apart from ``exclude`` and
    this process: a second app window, a queued render, the PC check. As Install.bat checks. Matches by long
    spelling and by file identity, so 8.3 short names and ``subst`` drives are found too (task 0060)."""
    if not install_dir:
        return []
    skip = {int(p) for p in exclude if p} | {os.getpid()}
    found = []
    for pid in _all_pids():
        if pid in skip:
            continue
        image = process_image(pid)
        if not image or os.path.basename(image).lower() not in BLENDER_NAMES:
            continue
        if is_inside(image, install_dir) and pid_alive(pid):
            found.append(pid)
    return sorted(found)


def _wait_windows(pid: int, seconds: float):
    """Windows: hold the process once and wait on it (no mix-up with a new process that gets the same
    number). True/False, or None when the process cannot be held (then the caller polls)."""
    import ctypes
    k = _kernel32()
    handle = k.OpenProcess(0x00100000 | 0x1000, False, pid)     # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return True if ctypes.get_last_error() == 87 else None
    try:
        return k.WaitForSingleObject(handle, int(seconds * 1000)) == 0      # WAIT_OBJECT_0
    finally:
        k.CloseHandle(handle)


def wait_for_exit(pid: int, seconds: float, poll: float = 0.25) -> bool:
    if sys.platform == "win32":
        done = _wait_windows(pid, seconds)
        if done is not None:
            return done
    end = time.time() + seconds
    while time.time() < end:
        if not pid_alive(pid):
            return True
        time.sleep(poll)
    return not pid_alive(pid)


# ---------------------------------------------------------------------------
# install
# ---------------------------------------------------------------------------

def installed_version(ext_dir: str) -> str:
    """The version in ``ext_dir``, '' when there is none. Read again for ~1 s when the file is there but held."""
    for attempt in range(5):
        try:
            with open(os.path.join(ext_dir, "blender_manifest.toml"), encoding="utf-8", errors="replace") as fh:
                m = re.search(r'^version\s*=\s*"([^"]+)"', fh.read(), re.M)
            return m.group(1) if m else ""
        except (FileNotFoundError, NotADirectoryError):
            return ""
        except OSError:
            time.sleep(0.1 * (attempt + 1))
    return ""


def _child_flags() -> int:
    return CREATE_NO_WINDOW if sys.platform == "win32" else 0


def _kill_tree(plan: dict, proc) -> None:
    """End a program with every program it started: Blender's installer unpacks in a second program (its Python), which
    would go on and swap the files later."""
    try:
        if sys.platform == "win32":
            done = subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
                                  creationflags=_child_flags())
            if done.returncode:
                _log(plan, f"taskkill ended with code {done.returncode}: a part of the installer may still run")
        else:
            os.killpg(proc.pid, 9)
    except (OSError, subprocess.SubprocessError):
        pass
    for end in (proc.kill, lambda: proc.wait(timeout=30)):
        try:
            end()
        except (OSError, subprocess.SubprocessError):
            pass


def _run_limited(plan: dict, cmd: list[str], cwd: str, seconds: float) -> tuple[int | None, str]:
    """Run a program for at most ``seconds``: (exit code, its output); None = it was ended because it took longer. The
    output goes to a file, never a pipe: a pipe stays open as long as any program started by it lives, and then the
    limit is none."""
    try:
        out = tempfile.TemporaryFile()
    except OSError:                                          # no room for it: the output is lost, the install is not
        out = None
    try:
        proc = subprocess.Popen(cmd, stdout=out or subprocess.DEVNULL, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, cwd=cwd, creationflags=_child_flags(),
                                start_new_session=sys.platform != "win32")
        try:
            code = proc.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            _kill_tree(plan, proc)
            code = None
        text = ""
        if out is not None:
            try:
                out.seek(0)
                text = out.read().decode("utf-8", "replace")        # (the log file is UTF-8)
            except OSError:
                pass
        return code, text
    finally:
        if out is not None:
            out.close()


def drop_lock(plan: dict, older: float = LOCK_OLD_SECONDS) -> None:
    """Blender's installer locks the extension folder with a file. One that was ended half-way (the time limit, a power
    cut) leaves it, and Blender then refuses every later install ("lock is held by other session"). Only asked once no
    other Blender of the install runs; a lock younger than ``older`` seconds is left alone."""
    path = _lock_path(plan["ext_dir"])
    try:
        if time.time() - os.path.getmtime(path) >= older:
            os.remove(path)
            _log(plan, "an old lock of Blender's installer was removed")
    except OSError:
        pass


def _lock_path(ext_dir: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(ext_dir)), ".blender_ext", "index.lock")


def installer_at_work(ext_dir: str) -> bool:
    """May Blender's installer of a stopped update still be going on? Its second program, which unpacks, outlives it and is
    called "python": only its lock tells (task 0973)."""
    try:
        return abs(time.time() - os.path.getmtime(_lock_path(ext_dir))) < LOCK_OLD_SECONDS
    except OSError:
        return False


def _wait_for_installer(plan: dict) -> None:
    """No other Blender runs: a fresh lock is that second program's, or left by a kill. Wait until it is gone or old, then
    take it away: Blender's installer (Install.bat's too) refuses to work beside it."""
    if installer_at_work(plan["ext_dir"]):
        _log(plan, "Blender's installer may still be at work (its lock is new): waiting a minute at most")
    for _ in range(int(LOCK_OLD_SECONDS) + 1):
        if not installer_at_work(plan["ext_dir"]):
            break
        time.sleep(1.0)
    drop_lock(plan, 0.0)


def _installer_left(ext_dir: str) -> list[str]:
    """What Blender's installer leaves beside the extension when it is ended: the old folder moved aside, the new one half
    unpacked (some 100 MB each)."""
    parent, base = os.path.split(os.path.abspath(ext_dir))
    return [os.path.join(parent, base + "@"), os.path.join(parent, f".{base}.~temp~")]


def not_switched_on(text: str, ext_dir: str) -> bool:
    """Did Blender say that it could not switch on the new extension in ``ext_dir``? It may still end with exit code 0
    (another add-on's trouble does not count)."""
    folder = os.path.normcase(os.path.normpath(ext_dir)) + os.sep
    done = list(re.finditer(r"^\s*STATUS (Reinstalled|Installed) .*$", text, re.M))
    for line in (text[done[-1].end():] if done else "").splitlines():       # before it: the old version's own trouble
        head, found, path = line.partition("Exception in module register():")
        if found and os.path.normcase(os.path.normpath(path.strip())).startswith(folder):
            return True
    return False


def installed_in_words(text: str) -> bool:
    """Blender's own "STATUS Reinstalled …" without any error line."""
    return bool(re.search(r"^\s*STATUS (Reinstalled|Installed) ", text, re.M)) and not re.search(
        r"^\s*(Error\b|Exception\b|Traceback\b)", text, re.M)


def run_install(plan: dict) -> tuple[bool, str]:
    cmd = [plan["blender"], "--command", "extension", "install-file", "-r", plan.get("repo") or "user_default",
           "-e", plan["zip"]]
    drop_lock(plan)
    _log(plan, "running: " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    seconds = float(plan.get("install_seconds") or INSTALL_SECONDS)
    try:
        code, text = _run_limited(plan, cmd, os.path.dirname(os.path.abspath(plan["zip"])), seconds)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"Blender could not be started to install the update ({exc})"
    for line in text.splitlines():
        _log(plan, "   " + line)
    if code is None:
        plan["_no_retry"] = True                 # what took this long once takes as long again: the user waits
        # what it was unpacking: room on the disk, and a part that still runs has nothing left to swap in
        _remove_tree(plan["ext_dir"].rstrip("\\/") + "@")
        drop_lock(plan, 0.0)                     # (its holder was just ended)
        return False, f"Blender's installer had not finished after {max(1, round(seconds / 60))} min and was stopped"
    if not_switched_on(text, plan["ext_dir"]):
        return False, "the new version does not start on this PC"
    if code != 0 and installed_in_words(text):   # an add-on or a driver that crashes while Blender closes
        _log(plan, f"Blender ended with code {code} after the install was done")
        return True, ""
    if code != 0:
        return False, f"Blender's installer stopped with exit code {code}"
    return True, ""


def _replace(tmp: str, path: str, tries: int = 8) -> None:
    """``os.replace``, tried again for about 1.5 s: Windows refuses it while another program (a virus scanner, a
    reader) holds the file for a moment."""
    for attempt in range(tries):
        try:
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == tries - 1:
                raise
            _writable(path)
            time.sleep(min(0.3, 0.05 * (attempt + 1)))


def _writable(path: str) -> None:
    """Windows never replaces or deletes a file marked read-only: take the mark off."""
    try:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE | (os.stat(path).st_mode & 0o777))
    except OSError:
        pass


def _drop(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def _write_files(folder: str, files: list) -> None:
    """Write ``files`` = [(name, new bytes or None = delete, old bytes or None = was not there)] into ``folder``: all of
    them or none (task 0944). First every new file beside the old one, then the swaps; when one is refused, the ones
    already swapped get their old content back and the error is raised."""
    staged, done = [], []
    try:
        for name, new, _old in files:
            if new is not None:
                tmp = os.path.join(folder, name) + ".new"
                staged.append(tmp)
                with open(tmp, "wb") as fh:
                    fh.write(new)
        for name, new, old in files:
            path = os.path.join(folder, name)
            if new is None:
                _writable(path)
                os.remove(path)
            else:
                _replace(path + ".new", path)
            done.append((path, old))
    except Exception:  # noqa: BLE001 - whatever stopped it: never half old, half new
        for path, old in done:
            try:
                if old is None:
                    os.remove(path)
                else:
                    with open(path + ".new", "wb") as fh:
                        fh.write(old)
                    _replace(path + ".new", path)
            except OSError:
                pass
        for tmp in staged:
            _drop(tmp)
        raise


def _read(path: str) -> bytes | None:
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as fh:
        return fh.read()


def copy_template(src: str, dst: str, failed: list | None = None) -> list[str]:
    """Copy the app template files from ``src`` over ``dst`` where they differ – all of them or none, so the layout
    is never half old, half new (task 0944); returns the names copied. What went wrong is added to ``failed`` in
    words. Old compiled files (__pycache__) in ``dst`` are removed with any change."""
    if not os.path.isdir(src):
        return []
    files = []
    try:
        os.makedirs(dst, exist_ok=True)
        for name in sorted(os.listdir(src)):
            new = None if name.endswith(".pyc") else _read(os.path.join(src, name))
            if new is None:
                continue
            old = _read(os.path.join(dst, name))
            if old != new:
                files.append((name, new, old))
        _write_files(dst, files)
    except OSError as exc:
        if failed is not None:
            failed.append(reason(exc))
        return []
    if files:
        shutil.rmtree(os.path.join(dst, "__pycache__"), ignore_errors=True)
    return [name for name, _new, _old in files]


def disk_full(exc: BaseException) -> bool:
    """Is it the disk that is full? (``shutil.copytree`` gathers the errors of its files as texts.)"""
    if getattr(exc, "winerror", None) in (39, 112) or getattr(exc, "errno", None) in (
            errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)):
        return True
    return isinstance(exc, shutil.Error) and any(
        t in str(exc) for t in ("[Errno 28]", "[WinError 112]", "[WinError 39]", os.strerror(errno.ENOSPC)))


def reason(exc: BaseException) -> str:
    """An error of the disk in a few plain words."""
    if disk_full(exc):
        return "the disk is full"
    if isinstance(exc, shutil.Error) and exc.args and isinstance(exc.args[0], list) and exc.args[0]:
        name, _to, why = exc.args[0][0]              # the first file that could not be copied
        return f"{os.path.basename(str(name))}: {why}"
    if isinstance(exc, PermissionError):
        return f"Windows does not allow it: {exc.filename}" if sys.platform == "win32" and exc.filename else str(exc)
    return str(exc) or type(exc).__name__


def restart(plan: dict) -> str:
    """Start the app again, once (also when called a second time after an error). A program that cannot be started
    (gone, or blocked by Windows) does not leave the user without the app: Blender's own program is tried next
    (task 0944)."""
    cmd = list(plan.get("restart") or [])
    if not cmd or plan.get("_restarted"):
        return ""
    plan["_restarted"] = True
    own = plan.get("blender") or cmd[0]
    for program in (cmd[0], own):
        try:
            return _popen(plan, [program] + cmd[1:])
        except Exception as exc:  # noqa: BLE001
            _log(plan, f"{program} could not be started ({exc}): trying {own}")
            time.sleep(1.0)
    return _popen(plan, [own] + cmd[1:])


def _popen(plan: dict, cmd: list[str]) -> str:
    kwargs = dict(cwd=os.path.dirname(os.path.abspath(cmd[0])) or None, stdin=subprocess.DEVNULL,
                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    if sys.platform == "win32":
        base = CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        try:
            proc = subprocess.Popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kwargs)
        except OSError:              # a job that does not allow breaking away
            proc = subprocess.Popen(cmd, creationflags=base, **kwargs)
    else:
        proc = subprocess.Popen(cmd, start_new_session=True, **kwargs)
    plan["_restart_pid"] = proc.pid
    return " ".join(cmd)


APP_FIND_SECONDS = 20.0


def app_started(plan: dict) -> int:
    """Task 0662: the process of the app started again – the program the helper started (Blender, "Fresing
    Render.exe"), or, after ``blender-launcher.exe`` (it starts Blender and ends), the first new Blender of the
    install that shows up within ``APP_FIND_SECONDS``. 0 when none is found."""
    pid = int(plan.get("_restart_pid") or 0)
    program = os.path.basename((plan.get("restart") or [""])[0]).lower()
    if "launcher" not in program:                  # the app itself (or a test's stand-in)
        return pid if pid and pid_alive(pid) else 0
    install_dir = os.path.dirname(os.path.abspath(plan.get("blender") or ""))
    if not plan.get("blender"):
        return 0
    old = {int(plan.get("wait_pid") or 0)}
    end = time.time() + float(plan.get("app_find_seconds", APP_FIND_SECONDS))
    while True:
        found = [p for p in other_blenders(install_dir) if p not in old]
        if found:
            return min(found)
        if time.time() >= end:
            return 0
        time.sleep(0.5)


def note_restart(plan: dict) -> None:
    """Task 0662: tell the update's window which process is the app started again (``app_pid``) and since when
    (``restarted``): the window closes once that app runs, even when the app's own "up" never reaches it. Written
    only while the stage is still the helper's last one – never over the app's "up"."""
    path = plan.get("progress_file") or ""
    if not path or plan.get("_stage") != "starting":
        return
    pid = app_started(plan)
    if not pid:
        _log(plan, "the app started again was not found among the running programs")
        return
    with _PROGRESS_LOCK:
        _progress(plan, path, "starting", {"app_pid": pid, "restarted": float(plan.get("_restart_t") or time.time())},
                  only_if="starting")


def _busy_path(plan: dict) -> str:
    st = plan.get("status_file") or ""
    return os.path.join(os.path.dirname(st), BUSY_FILE) if st else ""


def mark_busy(plan: dict, busy: bool) -> bool:
    """While the helper works, a file says so: an app started meanwhile (Desktop icon) tells the user to
    wait instead of starting on half-installed files. False: another helper is at work (two of them would share the
    backup and take each other's version away, task 0944)."""
    path = _busy_path(plan)
    if not path:
        return True
    if not busy:
        for attempt in range(5):
            try:
                os.remove(path)
                return True
            except FileNotFoundError:
                return True
            except OSError:
                time.sleep(0.1 * (attempt + 1))
        try:                                      # it cannot be deleted: at least it says "no helper"
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("{}")
        except OSError:
            pass
        return True
    note = json.dumps({"pid": os.getpid(), "to": plan.get("expected_version", ""), "started": time.time(),
                       "exe": sys.executable})
    for _attempt in range(30):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _create_new(path, note)
            plan["_busy"] = True
            return True
        except FileExistsError:
            other = busy_helper(path)                                  # deletes one that is left over
            if other is not None and int(other.get("pid") or 0) != os.getpid():
                return False
            if other is None and _fresh_and_unreadable(path):          # held for a moment: look again
                time.sleep(0.5)
                continue
            _drop(path)
        except OSError:
            break
    plan["_busy"] = True
    return True         # no note can be written, or nobody could read it for 15 s: that never stopped an update


def _create_new(path: str, text: str) -> None:
    """Make the file ``path`` with its whole content in one step; FileExistsError when it is there. Nobody ever sees it
    empty."""
    tmp = f"{path}.{os.getpid()}.new"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        if sys.platform == "win32":
            os.rename(tmp, path)                  # refuses an existing file on Windows
        else:
            os.link(tmp, path)
    finally:
        _drop(tmp)


def _fresh_and_unreadable(path: str) -> bool:
    try:
        if time.time() - os.path.getmtime(path) > 10.0:
            return False
        with open(path, encoding="utf-8") as fh:
            json.load(fh)
        return False
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True


def busy_helper(path: str, now: float | None = None) -> dict | None:
    """What the busy file ``path`` says when a helper is really installing right now, else None. A file left by
    a helper that was killed (power cut, log-off, virus scanner) is deleted: it is older than a helper can
    take, or its process number now belongs to another program (Windows reuses them)."""
    try:
        with open(path, encoding="utf-8") as fh:
            info = json.load(fh)
        pid = int(info.get("pid", 0))
    except (OSError, ValueError, TypeError, AttributeError):
        return None
    now = time.time() if now is None else now
    try:
        started = float(info.get("started") or os.path.getmtime(path))     # older helpers wrote no time
    except (OSError, TypeError, ValueError):
        started = 0.0
    stale = ""
    if not pid_alive(pid):
        stale = "its helper has ended"
    elif now - started > BUSY_MAX_SECONDS:
        stale = f"it is {(now - started) / 60:.0f} min old"
    else:
        # the helper and the app run as the same user, so the helper's program can always be read: a number that
        # cannot be read (a system service after a restart) or that is another program is not the helper
        image = process_image(pid)
        want = info.get("exe") or ""
        if not image:
            stale = f"process {pid} is not the update helper"
        elif want and not same_place(image, want):
            stale = f"process {pid} is now {os.path.basename(image)}"
        elif not want and not os.path.basename(image).lower().startswith("python"):
            stale = f"process {pid} is now {os.path.basename(image)}"
    if stale:
        try:
            os.remove(path)
        except OSError:
            pass
        print(f"Fresing Render: an old update note was removed ({stale})")
        return None
    return info


def progress(plan: dict, stage: str, **fields) -> None:
    """Task 0520: tell the update's window (``update_window.py``, its own program) where the update is. The same file
    format as ``update_window.set_stage`` (this file runs on its own, so it cannot import that one): the old content
    kept, ``stage`` and ``fields`` changed, ``since`` = when the stage began, ``t`` = now. Never stops the update."""
    path = plan.get("progress_file") or ""
    if not path:
        return
    with _PROGRESS_LOCK:                 # task 0662: one writer at a time (the heartbeat thread and the main one)
        _progress(plan, path, stage, fields)


def _progress(plan: dict, path: str, stage: str, fields: dict, only_if: str = "") -> None:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        data = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        data = {}
    if only_if and data.get("stage") != only_if:
        return                           # the app wrote its own stage meanwhile ("up"): keep it
    now = time.time()
    if data.get("stage") != stage:
        data["since"] = now
    data.update(fields, stage=stage, t=now)
    data.setdefault("to", plan.get("expected_version", ""))
    data.setdefault("from", plan.get("old_version", ""))
    plan["_stage"] = stage
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.new"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except OSError:
        return
    swapped = False
    for i in range(12):                  # the window reads the file 4 times a second: Windows may refuse ~0.5 s
        try:
            os.replace(tmp, path)
            swapped = True
            break
        except OSError:
            time.sleep(min(0.3, 0.03 * (i + 1)))
    if not swapped:
        try:
            os.remove(tmp)
        except OSError:
            pass
        try:                             # in place: works while a reader has it open
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        except OSError:
            pass
    if stage in ("waiting", "others", "installing") and not plan.get("_beat"):
        _start_beat(plan)


BEAT_SECONDS = 15.0
BEAT_STAGES = ("waiting", "others", "installing")
_PROGRESS_LOCK = threading.Lock()


def _start_beat(plan: dict) -> None:
    """While the helper waits or installs, ``t`` is written again every 15 s: the window takes a file that has not
    moved for minutes as a helper that died – never a slow close or a slow install (independent review of 0520)."""
    plan["_beat"] = True

    def beat():
        while plan.get("_stage") in BEAT_STAGES:
            time.sleep(BEAT_SECONDS)
            _beat_once(plan)
    threading.Thread(target=beat, name="fresing-update-beat", daemon=True).start()


def _beat_once(plan: dict) -> None:
    """One heartbeat: the stage written again, checked under the writers' lock – a beat that wakes while the main
    thread writes "starting" never puts "installing" back over it (task 0662: the window then waited for an app that
    had already said it was up, and later called the installer silent)."""
    path = plan.get("progress_file") or ""
    if not path:
        return
    with _PROGRESS_LOCK:
        stage = plan.get("_stage")
        if stage in BEAT_STAGES:
            _progress(plan, path, stage, {})


def write_status(plan: dict, ok: bool, message: str, version: str, note: str = "") -> None:
    """What the app says at its next start. ``note``: the new version is in place, but not everything (task 0944)."""
    path = plan.get("status_file")
    if not path:
        return
    data = {"ok": ok, "message": message, "from": plan.get("old_version", ""), "to": plan.get("expected_version", ""),
            "installed": version, "log": plan.get("log_file", ""),
            "time": datetime.datetime.now().isoformat(timespec="seconds")}
    if note:
        data["note"] = note
    if not ok:
        data.update(_whole_field(plan))
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".new"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        _replace(tmp, path)
    except OSError as exc:
        _log(plan, f"could not write the status file: {exc}")


def run(plan: dict) -> bool:
    _log(plan, f"Fresing Render update {plan.get('old_version', '?')} -> {plan.get('expected_version', '?')}")
    pid = int(plan.get("wait_pid") or 0)
    if pid:
        _log(plan, f"waiting for Fresing Render (process {pid}) to close")
        progress(plan, "waiting")
        if not wait_for_exit(pid, float(plan.get("wait_seconds") or WAIT_SECONDS)):
            _log(plan, "it did not close: nothing was changed")
            message = "Fresing Render did not close, so the update was not installed. Press Update now again."
            write_status(plan, False, message, plan.get("old_version", ""))
            progress(plan, "failed", message=message, changed=False)
            return False
        time.sleep(1.0)                       # let Windows release the files
    if not mark_busy(plan, True):    # an app started from the Desktop meanwhile says "being installed"
        _log(plan, "another update is being installed right now: this one stops. That one starts the app again")
        return False
    ok, message, version, note, why = False, "", "", "", ""
    try:
        if not wait_for_others(plan):
            why = OTHERS_OPEN
        else:
            progress(plan, "installing")
            why = "" if make_backup(plan) else plan["_no_backup"]
            if not why and not wait_for_others(plan):         # one was opened while the backup was made
                why = OTHERS_OPEN
        if not why:
            ok, message, version = _install_with_retries(plan)
            if ok:
                plan["_installed"] = version                  # from here on the new version stays
                note = _new_layout(plan)
                _write_through(plan["ext_dir"])               # on the disk before the old one goes
            else:
                message, version = _put_back(plan, message)
        if ok or why or plan.get("_whole"):
            _drop_backup(plan)
    finally:
        mark_busy(plan, False)
    if why:                                                   # nothing was touched
        _log(plan, "FAILED: " + why)
        there = installed_version(plan["ext_dir"])
        # (it was not whole before this update either, or nobody could tell: an earlier update's note still stands)
        plan["_broken"] = plan.get("_broken") or not there or _unsettled(plan)
        write_status(plan, False, why, there)
        progress(plan, "failed", message=why, changed=False, **_whole_field(plan))
        _start_again(plan)
        return False
    if ok:
        _drop(plan["zip"])
        message = f"Updated to {version}." + (" " + note if note else "")
        for done in (set_installed_apps_version(plan, version), set_gpu_preference(plan)):
            if done:
                _log(plan, done)
    _log(plan, ("OK: " if ok else "FAILED: ") + message)
    write_status(plan, ok, message, version, note)
    if ok:
        progress(plan, "starting", installed=version, note=note)
    else:
        progress(plan, "failed", message=message, installed=version, **_whole_field(plan))
    _start_again(plan)
    return ok


def _whole_field(plan: dict) -> dict:
    """``whole: false`` for the app and the window: what is installed now is not a whole version (the old one could not
    be put back), so nobody says "it still works"."""
    return {"whole": False} if plan.get("_broken") else {}


OTHERS_OPEN = ("Another Fresing Render was still open (a second window, a queued render or the PC check), so the "
               "update was not installed. Close it, then press Update now again.")


def _new_layout(plan: dict) -> str:
    """The app template of the new version over the old one. '' or, in words, that it could not be written: the new
    version works with the old layout, and copies its own again at every start (``updates.refresh_template``)."""
    tdir = plan.get("template_dir") or ""
    if not tdir:
        return ""
    failed: list[str] = []
    changed = copy_template(os.path.join(plan["ext_dir"], TEMPLATE_FILES_DIR), tdir, failed)
    if failed:
        _log(plan, f"app template not updated ({failed[0]}): {tdir}")
        return (f"Its layout files could not be written ({failed[0]}), so the app may still have the old layout. It "
                "tries again at every start; if the layout stays old, run Install.bat.")
    if changed:
        _write_through(tdir)
    _log(plan, "app template: " + (", ".join(changed) + " updated" if changed else "already current"))
    return ""


UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\FresingRender"   # core/installed_apps.py (task 0265)
UNINSTALLER = "Uninstall-FresingRender.ps1"


def _apps_key_read() -> dict | None:
    import winreg
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0, winreg.KEY_READ)
    except OSError:
        return None
    out, i = {}, 0
    with key:
        while True:
            try:
                name, value, _kind = winreg.EnumValue(key, i)
            except OSError:
                return out
            out[name] = value
            i += 1


def _apps_key_write(values: dict) -> None:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0, winreg.KEY_SET_VALUE) as key:
        for name, value in values.items():
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD if isinstance(value, int) else winreg.REG_SZ, value)


def _folder_kb(folder: str) -> int:
    total = 0
    for root, _dirs, files in os.walk(folder):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return max(1, (total + 1023) // 1024)


def set_installed_apps_version(plan: dict, version: str, read=None, write=None) -> str:
    """Task 0265: after an update the entry in Windows' Installed apps shows the new version (and size), and the
    uninstaller in the install's Tools folder is the one of the new extension. Only an entry that exists and belongs to
    the install this update ran in is touched. Returns what was done ('' = nothing; never raises)."""
    try:
        if sys.platform != "win32" and read is None:
            return ""
        current = (read or _apps_key_read)()
        folder = str((current or {}).get("InstallLocation") or "")
        if not current or not folder or not is_inside(plan.get("blender", ""), folder):
            return ""
        done = []
        src = os.path.join(plan.get("ext_dir", ""), "installer_files", UNINSTALLER)
        dst = os.path.join(folder, "Tools", UNINSTALLER)
        if os.path.isfile(src) and os.path.isdir(os.path.dirname(dst)):
            data = open(src, "rb").read()
            try:
                same = open(dst, "rb").read() == data
            except OSError:
                same = False
            if not same:
                with open(dst + ".new", "wb") as fh:
                    fh.write(data)
                os.replace(dst + ".new", dst)
                done.append("uninstaller")
        values = {"DisplayVersion": str(version), "EstimatedSize": _folder_kb(folder)}
        (write or _apps_key_write)(values)
        return "Installed apps: version " + str(version) + (", " + ", ".join(done) + " updated" if done else "")
    except Exception as exc:  # noqa: BLE001 - the update is done; the app sets the entry right at its next start
        return f"Installed apps entry not updated ({exc})"


GPU_KEY = r"Software\Microsoft\DirectX\UserGpuPreferences"      # core/gpu_choice.py (task 0296)


def gpu_preference_text(current: str | None) -> str | None:
    """Task 0296 (the rule of ``core/gpu_choice.auto_preference``; this helper runs on its own): "High performance"
    where the user has not chosen; None = leave it."""
    values = {}
    for part in (current or "").split(";"):
        if "=" in part:
            k, _, v = part.partition("=")
            if k.strip():
                values[k.strip()] = v.strip()
    if values.get("GpuPreference", "0") not in ("", "0"):
        return None
    values["GpuPreference"] = "2"
    return "".join(f"{k}={v};" for k, v in values.items())


def _gpu_read(exe: str) -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, GPU_KEY, 0, winreg.KEY_READ) as key:
            value, kind = winreg.QueryValueEx(key, exe)
    except OSError:
        return None
    return value if isinstance(value, str) else None


def _gpu_write(exe: str, text: str) -> None:
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, GPU_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, exe, 0, winreg.REG_SZ, text)


def set_gpu_preference(plan: dict, read=None, write=None) -> str:
    """Task 0296: Windows' per-user graphics preference "High performance" for the app's programs (``blender.exe`` and
    ``Fresing Render.exe`` next to it), so the app restarted by this update already draws on the graphics card. Never
    raises; '' = nothing done."""
    try:
        if sys.platform != "win32" and read is None:
            return ""
        program = plan.get("blender", "")
        folder = os.path.dirname(os.path.abspath(program)) if program else ""
        if not folder or not os.path.isfile(os.path.join(os.path.dirname(folder), "installed.txt")):
            return ""                       # only the app's own install (Install.bat), never someone's own Blender
        done = []
        for exe in (os.path.join(folder, "blender.exe"), os.path.join(folder, "Fresing Render.exe")):
            if not folder or not os.path.isfile(exe):
                continue
            new = gpu_preference_text((read or _gpu_read)(exe))
            if new is not None:
                (write or _gpu_write)(exe, new)
                done.append(os.path.basename(exe))
        return ("graphics preference High performance: " + ", ".join(done)) if done else ""
    except Exception as exc:  # noqa: BLE001 - the app sets it at its next start
        return f"graphics preference not set ({exc})"


def _start_again(plan: dict) -> None:
    try:
        plan["_restart_t"] = time.time()
        started = restart(plan)
        if started:
            _log(plan, "started again: " + started)
    except Exception as exc:  # noqa: BLE001
        _log(plan, f"could not start Fresing Render again ({exc}): start it from the Desktop")
        return
    if started:
        try:
            note_restart(plan)
        except Exception as exc:  # noqa: BLE001 - the window's note never stops the helper
            _log(plan, f"could not tell the update window which app started ({exc})")


def _put_back(plan: dict, message: str) -> tuple[str, str]:
    """The install did not end with the expected version: the old one goes back, its layout too, unless it was never
    touched. A folder that is gone (a failed swap: the app would open as plain Blender), another version, a half one –
    all the same (task 0944). Returns (message, installed version); ``plan["_whole"]`` = the old version is there, the
    backup is not needed any more."""
    backup, ext = plan.get("_backup") or "", plan["ext_dir"]
    if not backup:
        return message, installed_version(ext)
    layout, old = _restore_layout(plan), plan.get("_old") or {}
    if holds(ext, old):
        plan["_whole"] = True
        return message + layout, installed_version(ext)
    found = installed_version(ext)
    _log(plan, f"WARNING: {'version ' + found if found else 'no extension'} found after the update: putting the old "
               "version back")
    to = plan.get("expected_version", "?")
    if restore_backup(plan, backup, old):
        plan["_whole"] = True
        version = installed_version(ext)
        return (f"The update to {to} could not be installed ({message}), so the old version {version} was put back. "
                f"Press Update now again later, or run Install.bat.{layout}"), version
    plan["_broken"] = True
    _mark_tried(_not_put_back_path(plan))            # (the note is there since before the installer started)
    version = installed_version(ext)
    return (f"The update to {to} could not be installed ({message}), and the old version could not be put back"
            + (f": this is {version}" if version else "") + ". Run Install.bat: projects and settings stay."), version


def wait_for_others(plan: dict) -> bool:
    """Wait until no other Blender of the same install runs (a second app window, a queued render, the PC check):
    Blender's installer swaps files those still use. Asked anew until none is left (task 0944: one that was started
    while the first closed counts too). When one stays open, nothing is changed, the status says why and the app starts
    again with the old version (``run``). True when the install can go ahead."""
    if not plan.get("blender"):
        return True
    install_dir = os.path.dirname(os.path.abspath(plan["blender"]))
    end = time.time() + float(plan.get("wait_seconds") or WAIT_SECONDS)
    seen: set[int] = set()
    quiet = True
    while True:
        others = other_blenders(install_dir)
        if not others:
            if quiet:
                if seen:
                    progress(plan, "installing")
                return True
            quiet = True
            time.sleep(1.0)                   # let Windows release the files, then look once more
            continue
        quiet = False
        if not seen.issuperset(others):
            _log(plan, "waiting for the other Blender(s) of this install to close: process "
                 + ", ".join(map(str, others)))
            seen.update(others)
            progress(plan, "others")
        if time.time() >= end:
            _log(plan, "still open: process " + ", ".join(map(str, others)))
            return False
        for other in others:
            wait_for_exit(other, max(0.0, end - time.time()))
        time.sleep(0.1)


def _remove_tree(path: str, tries: int = 3) -> bool:
    """Delete a folder, also read-only files, trying again after a pause (a virus scanner can hold a file for a
    moment). True when it is gone."""
    def writable(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    for attempt in range(tries):
        if not os.path.lexists(path):
            return True
        try:
            shutil.rmtree(path, onexc=writable)
        except OSError:
            pass
        if not os.path.lexists(path):
            return True
        if attempt < tries - 1:
            time.sleep(1.0)
    return not os.path.lexists(path)


def _backup_path(plan: dict) -> str:
    if plan.get("backup_dir"):
        return plan["backup_dir"]
    st = plan.get("status_file") or ""
    return os.path.join(os.path.dirname(st), BACKUP_DIR, "fresing_render") if st else ""


def _files(folder: str) -> set[str]:
    out = set()
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        out.update(os.path.relpath(os.path.join(root, name), folder) for name in files)
    return out


def same_files(a: str, b: str, extra: bool = False) -> bool:
    """Do the folders hold the same files with the same content (compiled files left out)? ``extra``: ``b`` may hold
    more. Every byte is compared: a file of the same size and time may hold something else (task 0973)."""
    try:
        return holds(b, listing(a), extra)
    except OSError:
        return False


# --------------------------------------------------------------------------- what a whole version is (task 0973)

def _sum(path: str, until: float = 0.0) -> list:
    """[size, SHA-256] of a file. One that something holds for a moment is tried again until the time ``until``."""
    while True:
        try:
            digest, size = hashlib.sha256(), 0
            with open(path, "rb") as fh:
                while chunk := fh.read(1 << 20):
                    digest.update(chunk)
                    size += len(chunk)
            return [size, digest.hexdigest()]
        except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
            raise
        except OSError:
            if time.time() >= until:
                raise
            time.sleep(0.2)


def listing(folder: str) -> dict:
    """{path with "/": [size, SHA-256]} of every file in ``folder``, compiled files left out. OSError: no such folder, or
    a file that cannot be read."""
    if not os.path.isdir(folder):
        raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), folder)
    until = time.time() + 5.0
    return {n.replace(os.sep, "/"): _sum(os.path.join(folder, n), until) for n in sorted(_files(folder))}


def zip_listing(path: str) -> tuple[dict, str]:
    """(``listing`` of the extension in the zip ``path``, its version). Its files may lie in one folder in the zip, as
    Blender's installer allows."""
    import zipfile
    out, version = {}, ""
    with zipfile.ZipFile(path) as zf:
        items = [i for i in zf.infolist() if not i.is_dir()]
        names = {i.filename for i in items}
        tops = {n.split("/", 1)[0] for n in names}
        top = f"{next(iter(tops))}/" if "blender_manifest.toml" not in names and len(tops) == 1 else ""
        for item in items:
            name = item.filename[len(top):]
            if "__pycache__" in name.split("/"):
                continue
            digest = hashlib.sha256()
            with zf.open(item) as fh:
                while chunk := fh.read(1 << 20):
                    digest.update(chunk)
            out[name] = [item.file_size, digest.hexdigest()]
            if name == "blender_manifest.toml":
                m = re.search(r'^version\s*=\s*"([^"]+)"', zf.read(item).decode("utf-8", "replace"), re.M)
                version = m.group(1) if m else ""
    return out, version


def holds(folder: str, want: dict, extra: bool = False) -> bool:
    """Are the files of ``want`` (a ``listing``) in ``folder``, each with its content? ``extra``: others may be there too.
    A file that cannot be read is not proved."""
    if not want or not os.path.isdir(folder):
        return False
    names = {n.replace(os.sep, "/") for n in _files(folder)}
    if not names >= set(want) or not extra and len(names) != len(want):
        return False
    try:
        if any(os.path.getsize(os.path.join(folder, n)) != size for n, (size, _sha) in want.items()):
            return False
        until = time.time() + 5.0
        return all(_sum(os.path.join(folder, n), until) == list(is_) for n, is_ in want.items())
    except (OSError, TypeError, ValueError):
        return False


def _write_through(folder: str) -> None:
    """Have the disk really write what ``folder`` holds: after a power cut a file that was only in Windows' memory is
    empty. Never stops the update; at most ``SYNC_SECONDS``."""
    from concurrent.futures import ThreadPoolExecutor
    end = time.time() + SYNC_SECONDS

    def one(path):
        if time.time() > end:
            return
        try:
            fd = os.open(path, os.O_RDWR | getattr(os, "O_BINARY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass
    try:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(one, [os.path.join(folder, n) for n in _files(folder)]))
    except Exception:  # noqa: BLE001 - a help against power cuts, no more
        pass


# --------------------------------------------------------------------------- the note beside the safety copy (task 0973)

def note_path(folder: str) -> str:
    """The note in the update folder ``folder`` (the app's config folder, ``fresing_update``)."""
    return os.path.join(folder, BACKUP_DIR, NOT_PUT_BACK)


def _not_put_back_path(plan: dict) -> str:
    dst = _backup_path(plan)
    return os.path.join(os.path.dirname(dst), NOT_PUT_BACK) if dst else ""


def _write_note(path: str, data: dict) -> None:
    """The note, whole or not at all, and on the disk when this returns."""
    tmp = path + ".new"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data))
            fh.flush()
            os.fsync(fh.fileno())
        _replace(tmp, path)
    except BaseException:
        _drop(tmp)
        raise


def read_note(path: str) -> dict | None:
    """What the note says; None: there is none; {}: one without words (cut short by a full disk, before task 0973).
    OSError: it is there, but cannot be read now."""
    for attempt in range(8):
        try:
            with open(path, "rb") as fh:
                data = json.loads(fh.read().decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (FileNotFoundError, NotADirectoryError):
            return None
        except ValueError:
            return {}
        except OSError:
            if attempt == 7:
                raise
            time.sleep(0.1 * (attempt + 1))
    return None


def _note_backup(plan: dict, old: dict, new: dict, new_version: str) -> None:
    """Before the installer starts: "a safety copy exists, the installed version may be half". With what the old version
    and the new one consist of, so whoever reads it can tell a whole version from a half one."""
    _write_note(_not_put_back_path(plan), {
        "backup": plan["_backup"], "layout": plan["_layout"], "old": old, "new": new,
        "old_version": installed_version(plan["_backup"]), "new_version": new_version,
        "to": plan.get("expected_version", ""), "time": time.time(), "python": sys.executable,
        "layout_files": plan.get("_layout_files") or {}, "helper": _sum(os.path.abspath(__file__)),
        **{k: plan.get(k) or "" for k in ("ext_dir", "template_dir", "repo", "blender", "status_file", "log_file",
                                          "progress_file")}, "restart": plan.get("restart") or []})
    plan["_noted"] = True


def _unsettled(plan: dict) -> bool:
    """Is there a note, and no whole version by it?"""
    note = _not_put_back_path(plan)
    try:
        data = read_note(note) if note else None
    except OSError:
        return True
    return data is not None and standing(data, plan["ext_dir"], _where(note, str(data.get("backup") or ""))) == "mixed"


def _mark_tried(path: str, when: float | None = None) -> bool:
    """Write into the note that a repair starts now (or has just failed): the app does not close itself for the next one
    straight away. ``when`` = 0: it never came to it, so the next start may try at once. False: it could not be written."""
    try:
        data = read_note(path)
        if data is None:
            return False
        _write_note(path, dict(data, tried=time.time() if when is None else when))
        return True
    except (OSError, ValueError):
        return False


def _where(note: str, path: str) -> str:
    """A copy the note names: it lies beside the note, wherever the app's folder was moved or copied to since."""
    return os.path.join(os.path.dirname(note), re.split(r"[\\/]", path.rstrip("\\/"))[-1]) if path else ""


def _by_its_own_list(ext_dir: str) -> bool | None:
    """Are all files there that the extension's own list names (``installer_files/fresing_render.files.txt``, task 0960),
    each of its size? None: it has no list. Only for a version nothing else is known of."""
    try:
        with open(os.path.join(ext_dir, "installer_files", "fresing_render.files.txt"), encoding="utf-8-sig") as fh:
            rows = [ln.rstrip("\n").split("\t") for ln in fh if ln.strip() and not ln.startswith("#")]
    except (OSError, ValueError):
        return None
    for name, *rest in rows:
        try:
            size = os.path.getsize(os.path.join(ext_dir, name))
        except OSError:
            return False
        if rest and rest[0].isdigit() and int(rest[0]) != size:
            return False
    return True if rows else None


def standing(data: dict, ext_dir: str, backup: str = "") -> str:
    """What the extension folder holds, by the note ``data``: "old" / "new" = that version, whole; "old+" = the old one
    whole with other files beside it; "other" = a version the note does not know, put there since (Install.bat);
    "mixed" = none of them: half a version, or nothing."""
    here, old, new = installed_version(ext_dir), data.get("old"), data.get("new")
    if old:
        if holds(ext_dir, old):
            return "old"
        if new and holds(ext_dir, new, extra=True):
            return "new"
        if here and here not in (data.get("old_version"), data.get("new_version")) and \
                _by_its_own_list(ext_dir) is not False:
            return "other"
        return "old+" if holds(ext_dir, old, extra=True) else "mixed"
    # a note from before task 0973 (or without words: the copy goes back over the same version only, never over a newer one)
    kept, found = installed_version(backup), data.get("found")
    if here and kept and found is None and _by_its_own_list(ext_dir) is False and _by_its_own_list(backup) is not False:
        return "mixed"
    if kept and (not here or found == _fingerprint(ext_dir) or found is None and here == kept):
        return "old" if same_files(backup, ext_dir) else "mixed"
    return "other" if here else "mixed"


def _fingerprint(folder: str) -> list:
    """Size and time of the manifest in ``folder``, as a note from before task 0973 has it."""
    try:
        st = os.stat(os.path.join(folder, "blender_manifest.toml"))
        return [st.st_size, st.st_mtime_ns]
    except OSError:
        return []


NOT_MENDED = ("The update was not installed: the files of the installed version are mixed, and its safety copy could not be "
              "put back. Restart the PC and try again, or run Install.bat: projects and settings stay.")


def settle(plan: dict) -> str:
    """An earlier update was stopped (its note is still there): make the installed version whole first – leave it when it
    is, else put the safety copy back. '' or why not; then nothing was thrown away. Can be stopped at any moment and
    started anew: the note goes only when a whole version stands, the copy after the note."""
    note = _not_put_back_path(plan)
    if not note:
        return ""
    try:
        data = read_note(note)
    except OSError as exc:
        return (f"The update was not installed: the note of an earlier, stopped update cannot be read ({reason(exc)}). "
                "Nothing was changed. Restart the PC and try again.")
    if data is None:
        return ""
    ext, old = plan["ext_dir"], data.get("old") or {}
    _wait_for_installer(plan)
    backup = _where(note, str(data.get("backup") or _backup_path(plan)))
    layout = _where(note, str(data.get("layout") or ""))
    here, is_ = installed_version(ext), standing(data, ext, backup)
    _log(plan, f"an earlier update to {data.get('to') or '?'} was stopped; installed now: {here or 'nothing'} ({is_})")
    plan["_layout"], plan["_layout_files"] = layout if os.path.isdir(layout) else "", data.get("layout_files") or {}
    plan["_did"] = "nothing had to be put back"
    # the new version counts once it is known to start: the app that asked for this is it
    fits = is_ == "new" and here == data.get("to")
    if fits and here == plan.get("old_version"):
        _new_layout(plan)
    elif is_ == "other":                          # Install.bat was here: that version stays, and so does the copy
        plan["_did"] = f"version {here}, installed since, stays"
        kept = os.path.join(os.path.dirname(note), KEPT_DIR)
        try:
            if os.path.isdir(backup):
                _remove_tree(kept)
                os.replace(backup, kept)
        except OSError as exc:
            plan["_layout"] = ""
            return (f"The update was not installed: the safety copy of an earlier update cannot be moved ({reason(exc)}). "
                    "Nothing was changed. Restart the PC and try again.")
    elif is_ in ("old", "old+"):                  # ("old+": a file of the user's own may lie beside it)
        _restore_layout(plan)
    elif restore_backup(plan, backup, old):
        plan["_did"] = f"the whole version {installed_version(ext)} was put back"
        _restore_layout(plan)
    elif fits:
        plan["_did"] = f"version {here} is whole and stays"
        _log(plan, "the safety copy cannot be used, but the installed version is whole: it stays")
    else:
        plan["_broken"], plan["_layout"] = True, ""
        _mark_tried(note)
        return NOT_MENDED
    plan["_layout"] = ""
    _forget(note, backup, layout, *_installer_left(ext))
    now = installed_version(ext)
    if now and now != plan.get("old_version"):          # what the messages and the window call the old version
        plan["old_version"] = now
        if plan.get("_stage"):
            progress(plan, plan["_stage"], **{"from": now})
    return ""


def _forget(note: str, *copies: str) -> None:
    """A whole version stands: the note first, then the copies it names. A note that cannot be deleted keeps them."""
    for attempt in range(5):
        _drop(note)
        if not os.path.lexists(note):
            for path in copies:
                if path:
                    _remove_tree(path)
            return
        time.sleep(0.1 * (attempt + 1))


def forget(folder: str, data: dict, ext_dir: str = "") -> None:
    """The app found itself whole (``standing``) after a stopped update. Only when no other Blender of the install runs and
    not ``installer_at_work``: an installer that lives on still changes the version."""
    note = note_path(folder)
    _forget(note, *(_where(note, str(data.get(k) or "")) for k in ("backup", "layout")),
            *(_installer_left(ext_dir) if ext_dir else ()))


def copy_whole(src: str, dst: str) -> None:
    """``src`` over ``dst`` in one step, and on the disk when this returns."""
    shutil.copy2(src, dst + ".new")
    with open(dst + ".new", "rb+") as fh:
        os.fsync(fh.fileno())
    _replace(dst + ".new", dst)


def start_mend(folder: str, pid: int, running: str = "", project: str | None = None, *, ext_dir: str = "",
               template_dir: str = "", blender: str = "") -> bool:
    """Start the repair of a stopped update in a program of its own, for an app (process ``pid``) that then closes: the
    helper waits for that, settles, and starts the app again. ``running``: the version that is running; '' = the
    extension does not start. ``ext_dir``, ``template_dir``, ``blender``: where the caller has them now – its folder may
    have been moved since the note. False: nothing to do, another helper is at work, or a repair was tried just now."""
    note = note_path(folder)
    try:
        data = read_note(note)
    except OSError:
        return False
    if not data or not data.get("ext_dir") or not data.get("restart"):
        return False
    cmd = list(data["restart"])
    moved = bool(ext_dir) and not same_place(ext_dir, data["ext_dir"])
    if blender and (moved or not os.path.isfile(cmd[0])):
        cmd[0] = blender
        if moved and project is None and cmd[-1].lower().endswith(".blend") and not os.path.isfile(cmd[-1]):
            cmd.pop()
    if busy_helper(os.path.join(folder, BUSY_FILE)) is not None:
        return False
    if abs(time.time() - float(data.get("tried") or 0.0)) < MEND_AGAIN_SECONDS or not _mark_tried(note):
        return False
    if project is not None:                              # the project that is open now, not the one of that update
        if cmd[-1].lower().endswith(".blend"):
            cmd.pop()
        cmd += [project] if project else []
    helper, own = os.path.join(folder, "update_helper.py"), os.path.abspath(__file__)
    try:
        good = _sum(helper) == (data.get("helper") or _sum(own))
    except OSError:
        good = False
    if not good and not same_place(helper, own):         # empty after a power cut: the app closes for nothing
        copy_whole(own, helper)
    beside = {k: os.path.join(folder, re.split(r"[\\/]", data.get(k) or "")[-1]) if data.get(k) else ""
              for k in ("status_file", "log_file", "progress_file")}
    plan = {**beside, "repo": data.get("repo") or "", "ext_dir": ext_dir or data["ext_dir"],
            "template_dir": template_dir or data.get("template_dir") or "", "blender": blender or data.get("blender") or "",
            "mend": True, "wait_pid": pid, "restart": cmd, "old_version": running, "expected_version": data.get("to") or ""}
    path = os.path.join(folder, "mend.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=1)
    python = data.get("python") or ""
    if moved or not os.path.isfile(python):
        python = _python_of(blender) or sys.executable
    _popen({}, [python, "-I", "-X", "utf8", helper, path])
    return True


def _python_of(blender: str) -> str:
    """Blender's own Python, in the folder of the program ``blender``. '' = not found."""
    import glob
    name = "python.exe" if sys.platform == "win32" else "python3*"
    found = sorted(glob.glob(os.path.join(glob.escape(os.path.dirname(blender)), "*", "python", "bin", name))) if blender else []
    return found[0] if found else ""


def mend(plan: dict) -> bool:
    """The repair (``start_mend``): wait for the app to close, ``settle``, say what was done, start the app again."""
    to = plan.get("expected_version") or "?"
    _log(plan, f"Fresing Render: mending after the update to {to} was stopped")
    note = _not_put_back_path(plan)
    if not wait_for_exit(int(plan.get("wait_pid") or 0), float(plan.get("wait_seconds") or WAIT_SECONDS)):
        _log(plan, "the app did not close: nothing was changed")
        _mark_tried(note, 0.0)
        return False
    time.sleep(1.0)
    if not mark_busy(plan, True):
        _log(plan, "another update is being installed right now: this one stops")
        return False
    was = plan.get("old_version") or ""
    try:
        if wait_for_others(plan):
            why = settle(plan)
        else:
            _mark_tried(note, 0.0)
            why = ("Another Fresing Render was still open, so the files of a stopped update could not be put right. Close "
                   "it, then start Fresing Render again.")
    finally:
        mark_busy(plan, False)
    version = installed_version(plan["ext_dir"])
    if why:
        plan["_broken"] = True
    ok = not why and version == to and version == was
    did = plan.get("_did") or ""
    message = why.replace("The update was not installed: ", f"The update to {to} was stopped half-way: ") or (
        f"Updated to {version}." if ok else
        f"The update to {to} was stopped before it was done: {did}. Press Update now again.")
    _log(plan, ("OK: " if not why else "FAILED: ") + message)
    write_status(plan, ok, message, version)
    if ok:
        progress(plan, "starting", installed=version)
    else:
        progress(plan, "failed", message=message, installed=version, **_whole_field(plan))
    _start_again(plan)
    return not why


def mend_here(folder: str, ext_dir: str, template_dir: str = "") -> int:
    """For Install.bat, before it installs: ``settle`` at once, nobody waited for and nothing started. 0 = a whole version
    stands (or there was nothing to mend), 3 = an update is being installed right now."""
    plan = {"ext_dir": ext_dir, "template_dir": template_dir if os.path.isdir(template_dir) else "", "old_version": "",
            "status_file": os.path.join(folder, "status.json"), "log_file": os.path.join(folder, "update.log")}
    if not os.path.isfile(note_path(folder)):
        return 0
    if not mark_busy(plan, True):
        return 3
    try:
        why = settle(plan)
    finally:
        mark_busy(plan, False)
    if why:
        _log(plan, "FAILED: " + why)
        return 1
    _log(plan, f"OK: version {installed_version(ext_dir)} is whole")
    return 0


def _clear_old_backups(dst: str) -> None:
    """What an earlier update could not delete beside ``dst`` (``make_backup``'s other names)."""
    parent, base = os.path.split(dst)
    for name in (os.listdir(parent) if dst and os.path.isdir(parent) else ()):
        if name.startswith((base + "-", LAYOUT_BACKUP + "-")):
            _remove_tree(os.path.join(parent, name), tries=1)


def make_backup(plan: dict) -> str:
    """Copy the installed extension and the app template aside before Blender's installer removes the extension (it
    deletes the old folder before it renames the new one in; the new version copies its app template by itself when
    Blender switches it on). Returns the backup folder (``plan["_backup"]``; the layout's: ``plan["_layout"]``); '' =
    there is none, ``plan["_no_backup"]`` says why in words: then nothing is installed (task 0944)."""
    src, dst = plan.get("ext_dir") or "", _backup_path(plan)
    tdir = plan.get("template_dir") or ""
    plan["_backup"] = plan["_layout"] = plan["_no_backup"] = ""
    again = " Nothing was changed. {} Then press Update now again."
    plan["_no_backup"] = settle(plan)
    if plan["_no_backup"]:
        return ""
    _clear_old_backups(dst)
    for name in _beside(src) if src else ():
        _remove_tree(name, tries=1)
    if not dst or not installed_version(src):
        _log(plan, f"no backup possible: from '{src}' to '{dst}'")
        plan["_no_backup"] = ("The update was not installed: no safety copy of the installed version could be made "
                              "(its files are not complete). Run Install.bat.")
        return ""
    archive = plan["zip"]
    try:
        new, new_version = zip_listing(archive)
    except Exception as exc:  # noqa: BLE001 - zipfile raises many kinds
        _log(plan, f"the downloaded file cannot be read ({type(exc).__name__}: {exc})")
        plan["_no_backup"] = ("The update was not installed: the downloaded file cannot be read. Nothing was changed. "
                              "Press Update now again: it is downloaded anew.")
        return ""
    for attempt, wait in enumerate((0.0,) + tuple(plan.get("backup_waits", (2.0, 4.0)))):
        time.sleep(wait)
        t0 = time.time()
        target = dst if _remove_tree(dst) else f"{dst}-{int(t0)}-{attempt}"      # an older backup that stays: beside it
        layout = os.path.join(os.path.dirname(target), LAYOUT_BACKUP + os.path.basename(target)[len(
            os.path.basename(dst)):])
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            _remove_tree(layout)
            old = listing(src)
            shutil.copytree(src, target, ignore=shutil.ignore_patterns("__pycache__"))
            if tdir and os.path.isdir(tdir):
                shutil.copytree(tdir, layout, ignore=shutil.ignore_patterns("__pycache__", "*.new"), dirs_exist_ok=True,
                                ignore_dangling_symlinks=True)
            lay = {n: s for n, s in listing(tdir).items() if not n.endswith(".new")} if os.path.isdir(layout) else {}
            if not holds(target, old) or lay and not holds(layout, lay):
                raise OSError("the copy is not the same as the original")
            _write_through(target)
            _write_through(layout)
            plan["_layout_files"] = lay
            plan.update(_backup=target, _layout=layout if os.path.isdir(layout) else "", _old=old, _new=new)
            _note_backup(plan, old, new, new_version)           # from here on a stop is mended by the next start
        except (OSError, shutil.Error) as exc:
            plan["_backup"] = plan["_layout"] = ""
            _log(plan, f"no backup of the old version ({exc})")
            why, full = reason(exc), disk_full(exc)
            _remove_tree(target)
            _remove_tree(layout)
            if full:
                break
            continue
        _log(plan, f"backup of {installed_version(target)} made in {time.time() - t0:.1f} s: {target}")
        return target
    if full:
        need = max(1, round(_folder_kb(src) / 1000))
        plan["_no_backup"] = (f"The update was not installed: the disk is full (a safety copy of the old version needs "
                              f"{need} MB)." + again.format("Make room on the disk."))
    else:
        plan["_no_backup"] = (f"The update was not installed: no safety copy of the old version could be made ({why})."
                              + again.format("Wait a moment."))
    return ""


def _drop_backup(plan: dict) -> None:
    """A whole version stands. The note goes first: a stop after it leaves a copy nobody needs, never a note without one."""
    if not plan.get("_noted") and not plan.get("_backup"):              # (a note that is there is an earlier update's)
        return
    copies = [plan.get("_backup") or "", plan.get("_layout") or ""]
    note = _not_put_back_path(plan)
    if plan.get("_installed"):
        copies.append(os.path.join(os.path.dirname(note), KEPT_DIR))
    plan["_noted"], plan["_backup"], plan["_layout"] = False, "", ""      # an error after this must not look for it again
    _forget(note, *copies)


def _restore_layout(plan: dict) -> str:
    """The old app template back where it was. '' or one sentence for the message when it could not be written."""
    old, tdir, want = plan.get("_layout") or "", plan.get("template_dir") or "", plan.get("_layout_files") or {}
    if not old or not tdir:
        return ""
    if want and not holds(old, want):
        _log(plan, "the safety copy of the app template is damaged: the one inside the extension is taken")
        return _new_layout(plan)
    try:
        os.makedirs(tdir, exist_ok=True)
        for n in os.listdir(tdir):
            if n.endswith(".new"):                        # begun when an update was stopped (``_write_files``), no layout file
                _drop(os.path.join(tdir, n))
        names = {n for d in (old, tdir) for n in os.listdir(d) if os.path.isfile(os.path.join(d, n))}
        files = [(n, _read(os.path.join(old, n)), _read(os.path.join(tdir, n))) for n in sorted(names)]
        files = [f for f in files if f[1] != f[2]]
        _write_files(tdir, files)
        if files:
            _write_through(tdir)
            shutil.rmtree(os.path.join(tdir, "__pycache__"), ignore_errors=True)
            _log(plan, "app template put back: " + ", ".join(f[0] for f in files))
        return ""
    except OSError as exc:
        _log(plan, f"the old app template could not be put back ({exc}): the app copies its own at its next start")
        return " Its layout files are put right at the next start."


def _beside(ext_dir: str) -> tuple[str, str]:
    """Two names beside the extension, so on its own disk: (what is moved out of the way, a copy to be renamed in). With
    a dot in front: Blender looks past them."""
    parent, base = os.path.split(os.path.abspath(ext_dir))
    return os.path.join(parent, f".{base}-failed"), os.path.join(parent, f".{base}-back")


def _same_disk(a: str, b: str) -> bool:
    try:
        return os.stat(a).st_dev == os.stat(b).st_dev
    except OSError:
        return True


def _copy_over(source: str, dst: str) -> None:
    """The files of ``source`` into ``dst``; one that is there already with its content is left alone: it may be the very
    file a program holds (task 0973)."""
    for name in sorted(_files(source)):
        src, to = os.path.join(source, name), os.path.join(dst, name)
        try:
            if os.path.getsize(src) == os.path.getsize(to) and _sum(src) == _sum(to):
                continue
        except OSError:
            pass
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copy2(src, to)


def _swap_back(dst: str, backup: str, keep: bool = False) -> None:
    """The backup in the place of ``dst``. What is there is moved aside first and only deleted when the old version is
    in place: at every moment there is a version to start with. Nothing needs more room on the disk when the backup can
    be renamed; ``keep`` (the backup is needed again) or a backup on another disk: a copy beside ``dst`` is made whole
    first, before anything is touched."""
    aside, staged = _beside(dst)
    parent = os.path.dirname(aside)
    _remove_tree(aside)
    _remove_tree(staged)
    os.makedirs(parent, exist_ok=True)
    source = backup
    if keep or not _same_disk(backup, parent):
        try:
            shutil.copytree(backup, staged, dirs_exist_ok=True)
            if not same_files(backup, staged):
                raise OSError("the copy is not the same as the original")
        except (OSError, shutil.Error):
            _remove_tree(staged)
            raise
        source = staged
    try:
        if os.path.lexists(dst):
            os.replace(dst, aside)
    except OSError:                                       # a file in it is held: delete what can be deleted
        _remove_tree(dst)
    try:
        try:
            if os.path.lexists(dst):
                raise OSError("what is left of the new version cannot be deleted")
            os.replace(source, dst)                       # same disk: a rename
        except OSError:                                   # copy over whatever could not be deleted
            _copy_over(source, dst)
            if not same_files(source, dst, extra=True):
                raise OSError("the old version was not copied back whole") from None
    except (OSError, shutil.Error):
        if os.path.isdir(aside) and installed_version(aside) and _remove_tree(dst):
            os.replace(aside, dst)                        # better this version than none
        raise
    _remove_tree(aside)
    _remove_tree(staged)


def restore_backup(plan: dict, backup: str, want: dict | None = None) -> bool:
    """Put the backup back where the extension was, tried again after a pause (a virus scanner can hold a file). ``want``:
    what it consists of (``listing``) – asked before anything is touched, and of what stands there afterwards. The copy is
    left for the caller to delete, after the note."""
    dst = plan["ext_dir"]
    for wait in (0.0,) + tuple(plan.get("restore_waits", RESTORE_WAITS)):
        time.sleep(wait)
        try:
            if want and not os.path.isdir(backup) and holds(dst, want, extra=True):
                return True                                    # moved into place just before a stop or an error
            if want and not holds(backup, want):
                raise OSError("the safety copy is not whole")
            _swap_back(dst, backup)
            if want and not holds(dst, want, extra=True):
                raise OSError("it is not whole")
        except (OSError, shutil.Error) as exc:
            _log(plan, f"could not put the old version back ({exc})")
            continue
        _write_through(dst)                                    # on the disk before the note and the copy go
        _log(plan, f"old version {installed_version(dst)} put back")
        return True
    _log(plan, f"the old version could not be put back; a copy is in {backup}: run Install.bat")
    return False


def _install_with_retries(plan: dict) -> tuple[bool, str, str]:
    """Blender's installer, tried again after a pause when it fails or leaves another version (a virus
    scanner or an Explorer window can hold a file for a moment). The old version stays until the swap. Only the
    installer's own word and the expected version together count as done."""
    expected = plan.get("expected_version", "")
    waits = list(plan.get("retry_waits", RETRY_WAITS))
    while True:
        ok, message = run_install(plan)
        version = installed_version(plan["ext_dir"])
        if ok and (not version or expected and version != expected):
            ok, message = False, f"after installing, the version is '{version or 'missing'}' instead of {expected}"
        if ok and plan.get("_new") and not holds(plan["ext_dir"], plan["_new"], extra=True):
            ok, message = False, "after installing, files of the new version are missing or damaged"
        if ok or not waits or plan.get("_no_retry"):
            return ok, message, version
        wait = waits.pop(0)
        _log(plan, f"{message}: trying again in {wait:.0f} s")
        time.sleep(wait)
        if not wait_for_others(plan):                 # one opened meanwhile holds the files
            return False, message, version
        if not _old_again(plan):
            return False, message, version


def _old_again(plan: dict) -> bool:
    """Before a new try: the old version in place, the backup kept. Else the second try installs the new version over
    itself, and Blender – which found nothing switched on – does not try to switch it on and calls it done (independent
    check of 0944: a version that does not start was "updated")."""
    backup, ext = plan.get("_backup") or "", plan["ext_dir"]
    if not backup or holds(ext, plan.get("_old") or {}):
        return True
    try:
        if not holds(backup, plan.get("_old") or {}):
            raise OSError("the safety copy is not whole any more")
        _swap_back(ext, backup, keep=True)
        return True
    except (OSError, shutil.Error) as exc:
        _log(plan, f"no new try: the old version could not be put in place for it ({exc})")
        return False


def _read_plan(path: str) -> dict:
    """The plan the app wrote just before it closed; read again for ~2 s when something holds the file."""
    for attempt in range(8):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:  # noqa: BLE001 - without the plan nobody starts the app again
            if attempt == 7:
                raise
            time.sleep(0.3)
    raise OSError(path)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "--here":
        return mend_here(*argv[1:4])
    plan = _read_plan(argv[0])
    if plan.get("mend"):
        try:
            return 0 if mend(plan) else 1
        except Exception as exc:  # noqa: BLE001 - the note is still there; the app starts again and says what it is
            _log(plan, f"FAILED: {type(exc).__name__}: {exc}")
            _start_again(plan)
            return 1
    try:
        return 0 if run(plan) else 1
    except Exception as exc:  # noqa: BLE001 - always leave a status and start the app again (once)
        _log(plan, f"FAILED: {type(exc).__name__}: {exc}")
        done = plan.get("_installed") or ""          # the new version was in place before the error: it stays
        text = f"The update stopped with an error ({exc})."
        if not done:
            try:
                text, _version = _put_back(plan, f"The update stopped with an error ({exc})")
                if plan.get("_whole"):
                    _drop_backup(plan)
            except Exception as again:  # noqa: BLE001
                _log(plan, f"could not put the old version back ({again})")
                plan["_broken"] = not holds(plan.get("ext_dir") or "", plan.get("_old") or {}, extra=True)
        else:
            try:
                _drop_backup(plan)
            except Exception as again:  # noqa: BLE001 - the app does it at its next start
                _log(plan, f"the safety copy stays ({again})")
        if not plan.get("_restarted"):           # an error after the restart must not undo a good result
            version = installed_version(plan.get("ext_dir", ""))
            if done:
                note = f"A step after the install stopped with an error ({exc})."
                write_status(plan, True, f"Updated to {version}. {note}", version, note)
                progress(plan, "starting", installed=version, note=note)
            else:
                write_status(plan, False, text, version)
                progress(plan, "failed", message=text, installed=version, **_whole_field(plan))
        if plan.get("_busy"):                      # never another helper's note
            mark_busy(plan, False)
        if not pid_alive(int(plan.get("wait_pid") or 0)):          # still open: no second one beside it
            _start_again(plan)
        return 1


if __name__ == "__main__":
    sys.exit(main())
