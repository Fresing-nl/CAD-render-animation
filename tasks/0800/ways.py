"""Task 0800 round 3, step 1: the ways compared – the same terrain and cameras as ``pictures.py``, one way per run.

    ~/venv/bin/python tasks/0800/ways.py <way> <out folder> [set …]      (from the checkout's root)

``E`` fewer look-ups alone (a near and a far level) · ``C`` E + real things on the border · ``D`` E + real relief close by ·
``CDE`` what round 3 builds · ``B`` the mix painted once into pictures (4 cm a point) · ``F`` ready-made border strips.
``A`` is round 2: ``pictures.py`` run in a worktree of commit 4f7716f. Prints render times (best of FR_TIMES), Cycles' own
memory and the saved project's size. Prototypes for the comparison only: nothing here is the app's. They were built on round 3's
shader (commit 4f7716f's next ones) and were not run again on the finished one."""

import importlib.util
import os
import resource
import sys
import time

import numpy as np

sys.path.insert(0, os.getcwd())
_sp = importlib.util.spec_from_file_location("pictures", os.path.join("tasks", "0800", "pictures.py"))
P = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(P)
import bpy  # noqa: E402

from fresing_render.blender import ground_looks as GL  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.core import ground_looks as G  # noqa: E402
from fresing_render.core import ground_pieces as GP  # noqa: E402

FINE, COARSE = 0.04, 0.125      # B: metres a point near the machine, and over the whole site
NEAR_M, SITE_M = 32.0, 64.0


def from_above(sc, size, step, at=(0.0, 0.0), what="Base Color"):
    """The ground's colour (or its slopes) as a picture, looked at straight down: the mix worked out once."""
    swapped = []
    trees = [m.node_tree for m in bpy.data.materials if m.name.startswith(MT.MAT)] + \
            [g for g in bpy.data.node_groups if g.name.startswith(GL.MIX_GROUP)]
    for nt in trees:
        for n in [n for n in nt.nodes if n.bl_idname in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfDiffuse")]:
            em = nt.nodes.new("ShaderNodeEmission")
            src = n.inputs[what if what in n.inputs else 0 if what != "Normal" else "Normal"]
            b = GL.Nodes(nt)
            if what == "Normal":
                v = src.links[0].from_socket if src.is_linked else (0.0, 0.0, 1.0)
                nt.links.new(b.vec("ADD", b.vec("SCALE", v, scale=0.5), (0.5, 0.5, 0.5)), em.inputs[0])
            elif src.is_linked:
                nt.links.new(src.links[0].from_socket, em.inputs[0])
            for ln in list(n.outputs[0].links):
                swapped.append((nt, n.outputs[0], ln.to_socket))
                nt.links.new(em.outputs[0], ln.to_socket)
    cam = bpy.data.objects.new("above", bpy.data.cameras.new("above"))
    sc.collection.objects.link(cam)
    cam.location, cam.data.type, cam.data.ortho_scale = (*at, 3.0), "ORTHO", size
    was = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples, sc.view_settings.view_transform,
           sc.render.image_settings.file_format, sc.render.filepath)
    others = [o for o in sc.objects if o.type == "MESH" and not o.hide_render and not MT.is_tile(o)]
    for o in others:
        o.hide_render = True
    sc.camera, sc.cycles.samples = cam, 4
    sc.render.resolution_x = sc.render.resolution_y = int(size / step)
    sc.view_settings.view_transform = "Raw"
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.filepath = os.path.join(bpy.app.tempdir, f"above_{what[:4]}_{size:.0f}.exr")
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    took = time.perf_counter() - t0
    im = bpy.data.images.load(sc.render.filepath)
    im.colorspace_settings.name = "Non-Color"
    im.pack()
    (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples, sc.view_settings.view_transform,
     sc.render.image_settings.file_format, sc.render.filepath) = was
    for o in others:
        o.hide_render = False
    for nt, sock, to in swapped:
        nt.links.new(sock, to)
    bpy.data.objects.remove(cam)
    return im, took


