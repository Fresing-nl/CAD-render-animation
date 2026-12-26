"""Study 0806: the four test scenes, on the app's own projects, with and without animals.

    ~/venv/bin/python tasks/0806/scenes.py ship|quay|field|pile --work DIR [--none] [--still F] [--size 640x360]
                                             [--samples 16] [--frames a-b] [--threads 2] [--out DIR]

``DIR`` holds the made projects (``tests/demo_made.py DIR/demo``; the tour sets "people" and "outdoor" in DIR/tour).
Writes PNG frames ``<out>/<scene>_<life|none>_NNNN.png`` and one line of numbers per run to ``<out>/numbers.jsonl``."""

import argparse
import glob
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [HERE, ROOT, os.path.join(ROOT, "tasks", "0597", "under")]

import bpy  # noqa: E402,I001
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import cow  # noqa: E402
import fish  # noqa: E402
import gull  # noqa: E402
import life  # noqa: E402

FPS = 24
INFO = {}


def start_app():
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()


def opened(pattern):
    start_app()
    f = sorted(glob.glob(pattern, recursive=True), key=len)[0]
    bpy.ops.wm.open_mainfile(filepath=f)
    return bpy.context.scene


def look(sc, eye, at, lens):
    cam = bpy.data.objects.new("Study camera", bpy.data.cameras.new("Study camera"))
    sc.collection.objects.link(cam)
    e, a = Vector(eye), Vector(at)
    cam.location, cam.rotation_euler = e, (a - e).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.clip_end, cam.data.clip_start = lens, 30000, 0.1
    sc.camera = cam
    sc.timeline_markers.clear()
    return cam


def boxes_of(objs, frames, sc, pad=0.0, zmin=-1.0):
    out = {}
    for f in frames:
        sc.frame_set(f)
        for o in objs:
            P = np.array([o.matrix_world @ Vector(c) for c in o.bound_box])
            lo, hi = P.min(0), P.max(0)
            if hi[2] < zmin:
                continue
            if o.name in out:
                lo, hi = np.minimum(lo, out[o.name][0]), np.maximum(hi, out[o.name][1])
            out[o.name] = (lo, hi)
    return [(tuple(a - pad), tuple(b + pad)) for a, b in out.values()]


def parts(root):
    return [o for o in root.children_recursive if o.type == "MESH" and len(o.data.polygons) and not o.hide_render]


def gulls(sc, name, pos, rot, pose, first, scale=None):
    col = life.shapes(bpy, sc, name + " shapes", life.gull_poses(gull), life.material(bpy, "Gull"))
    return life.table(bpy, sc, name, col, pos, rot, pose, scale=scale, first=first)


def closest(pos):
    d = np.linalg.norm(pos[:, :, None] - pos[:, None], axis=3) + np.eye(pos.shape[1]) * 1e3
    return round(float(d.min()), 2)


def ship(a):
    sc = opened(a.work + "/demo/**/Vessel in a wind park*.blend")
    f0, secs = a.f0 or 410, 5.0
    eye = (141.0, -46.0, 12.5)
    look(sc, eye, (88.0, 2.0, 14.0), 34)
    sc.frame_set(f0)
    if a.life:
        root = bpy.data.objects["DEMO VESSEL"]
        bx = boxes_of(parts(root), range(f0, f0 + 121, 8), sc)
        t = time.perf_counter()
        # more are flown than are shown: only those stay whose whole way keeps clear of ship, crane, lens and each other
        pos, rot, pose, near = life.fly(90, secs, FPS, (100.0, -18.0), (40.0, 26.0), (8.0, 26.0), bx, seed=a.seed or 4, eye=eye)
        keep = life.choose(pos, near, 18, clear=4.0, apart=2.5, eye=eye, at=(88.0, 2.0, 14.0), half=27.0)
        pos, rot, pose, near = pos[:, keep], rot[:, keep], pose[:, keep], near[keep]
        INFO.update(path_s=round(time.perf_counter() - t, 2), animals=len(keep), nearest_camera_m=round(float(np.linalg.norm(pos - np.array(eye), axis=2).min()), 1), nearest_part_m=round(float(near.min()), 2), nearest_gull_m=closest(pos),
                    lowest_m=round(float(pos[..., 2].min()), 1))
        gulls(sc, "Gulls", pos, rot, pose, f0)
    return sc, f0, int(secs * FPS)


