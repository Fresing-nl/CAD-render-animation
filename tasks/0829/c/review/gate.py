"""0777: every fresing.* button that is neither gated while a try is open nor says why it is safe."""
from _env import *
from fresing_render.blender import registry
out = []
for c in bpy.types.Operator.__subclasses__():
    pass
def subs(c):
    for s in c.__subclasses__():
        yield s; yield from subs(s)
for c in sorted({c for c in subs(bpy.types.Operator) if getattr(c, "bl_idname", "").startswith("fresing.")}, key=lambda c: c.bl_idname):
    if not RT.gated(c) and not getattr(c, "fr_with_try", ""): out.append(c.bl_idname[8:] + ":" + c.__module__.rsplit(".",1)[-1])
print(len(out)); print(" ".join(out))
