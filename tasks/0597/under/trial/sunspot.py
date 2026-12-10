"""Trial: the sun-disc spot 0312 saw through its lens dome – the cause. A glass sphere round the lens (0312's dome:
a water/air surface 0.35 m round the lens) vs the portal (no surface). The camera looks at the anti-sun point (the
sun straight behind it): a ray from the lens meets the sphere square, ~2 % of it is reflected straight back through
the lens' place – out of the sphere's far side, into the air, along the sun's direction: the sun disc, 2 % of a light
~10^4 x the sky, is a bright spot at the anti-sun point."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from setup import build
import underwater as U
import bpy
import numpy as np
mode = sys.argv[-1]
sc = build("/tmp/claude-0/s/862836474227/scratchpad/work", clarity=20, depth=10, w=320, h=180)
U.water_body(sc, 20)
U.far_wall(sc)
U.lens_dome(sc, 0.35)
sun, sky = U.sun_direction(sc)
x, y, z = -3.0, -10.0, 0.0
for _ in range(2):
    U.camera(sc, (x, y, z), (x - sun.x, y - sun.y, z - sun.z), lens=14)
    sc.frame_set(36)
    z = U.surface_z(sc, x, y) - 0.02
if mode in ("glass", "glass_cured"):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, segments=64, ring_count=32, location=(x, y, z))
    dome = bpy.context.active_object
    for p in dome.data.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new("dome")
    m.use_nodes = True
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    if mode == "glass":
        g = nt.nodes.new("ShaderNodeBsdfGlass")
        g.inputs["IOR"].default_value = 1.333
        g.inputs["Roughness"].default_value = 0.0
    else:                       # cure: the dome only lets light through (a refraction, no mirror)
        g = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(g.outputs[0], out.inputs["Surface"])
    dome.data.materials.append(m)
sc.render.filepath = f"/tmp/claude-0/s/862836474227/scratchpad/sun_{mode}.png"
sc.render.image_settings.file_format = "PNG"
t0 = time.perf_counter(); bpy.ops.render.render(write_still=True); dt = time.perf_counter() - t0
im = bpy.data.images.load(sc.render.filepath)
px = np.array(im.pixels[:]).reshape(180, 320, 4)[:, :, :3].mean(2)
c = px[80:100, 150:170]
print(mode, "centre max", round(float(c.max()), 3), "image median", round(float(np.median(px)), 3), "s", round(dt, 1))
