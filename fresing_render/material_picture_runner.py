"""Makes material pictures in a background Blender (task 0273; see blender/material_pictures.py).

Started as:
    blender --background [--factory-startup] --python material_picture_runner.py -- <job.json> <package name> [<folder>]
(the app leaves out --factory-startup: its extension must load; tools/material_pictures.py passes it with <folder>)
or, with Blender as a Python module (tests):
    python material_picture_runner.py <job.json> <package name> [<folder>]

``<folder>``: the folder that holds the package (``tools/material_pictures.py`` runs it from the repository).
job.json = {"items": [{"out", "base", "changes"} | {"out", "blend", "material"}, …]}; each finished picture is
reported on a line "PICTURE <seconds> <out>", a failed one "FAILED <out>: <reason>"; status.json next to the job
says how far it got. The app sends one item and gets only an exit code, never a log or status file."""

import importlib
import json
import os
import sys
import traceback

# Private single-picture jobs. Keep material names, paths and Blender errors out of the parent log.
MISSING = 10
DENIED = 11
REASONS = {
    MISSING: "the material file is missing",
    DENIED: "access was denied",
    1: "Blender could not make the picture",
}


def _args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return argv[0], argv[1], (argv[2] if len(argv) > 2 else "")


def _status(job: str, data: dict) -> None:
    path = os.path.join(os.path.dirname(os.path.abspath(job)), "status.json")
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, path)
    except OSError:
        pass


def _parent_alive(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and code.value == 259                           # STILL_ACTIVE
    return os.getppid() == pid


def _end_with_parent() -> None:
    """Task 0684: the app that started this helper (FRESING_PARENT_PID) is gone, e.g. after a crash: end at once."""
    try:
        pid = int(os.environ.get("FRESING_PARENT_PID", "0"))
    except ValueError:
        return
    if pid <= 0:
        return
    import threading
    import time

    def watch():
        while True:
            time.sleep(2.0)
            if not _parent_alive(pid):
                os._exit(3)

    threading.Thread(target=watch, daemon=True).start()


def main() -> int:
    _end_with_parent()
    job, package, folder = _args()
    if folder:
        sys.path.insert(0, folder)
    import bpy

    import addon_utils
    if "cycles" not in bpy.context.preferences.addons:
        addon_utils.enable("cycles", default_set=False)
    pkg = importlib.import_module(package)
    if not hasattr(bpy.types.Scene, "fresing"):
        pkg.register()
    pictures = importlib.import_module(package + ".blender.material_pictures")
    with open(job, encoding="utf-8") as fh:
        items = json.load(fh)["items"]
    if os.environ.get("FRESING_PARENT_PID"):
        item, = items
        try:
            pictures.make(item)
        except PermissionError:
            return DENIED
        except Exception:  # noqa: BLE001 - a Blender error can include the entire path
            if item.get("blend") and not os.path.isfile(item["blend"]):
                return MISSING
            return 1
        return 0

    # The command-line tool builds a batch of public library thumbnails and reads these lines.
    done, failed = [], []
    for item in items:
        try:
            sec = pictures.make(item)
            done.append(item["out"])
            print(f"PICTURE {sec} {item['out']}", flush=True)
        except Exception as exc:  # noqa: BLE001 - one bad material does not stop the others
            traceback.print_exc()
            failed.append({"out": item.get("out", ""), "why": " ".join(str(exc).split())[:200]})
            print(f"FAILED {item.get('out')}: {exc}", flush=True)
        _status(job, {"done": done, "failed": failed, "total": len(items)})
    _status(job, {"done": done, "failed": failed, "total": len(items), "finished": True})
    return 0 if not failed else 1


if __name__ == "__main__":
    code = main()
    if "--" in sys.argv:            # inside Blender: quit with the code
        sys.exit(code)
    sys.exit(code)