def quay(a):
    sc = opened(a.work + "/tour/people/**/People walk and meet.blend")
    from fresing_render.blender import animation, people
    for n in ("Anna", "Ben"):
        people.remove_person(sc, bpy.data.objects[n])
    for o in list(sc.objects):
        if "container" in o.name or "oolbox" in o.name:
            bpy.data.objects.remove(o)
    ben = people.add_person(sc, QUAY["walk"][0], "Ben", heading=math.radians(180), height="1.85", outfit="OFFSHORE")
    people.set_path(sc, ben, QUAY["walk"][1:])
    people._act(ben.fresing_person, "WALK", place="END", gait="WALK")
    people.rest_state(sc)
    people.forget()
    sc.render.fps = FPS
    animation.bake(sc, sc.fresing.animations["Two people meet"])
    f0, secs = a.f0 or 1, 5.0
    look(sc, QUAY["eye"], QUAY["at"], QUAY["lens"])
    if a.life:
        g = np.random.default_rng(5)
        dg = bpy.context.evaluated_depsgraph_get()

        def top(x, y):
            return sc.ray_cast(dg, Vector((x, y, 3.0)), Vector((0, 0, -1)))[1].z

        spots = [(x, y, top(x, y), h) for x, y, h in QUAY["spots"]]
        bol = [x for x in np.arange(-6.0, 16.0, 0.1) if top(x, 9.06) > 0.6]
        INFO["bollards_x"] = [round(float(x), 1) for x in bol][:12]
        if bol:
            spots.append((bol[0] + 0.3, 9.06, 0.68, 0.3))
        spots = np.array(spots, float)
        track = []
        for f in range(f0, f0 + int(secs * FPS)):
            sc.frame_set(f)
            e = ben.evaluated_get(bpy.context.evaluated_depsgraph_get())
            q = np.array([ben.matrix_world @ v.co for v in list(e.data.vertices)[::50]]).mean(0)
            track.append(tuple(q[:2]))
        track = np.array(track)
        INFO["walker"] = [tuple(np.round(track[i], 1).tolist()) for i in (0, 40, 80, 119)]
        # each one flies when the walking person is near, or a moment after its neighbour has gone
        d = np.linalg.norm(spots[:, :2][:, None] - track[None], axis=2)
        near = QUAY["near"] + g.uniform(-.5, .5, len(spots))
        alarm = np.array([np.argmax(r < k) / FPS if (r < k).any() else 99.0 for r, k in zip(d, near)])
        k = int(np.argmin(alarm))
        dn = np.linalg.norm(spots[:, :2] - spots[k, :2], axis=1)
        alarm = np.minimum(alarm, max(alarm[k], 0.5) + 0.12 + 0.10 * dn + g.uniform(0, 0.35, len(spots)))
        away = np.array([QUAY["away"] + g.normal(0, 0.24) for _ in spots])
        pos, rot, pose = life.flush(spots, secs, FPS, alarm, away, seed=2)
        INFO.update(animals=len(spots), alarm=[round(float(x), 2) for x in alarm], nearest_gull_m=closest(pos))
        gulls(sc, "Gulls", pos, rot, pose, f0)
    return sc, f0, int(secs * FPS)


QUAY = dict(eye=(20.4, 2.6, 1.75), at=(7.0, 7.3, 1.45), lens=35, away=2.45, near=5.0, walk=[(17.2, 6.3, 0.0), (12.0, 7.0, 0.0), (4.0, 7.4, 0.0)],
            spots=[(10.6, 7.6, 0.5), (9.9, 6.3, 0.1), (9.4, 8.5, 0.4), (8.9, 7.3, 2.6), (8.3, 6.0, 0.2), (8.0, 8.1, 0.6), (7.3, 6.9, 0.3), (6.6, 8.6, 5.9),
                   (6.2, 5.9, 0.3), (5.6, 7.5, 0.5), (4.8, 8.4, 0.1), (4.4, 6.4, 0.7), (9.0, 9.78, 0.4), (6.0, 9.78, 0.2), (3.2, 7.4, 0.4), (2.4, 9.78, 0.6)])


def field(a):
    sc = opened(a.work + "/tour/outdoor/**/The ground round the crane.blend")
    from fresing_render.blender import maker_terrain
    t = maker_terrain.current(sc)
    sc.render.fps = FPS
    f0, secs = 1, 5.0

    def ground(x, y):
        return float(t.height_fine(np.array([x]), np.array([y]))[0])

    e = FIELD["eye"]
    look(sc, (e[0], e[1], ground(e[0], e[1]) + e[2]), FIELD["at"], FIELD["lens"])
    if a.life:
        q = time.perf_counter()
        rest = cow.build(bpy, voxel=0.028)
        poses = life.cow_poses(cow, rest)
        pos, rot, pose = life.herd(FIELD["cows"], secs, FPS, ground)
        col = life.shapes(bpy, sc, "Cow shapes", poses, life.material(bpy, "Cow", coat=True, rough=0.8))
        life.table(bpy, sc, "Cows", col, pos, rot, pose, scale=[r[4] for r in FIELD["cows"]], first=f0)
        INFO.update(animals=len(FIELD["cows"]), build_s=round(time.perf_counter() - q, 1), points_per_pose=len(poses[0][0]), nearest_cow_m=closest(pos))
    return sc, f0, int(secs * FPS)


