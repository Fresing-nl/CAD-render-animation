"""Does code sent through Blender Lab's execute tool get past Fresing Render's Client view lock? (bpy module)"""
import sys, os
sys.path.insert(0, "/home/user/CAD-render-animation/tasks/0750/proto")
sys.path.insert(0, "/home/user/CAD-render-animation")
sys.path.insert(0, sys.argv[1])
import bpy, helper as H, tools_v1 as T
H.use_tools(T)
sc = H.fresh_project(bpy, "crane", client_view=False)
from fresing_render.blender import workspaces
workspaces.switch(sc, "client")
print("lock on:", workspaces.locked(sc))
import blender_mcp_addon.mcp_to_blender_server as M
fn = [getattr(M, n) for n in dir(M) if n.startswith("_execute") or n == "execute_code"]
print("exec fns:", [f.__name__ for f in fn])
code = """
import bpy
from fresing_render.blender import workspaces
sc = bpy.context.scene
ob = bpy.data.objects.new("Lab cam", bpy.data.cameras.new("Lab cam")); sc.collection.objects.link(ob)
b = [o for o in sc.objects if o.name.startswith("BOOM")][0]; b.location.z += 1.0
result["camera_made"] = ob.name in sc.objects
workspaces.use_all(sc)
result["lock_after"] = workspaces.locked(sc)
"""
r = fn[0](code, strict_json=False) if fn else None
print("result:", getattr(r, "response", r))
