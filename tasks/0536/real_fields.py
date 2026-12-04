"""Task 0536: how Blender 5.2.3 itself draws length / angle / mass fields under each scene unit setting (real Blender,
xvfb, factory settings – not the app). Saves one picture per setting into $OUT (default /tmp/0536_fields).

xvfb-run -a -s "-screen 0 1400x900x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --factory-startup \
    -p 0 0 1400 900 --enable-event-simulate --python tasks/0536/real_fields.py
"""
import os
import bpy

OUT = os.environ.get("OUT", "/tmp/0536_fields")
os.makedirs(OUT, exist_ok=True)
VALUES = [("Bolt hole Ø", 0.0135, "LENGTH"), ("Plate", 0.012, "LENGTH"), ("Boom length", 32.5, "LENGTH"),
          ("Water depth", 124.0, "LENGTH"), ("Crane radius", 18.25, "LENGTH"), ("Tilt", 0.2618, "ROTATION"),
          ("Load", 12500.0, "MASS"), ("Wind", 9.5, "VELOCITY")]


class FRU_Props(bpy.types.PropertyGroup):
    pass


for i, (name, v, unit) in enumerate(VALUES):
    kw = dict(name=name, default=v, precision=3)
    if unit == "ROTATION":
        kw.update(subtype="ANGLE")
    else:
        kw.update(unit=unit)
    FRU_Props.__annotations__[f"v{i}"] = bpy.props.FloatProperty(**kw)


class FRU_PT_panel(bpy.types.Panel):
    bl_order = -100
    bl_space_type, bl_region_type, bl_category, bl_label = "VIEW_3D", "UI", "Item", "Blender's own fields"

    def draw(self, context):
        us = context.scene.unit_settings
        self.layout.label(text=f"{us.system} · length {us.length_unit} · mass {us.mass_unit} · "
                               f"separate {us.use_separate}")
        for i in range(len(VALUES)):
            self.layout.prop(context.scene.fru, f"v{i}")


bpy.utils.register_class(FRU_Props)
bpy.utils.register_class(FRU_PT_panel)
bpy.types.Scene.fru = bpy.props.PointerProperty(type=FRU_Props)

SETTINGS = [("METRIC", "MILLIMETERS", "KILOGRAMS", False), ("METRIC", "METERS", "TONNES", False),
            ("METRIC", "ADAPTIVE", "ADAPTIVE", False), ("IMPERIAL", "INCHES", "POUNDS", False),
            ("IMPERIAL", "FEET", "POUNDS", False), ("IMPERIAL", "FEET", "POUNDS", True)]
state = {"i": 0, "wait": 0}


def setup():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS")     # the first-start splash (needs --enable-event-simulate)
    win.event_simulate(type="ESC", value="RELEASE")
    for area in win.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces[0].show_region_ui = True
            for r in area.regions:
                if r.type == "UI":
                    pass
    bpy.context.preferences.system.use_region_overlap = False
    return None


def step():
    i = state["i"]
    if i >= len(SETTINGS):
        bpy.ops.wm.quit_blender()
        return None
    us = bpy.context.scene.unit_settings
    if state["wait"] == 0:
        us.system, us.length_unit, us.mass_unit, us.use_separate = SETTINGS[i]
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                a.tag_redraw()
        state["wait"] = 1
        return 0.5
    # screenshot_area draws black under xvfb: take the screen with ImageMagick (as the repo's real-app tools do)
    import subprocess
    subprocess.run(["import", "-window", "root", os.path.join(OUT, f"{i}_{'_'.join(map(str, SETTINGS[i]))}.png")],
                   check=False)
    state["i"] += 1
    state["wait"] = 0
    return 0.2


bpy.app.timers.register(setup, first_interval=0.5)
bpy.app.timers.register(step, first_interval=1.5)
