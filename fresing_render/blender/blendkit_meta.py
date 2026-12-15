"""Task 0704: the licence notes of Blendkit's downloads, read by a helper Blender (study 0668 FG 9).

Run as a script, never imported by the app: ``blender --background --factory-startup --python blendkit_meta.py --
<out.json> <file.blend> …`` (or, Blender as a Python module, ``python -s blendkit_meta.py -- <out.json> …``). The helper
starts with an empty project, so linking a file for a moment costs a few ms – in the user's open project it cost
1.3–1.6 s a file at 25,000 objects (``lib_blendkit.read_meta``, measured in 0668). Writes ``{path: {"license", "author",
"name", "tags", "ok"}}`` as JSON (``<out>.part`` first, then renamed). Plain standard library + bpy: no Fresing import.
"""

import json
import os
import sys

KINDS = ("objects", "collections", "materials", "worlds", "images")


def read(bpy, path: str) -> dict:
    """One file's asset metadata: its first asset of the first kind it has, linked and taken away again."""
    note = {"license": "", "author": "", "name": "", "tags": [], "ok": False}
    lib = None
    try:
        with bpy.data.libraries.load(path, link=True, assets_only=True) as (src, dst):
            for attr in KINDS:
                names = list(getattr(src, attr, []) or [])
                if names:
                    setattr(dst, attr, names[:1])
                    break
        want = os.path.normcase(os.path.abspath(path))
        for attr in KINDS:
            for idb in list(getattr(bpy.data, attr)):
                if getattr(idb, "library", None) is None or not idb.library.filepath:
                    continue
                if os.path.normcase(os.path.abspath(bpy.path.abspath(idb.library.filepath))) != want:
                    continue
                lib = idb.library
                ad = getattr(idb, "asset_data", None)
                if ad is not None and not note["name"]:
                    note.update(license=str(getattr(ad, "license", "") or ""),
                                author=str(getattr(ad, "author", "") or ""),
                                tags=[t.name for t in ad.tags], name=idb.name)
        note["ok"] = True
    except Exception as exc:  # noqa: BLE001 - one unreadable file never stops the others
        note["error"] = " ".join(str(exc).split())[:200]
    finally:
        if lib is not None:
            try:
                bpy.data.libraries.remove(lib)
            except Exception:  # noqa: BLE001
                pass
    return note


def main(argv: list) -> int:
    if len(argv) < 1:
        return 2
    import bpy
    out, paths = argv[0], argv[1:]
    got = {p: read(bpy, p) for p in paths}
    part = out + ".part"
    with open(part, "w", encoding="utf-8") as fh:
        json.dump(got, fh)
    os.replace(part, out)
    return 0


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(args)                  # (no sys.exit: Blender ends by itself after a background script; the file is the answer)
