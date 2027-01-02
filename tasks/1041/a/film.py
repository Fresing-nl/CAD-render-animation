"""1041a – public boat and hook. From repo root run with bpy 5.2.3:
PYTHONPATH=. python tasks/1041/a/film.py OUTPUT [wake|hull|jets|together|film]
Pass frame indices after film for stills. For the six-second MP4 run
ffmpeg -framerate 15 -i OUTPUT/%03d.jpg -c:v libx264 -pix_fmt yuv420p -crf 16 -movflags +faststart stop.mp4

Benchmark modes time complete pictures, including scene updates and denoising.
For each separate run prepend the respective archived source tree to PYTHONPATH.
The mesh, camera, sample count and frames are the same in all four runs.
"""
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

import fresing_render
from fresing_render.demo_model import geom
from fresing_render.importer import step_reader as sr
from fresing_render.lifting_model import hooks
from fresing_render.core import wake as W

sys.path.append(str(Path.cwd() / 'tasks/0597/wake'))
import make_boat

folder = Path(sys.argv[1]).resolve()
folder.mkdir(exist_ok=True, parents=True)
mode = sys.argv[2]
film = mode == 'film'
wet = mode in ('film', 'hull', 'together')
jets = mode in ('jets', 'together')
fps = 15
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
sc = bpy.context.scene
r = sc.render
r.engine, r.fps = 'CYCLES', fps
r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 360, 100
r.image_settings.file_format, r.image_settings.quality = 'JPEG', 95
r.use_persistent_data = True
sc.cycles.samples = 3
if not film:
    r.threads_mode = 'FIXED'
    r.threads = 1
sc.cycles.max_bounces = 3
sc.cycles.use_denoising = True
sc.world = bpy.data.worlds.new("Sky")
sc.world.node_tree.nodes.get('Background').inputs[0].default_value = (.58, .77, 1., 1)
sc.view_settings.look = 'Medium High Contrast'
bpy.ops.object.light_add(type='SUN', rotation=(.55, -.44, -.45))
sun = bpy.context.object.data
sun.energy, sun.angle, sun.color = 3.8, .14, (1., .88, .7)
bpy.ops.object.camera_add()
cam = sc.camera = bpy.context.object


def material(name, color, metallic=.0, rough=.35):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    return m


def mesh(name, pos, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(pos.tolist(), [], faces.tolist())
    ob = bpy.data.objects.new(name, data)
    sc.collection.objects.link(ob)
    data.materials.append(mat)
    return ob


def solid(part, matrix, offset, hook=False):
    pos, _, tri, *_ = sr._mesh_shape(sr._occ(), part.shape, .008, .22)
    pos = pos @ matrix[:3, :3].T + matrix[:3, 3] * .001 + offset
    color = np.asarray(part.color) ** 1.65
    if part.name == 'HULL':
        color = (.105, .21, .29)
    elif hook and 'CHEEK' in part.name:
        color = (1., .38, .02)
    return mesh(part.name, pos, tri, material(part.name, color, .45 if hook else .08))


boat, dims = make_boat.build('rib')
parts = [solid(p, m, (-4.5, 0, 0)) for p, _, m, *_ in geom.walk(boat)[1:]]
hull = parts[0]
assert hull.name == 'HULL'
profile = W.Hull(9., 1.4)
track = W.ahead([0, .45, 3.55, 6], [14, 14, 0, 0])
course = W.passages(track, profile)
water = material('Sea', (.018, .11, .13), .16, .19)
nt = water.node_tree
bsdf = nt.nodes.get('Principled BSDF')
attr = nt.nodes.new('ShaderNodeAttribute')
attr.attribute_name = 'Foam'
mix = nt.nodes.new('ShaderNodeMixRGB')
mix.inputs[1].default_value = (.012, .082, .108, 1)
mix.inputs[2].default_value = (.83, .95, .99, 1)
nt.links.new(attr.outputs['Fac'], mix.inputs[0])
nt.links.new(mix.outputs[0], bsdf.inputs['Base Color'])
noise = nt.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value = 5.
nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], noise.inputs[0])
bump = nt.nodes.new('ShaderNodeBump')
bump.inputs['Distance'].default_value = .018
bump.inputs['Strength'].default_value = .26
nt.links.new(noise.outputs[0], bump.inputs['Height'])
nt.links.new(bump.outputs[0], bsdf.inputs['Normal'])
# Widen the outer cells beyond the boat so the mesh continues to the horizon.
y, x = np.mgrid[-9:16:220j, -15:13:300j]
x += np.sign(x) * np.maximum(np.abs(x)-8, 0)**3
y += .5*np.maximum(y-9, 0)**3
v = np.stack((x, y, x*0), -1).reshape(-1, 3)
q = np.arange(x.size).reshape(x.shape)[:-1, :-1].reshape(-1, 1)
sea = mesh('Water', v, q + [0, 1, x.shape[1]+1, x.shape[1]], water)
sea.data.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
sea.data.attributes.new('Foam', 'FLOAT', 'POINT')
bpy.context.view_layer.update()
if wet:
    from fresing_render.blender import water_contact as C, water_edge as E
    sea[E.KEY] = 'trial'
    E._put(hull, E.ON, [1., 1., 1.])
    E.node_group(sc, sea)
    E.wrap(hull.active_material)
    E.wrap(hull.active_material)
    contact = C.Surface(sc, sea, 1.5)
    assert len(contact.tiles) == sum(E._is(n) for n in hull.active_material.node_tree.nodes) == 1

