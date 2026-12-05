"""Task 0537, route C: a picture of a search field and its result rows drawn by real Blender 5.2.3 (not the app).

    xvfb-run -a -s "-screen 0 1100x760x24" <blender> --factory-startup -p 0 0 1100 760 --enable-event-simulate <empty.blend> \
        --python tasks/0537/blender_search_mock.py -- <index.json> <out.png> "<query>"

Draws the rows the way Settings > Keys draws its search (a text field that searches while you type, then rows): the
results come from tasks/0537/app_search.py. The buttons do nothing here; in a build they would open the panel, the lesson
step / test-tour stop, and the guide at the section.
"""
import os
import subprocess
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
args = sys.argv[sys.argv.index("--") + 1:]
INDEX, OUT, QUERY = args[0], args[1], args[2]

import json  # noqa: E402

import app_search  # noqa: E402

IDX = app_search.Index(json.load(open(INDEX, encoding="utf-8")))
ICONS = {"function": "TOOL_SETTINGS", "guide": "HELP", "lesson": "PLAY"}


class FRPROTO_OT_noop(bpy.types.Operator):
    """Prototype button: in a build it opens the panel, the lesson or the guide"""
    bl_idname = "frproto.noop"
    bl_label = "noop"
    what: bpy.props.StringProperty()

    def execute(self, context):
        return {"FINISHED"}


class FRPROTO_PT_search(bpy.types.Panel):
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"
    bl_label = "Search Fresing Render (prototype)"
    bl_order = -100

    def draw(self, context):
        lay = self.layout
        wm = context.window_manager
        lay.prop(wm, "frproto_q", text="", icon="VIEWZOOM")
        rows = IDX.search(wm.frproto_q, 7)
        lay.label(text=f"{len(rows)} results – functions first: Go there opens the panel")
        for it in rows:
            box = lay.box()
            r = box.split(factor=0.55)
            r.label(text=it["title"][:60], icon=ICONS[it["kind"]])
            sub = r.row(align=True)
            if it["kind"] == "function":
                sub.operator("frproto.noop", text="Go there", icon="RIGHTARROW").what = "go"
            if it.get("lesson") or it.get("tour"):
                sub.operator("frproto.noop", text="Show me", icon="PLAY").what = "show"
            if it["guide"]:
                sub.operator("frproto.noop", text="Guide", icon="HELP").what = "guide"
            g = box.row()
            g.enabled = False
            g.label(text=("Side panel: " if it["kind"] == "function" else "Guide: ") + it["where"][:80])


def setup():
    win = bpy.context.window
    for ev in ("PRESS", "RELEASE"):                          # the splash: Esc (needs --enable-event-simulate)
        try:
            win.event_simulate(type="ESC", value=ev)
        except Exception:  # noqa: BLE001
            pass
    bpy.types.WindowManager.frproto_q = bpy.props.StringProperty(name="Search", default=QUERY,
                                                                 options={"TEXTEDIT_UPDATE"})
    for cls in list(bpy.types.Panel.__subclasses__()):          # a mock: only our panel on the Scene tab
        if getattr(cls, "bl_space_type", "") == "PROPERTIES" and getattr(cls, "bl_context", "") == "scene":
            try:
                bpy.utils.unregister_class(cls)
            except RuntimeError:
                pass
    bpy.utils.register_class(FRPROTO_OT_noop)
    bpy.utils.register_class(FRPROTO_PT_search)
    scr = bpy.context.window.screen
    big = max(scr.areas, key=lambda a: a.width * a.height)
    big.ui_type = "PROPERTIES"
    big.spaces.active.context = "SCENE"
    for a in scr.areas:
        a.tag_redraw()
    bpy.app.timers.register(shot, first_interval=2.5)
    return None


def shot():
    subprocess.run(["import", "-window", "root", OUT], check=False)
    bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=0.3)
    return None


bpy.app.timers.register(setup, first_interval=1.0)
