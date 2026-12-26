"""Inside Blender: a tiny command server for study 0601's prototypes. A timer reads cmd/<n>.py, runs it, writes
cmd/<n>.out (repr of `result`, or the traceback)."""
import glob, os, traceback, importlib, sys, json
import bpy
CMD = os.environ["PROTO_CMD"]
NS = {"bpy": bpy, "os": os, "json": json, "sys": sys}

def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
def mod(name):
    return importlib.import_module(pkg() + "." + name)
def ui(i=0):
    win = bpy.context.window_manager.windows[i]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region
def override(i=0):
    win, area, region = ui(i)
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)
def op(idname, *a, **kw):
    g, n = idname.split(".")
    with override():
        return getattr(getattr(bpy.ops, g), n)("EXEC_DEFAULT", True, **kw)
NS.update(pkg=pkg, mod=mod, ui=ui, override=override, op=op)

def tick():
    for p in sorted(glob.glob(os.path.join(CMD, "*.py"))):
        out = p[:-3] + ".out"
        if os.path.exists(out):
            continue
        NS["result"] = None
        try:
            exec(compile(open(p).read(), p, "exec"), NS)
            txt = repr(NS.get("result"))
        except Exception:
            txt = "ERROR\n" + traceback.format_exc()
        open(out + ".tmp", "w").write(txt)
        os.rename(out + ".tmp", out)
        break
    return 0.03
bpy.app.timers.register(tick, first_interval=1.0, persistent=True)
open(os.path.join(CMD, "ready"), "w").write("1")
