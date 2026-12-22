# Blender 5.2.3: a sub-panel still slides (0.3 s) while its area is closed -> crash at the next event.
#   blender --factory-startup --python show_panel_crash.py
# It splits the 3D view, lets the sub-panel change its height and closes the area while the panels slide, up to 25 times
# (1.4 s each). Blender stops at one of the first rounds (access violation in ui::handler_panel).
import bpy


class DEMO_PT_top(bpy.types.Panel):
    bl_space_type, bl_region_type, bl_category = "VIEW_3D", "UI", "Demo"
    bl_label = "Top"

    def draw(self, context):
        self.layout.label(text="top")


class DEMO_PT_sub(bpy.types.Panel):
    bl_space_type, bl_region_type, bl_category = "VIEW_3D", "UI", "Demo"
    bl_label, bl_parent_id = "Sub-panel", "DEMO_PT_top"
    rows = 1

    def draw(self, context):
        for i in range(DEMO_PT_sub.rows):
            self.layout.label(text=f"row {i}")


class DEMO_PT_under(bpy.types.Panel):
    bl_space_type, bl_region_type, bl_category = "VIEW_3D", "UI", "Demo"
    bl_label = "Under"

    def draw(self, context):
        self.layout.label(text="under")


for cls in (DEMO_PT_top, DEMO_PT_under, DEMO_PT_sub):
    bpy.utils.register_class(cls)


def views():
    return [a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == "VIEW_3D"]


def call(op, **kw):
    win = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=win, screen=win.screen, area=views()[0]):
        op(**kw)


def show_tab():
    views()[0].spaces.active.show_region_ui = True


def pick_tab():
    for area in views():
        next(r for r in area.regions if r.type == "UI").active_panel_category = "Demo"


def split():
    call(bpy.ops.screen.area_split, direction="VERTICAL", factor=0.5)


def grow():                                    # the sub-panel gets another height: the panels start to slide
    DEMO_PT_sub.rows = 7 - DEMO_PT_sub.rows
    for area in views():
        area.tag_redraw()


def close():                                   # ... and their area is closed 0.1 s later
    call(bpy.ops.screen.area_close)


ROUND = [(split, 0.3), (pick_tab, 0.4), (grow, 0.05), (lambda: None, 0.05), (close, 0.6)]
STEPS = [(show_tab, 0.8)] + 25 * ROUND


def run():                                     # one step after the other, Blender draws in between
    if not STEPS:
        print("still running", flush=True)
        return None
    step, wait = STEPS.pop(0)
    step()
    if step is close:
        print("rounds left:", len(STEPS) // len(ROUND), flush=True)
    return wait


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(run, first_interval=1.0)
