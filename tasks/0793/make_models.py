"""Task 0793 (study, never app code): one test model -> what each program of the kit reads.

  ~/venv/bin/python make_models.py gantry|stress|ship <out folder> [file.step]

Writes <out>/<model>/: ``project.blend`` (Fresing Render, the yardstick), ``scene.glb`` (every mesh once + every part's
node; Godot), ``meshes.glb`` (every mesh once, at the origin; Unreal), ``model.json`` (parts, joints, camera, light) and
``sky.hdr`` (the app's Outdoor sun sky without the sun itself). The looks come from the app's own Web 3D bake; its
16-bit file is written out again in plain 32-bit floats, which every glTF reader takes.
Everything in model.json is in Fresing's world: metres, Z up. glTF = (x, z, -y).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path[:0] = [REPO, os.path.join(REPO, "tasks", "0589", "proto")]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

GROUND = (0.32, 0.31, 0.29)


def load(model: str, step: str):
    if model == "gantry":
        from plc_client_bpy import set_up_model
        return set_up_model(bpy, quality="normal")[0]
    import addon_utils

    import fresing_render
    from fresing_render.pccheck import stress
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    with open(os.path.splitext(step)[0] + ".joints.json", encoding="utf-8") as fh:
        stress.make_joints(sc, json.load(fh))
    return sc


def floats(doc, binary):
    """The app's glTF -> [(name, [(material, positions, normals, uvs | None, triangles)])] in plain numbers, metres,
    glTF axes; the 16-bit points' own scale still sits in the node (``place_mesh``)."""
    from fresing_render.core import web3d as core
    out = []
    for m in doc["meshes"]:
        prims = []
        for p in m["primitives"]:
            a = p["attributes"]
            pos = core.accessor_array(doc, binary, a["POSITION"]).astype(np.float64)
            nrm = core.accessor_array(doc, binary, a["NORMAL"]).astype(np.float32)
            nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
            uv = core.accessor_array(doc, binary, a["TEXCOORD_0"]).astype(np.float32) if "TEXCOORD_0" in a else None
            idx = core.accessor_array(doc, binary, p["indices"]).astype(np.uint32).ravel()
            used, inv = np.unique(idx, return_inverse=True)       # only the points this look uses
            prims.append([p.get("material", -1), pos[used], nrm[used], uv[used] if uv is not None else None,
                          inv.astype(np.uint32)])
        out.append((m.get("name", ""), prims))
    return out


def as_png(data: bytes) -> bytes:
    """The app's WebP pictures as PNG: standard glTF knows only PNG and JPG (Godot refused them, Unreal has no WebP)."""
    import io

    from PIL import Image
    out = io.BytesIO()
    Image.open(io.BytesIO(bytes(data))).convert("RGB").save(out, "PNG")
    return out.getvalue()


