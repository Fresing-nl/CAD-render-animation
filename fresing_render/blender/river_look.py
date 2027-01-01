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
            player._smooth(me, kind == "strata")
            me.materials.append(material("wood" if kind == "roots" else kind))
            cache[key] = me
        ob = create(item["id"], me)
        ob.location = item["at"]
        if stone:
            ob.rotation_euler.z = angle-key[1]*.5
            ob.scale = (item["radius"],)*3
