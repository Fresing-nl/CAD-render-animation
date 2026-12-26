"""tools/ui_screens.py with the sea on (section 5's water fields drawn in the user's units). Run as ui_screens.py."""
import runpy
g = runpy.run_path("/home/user/CAD-render-animation/tools/ui_screens.py", run_name="__shots__")
bpy = g["bpy"]


def s_sea():
    s = bpy.context.scene.fresing
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    g["log"]("sea on", s.background)
    return 2.0


steps = g["STEPS"]
steps.insert([f.__name__ for f in steps].index("s_state") + 1, s_sea)
