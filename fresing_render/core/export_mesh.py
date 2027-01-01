"""File > Export mesh… (task 0395): the choices and the file names. No Blender here.

The export writes the user's own model – what the view shows of it – with Blender's own exporters: STL (mm by default),
OBJ (m) and glTF binary (.glb, m; glTF counts in metres). OBJ and glTF carry the app's looks as plain materials (their
colour, metal and roughness as the solid view shows them); no picture of a look, a sticker or the assets pack is ever
written (task 0364's rule). STL can be one file per part, in a folder named after the file.
"""

from __future__ import annotations

import os
import re

FORMATS = ("STL", "OBJ", "GLB")
EXT = {"STL": ".stl", "OBJ": ".obj", "GLB": ".glb"}
TITLES = {"STL": "STL", "OBJ": "OBJ", "GLB": "glTF (.glb)"}
HELP = {
    "STL": "Triangles only, no colours: for 3D printing, CAD and FEA programs. One file, or one file per part",
    "OBJ": "Triangles with the looks' colours as materials (a .mtl file beside it): for most 3D programs",
    "GLB": "One file with the looks' colours: for web viewers, game engines and 3D programs (glTF counts in metres)",
}
UNITS = ("MM", "M")
DEFAULT_UNITS = {"STL": "MM", "OBJ": "M", "GLB": "M"}
PER_M = {"MM": 1000.0, "M": 1.0}
WHAT = ("SELECTION", "MODEL")

_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$", "CLOCK$"} | {f"{d}{n}" for d in ("COM", "LPT")
                                                                          for n in "0123456789¹²³"}
MAX_NAME = 80


def scale(units: str) -> float:
    """How many file units one metre is (the app counts in metres)."""
    return PER_M.get(units, 1000.0)


def with_ext(path: str, fmt: str) -> str:
    """``path`` ending in the format's extension (another export extension is replaced)."""
    ext = EXT[fmt]
    stem, old = os.path.splitext(path)
    if old.lower() == ext:
        return path
    if old.lower() in EXT.values():
        return stem + ext
    return path + ext


def safe_name(name: str) -> str:
    """A part's name as a file name every PC takes: no \\ / : * ? " < > | or control characters, no dot or space at
    the end, not a Windows device name, at most ``MAX_NAME`` characters; '' becomes 'part'."""
    s = _BAD.sub("_", name).strip().rstrip(". ")
    s = s[:MAX_NAME].rstrip(". ")
    if not s:
        s = "part"
    if s.split(".")[0].upper().rstrip() in _RESERVED:
        s = "_" + s
    return s


def unique_names(names) -> list:
    """Safe file names, one per name, none twice (compared without case, as Windows does): 'Bolt', 'Bolt 2' …"""
    out, used = [], set()
    for n in names:
        base = safe_name(n)
        cand, k = base, 2
        while cand.lower() in used:
            cand = f"{base} {k}"
            k += 1
        used.add(cand.lower())
        out.append(cand)
    return out


def part_folder(path: str) -> str:
    """Where one file per part goes: a folder beside ``path`` named after it ('crane.stl' -> 'crane')."""
    return os.path.splitext(path)[0]


def new_part_folder(path: str) -> str:
    """Reserve a fresh directory, even if an earlier export left only one file."""
    base = folder = part_folder(path)
    number = 1
    while True:
        try:
            os.makedirs(folder)
            return folder
        except FileExistsError:
            number += 1
            folder = f"{base} {number}"


def summary(fmt: str, n_parts: int, n_files: int, units: str, path: str, folder: str = "") -> str:
    """The line after an export: 'Exported 37 parts as STL in mm: crane.stl'."""
    p = "part" if n_parts == 1 else "parts"
    where = os.path.basename(path)
    if folder or n_files > 1:
        from .words import plural
        where = f"{plural(n_files, 'file')} in the folder {os.path.basename(folder or part_folder(path))}"
    return f"Exported {n_parts} {p} as {TITLES[fmt]} in {units.lower()}: {where}"
