"""Second half of the wheel test: the guided steps, inside Blender's own window, as the app would read the wheel.

    blender --factory-startup --python in_blender.py -- <results folder>          (WHEEL_TEST_MADEUP=1: a made-up wheel)
"""
import json
import os
import sys

import blf
import bpy
import gpu
from gpu_extras.batch import batch_for_shader

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import steps  # noqa: E402
import ways  # noqa: E402

FOLDER = sys.argv[sys.argv.index("--") + 1]
COLOURS = {"head": (1, 1, 1, 1), "text": (0.85, 0.87, 0.9, 1), "dim": (0.55, 0.58, 0.62, 1), "go": (0.45, 0.9, 0.5, 1),
           "warn": (1.0, 0.75, 0.3, 1)}
KEYS = {"SPACE": "SPACE", "BACK_SPACE": "BACK", "ESC": "ESC", "P": "P", "Y": "Y", "N": "N"}
run = None
text = open(os.path.join(FOLDER, "Wheel result.txt"), "a", encoding="utf-8")


def write(line: str) -> None:
    text.write(line + "\n")
    text.flush()                                                 # a crash loses nothing


def open_ways() -> list:
    if os.environ.get("WHEEL_TEST_MADEUP"):
        import madeup
        return [madeup.Wheel()]
    with open(os.path.join(FOLDER, "ways.json"), encoding="utf-8") as f:
        good, out = json.load(f), []
    for c in ways.ALL:
        if c.key in good:
            write(f"(opening {c.title} inside Blender)")
            w = c()
            try:
                w.open()
                out.append(w)
            except Exception as e:
                write(f"  does not open inside Blender: {type(e).__name__}: {e}")
    return out


def wrap(size: float, words: str, width: float) -> list:
    blf.size(0, size)
    out, line = [], ""
    for word in words.split(" "):
        if line and blf.dimensions(0, f"{line} {word}")[0] > width:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}" if line else word
    return out + [line]


def draw():
    region = bpy.context.region
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    w, h = region.width, region.height
    shader.uniform_float("color", (0.09, 0.1, 0.12, 1))
    batch_for_shader(shader, "TRIS", {"pos": [(0, 0), (w, 0), (w, h), (0, 0), (w, h), (0, h)]}).draw(shader)
    if run is None:
        return
    k = min(w / 1600, h / 900)
    y, rows = h - 60 * k, run.lines()
    for n, (size, colour, words) in enumerate(rows):
        if n == len(rows) - 1:
            y = 60 * k + size * k * 1.55                         # what the keys do: always at the same place, at the bottom
        for part in wrap(size * k, words, w - 160 * k):
            y -= size * k * 1.55
            blf.size(0, size * k)
            blf.color(0, *COLOURS[colour])
            blf.position(0, 80 * k, y, 0)
            blf.draw(0, part)


class WHEELTEST_OT_run(bpy.types.Operator):
    bl_idname = "wm.fresing_wheel_test"
    bl_label = "Fresing wheel test"

    def invoke(self, context, _event):
        wm = context.window_manager
        self.timer = wm.event_timer_add(0.008, window=context.window)
        self.shown = self.late = 0
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type == "TIMER":
            if run.done:
                self.late += 1
                if self.late == 250:                             # about 2 s to read "Done"
                    bpy.ops.wm.quit_blender()
                    return {"FINISHED"}
            run.tick()
            self.shown += 1
            if self.shown % 4 == 0:
                for area in context.window.screen.areas:
                    area.tag_redraw()
        elif event.value == "PRESS" and event.type in KEYS and not event.is_repeat:
            run.key(KEYS[event.type])
        return {"RUNNING_MODAL"}


def start():
    global run
    window = bpy.context.window_manager.windows[0]
    area = max(window.screen.areas, key=lambda a: a.width * a.height)
    if area.type != "VIEW_3D":
        area.type = "VIEW_3D"
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.screen.screen_full_area(use_hide_panels=True)
    bpy.app.timers.register(begin, first_interval=0.5)


def begin():
    global run
    window = bpy.context.window_manager.windows[0]
    area = max(window.screen.areas, key=lambda a: a.width * a.height)
    area.spaces.active.show_gizmo = area.spaces.active.overlay.show_overlays = False
    write("\n=== The guided test, inside Blender " + bpy.app.version_string)
    run = steps.Run(open_ways(), write)
    with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
        bpy.ops.wm.fresing_wheel_test("INVOKE_DEFAULT")


bpy.utils.register_class(WHEELTEST_OT_run)
bpy.context.preferences.view.show_splash = False
bpy.types.SpaceView3D.draw_handler_add(draw, (), "WINDOW", "POST_PIXEL")
bpy.app.timers.register(start, first_interval=0.5)
