"""Real place river meshes. Share the existing falls player and weather clock."""
import bpy
import numpy as np

from ..core import river_shape
from . import maker_falls as player
from .maker_falls_look import N


def material(kind):
    if kind in ("boulder", "slab", "strata"):
        return player.look.material("rock")
    name = "FR river " + kind
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = N(mat.node_tree)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    pos = n.node("ShaderNodeNewGeometry").outputs["Position"]
    a, b, scale = {
        "sedge": ((.031, .047, .004), (.33, .38, .068), 4.),
        "peat": ((.008, .004, .002), (.096, .049, .019), 6.),
        "gravel": ((.066, .04, .025), (.51, .42, .29), 14.),
        "wood": ((.012, .006, .002), (.18, .088, .031), 4.),
    }[kind]
    noise = n.noise(pos, scale, 5, .67)
    colour = n.mix(n.ramp(noise, .31, .68), (*a, 1.), (*b, 1.))
    if kind == "peat":
        grass = n.mix(n.ramp(n.noise(pos, .54, 6), .28, .71),
                      (.012, .018, .003, 1.), (.15, .235, .053, 1.))
        mask = n.mad(noise, .35, n.attr("fr_river_turf"))
        colour = n.mix(n.ramp(mask, .28, 1.), colour, grass)
    wet = n.attr("fr_wet")
    n.put(shader.inputs["Base Color"], n.mix(wet, colour, (*a, 1.)))
    n.put(shader.inputs["Roughness"], n.mad(wet, -.49, .81))
    n.put(shader.inputs["Normal"], n("ShaderNodeBump", ins={"Height": noise, "Distance": .035}))
    mat.diffuse_color = (*b, 1)
    return mat


def bed(ob, reach):
    me = ob.data
    player._write(me, reach.meshes["bed"])
    player._smooth(me, False)
    rock = reach.drops or reach.sources["channel"] in ("step pool", "mountain", "gorge")
    peat = reach.sources["colour"] == "PEAT"
    me.materials.append(material("strata" if rock and not peat else "gravel"))
    me.materials.append(material("peat" if peat or not rock else "strata"))
    cols = len(me.vertices)//len(reach.s)
    index = np.arange(len(me.polygons)) % (cols-1)
    me.polygons.foreach_set("material_index", ((index < 3) | (index >= cols-4)).astype("i"))


def pieces(reach, create):
    """Keep local origins for moving individual rocks. Share small stone meshes."""
    cache = {}
    detail = reach.sources["detail"]
    for item in reach.pieces:
        kind, angle = item["kind"], item["angle"]
        stone = kind in ("boulder", "gravel", "slab")
        key = (kind, int(angle*2) % 12) if stone else item["id"]
        me = cache.get(key)
        if me is None:
            # Turn the stone back out of its baked orientation for instancing.
            local = dict(item, at=(0, 0, 0))
            if stone:
                local.update(angle=key[1]*.5, radius=1.)
            buf = river_shape.shapes([local], detail)[kind]
            if "wet" in item:
                buf["fr_wet"] = np.full(len(buf["V"]), item["wet"], "f")
            me = bpy.data.meshes.new("FR river "+kind)
            player._write(me, buf)
            player._smooth(me, False)
            if kind == "strata":
                me.set_sharp_from_angle(angle=.94)
            me.materials.append(material("wood" if kind == "roots" else kind))
            cache[key] = me
        ob = create(item["id"], me)
        ob.location = item["at"]
        if stone:
            ob.rotation_euler.z = angle-key[1]*.5
            ob.scale = (item["radius"],)*3


def rings(ob):
    """Two overlapping wave trains from the pool. Advect them downstream."""
    if "fr_river_ring" not in ob.data.attributes:
        return
    tree, n = player.look._tree("FR river pool rings")
    if n is not None:
        gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
        t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
        radius, fade, downstream = n.xyz(n.at("fr_river_ring"))
        travel = n.mad(downstream, -.21, radius)
        a = n.m("SINE", n.mad(t, -6.4, n.m("MULTIPLY", 3.2, travel)))
        b = n.m("SINE", n.mad(t, -8.7, n.m("MULTIPLY", 4.7, radius)))
        dz = n.m("MULTIPLY", fade, n.mad(a, .045, n.m("MULTIPLY", b, .021)))
        n.put(go.inputs[0], n("GeometryNodeSetPosition", gi.outputs[0], ins={"Offset": n.vec(0., 0., dz)}))
    ob.modifiers.new("Pool rings", "NODES").node_group = tree


def soaked_tree(ob):
    """A distinct set of material slots for the trees inside the spray."""
    for slot in ob.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree:
            continue
        name = "FR spray " + mat.name
        wet = bpy.data.materials.get(name)
        if wet is None:
            wet = mat.copy()
            wet.name = name
            n = N(wet.node_tree)
            for bs in list(wet.node_tree.nodes):
                if bs.type != "BSDF_PRINCIPLED":
                    continue
                colour = bs.inputs["Base Color"]
                src = colour.links[0].from_socket if colour.links else tuple(colour.default_value)
                n.put(colour, n.mix(.34, src, (.003, .005, .002, 1.)))
                bs.inputs["Roughness"].default_value = .25
        slot.link = "OBJECT"
        slot.material = wet
