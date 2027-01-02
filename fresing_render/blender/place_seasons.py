"""One calendar for newly generated places. Shading follows the scene, without
replacing the ground, its packed image, plant placements or material slots.
"""
import bpy
import numpy as np

from ..core import place_seasons as S
from .ground_looks import Nodes
from .idprops import store_array

SITE = "fr_season_site"       # on this terrain, never inferred on opening an old file
OWN = "fr_season_generated"   # object gate on materials shared with the user's objects
CROWN = "fr_season_crown"
CLIMATE = "fr_season_climate"
GRAIN = "fr_season_grain"
EDGE = "fr_season_edge"
NAME = "FR seasonal "


def changed(scene):
    from . import compat, maker_terrain
    coll = maker_terrain.collection(scene)
    if coll is None or SITE not in coll or compat.blocked(scene):
        return
    lat, height = coll[SITE]
    w = scene.fresing.weather
    date = int(w.real_month), w.real_day
    if tuple(coll.get("fr_season_date", ())) == date:
        return
    y = S.year(lat, *date, height)
    _grow(scene, y)
    store_array(scene, CROWN, [y.leaves, y.spring, y.autumn])
    store_array(scene, CLIMATE, [y.snow, y.aspect, y.dry])
    store_array(scene, GRAIN, y.field)
    store_array(coll, "fr_season_date", date)
    scene.update_tag()


def install(scene, pl, edits):
    from . import maker_terrain, maker_roads, maker_workshop, maker_extras, maker_world_parts
    coll = maker_terrain.collection(scene)
    store_array(coll, SITE, (pl.lat, pl.zero))
    for ob in maker_terrain.tiles(scene):
        dress(ob, "ground")
    for ob in maker_roads.ribbons(scene):
        dress(ob, "road")
    for ob in maker_workshop.objects(scene).values():
        if "roof" in ob.name.lower() or "deck" in ob.name.lower():
            dress(ob, "roof")
    for ob in maker_extras.objects(scene):
        dress(ob, "garden")
    details = maker_world_parts.collection(scene)
    if details:
        for ob in details.objects:
            key = ob.get(maker_world_parts.KEY, "")
            if ob.type == "MESH" and key not in edits and not key.endswith("water"):
                dress(ob, "roof")
    _plants(scene)
    changed(scene)


def dress(ob, role):
    from . import maker_water
    ob[OWN] = 1.
    for slot in ob.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree or mat.library:
            continue
        if role != "water" and maker_water.MAT_TAG in mat:
            continue
        kind = role
        if role == "road" and "asphalt" not in mat.name:
            kind = "kerb"
        if role == "garden" and any(k in mat.name for k in ("privet", "hedge", "leaf", "fill")):
            kind = "evergreen"
        wrap(mat, kind)


def far_edge(me, t, u):
    from . import place_far
    mask = t.channels.get(S.PLOTS)
    if mask is None:
        return
    codes = mask[place_far.L.around(*t.shape)]
    along = np.append(u[:len(codes)], u[0]+1.)
    place_far._put(me, EDGE, "FLOAT", "POINT", np.interp(u % 1., along, np.append(codes, codes[0])))


def far(scene):
    from . import place_far, maker_terrain
    t = maker_terrain.current(scene)
    if S.PLOTS not in t.channels:
        return
    for key, ob in place_far.objects(scene).items():
        ob[OWN] = 1.
        if key == "land":
            far_edge(ob.data, t, place_far._get(ob.data, "fr_far_u"))
        for mat in ob.data.materials:
            role = ("far " + mat.name.split()[2].split(".")[0]) if key == "land" else "wood" if key != "houses" else "roof"
            wrap(mat, role, distant=True)


