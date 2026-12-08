import bpy, os, sys, numpy as np
sys.path.insert(0,"/home/user/CAD-render-animation/tasks/0579")
import make_test_video as mtv
from PIL import Image
S="/tmp/claude-0/s/573057916755/scratchpad/pack"
def scene():
    sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.samples=1; sc.cycles.use_denoising=False
    sc.render.resolution_x,sc.render.resolution_y=320,180; sc.view_settings.view_transform="Standard"
    return sc
def shot(sc,f):
    sc.frame_set(f); sc.render.filepath=S+"/r.png"; bpy.ops.render.render(write_still=True)
    return mtv.read_code(np.asarray(Image.open(S+"/r.png").convert("RGB")))
mode=sys.argv[-1]
if mode=="make":
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=scene()
    bpy.ops.mesh.primitive_plane_add(size=1); ob=bpy.context.object; ob.scale=(1.6,0.9,1)
    cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); cam.data.type="ORTHO"; cam.data.ortho_scale=1.6; cam.location=(0,0,3); sc.collection.objects.link(cam); sc.camera=cam
    m=bpy.data.materials.new("m"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new("ShaderNodeOutputMaterial"); e=nt.nodes.new("ShaderNodeEmission"); t=nt.nodes.new("ShaderNodeTexImage"); t.interpolation="Closest"
    im=bpy.data.images.load(S+"/v.mp4"); im.source="MOVIE"; t.image=im; t.image_user.frame_duration=im.frame_duration
    nt.links.new(t.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],o.inputs[0]); ob.data.materials.append(m)
    print("BEFORE", shot(sc,30)); im.pack(); print("PACKED", bool(im.packed_file), im.packed_file.size if im.packed_file else 0)
    bpy.ops.wm.save_as_mainfile(filepath=S+"/p.blend"); print("BLEND", os.path.getsize(S+"/p.blend"))
else:
    bpy.ops.wm.open_mainfile(filepath=S+"/p.blend"); sc=scene()
    im=bpy.data.images[0]; print("FILEPATH", im.filepath, "packed", bool(im.packed_file))
    print("AFTER", {f:shot(sc,f) for f in (1,30,200)}, "has", im.has_data, im.frame_duration)
