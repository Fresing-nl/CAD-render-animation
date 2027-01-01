"""Is a mesh already what would be written into it? (task 0861f)

Writing any mesh - one triangle - makes Blender look at every object of the scene again before the next picture: about
65 - 75 ms in a project of 11,500 objects (study 0795, measured again in 0861f). The milled block, the chips, the coolant
and the liquid are drawn anew at every frame, often with exactly what they hold already (rapids, waits, a bit cutting
air, liquid at rest). Their writers ask ``holds`` first and leave such a mesh alone.

**The mesh is never read.** A writer leaves a short fingerprint of what it wrote on the mesh itself (``wrote``), so it
travels with the geometry through undo and a copy of the scene, and it counts only in the run of the app that wrote it.
Reading an attribute back looked simpler and is not safe: Blender 5.2.3 gives a mesh a private copy of an array that is
read, its corner normals stay pointing at the old one, and when nothing is written afterwards they are freed memory
(garbage in the picture, a crash not far off).

It only knows what the writers wrote. Whoever else changes such a mesh and keeps its numbers of points and faces calls
``forget`` (Paint faces on the milled block, the slots of merged parts, weather taken off). A change by hand in Edit
Mode is not seen: it stays until what is wanted changes, or a writer is told to write anyway.
"""

from __future__ import annotations

import hashlib
import os

import numpy as np

PROP = "fr_written"
RUN = os.urandom(6).hex()      # a fingerprint in a saved project says nothing to the next run (or another version)


def _digest(parts) -> str:
    h = hashlib.sha1()
    for name, values, kind in parts:
        if values is None:
            h.update(f"{name} none;".encode())
            continue
        a = np.ascontiguousarray(values, dtype=kind)
        h.update(f"{name} {a.size};".encode())
        h.update(a)
    return h.hexdigest()


def key(co, corners=(), starts=(), attrs=(), faces=(), normals=None) -> tuple:
    """What a write would put into a mesh: points (n, 3), face corners (the vertex of each), face starts, ``attrs``
    (name, array or None for "not there"), ``faces`` (name, whole numbers per face) and the corners' normals."""
    corners, starts = np.asarray(corners), np.asarray(starts)
    parts = [("co", co, np.float32), ("corners", corners, np.int32), ("starts", starts, np.int32)]
    parts += [(name, values, np.int32) for name, values in faces]
    for name, values in attrs:
        whole = values is not None and np.asarray(values).dtype.kind in "iu"
        parts.append((name, values, np.int32 if whole else np.float32))
    nrm = "-" if normals is None else _digest([("normals", normals, np.float32)])
    return (len(co), corners.size, starts.size), f"{RUN}:{_digest(parts)}:", nrm


def holds(me, k: tuple, keep_exact: bool = False) -> bool:
    """``me`` has what ``k`` (from ``key``) describes. ``keep_exact``: without normals wanted, the same geometry with
    normals of its own counts too (they are the better ones)."""
    counts, geometry, normals = k
    if (len(me.vertices), len(me.loops), len(me.polygons)) != counts:       # (a writer that emptied it, say)
        return False
    have = me.get(PROP)
    if not isinstance(have, str):
        return False
    return have == geometry + normals or (keep_exact and normals == "-" and have.startswith(geometry))


def wrote(me, k: tuple) -> None:
    """``me`` has just been written with what ``k`` describes."""
    me[PROP] = k[1] + k[2]


def forget(me) -> None:
    """Someone else has changed ``me``: its next writer writes it."""
    if PROP in me:
        del me[PROP]
