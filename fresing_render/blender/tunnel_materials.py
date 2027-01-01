"""Tunnel finishes in local metres for the Real place maker."""
import bpy
import numpy as np


PAINT = dict(asphalt="363438", white="ede7cf", yellow="ffc451", kerb="968f84", steel="71777b",
             tray="555861", cable="212328", lining="b5b4ac", soffit="545251", plinth="5e6466", band="da952a", shell="777673", rock="65594e",
             joint="4b4644", drain="202225", damp="918c84", tile="f4f4eb", grout="a6a8ad",
             ochre="ec9139", blue="206996", aqua="40b3ac", lamp="fff6df", housing="474946",
             wall="a8a398", concrete="b1afa9", hood="cecbc3", coping="cbc5ba", rim="d64929",
             mirror="e4ebec", fan="1d2022", symbol="ffffff", exit="008d56", frame="fbd74d",
             door="158673", water="335962", earth="6f5f46", grass="687244", masonry="776355",
             stone0="b0a290", stone1="9a8778", stone2="ad9781", reveal="928f84",
             brick="905442", brickwork="855442", runoff="5c4535", panels="d3d4c8", paint="c5cac0", spray="777471", stucco="be533d",
             timber="845031", railhead="aaaaa6", railweb="675047", sleeper="736960",
             passage="777777", handrail="a9a8a6", cabinet="e79a28", hydrant="ce281b",
             fire="bd2816", tread="666862", lens="131a20", camera="e7e4da", speaker="9c9b8e",
             sump="5d544b", duct="878581", shaft="868782", louvre="5d6366", ink="101010",
             signal="35f68d", ballast="60584e", vent="616060")


def material(name, label):
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    tree = m.node_tree
    def node(k):
        return tree.nodes.new("ShaderNode"+k)
    def link(a, output, b, slot):
        tree.links.new(a.outputs[output], b.inputs[slot])
    shader = tree.nodes.get("Principled BSDF")
    rgb = np.array(list(bytes.fromhex(PAINT[name])))/255
    col = rgb**2.2
    m.diffuse_color = (*col, 1)
    shader.inputs["Base Color"].default_value = (*col, 1)
    if name in ("lamp", "symbol", "exit", "signal"):
        shader.inputs["Emission Color"].default_value = (*col, 1)
        shader.inputs["Emission Strength"].default_value = 32 if name == "lamp" else 1.6
    if name in ("steel", "mirror", "housing", "louvre", "handrail", "railhead"):
        shader.inputs["Metallic"].default_value = .86
    shader.inputs["Roughness"].default_value = {"mirror": .035, "water": .1, "asphalt": .48, "tile": .22, "panels": .34, "steel": .32}.get(name, .68)
    if name in ("lamp", "mirror", "symbol", "signal", "lens", "exit", "ink", "white", "yellow"):
        return m
    tex = node("TexCoord")
    def noise(scale):
        n = node("TexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 5
        link(tex, "Object", n, "Vector")
        return n
    ramp = node("ValToRGB")
    ramp.color_ramp.elements[0].position = .27
    ramp.color_ramp.elements[0].color = (*((.42 if name in ("grass","rock") else .65)*col), 1)
    ramp.color_ramp.elements[1].position = .72
    ramp.color_ramp.elements[1].color = (*((1.45 if name in ("grass","rock") else 1.14)*col), 1)
    link(noise(.58 if name in ("rock", "grass") else 2.4), "Fac", ramp, "Fac")
    link(ramp, "Color", shader, "Base Color")
    bump = node("Bump")
    bump.inputs["Distance"].default_value = dict(grass=.06, rock=.21, spray=.075, water=.02, asphalt=.006).get(name, .003)
    link(noise(dict(grass=15, rock=3, spray=9, water=4).get(name, 95)), "Fac", bump, "Height")
    link(bump, "Normal", shader, "Normal")
    if name in ("masonry", "brick", "brickwork", "tile", "panels", "kerb", "wall"):
        # Floating point attributes follow bends, independent of world heading.
        def metre(axis):
            attr = node("Attribute")
            attr.attribute_name = "fr_tunnel_"+axis
            return attr
        front = name in ("masonry", "brick")
        combine = node("CombineXYZ")
        link(metre("y" if front else "s"), "Fac", combine, "X")
        link(metre("y" if name == "kerb" else "z"), "Fac", combine, "Y")
        brick = node("TexBrick")
        link(combine, "Vector", brick, "Vector")
        width, height, joint = {
            "brick": (.26,.085,.006), "brickwork": (.26,.085,.006), "masonry": (.53,.24,.011),
            "tile": (.4,.2,.003), "panels": (2.4,1.2,.009),
            "kerb": (1.,2.,.006), "wall": (2.8,.85,.007)
        }[name]
        brick.offset = .5 if front or name == "brickwork" else 0
        brick.offset_frequency = 2
        for slot, value in (("Color1", (*(.68*col),1)), ("Color2", (*col,1)),
                            ("Mortar", (.065,.062,.055,1)), ("Scale", 1.), ("Mortar Size", joint),
                            ("Brick Width", width), ("Row Height", height)):
            brick.inputs[slot].default_value = value
        mix = node("MixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = .38
        link(brick, "Color", mix, 1)
        link(noise(.9), "Fac", mix, 2)
        link(mix, "Color", shader, "Base Color")
        link(brick, "Fac", bump, "Height")
        bump.invert = True
        bump.inputs["Distance"].default_value = joint*1.5
    return m


def lamp(power):
    """Diffuse strip distribution, with light reaching the walls beside the lens."""
    data = bpy.data.lights.new("Tunnel lamp", "AREA")
    data.shape = "DISK"
    data.size = .72
    data.energy = power
    data.color = (1., .91, .78)
    return data
