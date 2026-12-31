"""The torn grass beside a cable run's slot (task 0879b): sods in one mesh, each born at the picture the machine tears it. Where the terrain has a
grass cover; ``core/run_ground.turf`` says where. Made at Build, gone when the film's keys come off."""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import run_ground as G

TAG = "fr_run_turf"
NAME = "FR torn grass"
TREE = "FR torn grass"
BORN = "fr_born"
COUNT = "fr_run_sods"               # on the object: how many pieces
SHAPES = 6


def _variants(seed: int = 3) -> list:
    """[(points (n, 3), triangles, how grassy each point is)]: a clod about 1 m across and 0.35 m thick, green side up, blades on it."""
    rng = np.random.default_rng(seed)
    out = []
    for _v in range(SHAPES):
        n = 11
        a = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.normal(0, 0.12, n)
        r = 0.42 + 0.13 * rng.random(n)
        stretch = 0.65 + 0.35 * rng.random()
        ring = np.c_[r * np.cos(a), r * np.sin(a) * stretch]
        P, T, C = [], [], []
        rings = ((1.0, 0.12, 1.0), (0.97, -0.02, 0.15), (0.72, -0.20, 0.0))
        for k, z, green in rings:
            P += np.c_[ring * k, z + 0.035 * rng.normal(size=n)].tolist()
            C += [green] * n
        for j in range(2):
            for i in range(n):
                q = (i + 1) % n
                T += [(j * n + i, (j + 1) * n + i, (j + 1) * n + q), (j * n + i, (j + 1) * n + q, j * n + q)]
        for j, z, turn in ((0, 0.16, 1), (2, -0.24, -1)):
            P.append((0.0, 0.0, z))
            C.append(1.0 if j == 0 else 0.0)
            m = len(P) - 1
            T += [((j * n + i, j * n + (i + 1) % n, m)[::turn]) for i in range(n)]
        for _b in range(46):                                      # blades
            q, h = 0.85 * math.sqrt(rng.random()), rng.random() * 2 * math.pi
            x, y = 0.45 * q * math.cos(h), 0.45 * q * stretch * math.sin(h)
            w, up, lean = 0.012 + 0.01 * rng.random(), 0.14 + 0.24 * rng.random(), rng.normal(0, 0.12, 2)
            d = rng.random() * math.pi
            m = len(P)
            P += [(x - w * math.cos(d), y - w * math.sin(d), 0.11), (x + w * math.cos(d), y + w * math.sin(d), 0.11), (x + lean[0], y + lean[1], 0.11 + up)]
            C += [0.9, 0.9, 1.0]
            T.append((m, m + 1, m + 2))
        out.append((np.array(P), np.array(T, np.int32), np.array(C)))
    return out