class Writer:
    def __init__(self, src: dict, binary: bytes):
        from fresing_render.core import web3d as core
        self.bin = bytearray()
        self.doc = {"asset": {"version": "2.0", "generator": "Fresing study 0793"}, "scene": 0,
                    "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "materials": [], "accessors": [],
                    "bufferViews": [], "buffers": [], "textures": [], "images": [],
                    "samplers": [{"wrapS": 10497, "wrapT": 10497, "magFilter": 9729, "minFilter": 9987}]}
        for im in src.get("images", []):
            data = as_png(core.view_bytes(src, binary, im["bufferView"]))
            self.doc["images"].append({"mimeType": "image/png", "bufferView": self.view(bytes(data)),
                                       "name": f"img{len(self.doc['images'])}"})
        for k in range(len(src.get("textures", []))):
            self.doc["textures"].append({"sampler": 0, "source": core.texture_image(src, k)})
        self.uv_scale = {}
        for k, m in enumerate(src["materials"]):
            m = json.loads(json.dumps(m))
            for t in _textures(m):
                tr = (t.pop("extensions", None) or {}).get("KHR_texture_transform")
                if tr:
                    self.uv_scale[k] = tr.get("scale", [1, 1])
            self.doc["materials"].append(m)
        used = set()
        for m in self.doc["materials"]:
            used |= set(m.get("extensions", {}))
        if used:
            self.doc["extensionsUsed"] = sorted(used)
        self.made = {}

    def view(self, data: bytes, target=None) -> int:
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        self.bin += data
        self.doc["bufferViews"].append(v)
        return len(self.doc["bufferViews"]) - 1

    def acc(self, a, kind, ctype, target, minmax=False) -> int:
        d = {"bufferView": self.view(a.tobytes(), target), "componentType": ctype, "count": len(a), "type": kind}
        if minmax:
            d["min"], d["max"] = a.min(0).astype(float).tolist(), a.max(0).astype(float).tolist()
        self.doc["accessors"].append(d)
        return len(self.doc["accessors"]) - 1

    def mesh(self, name, prims) -> int:
        ps = []
        for mat, pos, nrm, uv, idx in prims:
            at = {"POSITION": self.acc(pos.astype(np.float32), "VEC3", 5126, 34962, True),
                  "NORMAL": self.acc(nrm.astype(np.float32), "VEC3", 5126, 34962)}
            if uv is None:
                uv = np.zeros((len(pos), 2), np.float32)      # Unreal warns about a mesh without UVs
            s = self.uv_scale.get(mat)
            at["TEXCOORD_0"] = self.acc((uv * np.array(s or (1, 1), np.float32)).astype(np.float32), "VEC2", 5126,
                                        34962)
            p = {"attributes": at, "indices": self.acc(idx, "SCALAR", 5125, 34963), "mode": 4}
            if mat >= 0:
                p["material"] = mat
            ps.append(p)
        self.doc["meshes"].append({"name": name, "primitives": ps})
        return len(self.doc["meshes"]) - 1

    def node(self, n) -> int:
        self.doc["nodes"].append(n)
        self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"]) - 1)
        return len(self.doc["nodes"]) - 1

    def save(self, path):
        import struct
        doc = {k: v for k, v in self.doc.items() if v != []}
        doc["buffers"] = [{"byteLength": len(self.bin)}]
        j = json.dumps(doc, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        b = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(b)))
            fh.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
            fh.write(struct.pack("<II", len(b), 0x004E4942) + b)


def _textures(m):
    if isinstance(m, dict):
        if "index" in m:
            yield m
        for v in list(m.values()):
            yield from _textures(v)


def joints_of(sc) -> tuple[list, dict]:
    s = sc.fresing
    motions = {j.motion: j.name for j in s.joints}

    def carrier(ob):
        p = ob.parent
        while p is not None:
            if p in motions:
                return motions[p]
            p = p.parent
        return None
    out = []
    for j in s.joints:
        w = j.frame.matrix_world
        lim = ([j.slide_min, j.slide_max] if j.kind == "SLIDE" else [j.rot_min, j.rot_max]) if j.use_limits else None
        out.append({"id": j.name, "kind": "slide" if j.kind == "SLIDE" else "turn",
                    "origin": list(w.translation), "axis": list(w.to_3x3().col[2].normalized()),
                    "rides_on": carrier(j.frame), "limits": lim})
    return out, carrier


def sun_lamp(sc, sky, d, e):
    """The sun as a lamp in place of the sky's own disc: EEVEE does not light a scene with that disc (seen: a dark
    picture), and the engines get a lamp too. The same strength, so Cycles' picture stays the same."""
    sky.sun_disc = False
    lamp = bpy.data.objects.new("Study sun", bpy.data.lights.new("Study sun", "SUN"))
    top = float(max(e))
    lamp.data.energy = top
    lamp.data.color = [float(x) / top for x in e]
    lamp.data.angle = math.radians(0.545)
    lamp.rotation_mode = "QUATERNION"
    lamp.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")
    sc.collection.objects.link(lamp)