FIELD = dict(eye=(10, 34, 1.75), at=(4.5, 4.0, 1.6), lens=35, cows=[
    (13.2, 13.6, 3.10, "walk", 1.0), (17.4, 14.3, 3.12, "walk", 0.96), (2.0, 20.0, 0.3, "graze", 1.0),
    (-4.0, 14.0, 2.6, "graze", 0.98), (8.0, 9.5, -0.3, "graze", 1.02), (-9.5, 19.0, 0.9, "graze", 0.95),
    (12.6, 22.5, 2.75, "graze", 1.0), (-1.5, 9.0, 0.1, "graze", 1.0), (5.6, 17.0, 1.25, "stand", 1.03),
    (-7.0, 10.0, -2.8, "stand", 0.97)])


def pile(a):
    from setup import build
    import underwater as U
    w, h = a.size
    sc = build(a.work + "/pile", sea="NORTH_SEA", clarity=14.0, depth=16.0, w=w, h=h, samples=a.samples, threads=a.threads)
    sc.cycles.volume_bounces = 0
    sc.render.fps = FPS
    for r in [o for o in sc.objects if o.parent is None and o.type == "EMPTY" and "Surround" not in o.name]:
        for o in [r, *r.children_recursive]:
            o.hide_render = o.hide_viewport = True   # the test vessel leaves; the pile takes its place
    U.water_body(sc, clarity=14.0)
    U.far_wall(sc)
    R = 3.5
    sea_z = 0.0
    bed = U_bed(sc)
    INFO["bed_z"] = round(bed, 2)
    P = np.array(PILE["pile"])
    make_pile(sc, P, R, bed)
    U.caustics(sc)
    cam = U.camera(sc, PILE["eye"], PILE["at"], PILE["lens"])
    sc.camera = cam
    U.specks(sc, count=500)
    sc.view_settings.exposure += 0.9
    f0, secs = 1, 5.0
    if a.life:
        q = time.perf_counter()
        for name, kind, n, z, L, ring, st, seed in PILE["shoals"]:
            pos, rot, pose, size, gap = life.shoal(n, secs, FPS, R, z, seed=seed, L=L, ring=ring, start=st, zfloor=bed, turn_at=None)
            pos = pos + (P[0], P[1], 0)
            col = life.shapes(bpy, sc, name + " shapes", life.fish_poses(fish, kind),
                              life.material(bpy, name, rough=0.32))
            life.table(bpy, sc, name, col, pos, rot, pose, scale=size, first=f0)
            e = np.linalg.norm(pos - np.array(PILE["eye"]), axis=2)
            INFO[name] = dict(n=n, nearest_steel_m=round(gap, 2), nearest_fish_m=closest(pos[::12]), nearest_camera_m=round(float(e.min()), 2),
                              speed=round(float(np.linalg.norm(np.diff(pos, axis=0), axis=2).mean() * FPS), 2))
        INFO["paths_s"] = round(time.perf_counter() - q, 1)
    return sc, f0, int(secs * FPS)


PILE = dict(pile=(20.0, -30.0), eye=(13.6, -37.0, -6.6), at=(19.6, -31.0, -5.2), lens=17,
            shoals=[("Silver fish", "silver", 520, -5.3, 0.30, 1.6, 2.0, 1), ("Brown fish", "brown", 70, -7.3, 0.26, 1.0, 2.2, 2)])


def U_bed(sc):
    import underwater as U
    dg = sc.view_layers[0].depsgraph
    sea = U.sea_object()
    sea.hide_viewport = True
    dg.update()
    ok, p, *_ = sc.ray_cast(dg, Vector((20, -30, -1.0)), Vector((0, 0, -1)))
    sea.hide_viewport = False
    return p.z if ok else -16.0