def _material():
    m = next((m for m in bpy.data.materials if m.get(TAG)), None)
    if m is not None:
        return m
    from . import ground_looks as GL
    m = bpy.data.materials.new(NAME)
    m[TAG] = 1
    m.use_nodes = True
    m.diffuse_color = (0.09, 0.12, 0.03, 1.0)
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    at = b.attribute("fr_green").outputs["Fac"]
    noise = b.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 9.0
    ramp = b.new("ShaderNodeMix")
    ramp.data_type = "RGBA"
    ramp.inputs[6].default_value = (0.030, 0.055, 0.010, 1.0)
    ramp.inputs[7].default_value = (0.110, 0.125, 0.030, 1.0)
    b.links.new(noise.outputs[0], ramp.inputs[0])
    mix = b.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.050, 0.030, 0.016, 1.0)
    b.links.new(at, mix.inputs[0])
    b.links.new(ramp.outputs[2], mix.inputs[7])
    s = b.new("ShaderNodeBsdfPrincipled")
    s.inputs["Roughness"].default_value = 0.9
    b.links.new(mix.outputs[2], s.inputs["Base Color"])
    b.links.new(s.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def _tree():
    """Points born later than the frame shown are not there yet."""
    ng = next((g for g in bpy.data.node_groups if g.get(TAG)), None)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(TREE, "GeometryNodeTree")
    ng[TAG] = 1
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, link = ng.nodes, ng.links.new
    a, z = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    born, now, late, cut = (n.new(t) for t in ("GeometryNodeInputNamedAttribute", "GeometryNodeInputSceneTime", "FunctionNodeCompare", "GeometryNodeDeleteGeometry"))
    born.data_type = "FLOAT"
    born.inputs["Name"].default_value = BORN
    late.data_type, late.operation = "FLOAT", "GREATER_THAN"
    link(born.outputs[0], late.inputs[0])
    link(now.outputs["Frame"], late.inputs[1])
    cut.domain = "POINT"
    link(a.outputs[0], cut.inputs[0])
    link(late.outputs[0], cut.inputs[1])
    link(cut.outputs[0], z.inputs[0])
    return ng


def find(scene):
    return next((o for o in scene.objects if o.get(TAG)), None)


def clear(scene) -> None:
    ob = find(scene)
    if ob is not None:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and not me.users:
            bpy.data.meshes.remove(me)


def _pieces(film) -> list:
    """Per stretch in the ground: its two upper edges, the metres and the frame each place is dug at."""
    run, rows = film.w.run, film.rows
    s_of = np.maximum.accumulate(rows[:, 4]) + np.arange(len(rows)) * 1e-9
    out = []
    for q in run.spans:
        half = 0.5 * np.linalg.norm(q.walls[:, 0] - q.walls[:, 1], axis=1)[:, None]
        d = q.walls[:, 0] - q.walls[:, 1]
        d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
        when = film.f0 + np.interp(q.s, s_of, np.arange(len(rows)))
        out.append((q.slot_top + d * half, q.slot_top - d * half, q.s, when))
    return out


def make(scene, film):
    from . import cable_run, maker_terrain
    clear(scene)
    t, much = maker_terrain.current(scene), cable_run.settings(scene).turf / 100.0
    if t is None or much <= 0.0:
        return None
    shapes = _variants()
    P, T, C, B = [], [], [], []
    at = 0
    pit = film.w.pit
    for n, (left, right, s, when) in enumerate(_pieces(film)):
        got = G.turf(left, right, s, when, lambda x, y: t.kind_at(x, y) == "grass", much, seed=n, shapes=SHAPES)
        z = np.asarray(t.height(got.at[:, 0], got.at[:, 1]), float) if len(got) else np.zeros(0)
        away = np.hypot(got.at[:, 0] - pit.x, got.at[:, 1] - pit.y) < pit.reach if pit is not None and len(got) else np.zeros(len(got), bool)
        for i in np.flatnonzero(~away):
            p, tri, green = shapes[got.shape[i]]
            c, q = math.cos(got.turn[i]), math.sin(got.turn[i])
            ct, st = math.cos(got.tilt[i]), math.sin(got.tilt[i])
            r = p * got.size[i]
            r = np.c_[r[:, 0], r[:, 1] * ct - r[:, 2] * st, r[:, 1] * st + r[:, 2] * ct]
            r = np.c_[r[:, 0] * c - r[:, 1] * q, r[:, 0] * q + r[:, 1] * c, r[:, 2]]
            P.append(r + (got.at[i, 0], got.at[i, 1], z[i] + 0.10 * got.size[i] + 0.03))
            T.append(tri + at)
            C.append(green)
            B.append(np.full(len(p), float(got.k[i])))
            at += len(p)
    if not P:
        return None
    sods = len(P)
    P, T, C, B = np.concatenate(P), np.concatenate(T), np.concatenate(C), np.concatenate(B)
    me = bpy.data.meshes.new(NAME)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(3 * len(T))
    me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    for name, v in (("fr_green", C), (BORN, B)):
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))
    me.update()
    me.materials.append(_material())
    ob = bpy.data.objects.new(NAME, me)
    ob[TAG], ob[COUNT] = 1, sods
    ob["fr_soil"] = 1                                             # (no machine stands on it: ``paths_ground.ground_of``)
    ob.hide_select = True
    scene.collection.objects.link(ob)
    m = ob.modifiers.new("Torn", "NODES")
    m.node_group = _tree()
    return ob
