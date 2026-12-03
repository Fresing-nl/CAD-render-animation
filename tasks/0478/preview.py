"""Study 0478 – an invented load (a 2.4 t pump skid, as 0458) and a STAND-IN preview of a gear graph on it: hook over
the centre of gravity, fittings as small balls, legs as thin rods, a spreader as a beam, a hoist as a box. Only so the
pictures show "the 3D view of the load beside the canvas"; G2 draws the real gear from G1's shapes."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import graph as G

POINTS = {"A": (-0.9, -0.5), "B": (0.9, -0.5), "C": (0.9, 0.5), "D": (-0.9, 0.5), "E": (0.0, 0.62)}
PZ = 0.24
COLL = "FR gear preview"


def _mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


def _box(bm, c, s):
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=s, verts=r["verts"])
    bmesh.ops.translate(bm, vec=c, verts=r["verts"])


def make_load(scene):
    if bpy.data.objects.get("Pump skid"):
        return bpy.data.objects["Pump skid"]
    me = bpy.data.meshes.new("Pump skid")
    bm = bmesh.new()
    _box(bm, (0, 0, 0.075), (2.0, 1.2, 0.15))
    _box(bm, (-0.35, 0, 0.42), (0.9, 0.55, 0.55))
    _box(bm, (0.5, 0, 0.36), (0.6, 0.42, 0.42))
    for name, (x, y) in list(POINTS.items())[:4]:
        _box(bm, (x, y, 0.21), (0.14, 0.025, 0.13))
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Pump skid", me)
    me.materials.append(_mat("Skid blue", (0.12, 0.25, 0.55)))
    scene.collection.objects.link(ob)
    return ob


def _pos(g):
    """3D place of every node of the flat graph: points on the skid, the rest above the mean of its points."""
    flat = G.expand(g)
    nodes, down, up = G.index(flat)
    depth = {}
    for nid in nodes:
        d, x, seen = 0, nid, set()
        while up[x] and x not in seen:
            seen.add(x)
            x = up[x][0][0]
            d += 1
        depth[nid] = d
    deepest = max(depth.values()) if depth else 0
    pts = {}
    for nid, n in nodes.items():
        if n["kind"] == "lift_point":
            name = str(G.params_of(n).get("name", "A"))
            pts[nid] = Vector((*POINTS.get(name, (0.0, 0.0)), PZ))

    def leaves(x, seen=None):
        seen = seen or set()
        if x in seen:
            return []
        seen.add(x)
        if x in pts:
            return [pts[x]]
        out = []
        for b, _k in down[x]:
            out += leaves(b, seen)
        return out

    pos = {}
    tandem = len([n for n in nodes.values() if n["kind"] in G.STARTS]) > 1
    for nid, n in nodes.items():
        if nid in pts:
            pos[nid] = pts[nid]
            continue
        lv = leaves(nid)
        c = sum(lv, Vector()) / len(lv) if lv else Vector((0, 0, 0))
        steps = deepest - depth[nid]
        z = PZ + 0.55 * steps + (0.6 if steps >= 2 else 0.0)
        pos[nid] = Vector((c.x, c.y if tandem else c.y * 0.15, z))
    return flat, pos, down


def draw(scene, g):
    make_load(scene)
    old = bpy.data.objects.get(COLL)
    if old is not None:
        bpy.data.objects.remove(old)
    flat, pos, down = _pos(g)
    nodes = {n["id"]: n for n in flat["nodes"]}
    bm = bmesh.new()
    for nid, n in nodes.items():
        p = pos[nid]
        fam = G.KINDS[n["kind"]].family
        if fam == "hoist":
            _box(bm, p + Vector((0, 0, 0.1)), (0.22, 0.18, 0.3))
        elif fam == "frame":
            kids = [pos[b] for b, _k in down[nid]]
            if kids:
                xs = [k.x for k in kids]
                ys = [k.y for k in kids]
                _box(bm, (sum(xs) / len(xs), sum(ys) / len(ys), p.z), (max(xs) - min(xs) + 0.2, max(ys) - min(ys) + 0.12, 0.12))
        elif n["kind"] != "lift_point":
            r = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.05 if fam != "start" else 0.09)
            bmesh.ops.translate(bm, vec=p, verts=r["verts"])
        for b, _k in down[nid]:
            a, c = p, pos[b]
            d = c - a
            if d.length < 1e-6:
                continue
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.014, radius2=0.014, depth=d.length)
            rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.transform(bm, matrix=Matrix.Translation((a + c) / 2) @ rot, verts=r["verts"])
    me = bpy.data.meshes.new(COLL)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(COLL, me)
    me.materials.append(_mat("Gear yellow", (0.85, 0.62, 0.08)))
    scene.collection.objects.link(ob)
    ob["fr_gear_preview"] = 1
    return ob
