"""Metre-scale surfacing for Real place footways and mountain roads only."""
from ..core.ways_small import FINISH

ROAD = {
    "rock": ("655e54", .89, .32), "gabion": ("746e62", .95, .15),
    "shadow": ("302f2b", .88, .03), "ashlar0": ("978c77", .86, .09),
    "cap": ("b4ab96", .87, .04), "repair": ("464543", .77, .014),
    "timber": ("8b6341", .84, .09), "dirt": ("937350", .91, .04),
    "amber": ("f1a634", .25, .02), "rubber": ("222322", .84, .05),
    "zinc": ("b1afaa", .37, .006), "iron": ("524d44", .44, .012),
}


def finish(mat, bs, key):
    """Use one shader per finish across the whole square, with a noisy grass boundary."""
    rgb, rough, pitch = ROAD.get(key, FINISH.get(key, FINISH["asphalt"]))
    colour = tuple((v/255.)**2.2 for v in bytes.fromhex(rgb))
    mat.diffuse_color = (*colour,1.)
    mat.roughness = bs.inputs["Roughness"].default_value = rough
    bs.inputs["Base Color"].default_value = mat.diffuse_color
    if key in ("water","amber","grip","blade","straw","iron","steel","zinc"):
        if key == "water":
            bs.inputs["IOR"].default_value = 1.333
        return
    nt = mat.node_tree
    def node(kind,x,y):
        n = nt.nodes.new("ShaderNode"+kind)
        n.location = (x,y)
        return n

    def link(value, socket):
        if hasattr(value, "node"):
            nt.links.new(value,socket)
        else:
            socket.default_value = value

    def maths(op,a,b,x,y):
        n = node("Math",x,y)
        n.operation = op
        link(a,n.inputs[0])
        link(b,n.inputs[1])
        return n.outputs[0]

    coord = node("NewGeometry",-1530,0).outputs["Position"]
    def noise(scale,y):
        n = node("TexNoise",-1310,y)
        link(coord,n.inputs[0])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 3
        n.inputs["Roughness"].default_value = .73
        return n.outputs["Fac"]

    big = noise(1.45,420)
    small = noise(1./pitch,-35)
    grain = maths("ADD",big,small,-1070,280)
    ramp = node("ValToRGB",-860,240)
    link(maths("SUBTRACT",grain,.5,-1060,85),ramp.inputs[0])
    for stop,pos,k in zip(ramp.color_ramp.elements,(.25,.78),(.32,1.58)):
        stop.position = pos
        stop.color = (*[min(1.,v*k) for v in colour],1.)
    result = ramp.outputs[0]
    if key in ("earth","forest","sand","gravel","clay","chalk","chips","shells","trail","mud"):
        attr = node("Attribute",-1050,650)
        attr.attribute_name = "fr_margin"
        mask = maths("ADD",attr.outputs["Fac"],grain,-805,630)
        mask = maths("SUBTRACT",mask,1.29,-614,628)
        mask = maths("MULTIPLY",mask,2.1,-421,611)
        mix = node("MixRGB",-375,310)
        link(mask,mix.inputs[0])
        link(result,mix.inputs[1])
        grass = node("ValToRGB",-747,35)
        link(ramp.inputs[0].links[0].from_socket,grass.inputs[0])
        for stop,pos,k in zip(grass.color_ramp.elements,(.25,.78),(.32,1.58)):
            stop.position = pos
            stop.color = (*[k*(v/255.)**2.2 for v in bytes.fromhex(FINISH["grass"][0])],1.)
        link(grass.outputs[0],mix.inputs[2])
        result = mix.outputs[0]
        wet = node("Attribute",-730,-250)
        wet.attribute_name = "fr_wet"
        soil = node("MixRGB",-185,430)
        link(wet.outputs["Fac"],soil.inputs[0])
        link(result,soil.inputs[1])
        link((.046,.026,.015,1.),soil.inputs[2])
        result = soil.outputs[0]
        link(maths("SUBTRACT",rough,maths("MULTIPLY",wet.outputs["Fac"],.34,-548,-440),
                   -183,-439),bs.inputs["Roughness"])
    link(result,bs.inputs["Base Color"])
    bump = node("Bump",-365,-190)
    bump.inputs["Strength"].default_value = .58
    bump.inputs["Distance"].default_value = min(.05,pitch*.3)
    link(small,bump.inputs["Height"])
    link(bump.outputs[0],bs.inputs["Normal"])