def wrap(mat, role, distant=False):
    """Fit the coat inside the distant haze, so water, AOVs and fog stay intact."""
    from . import outdoor_looks
    nt = mat.node_tree
    if any(n.name.startswith(NAME) for n in nt.nodes):
        return
    if distant:
        targets = [n.inputs[0] for n in nt.nodes if n.type == 'GROUP' and
                   n.node_tree and n.node_tree.name.startswith(outdoor_looks.FAR_HAZE)]
    else:
        targets = [n.inputs["Surface"] for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
    for socket in targets:
        if not socket.is_linked:
            continue
        old = socket.links[0].from_socket
        node = nt.nodes.new("ShaderNodeGroup")
        node.name = NAME + role
        node.node_tree = _group(role)
        nt.links.new(old, node.inputs[0])
        if role.startswith("far "):
            tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
            nt.links.new(tex.outputs["Alpha"], node.inputs[1])
        nt.links.new(node.outputs[0], socket)


class Coat(Nodes):
    def __init__(self, tree):
        super().__init__(tree)
        geo = self.new("ShaderNodeNewGeometry")
        self.position = geo.outputs["Position"]
        self.east, self.y, _ = self.xyz(self.position)
        _, self.north, self.up = self.xyz(geo.outputs["True Normal"])
        self.leaves, self.spring, self.autumn = self.channel(CROWN)
        self.snow, self.aspect, self.dry = self.channel(CLIMATE)
        self.patch = self.noise(.26)
        self.grit = self.noise(4.)

    def xyz(self, vector):
        n = self.new("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], vector)
        return n.outputs

    def channel(self, name):
        return self.xyz(self.attribute(name, "VIEW_LAYER").outputs["Vector"])

    def noise(self, scale):
        n = self.new("ShaderNodeTexNoise")
        self.put(n.inputs["Vector"], self.position)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 3
        return n.outputs[0]

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def add(self, a, b):
        return self.math("ADD", a, b)

    def ramp(self, a, low, high):
        return self.math("MULTIPLY_ADD", a, 1/(high-low), -low/(high-low), clamp=True)

    def tint(self, fac, a, b):
        return self.mix("RGBA", fac, a, b)

    def shade(self, shader, color, weight):
        diffuse = self.new("ShaderNodeBsdfDiffuse")
        self.put(diffuse.inputs[0], color)
        mix = self.new("ShaderNodeMixShader")
        for socket, v in zip(mix.inputs, (weight, shader, diffuse.outputs[0])):
            self.put(socket, v)
        return mix.outputs[0]

    def grass(self):
        fresh = self.tint(self.spring, (.066,.119,.021,1), (.139,.228,.039,1))
        return self.tint(self.dry, fresh, (.192,.137,.057,1))

    def land(self, shader, role):
        if role == "ground":
            use = self.attribute("fr_tc_"+S.PLOTS).outputs["Fac"]
        else:
            from .outdoor_looks import FAR_EDGE
            edge = self.attribute(FAR_EDGE).outputs["Alpha"]
            code = {"far fields": 1., "far land": .35, "far woods": .65}.get(role, .12)
            use = self.mix("FLOAT", edge, code, self.attribute(EDGE).outputs["Fac"])
        field = self.ramp(use, .8, .93)
        wood = self.mul(self.ramp(use, .47, .6), self.ramp(use, .8, .69))
        green = self.ramp(use, .19, .29)
        # Sparse ochre flecks become a bed of fallen leaves under trees.
        litter = self.mul(wood, self.math("MAXIMUM", self.autumn, self.math("SUBTRACT", 1., self.leaves)))
        spots = self.new("ShaderNodeTexVoronoi")
        spots.voronoi_dimensions = "2D"
        self.put(spots.inputs["Vector"], self.position)
        spots.inputs["Scale"].default_value = 7.
        litter = self.mul(litter, self.ramp(spots.outputs["Distance"], .39, .29))
        grass = self.tint(litter, self.grass(), (.228,.073,.014,1))
        grain = self.attribute(GRAIN, "VIEW_LAYER").outputs["Color"]
        sine = self.math("SINE", self.add(self.mul(self.east, 34.), self.mul(self.y, 7.)))
        # Tractor passes remain readable beyond the individual drills.
        ripe = self.ramp(self.xyz(grain)[0], .12, .44)
        pitch = self.add(.87, self.mul(ripe, .26))
        along = self.add(self.east, self.mul(self.y, .206))
        runs = self.math("SINE", self.mul(along, pitch))
        runs = self.mul(runs, self.add(.027, self.mul(ripe,.022)))
        rows = self.mul(self.ramp(self.new("ShaderNodeCameraData").outputs["View Distance"], 80., 16.), sine)
        crop = self.vec("SCALE", grain, scale=self.add(self.add(1., runs), self.mul(rows,.43)))
        colour = self.tint(field, grass, crop)
        tone = self.add(.49, self.add(self.mul(self.patch,.58), self.mul(self.noise(.026),.42)))
        colour = self.vec("SCALE", colour, scale=tone)
        weight = self.add(.41, self.mul(field, .43))
        if role.startswith("far "):
            weight = self.mul(weight, self.mix("FLOAT", edge, .69, 1.))
        return self.shade(shader, colour, self.mul(weight, green)), self.ramp(use,.01,.1)

    def cover(self, shader, role, gate):
        # Snow survives on upward faces, melts faster on the equator-facing
        # slope. Use the same world coordinates on both sides of the border.
        slope = self.mul(self.aspect, self.north)
        hold = self.add(self.up, self.mul(slope, .38))
        drift = self.add(self.mul(self.patch, .64), self.mul(self.grit,.36))
        amount = self.add(self.snow, self.mul(self.math("SUBTRACT", drift, .5), 1.55))
        snow = self.mul(self.ramp(amount, .34,.73), self.ramp(hold,.14,.72))
        snow = self.mul(snow, self.ramp(self.snow,0.,.24))
        colour = self.tint(drift, (.44,.51,.60,1), (.92,.95,.98,1))
        if role == "road":
            # The ribbon's U is signed metres from its centre. Two tracks per
            # direction, a mottled centre and a wider dirty shoulder.
            uv = self.new("ShaderNodeUVMap")
            uv.uv_map = "UVMap"
            u = self.math("ABSOLUTE", self.xyz(uv.outputs[0])[0])
            half = self.attribute("fr_road_half", "OBJECT").outputs["Fac"]
            inward = self.math("SUBTRACT", half, u)
            lane = self.math("ABSOLUTE", self.math("SUBTRACT", u, self.mul(half,.5)))
            tracks = self.math("ABSOLUTE", self.math("SUBTRACT", lane,.76))
            between = self.ramp(self.add(tracks,self.mul(.19,self.grit)), .2,.38)
            bank = self.add(inward, self.mul(self.math("SUBTRACT", drift,.5),1.25))
            slush = self.mul(between, self.mul(.76, self.ramp(drift,.23,.62)))
            cover = self.math("MAXIMUM", slush, self.ramp(bank,1.14,.28))
            snow = self.mul(snow, self.mul(cover,self.ramp(self.snow,.32,.78)))
            colour = self.tint(self.ramp(bank,.14,.84), (.295,.26,.23,1), colour)
        elif role == "kerb":
            colour = self.tint(self.grit, (.17,.14,.11,1), colour)
        elif role in ("wood", "branch"):
            snow = self.mul(snow, .73)
        elif role == "evergreen":
            snow = self.mul(snow, .84)
        return self.shade(shader, colour, self.mul(gate, snow))


def _group(role):
    name = NAME + role
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for io in ("INPUT", "OUTPUT"):
        ng.interface.new_socket(name="Surface", in_out=io, socket_type="NodeSocketShader")
    if role.startswith("far "):
        ng.interface.new_socket(name="Water and routes", in_out="INPUT", socket_type="NodeSocketFloat")
    b = Coat(ng)
    gi = b.new("NodeGroupInput").outputs
    shader, gate = gi[0], b.attribute(OWN, "OBJECT").outputs["Fac"]
    if role == "ground" or role.startswith("far "):
        shader, painted = b.land(shader, role)
        gate = b.mul(gate, painted)
        if role != "ground":
            gate = b.mul(gate, b.ramp(gi[1], .045, .008))
    elif role == "water":
        depth = b.attribute("fr_depth").outputs["Fac"]
        cold = b.ramp(b.snow, .15, .81)
        shore = b.mul(b.ramp(depth, 1.1, .14), b.patch)
        winter = b.tint(shore, (.044,.072,.089,1), (.31,.35,.37,1))
        shader = b.shade(shader, winter, b.mul(cold, b.add(.55, b.mul(.43,shore))))
    elif role in ("grass", "reed"):
        grass = b.grass()
        if role == "reed":
            grass = b.tint(b.dry, grass, (.34,.225,.083,1))
        shader = b.shade(shader, grass, b.add(.29, b.mul(.69,b.dry)))
    elif role in ("wood", "leaf"):
        shader = b.shade(shader, (.205,.342,.038,1), b.mul(.62,b.spring))
        variation = b.add(b.mul(b.patch,.62), b.mul(b.attribute("fr_leaf").outputs["Fac"],.38))
        autumn = b.tint(b.ramp(variation,.25,.78), (.107,.023,.005,1), (.48,.234,.019,1))
        shader = b.shade(shader, autumn, b.mul(.94,b.autumn))
    if role != "water":
        shader = b.cover(shader, role, 1.)
    final = b.new("ShaderNodeMixShader")
    for socket, v in zip(final.inputs, (gate, gi[0], shader)):
        b.put(socket, v)
    b.put(b.new("NodeGroupOutput").inputs[0], final.outputs[0])
    return ng

# The modifier is on the species prototype, never on a million individual leaves.
# Its slots and the leaf random numbers come back with maker_scatter.fill_shapes.
BUDS = NAME + "buds"
LEVEL = NAME + "level"


def _geometry(name, inputs):
    from . import maker_scatter as ms
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.is_modifier = True
    for io in ("INPUT", "OUTPUT"):
        ms._sock(ng, "Geometry", io, "NodeSocketGeometry")
    for label in inputs:
        ms._sock(ng, label, "INPUT", "NodeSocketFloat")
    graph = ms._Tree(ng)
    return graph, graph.n("NodeGroupInput").outputs, graph.n("NodeGroupOutput").inputs[0]


def _buds(leaves, petals):
    name = BUDS+" "+",".join(map(str,leaves))+"/"+",".join(map(str,petals))
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    graph, ins, out = _geometry(name, ("Leaves", "Flowers"))
    index = graph.n("GeometryNodeInputMaterialIndex").outputs[0]
    value = graph.math("FRACT", graph.math("MULTIPLY", graph.attr("fr_leaf","FLOAT"), 19.17))
    delete = False
    for slots, label in ((leaves,"Leaves"),(petals,"Flowers")):
        for i in slots:
            slot = graph.math("LESS_THAN", graph.math("ABSOLUTE", graph.math("SUBTRACT", index, i)), .5)
            keep = graph.math("LESS_THAN", value, ins[label])
            drop = graph.boolean("AND",slot,graph.boolean("NOT",keep))
            delete = graph.boolean("OR",delete,drop)
    cut = graph.n("GeometryNodeDeleteGeometry", {"Geometry":ins[0], "Selection":delete}, domain="FACE")
    graph.L.new(cut.outputs[0],out)
    return graph.ng


def _level():
    if LEVEL in bpy.data.node_groups:
        return bpy.data.node_groups[LEVEL]
    graph, ins, out = _geometry(LEVEL, ("Rise",))
    offset = graph.n("ShaderNodeCombineXYZ", {"Z":ins["Rise"]}).outputs[0]
    raised = graph.n("GeometryNodeSetPosition", {"Geometry":ins[0], "Offset":offset})
    depth = graph.math("MAXIMUM",0.,graph.math("ADD",graph.attr("fr_depth","FLOAT"),ins["Rise"]))
    store = graph.n("GeometryNodeStoreNamedAttribute", {"Geometry":raised.outputs[0],"Name":"fr_depth","Value":depth},
                    data_type="FLOAT", domain="POINT")
    graph.L.new(store.outputs[0],out)
    return graph.ng


def _plant(ob):
    from . import maker_scatter as ms
    from ..core import plant_sets
    key = ob.data.get(ms.SHAPE_KEY)
    if not key:
        return
    pid = key.removeprefix("green:").split(":")[0]
    species = plant_sets.plants().get(pid)
    deciduous = (species.cycle == "deciduous" or species.bare) if species else pid in ("broadleaf","bush")
    leaves, petals = [], []
    ob[OWN] = 1.
    for i, mat in enumerate(ob.data.materials):
        if not mat:
            continue
        name = mat.name.removeprefix("FR plant ").split()[0]
        what = ms._colours(name)[0]
        if name.startswith(("flower_", "petal_")):
            petals.append(i)
        elif what in ("leaf", "silver", "needle") and deciduous:
            leaves.append(i)
            wrap(mat,"leaf")
        elif what == "grass":
            wrap(mat, "reed" if "reed" in name else "grass")
        else:
            wrap(mat, "branch")
    if leaves or petals:
        ob.modifiers.new(BUDS,"NODES").node_group = _buds(leaves, petals)


def _sources(scene):
    from . import maker_scatter as ms, maker_world_parts as parts
    for ob in ms.layer_objects(scene).values():
        for mod in ob.modifiers:
            if mod.type != "NODES" or mod.node_group is None or ms.get_input(mod,"Whole collection"):
                continue
            for key in ("Detailed","Light","View","Far shapes","Clumps"):
                col = ms.get_input(mod,key)
                if col:
                    yield mod,key,col
    details = parts.collection(scene)
    if details:
        for ob in details.objects:
            if ob.get(parts.KEY) == "Seasonal plants":
                mod = ob.modifiers.get("Plants")
                if mod:
                    yield mod,"Shapes",ms.get_input(mod,"Shapes")


def _plants(scene):
    """Keep the original mesh shared. A layer painted later or another scene
    may use the same species without inheriting these modifiers.
    """
    from . import maker_scatter as ms, maker_things, maker_water
    copies = {}
    for mod,key,col in list(_sources(scene)):
        if col not in copies:
            if key == "Shapes":
                local = col
            else:
                root = ms._sources_root(scene)
                local = next((c for c in root.children if ms.SEASON_EMPTY in c and not c.objects), None)
                if local is None:
                    local = bpy.data.collections.new(NAME+key)
                    root.children.link(local)
                else:
                    del local[ms.SEASON_EMPTY]
                local[OWN] = 1.
                if ms.MIX_TAG in col:
                    local[ms.MIX_TAG] = col[ms.MIX_TAG]
                for shape in col.objects:
                    local.objects.link(shape.copy())
            for shape in local.objects:
                _plant(shape)
            copies[col] = local
        if key != "Shapes":
            ms.set_input(mod,key,copies[col])
    ms._drop_unused()
    for ob in maker_things.objects(scene):
        _plant(ob)
    for ob in maker_water.objects(scene).values():
        if not ob.hide_render:
            dress(ob, "water")
            ob.modifiers.new(LEVEL,"NODES").node_group = _level()


def _grow(scene,y):
    from . import maker_scatter as ms, maker_things, maker_water
    obs = set(maker_things.objects(scene))
    for col in {c for mod,key,c in _sources(scene) if c}:
        obs.update(col.objects)
    for ob in obs:
        mod = ob.modifiers.get(BUDS)
        if mod:
            # Keep each variety a few days ahead of or behind the others.
            variant = int(ob.data[ms.SHAPE_KEY].split(":")[2])
            share = y.leaves + (variant%4-1.5)*.51*y.leaves*(1-y.leaves)
            ms.set_input(mod,"Leaves",share)
            ms.set_input(mod,"Flowers",y.flowers)
    for ob in maker_water.objects(scene).values():
        mod = ob.modifiers.get(LEVEL)
        if mod:
            ms.set_input(mod,"Rise",y.water)
