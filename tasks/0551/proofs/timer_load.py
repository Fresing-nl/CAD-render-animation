import bpy, sys, os, tempfile
def f():
    return 1.0
bpy.app.timers.register(f, first_interval=0.0)
print("registered before:", bpy.app.timers.is_registered(f))
p = os.path.join(tempfile.mkdtemp(), "a.blend")
bpy.ops.wm.save_as_mainfile(filepath=p)
bpy.ops.wm.open_mainfile(filepath=p)
print("registered after open:", bpy.app.timers.is_registered(f))
