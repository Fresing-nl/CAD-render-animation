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
    store_array(scene, CROWN, [y.leaves, y.spring, y.autumn])
    store_array(scene, CLIMATE, [y.snow, y.aspect, y.dry])
    store_array(scene, GRAIN, y.field)
    store_array(coll, "fr_season_date", date)
    scene.update_tag()


def install(scene, pl):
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
            if ob.type == "MESH" and not ob.get(maker_world_parts.KEY, "").endswith("water"):
                dress(ob, "roof")
    changed(scene)


def dress(ob, role):
    ob[OWN] = 1.
    for slot in ob.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree or mat.library:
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
        self.east, self.south, _ = self.xyz(self.position)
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
        litter = self.mul(litter, self.ramp(self.noise(19.), .36, .61))
        grass = self.tint(litter, self.grass(), (.228,.073,.014,1))
        grain = self.attribute(GRAIN, "VIEW_LAYER").outputs["Color"]
        sine = self.math("SINE", self.add(self.mul(self.east, 34.), self.mul(self.south, 7.)))
        rows = self.mul(self.ramp(self.new("ShaderNodeCameraData").outputs["View Distance"], 80., 16.), sine)
        crop = self.vec("SCALE", grain, scale=self.add(1., self.mul(rows,.23)))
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
            u = self.xyz(self.new("ShaderNodeUVMap").outputs[0])[0]
            half = self.attribute("fr_road_half", "OBJECT").outputs["Fac"]
            inward = self.math("SUBTRACT", half, self.math("ABSOLUTE", u))
            bank = self.add(inward, self.mul(drift,.9))
            snow = self.mul(snow, self.ramp(bank,1.22,.65))
            colour = self.tint(self.ramp(bank,.36,.95), colour, (.19,.16,.13,1))
        elif role == "kerb":
            colour = self.tint(self.grit, (.17,.14,.11,1), colour)
        elif role in ("wood", "evergreen", "branch"):
            snow = self.mul(snow, .55)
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
    elif role == "wood":
        autumn = b.tint(b.patch, (.088,.031,.009,1), (.32,.142,.017,1))
        shader = b.shade(shader, autumn, b.mul(.69,b.autumn))
    shader = b.cover(shader, role, 1.)
    final = b.new("ShaderNodeMixShader")
    for socket, v in zip(final.inputs, (gate, gi[0], shader)):
        b.put(socket, v)
    b.put(b.new("NodeGroupOutput").inputs[0], final.outputs[0])
    return ng