spray = material('Spray', (.6, .9, 1.), .25, .13)
if film:
    from fresing_render.core.water_out import Film
    from fresing_render.core.water_lift import Lift

    spec = hooks.Spec('single', 32., 1, 30., 240., 80., 920., 1220.)
    block = [solid(p, m, (0, 0, 0), True) for p, m in hooks.block(spec)]
    bpy.context.view_layer.update()
    low = min(p.bound_box[0][2] for p in block)
    line = material('Steel', (.047, .054, .06), .56)
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.015, depth=10)
        cable = bpy.context.object
        cable.data.materials.append(line)
        cable.data.transform(Matrix.Translation((side*.24, 0, 5.92)))
        block.append(cable)
    runoff = Film(fps)
    lift = Lift(runoff)
    path = np.tile(np.eye(4), (90, 1, 1))
    path[:, :2, 3] = [.65, -2.95]
    path[:, 2, 3] = np.clip((np.arange(90)-45)*.10, -1.65, 1.36) - low
    lift.ring(43, [.65, -2.95, 0], .13)
    lift.leave(45, path[45:], np.array([[-.055, 0, low], [.055, 0, low]]), 1.35)
    lift.land(lambda xy, z, k: (-5*np.ones_like(z), np.zeros_like(z)))
    lift.finish()
    runoff.finish()

if jets:
    from fresing_render.core import jets as J
    matrix = np.eye(4)
    matrix[:3, :3], matrix[:3, 3] = J.aim(180, 8), (-4., .1, 1.)
    nozzle = J.Paths(J.preset('HOSE'), J.Way(matrix[None]))
    nozzle.need(0, 0)
    hits = J.on_plane(nozzle, 0.)
    ground = J.Ground(0, 0, 1, np.zeros((1, 1)), 0.)

flecks = []


def beads(points, sizes, stretch):
    if not len(points):
        return
    axes = np.vstack((np.eye(3), -np.eye(3)))
    coords = points[:, None] + sizes[:, None, None] * axes * [1, 1, stretch]
    faces = np.array([[0,1,2], [1,3,2], [3,4,2], [4,0,2], [1,0,5], [3,1,5], [4,3,5], [0,4,5]])
    faces = faces + 6*np.arange(len(points))[:, None, None]
    flecks.append(mesh('Drops', coords.reshape(-1, 3), faces.reshape(-1, 3), spray))


def draw(k):
    for ob in flecks:
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(data)
    flecks.clear()
    sc.frame_set(k)
    t = k/fps
    shift = float(course.shift_at(t)[0])
    a = x + shift
    chop = sum(amp * np.sin(u*a + w*y - np.sqrt(9.81*np.hypot(u, w))*t)
               for amp, u, w in ((.046, 2.1, 1.7), (.033, -1., 4.), (.022, 3.3, -2.6),
                                 (.013, 6., 3.7), (.01, -8., -3.), (.009, 3., -9.)))
    for ob in parts:
        ob.location.z = .045*np.sin(3*t) + .09*course.knots_at(t)/14.
        ob.rotation_euler.y = -.024*course.knots_at(t)/14. + .009*np.cos(t*2.7)
    f = W.fields(course, x, y, t, profile, wob=chop)
    h = chop + f['kelvin'] + f.get('bow', 0.)
    v[:, 2] = h.ravel()
    sea.data.vertices.foreach_set('co', v.astype('f').ravel())
    foam = np.clip(np.maximum(f['foam'], .7*f.get('outer', 0.)) * (.87 + 3*chop), 0, 1)
    sea.data.attributes['Foam'].data.foreach_set('value', foam.astype('f').ravel())
    sea.data.update()
    if wet:
        bpy.context.view_layer.update()
        contact.update(sc, bpy.context.evaluated_depsgraph_get())
    if jets:
        jet = J.picture(nozzle, hits, ground, t+3.)
        beads(jet.P, jet.size[:, 0], 1.2)
        if jet.tube:
            flecks.append(mesh('Jet', *jet.tube[:2], spray))
    if film:
        for ob in block:
            ob.location = path[k, :3, 3]
        def level(points, clip=False):
            ij = np.rint((points[..., :2] - [-15, -9]) * [299/28, 219/25]).astype(int)
            return h[ij[..., 1], ij[..., 0]]
        faces, _ = lift.surfaces(k, level)
        if len(faces):
            flecks.append(mesh('Runoff', faces.reshape(-1, 3), np.arange(len(faces)*4).reshape(-1, 4), spray))
        drops, _, radii = runoff.drops(k)
        beads(drops, radii, 1.9)
    close = film and k >= 35
    cam.location = (1.7, -7.8, 2.) if close else (-7., -14., 8.)
    aim = (.52, -2.8, 1.22) if close else (-.75, 0., .18)
    cam.rotation_euler = (Vector(aim)-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 30 if close else 39
    r.filepath = str(folder / f'{k:03}.jpg')
    bpy.ops.render.render(write_still=film)


if film:
    for frame in (map(int, sys.argv[3:]) if sys.argv[3:] else range(90)):
        draw(frame)
else:
    times = []
    for frame in range(25, 38):
        start = time.perf_counter()
        draw(frame)
        times.append(time.perf_counter()-start)
    print(mode, 'seconds after two warm frames', times[2:], 'median', np.median(times[2:]), flush=True)
