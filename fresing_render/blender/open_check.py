"""Task 0983: does a project file open? Asked before Restore puts a backup in the place of the project's own file.

``problem(path)`` opens the file in a second Blender in the background (this Blender's program with its factory settings, no
add-ons, no scripts, no window; Blender as a Python module: this Python). The open project is not touched by it, and a file
that would stop Blender stops only that one. When no second Blender can be started, or it does not answer in time, the
file's own blocks are read instead (``core/blend_file``). Returns "" (it opens) or what is wrong, in plain words."""

from __future__ import annotations

import os
import subprocess
import sys

import bpy

from ..core import blend_file

SECONDS = 60.0                           # how long the second Blender may take, and …
BYTES_A_SECOND = 2_000_000               # … more for a big file (a slow disk)
RUN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "open_check_run.py")
HERE, OPENS, NOT = "FR-CHECK-HERE", "FR-CHECK-OPENS", "FR-CHECK-NOT"       # (as in open_check_run.py)
FORMAT = [None]                          # the project format the last file was saved in (``core/compat``), None = not known
USED = [""]                              # which way the last answer came: "blender" or "blocks" (tests, the PC check)

def _command(path: str) -> list:
    from .. import winexe
    exe = bpy.app.binary_path
    if exe:
        exe = winexe.console_exe(exe) or exe
        return [exe, "--background", "--factory-startup", "--disable-autoexec", "--python", RUN, "--", path]
    return [sys.executable, RUN, path]


def _ask_blender(path: str):
    """"" / what is wrong, or None when no second Blender could say."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    try:
        limit = SECONDS + os.path.getsize(path) / BYTES_A_SECOND
        done = subprocess.run(_command(path), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=limit, creationflags=flags)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("Fresing Render: no second Blender to look at the file:", exc)
        return None
    lines = [x.strip() for x in done.stdout.decode("utf-8", "replace").splitlines()]
    if HERE not in lines:
        return None
    for x in lines:
        if x.startswith("FR-CHECK-FORMAT ") and x.split()[1].isdigit():
            FORMAT[0] = int(x.split()[1])
    if OPENS in lines:
        return ""
    return "Blender cannot read it" if NOT in lines else "Blender stops when it opens it"


def problem(path: str) -> str:
    FORMAT[0] = None
    said = _ask_blender(path)
    USED[0] = "blocks" if said is None else "blender"
    known = blend_file.problem(path) if said is None or said else ""
    return known or said or ""
