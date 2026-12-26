"""Open a render, or show it in its folder (File Explorer with the file selected)."""

from __future__ import annotations

import os
import subprocess
import sys


def missing_words(path: str, what: str = "file") -> str:
    """Why a picked path cannot be read (task 0444, B3 row 19): a file window's Accept / Import with no file picked
    hands over the folder – "Pick a file first", not "File not found: …/"."""
    if not path or os.path.isdir(path) or path.endswith(("/", "\\")):
        return f"Pick a {what} first: click it in the list, then press the button again"
    return f"File not found: {path}"


def open_path(path: str) -> str:
    """Open a file with its program, or a folder in the file manager. Returns '' or, when that failed, a plain line
    that says what to open by hand (pilot row 2: no traceback when the PC has no program for it)."""
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606 - opening a file or folder for the user
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except OSError as exc:
        return f"Could not open it ({exc.strerror or exc}) – it is here: {path}"
    return ""


def explorer_select_command(path: str) -> str:
    """Windows command line that opens File Explorer with ``path`` selected.

    Explorer reads its own command line: the path goes in quotes right after "/select,"."""
    return f'explorer /select,"{os.path.normpath(path)}"'


def show_in_folder(path: str) -> str:
    """File manager at the file's folder, the file selected where the system supports it. Returns '' or a plain line
    with the folder when no file manager could be started."""
    path = os.path.abspath(path)
    try:
        if sys.platform == "win32":
            subprocess.Popen(explorer_select_command(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path])
        else:
            subprocess.Popen(["xdg-open", os.path.dirname(path)])
    except OSError as exc:
        return f"Could not open the folder ({exc.strerror or exc}) – it is: {os.path.dirname(path)}"
    return ""