def make_pile(sc, P, R, bed):
    """A steel foundation pile with sea growth, a cable tube beside it and rock round its foot – made here, plain shapes."""
    import bmesh
    from mathutils import Matrix, noise
    g = np.random.default_rng(3)
    m = bpy.data.materials.new("Pile growth")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = 0.9
    gm = nt.nodes.new("ShaderNodeNewGeometry")
    n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 0.9, 8
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 9.0, 6
    r = nt.nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = 0.36, (0.045, 0.05, 0.028, 1)
    el[1].position, el[1].color = 0.66, (0.20, 0.13, 0.075, 1)
    x = el.new(0.52)
    x.color = (0.10, 0.10, 0.05, 1)
    for n in (n1, n2):
        nt.links.new(gm.outputs["Position"], n.inputs["Vector"])
    nt.links.new(n1.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Distance"].default_value = 0.08
    nt.links.new(n2.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])

    def tube(name, x, y, r0, z0, z1, rough):
        bm = bmesh.new()
        seg, rows = (180, 160) if r0 > 1 else (24, 160)
        vs = []
        for i in range(rows + 1):
            z = z0 + (z1 - z0) * i / rows
            row = []
            for j in range(seg):
                t = 2 * math.pi * j / seg
                p = Vector((x + r0 * math.cos(t), y + r0 * math.sin(t), z))
                k = max(0.0, noise.fractal(p * 2.2, 0.9, 2.0, 4)) * rough
                row.append(bm.verts.new((x + (r0 + k) * math.cos(t), y + (r0 + k) * math.sin(t), z)))
            vs.append(row)
        for i in range(rows):
            for j in range(seg):
                bm.faces.new((vs[i][j], vs[i][(j + 1) % seg], vs[i + 1][(j + 1) % seg], vs[i + 1][j]))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        me.shade_smooth()
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)

    tube("Pile", P[0], P[1], R, bed - 1, 12.0, 0.11)
    tube("Cable tube", P[0] - R * 0.9 - .35, P[1] - R * 0.55 - .2, 0.23, bed - 1, 6.0, 0.05)
    bm = bmesh.new()
    for k in range(420):
        t, rr = g.uniform(0, 6.283), R + 0.3 + abs(g.normal(0, 3.2))
        s = g.uniform(0.18, 0.5) * (1.15 if rr < R + 3 else 0.8)
        M = Matrix.Translation((P[0] + rr * math.cos(t), P[1] + rr * math.sin(t), bed + s * 0.25)) @ Matrix.Rotation(g.uniform(0, 6), 4, "Z") \
            @ Matrix.Rotation(g.uniform(0, 6), 4, "X") @ Matrix.Diagonal((s, s * g.uniform(.6, .9), s * g.uniform(.45, .8), 1))
        q = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=Matrix())
        off = Vector((k * 3.1, 0, 0))
        for v in q["verts"]:
            v.co = M @ (v.co * (1 + 0.45 * noise.noise(v.co * 1.3 + off) + 0.12 * noise.noise(v.co * 4 + off)))
    me = bpy.data.meshes.new("Rock")
    bm.to_mesh(me)
    me.materials.append(m)
    o = bpy.data.objects.new("Rock", me)
    sc.collection.objects.link(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", choices=("ship", "quay", "field", "pile"))
    ap.add_argument("--work", required=True)
    ap.add_argument("--none", dest="life", action="store_false")
    ap.add_argument("--yes", action="store_true", help="with animals (the default)")
    ap.add_argument("--still", type=int)
    ap.add_argument("--size", type=lambda s: tuple(int(v) for v in s.split("x")), default=(640, 360))
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--frames")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--f0", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", default="")
    a = ap.parse_args()
    if a.set:
        exec(a.set, globals())                       # try other places without editing the file  # noqa: S102
    os.makedirs(a.out, exist_ok=True)
    t0 = time.perf_counter()
    sc, f0, n = {"ship": ship, "quay": quay, "field": field, "pile": pile}[a.scene](a)
    INFO["set_up_s"] = round(time.perf_counter() - t0, 1)
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", a.samples, True
    sc.cycles.use_adaptive_sampling = True
    r.threads_mode, r.threads = "FIXED", a.threads
    r.resolution_x, r.resolution_y, r.resolution_percentage = *a.size, 100
    r.use_persistent_data = True
    r.use_motion_blur = False
    r.use_sequencer = r.use_compositing = False
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    tag = "life" if a.life else "none"
    fr = [a.still] if a.still is not None else (range(*[int(v) + i for i, v in enumerate(a.frames.split("-"))]) if a.frames else range(n))
    ts = []
    for i in fr:
        sc.frame_set(f0 + i)
        r.filepath = os.path.join(a.out, f"{a.scene}_{tag}_{i:04d}.png")
        t = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        ts.append(time.perf_counter() - t)
    INFO.update(scene=a.scene, life=a.life, frames=len(ts), first_s=round(ts[0], 1), per_frame_s=round(float(np.median(ts[1:] or ts)), 2),
                size=a.size, samples=a.samples, threads=a.threads)
    print("NUMBERS", json.dumps(INFO, default=str), flush=True)
    with open(os.path.join(a.out, "numbers.jsonl"), "a") as fh:
        fh.write(json.dumps(INFO, default=str) + "\n")


if __name__ == "__main__":
    main()
