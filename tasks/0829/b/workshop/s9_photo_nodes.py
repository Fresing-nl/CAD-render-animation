"""A photo ground from a hand-made material of Mine: is every node copied as it is?"""
from _c import *
app()
from fresing_render.blender import ground_photo as G
m=bpy.data.materials.new("FRM hand made"); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links
bs=next(n for n in N if n.type=="BSDF_PRINCIPLED")
im=bpy.data.images.new("c",8,8); im.pixels.foreach_set(np.full(256,.5,np.float32))
t=N.new("ShaderNodeTexImage"); t.image=im; tc=N.new("ShaderNodeTexCoord"); mp=N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"],mp.inputs[0]); L.new(mp.outputs[0],t.inputs[0])
v=N.new("ShaderNodeValue"); v.outputs[0].default_value=0.9; L.new(v.outputs[0],bs.inputs["Roughness"])
rgb=N.new("ShaderNodeRGB"); rgb.outputs[0].default_value=(1,.1,.1,1); mx=N.new("ShaderNodeMix"); mx.data_type="RGBA"; mx.blend_type="MULTIPLY"; mx.inputs[0].default_value=1
L.new(rgb.outputs[0],mx.inputs[7]); L.new(t.outputs[0],mx.inputs[6])
cu=N.new("ShaderNodeRGBCurve"); cu.mapping.curves[3].points[1].location=(1,.4); cu.mapping.update(); L.new(mx.outputs[2],cu.inputs["Color"]); L.new(cu.outputs[0],bs.inputs["Base Color"])
iv=N.new("ShaderNodeInvert"); iv.mute=True
g=bpy.data.node_groups.new("g","ShaderNodeTree"); G.build(g,m,"own:x",True)
f=lambda ty:next(n for n in g.nodes if n.bl_idname==ty)
print("Value node (roughness): material",round(v.outputs[0].default_value,3),"ground",round(f("ShaderNodeValue").outputs[0].default_value,3))
print("Colour node (tint): material",[round(x,2) for x in rgb.outputs[0].default_value],"ground",[round(x,2) for x in f("ShaderNodeRGB").outputs[0].default_value])
print("RGB curve's end point: material",[round(x,2) for x in cu.mapping.curves[3].points[1].location],"ground",[round(x,2) for x in f("ShaderNodeRGBCurve").mapping.curves[3].points[1].location])
print("a muted node stays muted:",f("ShaderNodeInvert").mute)
