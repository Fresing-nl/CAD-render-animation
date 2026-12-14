"""Task 0579b3: "Make a lighter copy" in a Blender of its own (started by ``ops_screen_video.LighterJob``).

Run as: ``blender -b --factory-startup --python screen_lighter_run.py -- <package parent> <package name> <video>
<copy> <width>``. Blender prints "Video append frame N" for every frame it writes – the app reads that as the
progress; the last line is ``FR-LIGHTER-DONE``. Nothing of the open project is read or changed here.
"""

import importlib
import sys

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    parent, package, src, out, width = args[:5]
    sys.path.insert(0, parent)
    screens = importlib.import_module(package + ".blender.screens")
    screens.lighter_copy(src, out, int(width))
    print("FR-LIGHTER-DONE", flush=True)
