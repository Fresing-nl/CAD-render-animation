"""Task 0983: the second Blender of ``open_check.py``: opens the file named last on its command line and prints whether that
worked (plain ASCII lines). Run as a script of its own – never imported by the app."""

import sys

import bpy

HERE, OPENS, NOT, FORMAT = "FR-CHECK-HERE", "FR-CHECK-OPENS", "FR-CHECK-NOT", "FR-CHECK-FORMAT"


def main(path: str) -> None:
    print(HERE, flush=True)
    try:
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
        found = [sc.get("fr_format") for sc in bpy.data.scenes if sc.library is None]      # (core/compat.STAMP)
        print(FORMAT, max((f for f in found if isinstance(f, int)), default=0), flush=True)
        print(OPENS if len(bpy.data.scenes) else NOT, flush=True)
    except Exception as exc:  # noqa: BLE001
        print(ascii(str(exc)), flush=True)
        print(NOT, flush=True)


if __name__ == "__main__":
    main(sys.argv[-1])
