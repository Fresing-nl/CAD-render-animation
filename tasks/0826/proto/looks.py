"""The kit's materials (Blender 5.2, Cycles + EEVEE nodes). One paint with clear coat, dirt that knows where a vehicle gets dirty."""
import bpy

OPT = {"coat": True, "dirt": True, "flat_glass": False}
PAINT = {"white": (.80, .81, .80), "blue": (.012, .055, .19), "red": (.36, .012, .010), "yellow": (.72, .33, .008), "silver": (.42, .43, .44),
         "green": (.02, .13, .045), "orange": (.62, .11, .008), "grey": (.10, .11, .12)}
BODY = {"paint": "white", "metal": 0.0, "dirt": .45}

PLAIN = {   # key: colour, roughness, metal, coat
    "black": ((.017, .018, .019), .55, 0, 0), "gloss": ((.008, .008, .009), .12, 0, .6), "frit": ((.004, .004, .005), .06, 0, 0),
    "dark": ((.008, .008, .009), .75, 0, 0), "chrome": ((.86, .87, .88), .07, 1, 0), "reflector": ((.80, .81, .82), .16, 1, 0),
    "rim": ((.40, .41, .42), .34, .75, .3), "steel": ((.42, .42, .42), .35, 1, 0), "castiron": ((.075, .065, .058), .7, .4, 0),
    "disc": ((.40, .39, .38), .30, 1, 0), "seat": ((.030, .032, .036), .9, 0, 0), "interior": ((.045, .046, .05), .8, 0, 0),
    "headliner": ((.32, .31, .29), .95, 0, 0), "alu": ((.62, .63, .64), .32, 1, 0), "chassis": ((.028, .029, .031), .5, 0, .2),
    "plate_white": ((.80, .80, .78), .35, 0, 0), "plate_yellow": ((.80, .50, .02), .35, 0, 0), "ink": ((.01, .01, .012), .4, 0, 0),
    "bezel": ((.012, .012, .014), .28, 0, .3), "reflex_red": ((.35, .008, .006), .18, 0, .8), "reflex_amber": ((.75, .20, .01), .18, 0, .8),
    "white_lamp": ((.80, .80, .80), .2, 0, .5), "grease": ((.02, .017, .012), .25, .3, 0), "logo": ((.012, .06, .16), .3, 0, .6),
    "logo2": ((.28, .61, .16), .3, 0, .6), "wood": ((.30, .19, .10), .8, 0, 0), "red_hose": ((.45, .02, .015), .4, 0, .2), "yellow_hose": ((.70, .42, .02), .4, 0, .2),
    "fr_green": ((.063, .328, .022), .22, 0, .8), "tape_white": ((.85, .85, .82), .3, 0, .5), "tape_red": ((.62, .012, .010), .3, 0, .5), "sky_blue": ((.02, .12, .5), .4, 0, .4)}


def _new(key):
    m = bpy.data.materials.new("V " + key)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree


