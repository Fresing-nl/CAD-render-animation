import sys, bpy, io
LOG = []
class Tee(io.TextIOBase):
    def __init__(self, orig, tag): self.orig, self.tag = orig, tag
    def write(self, s):
        open("./cap_"+self.tag+".txt","a").write(s); return self.orig.write(s)
    def flush(self): self.orig.flush()
sys.stderr = Tee(sys.stderr, "err"); sys.stdout = Tee(sys.stdout, "out")

def bad_handler(scene, *a):
    raise ValueError("handler boom")
bpy.app.handlers.frame_change_pre.append(bad_handler)
bpy.context.scene.frame_set(3)

class OT(bpy.types.Operator):
    bl_idname = "test.boom"; bl_label = "boom"
    def execute(self, context):
        raise KeyError("op boom")
bpy.utils.register_class(OT)
try:
    bpy.ops.test.boom()
except Exception as e:
    print("caller got", type(e).__name__)

def tick():
    raise RuntimeError("timer boom")
bpy.app.timers.register(tick, first_interval=0.0)
import time
def done():
    got = "".join(s for t, s in LOG if t == "err")
    sys.__stdout__.write("CAPTURED STDERR:\n" + got + "\nEND\n")
    sys.__stdout__.flush()
    import os; os._exit(0)
bpy.app.timers.register(done, first_interval=0.5)
