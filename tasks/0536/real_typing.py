"""Task 0536: what typing into one of Blender's own length fields does (Item > Transform > Location X of the Cube) (real Blender 5.2.3, xvfb, factory settings),
and whether setting the scene's units from Python marks a saved project as changed.

B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
$B -b --factory-startup --python-expr "import bpy; bpy.ops.wm.save_as_mainfile(filepath='/tmp/0536_empty.blend')"
xvfb-run -a -s "-screen 0 1400x900x24" $B --factory-startup -p 0 0 1400 900 --enable-event-simulate \
    /tmp/0536_empty.blend --python tasks/0536/real_typing.py
Prints lines "[0536] ..." – typed text, scene units, the value stored (metres).
"""
import bpy

TRIES = [("METRIC", "METERS", "1"), ("METRIC", "METERS", "2,5"), ("METRIC", "MILLIMETERS", "2,5"), ("METRIC", "METERS", "2.5"),
         ("METRIC", "MILLIMETERS", "300"), ("METRIC", "MILLIMETERS", "2 ft 3 in"), ("IMPERIAL", "FEET", "2' 3\""),
         ("IMPERIAL", "INCHES", "1 500"), ("METRIC", "METERS", "1,5,3")]


class FRU_PT_type(bpy.types.Panel):
    bl_space_type, bl_region_type, bl_category, bl_label = "VIEW_3D", "UI", "Item", "Type here"
    bl_order = -100

    def draw(self, context):
        self.layout.prop(context.scene, "fru_depth", text="")


bpy.types.Scene.fru_depth = bpy.props.FloatProperty(name="Depth", default=1.0, unit="LENGTH", precision=3)
bpy.utils.register_class(FRU_PT_type)
st = {"i": -1, "phase": 0, "region": None}


def log(*a):
    print("[0536]", *a, flush=True)


def ev(win, t, v="PRESS", **kw):
    win.event_simulate(type=t, value=v, **kw)


def key_text(win, text):
    names = {" ": "SPACE", ",": "COMMA", ".": "PERIOD", "'": "QUOTE", '"': "QUOTE"}
    for ch in text:
        t = names.get(ch) or ({str(d): w for d, w in zip(range(10), ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE",
                                                                      "SIX", "SEVEN", "EIGHT", "NINE"])}.get(ch)
                               or ch.upper())
        shift = ch == '"'
        if shift:
            ev(win, "LEFT_SHIFT")
        ev(win, t, unicode=ch, shift=shift)
        ev(win, t, "RELEASE", shift=shift)
        if shift:
            ev(win, "LEFT_SHIFT", "RELEASE")


def step():
    win = bpy.context.window_manager.windows[0]
    sc = bpy.context.scene
    if st["i"] == -1:
        ev(win, "ESC"); ev(win, "ESC", "RELEASE")           # the first-start splash
        st["i"] = 0
        log("is_dirty after open:", bpy.data.is_dirty)
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                a.spaces[0].show_region_ui = True
        bpy.context.preferences.system.use_region_overlap = False
        sc.unit_settings.system = "IMPERIAL"
        st["phase"] = 9
        return 0.5
    if st["phase"] == 9:
        log("is_dirty after scene.unit_settings.system set from a timer:", bpy.data.is_dirty)
        st["phase"] = 0
        return 0.3
    if st["i"] >= len(TRIES):
        bpy.ops.wm.quit_blender()
        return None
    system, lu, text = TRIES[st["i"]]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "UI")
    x = region.x + region.width // 2
    if st["phase"] == 0:
        sc.unit_settings.system, sc.unit_settings.length_unit = system, lu
        bpy.data.objects['Cube'].location.x = 1.0   # the field typed into: Item > Transform > Location X
        area.tag_redraw()
        st["phase"] = 1
        return 0.4
    if st["phase"] == 1:
        # the field is the first row under the panel's title: find it from the region's top
        y = region.y + region.height - 62
        ev(win, "MOUSEMOVE", "NOTHING", x=x, y=y)
        if st["i"] == 0:   # the first click into the side panel only focuses it (CLAUDE.md section 8)
            ev(win, "LEFTMOUSE", x=x, y=y); ev(win, "LEFTMOUSE", "RELEASE", x=x, y=y)
            ev(win, "ESC"); ev(win, "ESC", "RELEASE")
        ev(win, "LEFTMOUSE", x=x, y=y); ev(win, "LEFTMOUSE", "RELEASE", x=x, y=y)   # a click edits a text field
        st["phase"] = 2
        return 0.3
    if st["phase"] == 2:
        ev(win, "A", ctrl=True); ev(win, "A", "RELEASE", ctrl=True)
        key_text(win, text)
        ev(win, "RET"); ev(win, "RET", "RELEASE")
        st["phase"] = 3
        return 0.4
    if st["i"] == -5:
        import subprocess
        subprocess.run(["import", "-window", "root", "/tmp/0536_typing.png"], check=False)
    log(f"{system}/{lu}: typed {text!r} -> stored {bpy.data.objects['Cube'].location.x!r} m")
    st["i"] += 1
    st["phase"] = 0
    return 0.1


bpy.app.timers.register(step, first_interval=1.0)
