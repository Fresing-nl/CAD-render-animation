"""Prep 0579d: what the Screen step's box and the Screens window's "When" draw, as text (bpy module, no screen).
Run on branch prep/0579d-on-0585g:  ~/venv/bin/python tasks/0579d_prep/box_text.py > tasks/0579d_prep/box_text.txt"""
import os
import sys
import tempfile

import bpy
import addon_utils

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, ops_screen_steps, screens  # noqa: E402
from fresing_render.blender.steps import screen as S  # noqa: E402

ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", "test_decals_a.step"), quality="draft")
sc = bpy.context.scene
p = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL"), key=lambda o: o[build.PROP_UID])[0]
it = screens.add(p, 5, (0.2, 0.15, 0.01), (0, 0, 1), video=os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4"))
it.start = "STANDBY"
a = sc.fresing.animations.add()
a.name, a.fps = "Demo", "25"
sc.fresing.animations_index = 0
for start, do, at in ((1.0, "PLAY", 3.0), (4.0, "PAUSE", 0), (6.0, "GO_ON", 0), (9.0, "PICTURE", 0), (11.0, "OFF", 0)):
    b = a.blocks.add()
    b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", start, 0.0
    b.scr_key, b.scr_do, b.scr_at = it.key, do, at
a.blocks_index = 0
warnings = animation.bake(sc, a)
OUT = []


class L:
    enabled = True
    alert = False
    scale_y = 1.0
    use_property_split = False

    def __init__(self, depth=0):
        self.d = depth

    def __getattr__(self, name):
        def call(*args, **kw):
            pad = "  " * self.d
            if name == "label":
                OUT.append(pad + kw.get("text", ""))
            elif name == "operator":
                OUT.append(pad + "[" + (kw.get("text") or args[0]) + "]")
                return type("Op", (), {})()
            elif name == "prop":
                OUT.append(pad + f"{kw.get('text', args[1])}: {getattr(args[0], args[1])!r}")
            elif name in ("box", "column", "row", "split"):
                return L(self.d + (1 if name == "box" else 0))
            return L(self.d)
        return call


print("Build's warnings:", warnings.get("warnings") if isinstance(warnings, dict) else warnings)
print("\n== the markers ==")
for m in sorted(sc.timeline_markers, key=lambda m: m.frame):
    print(f"  {m.frame:4d}  {m.name}")
print("\n== the step box (step 1) ==")
S.draw(L(), bpy.context, sc, a, a.blocks[0])
print("\n".join(OUT))
OUT.clear()
print("\n== the Screens window: When ==")
ops_screen_steps.draw_when(L(), bpy.context, it)
print("\n".join(OUT))
fresing_render.unregister()
