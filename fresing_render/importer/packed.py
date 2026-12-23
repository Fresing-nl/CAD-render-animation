"""The app's own STEP files are shipped packed (task 0848): ``KB-20.step.gz`` beside ``KB-20.json`` – a quarter of the size.

Everything else keeps speaking of ``KB-20.step``: that is the name a library item gives, a placed model remembers and a
project made before still holds. Only who opens or looks at the file asks here; a file that lies there as it is, is
always used first. The reader unpacks into its own cache folder and takes the copy away once it is read.

Standard library only: the reader's own program (``step_reader.py``) uses it too.
"""

from __future__ import annotations

import gzip
import os
import shutil

EXT = ".gz"
STEP = (".step", ".stp")


def on_disk(path: str) -> str:
    """The file that really lies there for ``path``: itself, or its packed form (``path`` itself when neither is)."""
    path = str(path)
    if path.lower().endswith(STEP) and not os.path.isfile(path) and os.path.isfile(path + EXT):
        return path + EXT
    return path


def isfile(path: str) -> bool:
    return bool(path) and os.path.isfile(on_disk(path))


def name_of(name: str) -> str:
    """The name an app file goes by: ``KB-20.step.gz`` is ``KB-20.step``; any other name as it is."""
    return name[:-len(EXT)] if name.lower().endswith(tuple(e + EXT for e in STEP)) else name


def read_bytes(path: str) -> bytes:
    real = on_disk(path)
    with (gzip.open(real, "rb") if real != str(path) else open(real, "rb")) as fh:
        return fh.read()


def copy(path: str, target: str) -> str:
    """``path`` written to ``target`` as a plain file (a user's copy opens in any CAD program)."""
    real = on_disk(path)
    if real == str(path):
        shutil.copyfile(real, target)
    else:
        with gzip.open(real, "rb") as src, open(target, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
    return target


def plain(path: str, folder: str) -> str:
    """A plain file to open: ``path``, or its unpacked copy in ``folder`` (the caller removes that one)."""
    if on_disk(path) == str(path):
        return path
    return copy(path, os.path.join(folder, os.path.basename(path)))


def pack(path: str) -> str:
    """``path`` packed beside itself, the plain file gone; the same content always gives the same bytes."""
    with open(path, "rb") as fh:
        data = fh.read()
    with open(path + EXT, "wb") as fh:
        fh.write(gzip.compress(data, 9, mtime=0))
    os.remove(path)
    return path + EXT