def painted_once(sc):
    """B: every tile gets one material that reads two pictures (near the machine and the whole site)."""
    took, pics = 0.0, {}
    for what in ("Base Color", "Normal"):
        for size, step in ((NEAR_M, FINE), (SITE_M, COARSE)):
            pics[what, size], s = from_above(sc, size, step, what=what)
            took += s
    m = bpy.data.materials.new("painted once")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    pos = b.new("ShaderNodeNewGeometry").outputs["Position"]

    def read(what):
        got = []
        for size in (NEAR_M, SITE_M):
            tex = b.new("ShaderNodeTexImage")
            tex.image, tex.extension = pics[what, size], "EXTEND"
            b.links.new(b.vec("ADD", b.vec("SCALE", pos, scale=1.0 / size), (0.5, 0.5, 0.0)), tex.inputs[0])
            got.append(tex.outputs[0])
        x, y = b.split(pos)[:2]
        out = b.math("GREATER_THAN", b.math("MAXIMUM", b.math("ABSOLUTE", x), b.math("ABSOLUTE", y)), NEAR_M / 2 - 0.1)
        return b.mix("RGBA", out, *got)
    sh = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(read("Base Color"), sh.inputs[0])
    b.links.new(b.vec("NORMALIZE", b.vec("SUBTRACT", b.vec("SCALE", read("Normal"), scale=2.0), (1.0, 1.0, 1.0))),
                sh.inputs["Normal"])
    b.links.new(sh.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    for ob in MT.tiles(sc):
        for s in ob.material_slots:
            s.link = "OBJECT"
            s.material = m
    print("PAINTED ONCE in", round(took, 1), "s,", sum(i.size[0] * i.size[1] for i in pics.values()) / 1e6, "M points", flush=True)


def border(level, x0, y0, step):
    """The line where ``level`` = 0.5, as chains of points (marching squares)."""
    nxt = {}
    ny, nx = level.shape
    up = level > 0.5
    for j, i in np.argwhere((up[:-1, :-1] != up[1:, 1:]) | (up[:-1, 1:] != up[1:, :-1])):
        ring = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
        cuts = []
        for (a, b) in zip(ring, ring[1:] + ring[:1]):
            if up[a] != up[b]:
                f = (0.5 - level[a]) / (level[b] - level[a])
                e = (min(a, b), max(a, b))
                cuts.append((up[a], e, (x0 + step * (a[1] + f * (b[1] - a[1])), y0 + step * (a[0] + f * (b[0] - a[0])))))
        outs, ins = [c for c in cuts if c[0]], [c for c in cuts if not c[0]]
        for o, n in zip(outs, ins):                              # (the painted ground always on the same hand)
            nxt[o[1]] = (o[2], n[1])
    chains = []
    while nxt:
        starts = set(nxt) - {v[1] for v in nxt.values()}
        e = next(iter(starts or nxt))
        line = []
        while e in nxt:
            p, e = nxt.pop(e)
            line.append(p)
        chains.append(np.array(line))
    return chains


def strips(sc, base, top):
    """F: one ready-made strip (4 m of a straight border, painted once) laid along every painted line."""
    t = MT.current(sc)
    G.FRAY, G.KEEP = 0.0, 1.0                                    # under the strips: a plain painted line
    for ob in MT.tiles(sc):
        MT._write_levels(ob.data, t, *tuple(ob[MT.TAG]))
    pic = bpy.data.images.load(os.environ["FR_STRIP"])
    pic.pack()
    m = bpy.data.materials.new("strip")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    uv = b.new("ShaderNodeUVMap").outputs[0]
    tex = b.new("ShaderNodeTexImage")
    tex.image = pic
    b.links.new(uv, tex.inputs[0])
    y = b.split(uv)[1]
    a = b.math("MULTIPLY", b.math("SUBTRACT", 0.5, b.math("ABSOLUTE", b.math("SUBTRACT", y, 0.5))), 8.0, clamp=True)
    sh, clear, both = b.new("ShaderNodeBsdfDiffuse"), b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeMixShader")
    b.links.new(tex.outputs[0], sh.inputs[0])
    b.links.new(a, both.inputs[0])
    b.links.new(clear.outputs[0], both.inputs[1])
    b.links.new(sh.outputs[0], both.inputs[2])
    b.links.new(both.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    slot = [i for i, k in enumerate(s.kind for s in t.slots) if k == top][0]
    wide, long = 1.4, 4.0
    verts, faces, uvs = [], [], []
    for line in border(np.asarray(t.shares[slot], float), t.origin[0], t.origin[1], t.step):
        if len(line) < 6:
            continue
        k = np.ones(5) / 5
        line = np.stack([np.convolve(np.pad(line[:, c], 2, "edge"), k, "valid") for c in (0, 1)], 1)
        d = np.gradient(line, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        o = len(verts)
        for p, q, u in zip(line, n, s):
            for f in (-1, 1):
                x, y2 = p + q * f * wide / 2
                verts.append((x, y2, float(t.height(x, y2)) + 0.006))
                uvs.append((u / long, 0.5 + f / 2))
        faces += [(o + 2 * i, o + 2 * i + 2, o + 2 * i + 3, o + 2 * i + 1) for i in range(len(line) - 1)]
    me = bpy.data.meshes.new("strips")
    me.from_pydata(verts, [], faces)
    lay = me.uv_layers.new()
    for lp in me.loops:
        lay.data[lp.index].uv = uvs[lp.vertex_index]
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new("strips", me))
    print("STRIPS", len(faces), "pieces", flush=True)


def strip_picture(path, base, top):
    """F's ready-made picture: a straight border of the same two grounds, 4 m x 1.4 m, painted once."""
    P.SETS["x"] = (base, top)
    sc = P.scene(base, top)
    P.light(sc)
    t = MT.current(sc)
    slot = [i for i, s in enumerate(t.slots) if s.kind == top][0]
    first = [i for i, s in enumerate(t.slots) if s.kind == base][0]
    t.paint_dab(first, 0, 0, 90, edge_noise=0, hardness=0.99)
    for x in np.arange(-31, 31, 1.0):                             # (its +y side is the painted ground, as in ``border``)
        t.paint_dab(slot, x, 16.0, 6.0, edge_noise=0, hardness=0.99)
    MT.update(sc)
    im, _s = from_above(sc, 4.0, 0.008, at=(0.0, 10.4))
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(im.size[1], im.size[0], 4)
    h = int(1.4 / 0.008)
    cut = px[(len(px) - h) // 2:(len(px) + h) // 2]
    out = bpy.data.images.new("strip", cut.shape[1], cut.shape[0], float_buffer=True)
    out.pixels.foreach_set(cut.ravel())
    out.filepath_raw, out.file_format = path, "OPEN_EXR"
    out.save()


def main():
    way, out, names = sys.argv[1], sys.argv[2], sys.argv[3:] or ["2_sand_dirt", "3_gravel_grass"]
    os.makedirs(out, exist_ok=True)
    if "D" not in way:
        GP.RELIEF_KINDS = ()
    if "C" not in way:
        GP.SORTS = {k: (0, v[1], v[2]) for k, v in GP.SORTS.items()}
    if "C" not in way and "D" not in way:
        os.environ["FR_PIECES"] = "0"
    for n in names:
        base, top = P.SETS[n][:2]
        if way == "F":
            os.environ["FR_STRIP"] = os.path.join(out, f"strip_{n}.exr")
            keep = G.FRAY, G.KEEP
            strip_picture(os.environ["FR_STRIP"], base, top)
        sc = P.scene(base, top)
        cam = P.light(sc)
        r = sc.render
        r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 24, False
        r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 540, 100
        if way == "B":
            painted_once(sc)
        elif way == "F":
            strips(sc, base, top)
            G.FRAY, G.KEEP = keep
        sc.view_settings.view_transform = "AgX"
        for v in os.environ.get("FR_VIEWS", "eye,near,crane").split(","):
            P.aim(cam, v)
            r.filepath = os.path.join(out, f"{n}_{v}_{way}.png")
            took = []
            for _ in range(int(os.environ.get("FR_TIMES", "2"))):
                t0 = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                took.append(round(time.perf_counter() - t0, 1))
            print("TIME", n, v, way, min(took), took, flush=True)
        path = os.path.join(out, f"{n}_{way}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, compress=True)
        print("SIZE", n, way, round(os.path.getsize(path) / 1e6, 2), "MB saved; peak memory",
              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "MB", flush=True)
        os.remove(path)


if __name__ == "__main__":
    main()