def _n(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith("_"):
            setattr(n, k[1:], v)
        else:
            s = n.inputs[k.replace("__", " ")] if not k[0] == "i" or not k[1:].isdigit() else n.inputs[int(k[1:])]
            if hasattr(v, "node"):
                nt.links.new(v, s)
            else:
                s.default_value = v
    return n


def _math(nt, op, a, b=0.0, c=0.0, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for i, v in enumerate((a, b, c)):
        if hasattr(v, "node"):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def _dirt(nt, amount):
    """0 … 1: road spray – thick low down, fans behind the wheels, dust on the back; broken up by noise."""
    at = _n(nt, "ShaderNodeAttribute", _attribute_type="GEOMETRY", _attribute_name="rest")
    xyz = _n(nt, "ShaderNodeSeparateXYZ", Vector=at.outputs["Vector"])
    z = xyz.outputs["Z"]
    low = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _math(nt, "DIVIDE", z, 1.35), clamp=True), 2.2)
    big = _n(nt, "ShaderNodeTexNoise", Vector=at.outputs["Vector"], Scale=2.6, Detail=5.0, Roughness=.62).outputs[0]
    st = _n(nt, "ShaderNodeMapping", Vector=at.outputs["Vector"], Scale=(2.0, 14.0, 1.1))
    streak = _n(nt, "ShaderNodeTexNoise", Vector=st.outputs[0], Scale=2.2, Detail=6.0, Roughness=.7).outputs[0]
    fine = _n(nt, "ShaderNodeTexNoise", Vector=at.outputs["Vector"], Scale=85.0, Detail=3.0, Roughness=.7).outputs[0]
    fan = _n(nt, "ShaderNodeAttribute", _attribute_type="GEOMETRY", _attribute_name="spray").outputs["Fac"]
    m = _math(nt, "ADD", _math(nt, "MULTIPLY", low, 1.25), _math(nt, "MULTIPLY", fan, .8))
    m = _math(nt, "MULTIPLY", m, _math(nt, "ADD", .25, _math(nt, "MULTIPLY", _math(nt, "ADD", big, streak), .8)))
    m = _math(nt, "ADD", m, .06)
    m = _math(nt, "MULTIPLY", m, _math(nt, "ADD", .55, _math(nt, "MULTIPLY", fine, .9)))
    return _math(nt, "MULTIPLY", m, amount * 1.7, clamp=True)


