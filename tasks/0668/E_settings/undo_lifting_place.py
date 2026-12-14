"""0668 area E – one of the twelve modals task 0565 listed: Ctrl+Z while Lifting > Place… is placing a crane
(the crane's model came in, inside the modal, with no undo step; the modal passes Ctrl+Z to Blender).

Steps: the crane test model imported (an undo step), one more undo step (a joint-free change: Light look), Place…
AT-40 by mouse; once it follows the mouse: Ctrl+Z, Ctrl+Z, Ctrl+Z as keys, each in its own timer step. Writes what it
saw after each to $E_OUT (E_CONTROL=1: a click puts the crane down first – the control); a crash ends Blender (exit 139) with the last line written.

    E=tasks/0668/E_settings; U=/tmp/claude-0/s/457734046528/scratchpad/fr_user_E
    E_OUT=$E/undo_lifting_place.json BLENDER_USER_RESOURCES=$U FRESING_LIFTING_UNDERSTOOD=1 \\
      xvfb-run -a -s "-screen 0 1600x1000x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender \\
      --app-template fresing_render --enable-event-simulate -p 0 0 1600 1000 --python $E/undo_lifting_place.py
"""

import importlib
import json
import os

import bpy

OUT = os.environ.get("E_OUT", "/tmp/e_undo.json")
CRANE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "tests", "data", "test_crane_a.step"))
LOG = []
S = {"step": 0, "n": 0}


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def ov():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def note(**kw):
    sc = bpy.context.scene
    kw.update(objects=len(bpy.data.objects), cranes=len(sc.fresing.lifting.cranes) if sc else -1)
    LOG.append(kw)
    json.dump(LOG, open(OUT, "w"), indent=1)
    print("[E-UNDO]", kw, flush=True)


def key(k, **mods):
    win, _a, region = ui()
    x, y = region.x + region.width // 2, region.y + region.height // 2
    win.event_simulate(type=k, value="PRESS", x=x, y=y, **mods)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, **mods)


def tick():
    S["n"] += 1
    st = S["step"]
    try:
        if st == 0:
            if pkg() is None:
                return 0.5
            key("ESC")                                         # the splash first (its own step: CLAUDE.md 8)
            S["step"] = 10
            return 1.0
        if st == 10:
            with ov():
                bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=CRANE, quality="draft")
            S["step"] = 1
            return 1.0
        if st == 1:
            if bpy.context.scene.fresing.model_count == 0:
                if S["n"] > 300:
                    note(at="the model never came")
                    S["step"] = 9
                return 0.5
            bpy.context.scene["e_mark"] = 1
            bpy.ops.ed.undo_push(message="E mark 1")
            bpy.context.scene["e_mark"] = 2
            bpy.ops.ed.undo_push(message="E mark 2")
            with ov():
                bpy.ops.fresing.lifting_pick("EXEC_DEFAULT", True,
                                             path=os.path.join(mod("core.lifting_library").BUILTIN_DIR, "AT-40"))
            note(at="before Place…")
            with ov():
                res = bpy.ops.fresing.lifting_place("INVOKE_DEFAULT", True)
            note(at="Place… invoked", res=list(res))
            S["step"] = 2
            return 1.0
        if st == 2:
            if not bpy.context.scene.fresing.lifting.cranes:
                if S["n"] > 400:
                    note(at="the crane never came")
                    S["step"] = 9
                return 0.5
            win, _a, region = ui()
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 500, y=region.y + 400)
            note(at="crane placing (follows the mouse)")
            if os.environ.get("E_CONTROL"):              # control run: the click puts it down first (its undo step)
                win.event_simulate(type="LEFTMOUSE", value="PRESS", x=region.x + 500, y=region.y + 400)
                win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=region.x + 500, y=region.y + 400)
                note(at="control: clicked to place")
            S["step"] = 3
            S["z"] = 0
            return 1.5
        if st == 3:
            S["z"] += 1
            key("Z", ctrl=True)
            note(at=f"Ctrl+Z {S['z']} sent")
            if S["z"] >= 3:
                S["step"] = 4
            return 2.0
        if st == 4:
            names = [o.name for o in bpy.data.objects][:3]
            note(at="alive after 3 Ctrl+Z", first=names, mark=bpy.context.scene.get("e_mark"))
            key("ESC")
            S["step"] = 9
            return 1.0
        if st == 9:
            note(at="end")
            win = bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=win):
                bpy.ops.wm.quit_blender()
            return None
    except Exception as exc:  # noqa: BLE001
        note(at=f"error in step {st}", error=repr(exc))
        S["step"] = 9
        return 0.5
    return None


bpy.app.timers.register(tick, first_interval=4.0, persistent=True)