def light(sc, out, size):
    """The app's Outdoor sun; the same sky as a picture without the sun, and the sun's strength measured."""
    from fresing_render.core import studio
    s = sc.fresing
    for k, v in studio.look_settings("SUN", s.background).items():
        setattr(s, k, v)
    s.floor = "NONE"
    from fresing_render.blender import world
    world.apply(sc, s)
    sky = next(n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY")
    t = bpy.data.scenes.new("sky")                     # an empty scene with only the world
    t.world = sc.world
    t.render.engine = "CYCLES"
    cam = bpy.data.objects.new("pano", bpy.data.cameras.new("pano"))
    t.collection.objects.link(cam)
    t.camera = cam
    cam.data.type = "PANO"
    cam.data.panorama_type = "EQUIRECTANGULAR"
    cam.rotation_euler = (math.pi / 2, 0, 0)           # the picture's middle looks along +Y, up is up
    t.cycles.samples = 16
    t.cycles.use_denoising = False
    r = t.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 2048, 1024, 100
    r.image_settings.file_format = "HDR"
    r.filepath = os.path.join(out, "sky.hdr")
    sky.sun_disc = False
    bpy.ops.render.render(write_still=True, scene=t.name)
    # the sun: a white matte plane square to it, with and without the disc
    el, az = math.radians(s.sun_elevation), float(sky.sun_rotation)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))

    def white():
        me = bpy.data.meshes.new("w")
        me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new("w", me)
        mt = bpy.data.materials.new("w")
        mt.use_nodes = True
        nt = mt.node_tree
        nt.nodes.clear()
        df, o = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeOutputMaterial")
        df.inputs["Color"].default_value = (1, 1, 1, 1)
        nt.links.new(df.outputs[0], o.inputs[0])
        me.materials.append(mt)
        ob.matrix_world = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        t.collection.objects.link(ob)
        return ob
    white()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 0.5
    cam.matrix_world = Matrix.Translation(d * 3) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    r.resolution_x = r.resolution_y = 16
    r.image_settings.file_format = "OPEN_EXR"
    t.cycles.samples = 256
    val = []
    for disc in (False, True):
        sky.sun_disc = disc
        r.filepath = os.path.join(out, "_w.exr")
        bpy.ops.render.render(write_still=True, scene=t.name)
        im = bpy.data.images.load(r.filepath, check_existing=False)
        px = np.empty(16 * 16 * 4, np.float32)
        im.pixels.foreach_get(px)
        val.append(px.reshape(-1, 4)[:, :3].mean(0))
        bpy.data.images.remove(im)
        os.remove(r.filepath)
    e = (val[1] - val[0]) * math.pi                    # irradiance square to the sun
    bpy.data.scenes.remove(t)
    sun_lamp(sc, sky, d, e)
    return {"sky": "sky.hdr", "sky_middle_looks": "+Y", "sun_from": list(d), "sun_irradiance": [float(x) for x in e],
            "exposure_ev": float(s.exposure), "sky_only_white": [float(x) for x in val[0]]}