def material(key):
    m = bpy.data.materials.get("V " + key)
    if m:
        return m
    m, nt = _new(key)
    out = _n(nt, "ShaderNodeOutputMaterial")
    if key in ("glass", "clear", "smoke"):
        tint = {"glass": (.52, .58, .55, 1), "clear": (.96, .97, .98, 1), "smoke": (.10, .11, .12, 1)}[key]
        fr = _n(nt, "ShaderNodeFresnel", IOR=1.52 if key == "glass" else 1.45)
        g = _n(nt, "ShaderNodeBsdfGlossy", Color=(1, 1, 1, 1), Roughness=.0)
        t = _n(nt, "ShaderNodeBsdfTransparent", Color=tint)
        # both faces of a pane mirror: a little more than one Fresnel face
        f2 = _math(nt, "MULTIPLY", fr.outputs[0], 1.7 if key == "glass" else 1.25, clamp=True)
        mx = _n(nt, "ShaderNodeMixShader", i0=f2, i1=t.outputs[0], i2=g.outputs[0])
        nt.links.new(mx.outputs[0], out.inputs[0])
        return m
    if key == "mirror":
        g = _n(nt, "ShaderNodeBsdfGlossy", Color=(.82, .85, .86, 1), Roughness=.0)
        nt.links.new(g.outputs[0], out.inputs[0])
        return m
    if key == "lens_glass":
        p = _n(nt, "ShaderNodeBsdfPrincipled", Roughness=.0, Transmission__Weight=.55, IOR=1.6)
        p.inputs["Base Color"].default_value = (.75, .80, .86, 1)
        nt.links.new(p.outputs[0], out.inputs[0])
        return m
    if key in ("lens_red", "lens_amber", "lens_white"):
        c = {"lens_red": (.62, .010, .008, 1), "lens_amber": (.95, .30, .01, 1), "lens_white": (.92, .92, .92, 1)}[key]
        w = _n(nt, "ShaderNodeTexWave", Scale=26.0, _wave_type="BANDS", _bands_direction="Z", Vector=_n(nt, "ShaderNodeTexCoord").outputs["Object"])
        bp = _n(nt, "ShaderNodeBump", Strength=.12, Distance=.002, Height=w.outputs[1])
        p = _n(nt, "ShaderNodeBsdfPrincipled", Roughness=.06, Transmission__Weight=.75, IOR=1.45)
        p.inputs["Base Color"].default_value = c
        nt.links.new(bp.outputs[0], p.inputs["Normal"])
        t = _n(nt, "ShaderNodeBsdfTransparent", Color=c)
        lp = _n(nt, "ShaderNodeLightPath")
        mx = _n(nt, "ShaderNodeMixShader", i0=lp.outputs["Is Shadow Ray"], i1=p.outputs[0], i2=t.outputs[0])
        nt.links.new(mx.outputs[0], out.inputs[0])
        return m
    if key.startswith("body") or key == "paint2":
        c = PAINT[BODY["paint"]] if key == "body" else PAINT.get(key[5:], PAINT["blue"]) if key != "paint2" else PAINT[BODY.get("paint2", "grey")]
        p = _n(nt, "ShaderNodeBsdfPrincipled", Metallic=BODY["metal"], Roughness=.38, IOR=1.5)
        col = (*c, 1)
        rough, coat = .38, 1.0 if OPT["coat"] else 0.0
        if not OPT["coat"]:
            rough = .5
        p.inputs["Coat Roughness"].default_value, p.inputs["Coat IOR"].default_value = .025, 1.5
        # orange peel: paint is never a perfect mirror
        no = _n(nt, "ShaderNodeTexNoise", Vector=_n(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=210.0, Detail=1.0)
        bp = _n(nt, "ShaderNodeBump", Strength=.035, Distance=.0015, Height=no.outputs[0])
        nt.links.new(bp.outputs[0], p.inputs["Coat Normal"])
        amt = BODY["dirt"]
        own = _n(nt, "ShaderNodeObjectInfo").outputs["Color"] if key == "body" else None
    elif key == "rubber":
        p = _n(nt, "ShaderNodeBsdfPrincipled", Roughness=.72)
        col, rough, coat, amt = (.018, .018, .019, 1), .72, 0.0, .22
        no = _n(nt, "ShaderNodeTexNoise", Vector=_n(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=60.0, Detail=4.0)
        bp = _n(nt, "ShaderNodeBump", Strength=.10, Distance=.001, Height=no.outputs[0])
        nt.links.new(bp.outputs[0], p.inputs["Normal"])
    elif key in PLAIN:
        c, rough, metal, coat = PLAIN[key]
        p = _n(nt, "ShaderNodeBsdfPrincipled", Roughness=rough, Metallic=metal)
        p.inputs["Coat Roughness"].default_value = .05
        col = (*c, 1)
        amt = {"black": BODY["dirt"] * .45, "chassis": .8, "castiron": .6, "rim": .3, "steel": .3, "frit": .12, "alu": .5, "plate_white": .2, "plate_yellow": .2,
               "dark": .4, "gloss": .3}.get(key, 0.0)
        if key in ("black", "interior", "seat"):
            no = _n(nt, "ShaderNodeTexNoise", Vector=_n(nt, "ShaderNodeTexCoord").outputs["Object"], Scale=700.0, Detail=1.0)
            bp = _n(nt, "ShaderNodeBump", Strength=.18, Distance=.0008, Height=no.outputs[0])
            nt.links.new(bp.outputs[0], p.inputs["Normal"])
    else:
        raise KeyError(key)
    p.inputs["Base Color"].default_value = col
    p.inputs["Coat Weight"].default_value = coat
    if key == "body":
        nt.links.new(own, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    if amt and OPT["dirt"]:
        d = _dirt(nt, amt)
        mc = _n(nt, "ShaderNodeMix", _data_type="RGBA", i0=d)
        mc.inputs[6].default_value, mc.inputs[7].default_value = col, (.20, .165, .125, 1)
        if key == "body":
            nt.links.new(own, mc.inputs[6])
        nt.links.new(mc.outputs[2], p.inputs["Base Color"])
        mr = _n(nt, "ShaderNodeMapRange", Value=d)
        mr.inputs[3].default_value, mr.inputs[4].default_value = rough, .92
        nt.links.new(mr.outputs[0], p.inputs["Roughness"])
        if coat:
            nt.links.new(_math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", d, 1.8), clamp=True), coat), p.inputs["Coat Weight"])
        if p.inputs["Metallic"].default_value > 0:
            nt.links.new(_math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, d), p.inputs["Metallic"].default_value), p.inputs["Metallic"])
    nt.links.new(p.outputs[0], out.inputs[0])
    return m
