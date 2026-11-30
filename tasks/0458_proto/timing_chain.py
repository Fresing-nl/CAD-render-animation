"""Study 0458 (part E): what a running chain costs per hoist move – three ways, Blender as a module (no GPU).

    ~/venv/bin/python tasks/0458_proto/timing_chain.py [links]

a) one object per link (moved one by one), b) one mesh per chain written again with foreach_set, c) ONE Geometry
Nodes modifier: a Mesh Line of `count` points from the chain's two ends, a link instanced on each, every other turned
90°; the joint's value reaches it as a modifier input (in the app: a simple-expression driver, no Python per frame).
"""

import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapes as S  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 600
D = 0.010
P = 3 * D
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
v, f = S.chain_link(D)
link_me = bpy.data.meshes.new("link")
link_me.from_pydata(np.asarray(v).tolist(), [], [list(x) for x in f])
link = bpy.data.objects.new("link", link_me)
sc.collection.objects.link(link)
link.hide_render = True


def upd():
    bpy.context.view_layer.update()
    bpy.context.evaluated_depsgraph_get()


def timed(fn, n=30):
    fn(0)
    upd()
    t = time.perf_counter()
    for i in range(n):
        fn(i + 1)
        upd()
    return (time.perf_counter() - t) / n * 1000


# a) one object per link
obs = []
for i in range(N):
    o = bpy.data.objects.new(f"L{i}", link_me)
    sc.collection.objects.link(o)
    obs.append(o)


def move_objects(k):
    ph = (k * 0.004) % (2 * P)
    for i, o in enumerate(obs):
        o.location = (0, 0, ph + i * P)
        o.rotation_euler = (0, 0, (math.pi / 2) * (i % 2))


ta = timed(move_objects)
for o in obs:
    bpy.data.objects.remove(o)

# b) one mesh, written again
lv = np.asarray(v, float)
lf = np.asarray(f, int)
me = bpy.data.meshes.new("chain")
nv = len(lv)
allf = (lf[None, :, :] + (np.arange(N) * nv)[:, None, None]).reshape(-1, 4)
pos = np.zeros((N * nv, 3))
me.from_pydata(pos.tolist(), [], allf.tolist())
mob = bpy.data.objects.new("chain", me)
sc.collection.objects.link(mob)
rot90 = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])


def write_mesh(k):
    ph = (k * 0.004) % (2 * P)
    out = np.empty((N, nv, 3))
    for par in (0, 1):
        idx = np.arange(par, N, 2)
        base = lv @ rot90.T if par else lv
        out[idx] = base[None] + np.stack([np.zeros(len(idx)), np.zeros(len(idx)), ph + idx * P], 1)[:, None, :]
    me.vertices.foreach_set("co", out.reshape(-1).astype(np.float32))
    me.update()


tb = timed(write_mesh)
bpy.data.objects.remove(mob)

# c) Geometry Nodes instances
ng = bpy.data.node_groups.new("FR chain", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
s_phase = ng.interface.new_socket("Phase", in_out="INPUT", socket_type="NodeSocketFloat")
s_count = ng.interface.new_socket("Count", in_out="INPUT", socket_type="NodeSocketInt")
nodes, links = ng.nodes, ng.links
gi = nodes.new("NodeGroupInput")
go = nodes.new("NodeGroupOutput")
line = nodes.new("GeometryNodeMeshLine")
start = nodes.new("ShaderNodeCombineXYZ")
links.new(gi.outputs["Phase"], start.inputs["Z"])
links.new(start.outputs[0], line.inputs["Start Location"])
line.inputs["Offset"].default_value = (0, 0, P)
links.new(gi.outputs["Count"], line.inputs["Count"])
oi = nodes.new("GeometryNodeObjectInfo")
oi.inputs["Object"].default_value = link
inst = nodes.new("GeometryNodeInstanceOnPoints")
idx = nodes.new("GeometryNodeInputIndex")
mod2 = nodes.new("ShaderNodeMath")
mod2.operation = "MODULO"
mod2.inputs[1].default_value = 2.0
links.new(idx.outputs[0], mod2.inputs[0])
mul = nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
mul.inputs[1].default_value = math.pi / 2
links.new(mod2.outputs[0], mul.inputs[0])
rot = nodes.new("ShaderNodeCombineXYZ")
links.new(mul.outputs[0], rot.inputs["Z"])
links.new(line.outputs[0], inst.inputs["Points"])
links.new(oi.outputs["Geometry"], inst.inputs["Instance"])
links.new(rot.outputs[0], inst.inputs["Rotation"])
links.new(inst.outputs[0], go.inputs[0])
host = bpy.data.objects.new("chain gn", bpy.data.meshes.new("host"))
sc.collection.objects.link(host)
mod = host.modifiers.new("FR chain", "NODES")
mod.node_group = ng


def set_in(ident, val):
    try:
        mod[ident] = val
    except Exception:  # noqa: BLE001
        getattr(mod.properties.inputs, ident).value = val


set_in(s_count.identifier, N)


def gn(k):
    set_in(s_phase.identifier, (k * 0.004) % (2 * P))
    host.update_tag()


tc = timed(gn)
dg = bpy.context.evaluated_depsgraph_get()
n_inst = sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == host)
print(f"{N} links of {D * 1000:.0f} mm chain, one move of the joint + a scene update (mean of 30, this machine):")
print(f"  a) one object per link : {ta:7.2f} ms")
print(f"  b) one mesh rewritten  : {tb:7.2f} ms")
print(f"  c) Geometry Nodes      : {tc:7.2f} ms  (instances: {n_inst})")