def main():
    model, root = sys.argv[1:3]
    out = os.path.abspath(os.path.join(root, model))
    os.makedirs(out, exist_ok=True)
    t = {}
    t0 = time.time()
    sc = load(model, sys.argv[3] if len(sys.argv) > 3 else "")
    t["import"] = time.time() - t0
    from fresing_render.blender import build, web3d
    from fresing_render.core import web3d as core
    for ob in list(sc.objects):                        # the app's own floor stays out: a plain ground takes its place
        if ob.type == "MESH" and ob.name.startswith("FR ") and not ob.get(build.PROP_UID):
            print("left out:", ob.name)
            ob.hide_set(True)
            ob.hide_render = True
    sc.fresing.floor = "NONE"
    parts = [o for o in web3d.objects(sc)[0]]
    mn, mx = build.world_bounds(parts)
    centre = [(a + b) / 2 for a, b in zip(mn, mx)]
    diag = math.dist(mn, mx)
    t0 = time.time()
    job = web3d.Job(sc, os.path.join(out, "app.glb"), hide_names=False, page=False, compress=False, light="LIVE",
                    faces=False, lead_motions=False)
    job.run()
    t["bake and write (the app's 3D export)"] = time.time() - t0
    with open(os.path.join(out, "app.glb"), "rb") as fh:
        doc, binary = core.read_glb(fh.read())
    os.remove(os.path.join(out, "app.glb"))
    t0 = time.time()
    meshes = floats(doc, binary)
    js, carrier = joints_of(sc)
    scene_w, lib_w = Writer(doc, binary), Writer(doc, binary)
    z_up = np.array(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)), float)
    index, rows = {}, []
    tris = 0
    for ob, k in job._nodes:
        n = doc["nodes"][k]
        tr, sc_, mi = (0, 0, 0), 1.0, n.get("mesh")
        if mi is None:
            ch = doc["nodes"][n["children"][0]]
            tr, sc_, mi = ch["translation"], ch["scale"][0], ch["mesh"]
        if mi not in index:
            nm, prims = meshes[mi]
            # points in the part's own frame, glTF-axed (x, z, -y) so that a node matrix is a plain change of axes
            ps = [(m, (p * sc_ + np.array(tr)) @ z_up[:3, :3].T, nr @ z_up[:3, :3].T, uv, ix)
                  for m, p, nr, uv, ix in prims]
            name = f"m{len(index):05d}"
            lo = np.min([p[1].min(0) for p in ps], 0)
            hi = np.max([p[1].max(0) for p in ps], 0)
            index[mi] = {"id": len(index), "name": name, "tris": int(sum(len(p[4]) // 3 for p in ps)),
                         "lo": lo.tolist(), "hi": hi.tolist(), "materials": [int(p[0]) for p in ps]}
            scene_w.mesh(name, ps)
            lib_w.node({"name": name, "mesh": lib_w.mesh(name, ps)})
        W = np.array(doc["nodes"][k].get("matrix", np.eye(4).T.ravel())).reshape(4, 4).T
        G = z_up @ W @ z_up.T                          # the part's place in glTF's world
        m = index[mi]
        scene_w.node({"name": f"p{len(rows):05d}", "mesh": m["id"], "matrix": G.T.ravel().tolist()})
        tris += m["tris"]
        rows.append({"n": ob.get(build.PROP_NAME, ob.name), "mesh": m["id"], "joint": carrier(ob),
                     "m": [round(float(x), 7) for x in W[:3].ravel()]})
    # the ground: one big plane, the same in every program
    g = diag * 6
    gz = min(mn[2], 0.0) if model != "ship" else mn[2]
    gm = {"name": "Ground", "pbrMetallicRoughness": {"baseColorFactor": [*GROUND, 1], "metallicFactor": 0,
                                                     "roughnessFactor": 0.9}}
    for w, node in ((scene_w, True), (lib_w, True)):
        w.doc["materials"].append(gm)
        q = np.array([(-g, 0, g), (g, 0, g), (g, 0, -g), (-g, 0, -g)], float)
        ps = [(len(w.doc["materials"]) - 1, q, np.tile((0, 1, 0), (4, 1)), None, np.array([0, 1, 2, 0, 2, 3], np.uint32))]
        nd = {"name": "ground", "mesh": w.mesh("ground", ps)}
        if w is scene_w:
            nd["translation"] = [centre[0], gz, -centre[1]]
        w.node(nd)
    scene_w.save(os.path.join(out, "scene.glb"))
    lib_w.save(os.path.join(out, "meshes.glb"))
    t["written in plain floats"] = time.time() - t0
    me = bpy.data.meshes.new("Study ground")
    me.from_pydata([(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Study ground", me)
    mt = bpy.data.materials.new("Study ground")
    mt.use_nodes = True
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*GROUND, 1)
    b.inputs["Roughness"].default_value = 0.9
    me.materials.append(mt)
    ob.location = (centre[0], centre[1], gz)
    sc.collection.objects.link(ob)
    lt = light(sc, out, diag)
    sc.fresing.floor = "NONE"
    az, el = math.radians(-125), math.radians(16 if model == "ship" else 24)
    dist = diag * (0.62 if model == "ship" else 0.95)
    eye = [centre[0] + dist * math.cos(az) * math.cos(el), centre[1] + dist * math.sin(az) * math.cos(el),
           centre[2] + dist * math.sin(el)]
    cam = {"eye": eye, "target": centre, "fov_x_deg": 50.0, "near": diag / 2000, "far": diag * 20}
    c = bpy.data.objects.new("Study camera", bpy.data.cameras.new("Study camera"))
    c.data.lens_unit = "FOV"
    c.data.sensor_fit = "HORIZONTAL"
    c.data.angle = math.radians(cam["fov_x_deg"])
    c.data.clip_start, c.data.clip_end = cam["near"], cam["far"]
    c.matrix_world = Matrix.Translation(eye) @ (Vector(centre) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.collection.objects.link(c)
    sc.camera = c
    ms = sorted(index.values(), key=lambda m: m["id"])
    info = {"format": 1, "model": model, "parts": len(rows), "unique": len(ms), "triangles": tris,
            "materials": [m.get("name", "") for m in doc["materials"]] + ["Ground"], "bounds": [list(mn), list(mx)],
            "ground": [centre[0], centre[1], gz], "camera": cam, "light": lt, "joints": js, "meshes": ms,
            "rows": rows, "made in s": {k: round(v, 1) for k, v in t.items()}}
    with open(os.path.join(out, "model.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, separators=(",", ":"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "project.blend"), compress=True)
    print(json.dumps({k: v for k, v in info.items() if k not in ("rows", "meshes", "joints", "materials")}))
    print({f: round(os.path.getsize(os.path.join(out, f)) / 1e6, 2) for f in os.listdir(out)})
    print("joints:", [(j["id"], j["rides_on"], sum(1 for r in rows if r["joint"] == j["id"])) for j in js])


if __name__ == "__main__":
    main()
