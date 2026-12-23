"""Route 2, step 1: Blender's own liquid simulation (FLIP + spray / foam / bubble particles) on round 2's rocks:
``sim.py <fall|weir> <resolution> <frames> <cache folder>`` then ``<cache>/points/*.npy`` (every frame's liquid and
spray points with their speeds)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np                      # noqa: E402
import lib2 as L                        # noqa: E402
import bpy                              # noqa: E402
import r1                               # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
what, res, frames, out = argv[0], int(argv[1]), int(argv[2]), os.path.abspath(argv[3])
X0, FOOT, TOP, WX = L.X0, L.FOOT, L.TOP, L.WX
sc, bvh, stones, wn, mesh = L.scene2()
if what == "fall":
    lo, hi = np.array([X0 - 1.5, -3.0, FOOT - 0.55]), np.array([X0 + 4.3, 3.0, TOP + 0.65])
    half, level_in, level_out, vin, xin = 2.5, TOP + 0.10, FOOT, 1.6, X0 - 1.1
else:
    lo, hi = np.array([WX - 1.3, -2.62, wn["bed"] - 0.1]), np.array([WX + 4.6, 2.62, wn["up"] + 0.65])
    half, level_in, level_out, vin, xin = 2.5, wn["up"], wn["down"], 1.15, WX - 0.95
step = 0.03
gr = r1.Ground(bvh, lo[0] - 0.1, hi[0] + 0.1, lo[1] - 0.1, hi[1] + 0.1, step)
bottom = lo[2] + 0.10
H = np.maximum(gr.H, bottom)
if what == "fall":                      # the bed upstream, closed banks beside the pool
    yy = gr.y0 + np.arange(H.shape[1]) * step
    H[:, np.abs(yy) > 2.72] = np.maximum(H[:, np.abs(yy) > 2.72], FOOT + 0.5)
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 25
sc.frame_start, sc.frame_end = 1, frames
nx, ny = H.shape                        # a closed block under the heights
xs, ys = gr.x0 + np.arange(nx) * step, gr.y0 + np.arange(ny) * step
X, Y = np.meshgrid(xs, ys, indexing="ij")
top = np.stack([X.ravel(), Y.ravel(), H.ravel()], 1)
low = np.stack([X.ravel(), Y.ravel(), np.full(X.size, lo[2] - 0.4)], 1)
n = nx * ny
F = L.P1.grid_faces(nx, ny)
idx = np.arange(n).reshape(nx, ny)
ring = np.concatenate([idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]])
side = np.stack([ring, np.roll(ring, -1), np.roll(ring, -1) + n, ring + n], 1)
rocks = L.obj("rocks", np.concatenate([top, low]), np.concatenate([F[:, ::-1], F + n, side]))


def box(name, a, b):
    c = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])], float)
    return L.obj(name, c, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3], [0, 2, 6, 4]], smooth=False)


def fluid(ob, kind):
    md = ob.modifiers.new("Fluid", "FLUID")
    md.fluid_type = kind
    return md.domain_settings if kind == "DOMAIN" else md.effector_settings if kind == "EFFECTOR" else md.flow_settings


for ob in bpy.data.objects:                                   # all normals outwards
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
fluid(rocks, "EFFECTOR").effector_type = "COLLISION"
bed_in = float(np.median(gr.at(np.full(50, xin + 0.1), np.linspace(-2, 2, 50))))
inn = box("in", (xin, -half, bed_in + 0.02), (xin + 0.22, half, level_in))
f = fluid(inn, "FLOW")
f.flow_type, f.flow_behavior, f.use_initial_velocity = "LIQUID", "INFLOW", True
f.velocity_coord = (vin, 0, 0)
dam = box("dam", (lo[0], -3.2, lo[2]), (xin - 0.03, 3.2, hi[2] - 0.02))
fluid(dam, "EFFECTOR").effector_type = "COLLISION"
px = (X0 + 0.9) if what == "fall" else WX + wn["run"] * 0.75
pool = box("pool", (px, lo[1] + 0.05, lo[2] + 0.06), (hi[0] - 0.1, hi[1] - 0.05, level_out))
f = fluid(pool, "FLOW")
f.flow_type, f.flow_behavior = "LIQUID", "GEOMETRY"
wall = box("sill", (hi[0] - 0.42, lo[1], lo[2]), (hi[0] - 0.30, hi[1], level_out - 0.10))      # holds the pool's level
fluid(wall, "EFFECTOR").effector_type = "COLLISION"
dm = box("domain", lo, hi)
d = fluid(dm, "DOMAIN")
d.domain_type = "LIQUID"
d.cache_directory = out
d.cache_type = "ALL"
d.cache_frame_start, d.cache_frame_end = 1, frames
d.resolution_max = res
d.use_mesh = False
d.flip_ratio = 0.97
d.particle_number, d.particle_radius = 2, 1.0
d.use_adaptive_timesteps, d.cfl_condition, d.timesteps_min, d.timesteps_max = True, 3.0, 1, 5
d.use_collision_border_front = d.use_collision_border_back = True
d.use_collision_border_left = True
d.use_collision_border_right = False
d.use_collision_border_top = False
d.use_collision_border_bottom = True
d.use_spray_particles = d.use_foam_particles = d.use_bubble_particles = True
d.sndparticle_combined_export = "OFF"
d.particle_scale = 1
d.sndparticle_potential_max_wavecrest, d.sndparticle_potential_max_trappedair = 6.0, 12.0
d.sndparticle_potential_min_trappedair, d.sndparticle_potential_min_wavecrest = 2.0, 1.5
d.sndparticle_potential_min_energy, d.sndparticle_potential_max_energy = 0.4, 5.0
d.sndparticle_sampling_wavecrest, d.sndparticle_sampling_trappedair = 45, 9
d.sndparticle_life_min, d.sndparticle_life_max = 1.0, 3.0
bpy.context.view_layer.objects.active = dm
dm.select_set(True)
t = time.time()
print("bake", bpy.ops.fluid.bake_all(), flush=True)
bake_s = time.time() - t
ptdir = os.path.join(out, "points")                   # a file a frame: all in memory at once was 13 GB
os.makedirs(ptdir, exist_ok=True)
count = {}
first = int(argv[4]) if len(argv) > 4 else 1
for k in range(1, frames + 1):
    sc.frame_set(k)
    if k < first:
        continue
    ev = dm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    for ps in ev.particle_systems:
        m = len(ps.particles)
        if not m:
            continue
        c, v = np.zeros(m * 3, np.float32), np.zeros(m * 3, np.float32)
        ps.particles.foreach_get("location", c)
        ps.particles.foreach_get("velocity", v)
        a = np.concatenate([c.reshape(-1, 3), v.reshape(-1, 3)], 1)      # what can be seen: not the depth of the pool
        a = a[(a[:, 2] > level_out - 0.12) & (a[:, 0] < hi[0] - 0.45)]
        if ps.settings.type == "BUBBLE":                      # only counted (how white the water is): a quarter will do
            a = a[::4]
        np.save(os.path.join(ptdir, f"{ps.settings.type.lower()}_{k}.npy"), a)
        count[ps.settings.type.lower()] = len(a)
np.savez(os.path.join(ptdir, "info.npz"), bake_s=bake_s, lo=lo, hi=hi, first=first, frames=frames, res=res)
print("RESULT", what, res, "bake s", round(bake_s, 1), count)
