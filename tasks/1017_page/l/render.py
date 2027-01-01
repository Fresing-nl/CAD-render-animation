"""Rebuild the owner sheets with bpy 5.2 and Pillow, from the repository root.
Pass a swatch id without cab_ to rebuild just that sheet.
"""
from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from fresing_render.blender.lamps import _N
from fresing_render.core.vehicles import cab_room, kit, looks, modular, paint, spec
from fresing_render.core.vehicles.looks import cab_materials as cab, cab_surface


def aim(obj, point, target):
    obj.location = point
    obj.rotation_euler = (Vector(target) - Vector(point)).to_track_quat("-Z", "Y").to_euler()


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 3
    s.render.use_persistent_data = True
    s.cycles.max_bounces = 3
    s.cycles.denoising_prefilter = "FAST"
    s.cycles.use_denoising = True
    s.cycles.use_light_tree = False
    s.render.resolution_percentage = 100
    s.render.threads_mode, s.render.threads = "FIXED", 4
    s.render.image_settings.file_format = "PNG"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("Sky")
    s.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    s.camera.data.clip_start = .005
    s.collection.objects.link(s.camera)
    for i, (at, size) in enumerate([((.5, 1.15, 1.5), 1.), ((.8, -.71, 1.05), .48), ((-.47, .31, 1.52), .68)]):
        area = bpy.data.lights.new(str(i), "AREA")
        area.size = size
        lamp = bpy.data.objects.new("Light", area)
        s.collection.objects.link(lamp)
        aim(lamp, at, (0, .1, .6))
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.002))
    bpy.context.object.data.materials.append(stock("rail_wall"))
    return s


def light(scene, night):
    scene.world.color = (.035, .053, .091) if night else (.52, .61, .75)
    for i, (power, colour) in enumerate(
        [(7, (.37, .53, 1.)), (48, (1., .48, .19)), (13, (1., .7, .45))] if night else
        [(66, (1., .95, .88)), (30, (.82, .91, 1.)), (55, (1., .94, .85))]
    ):
        lamp = bpy.data.lights[str(i)]
        lamp.energy, lamp.color = power, colour
    scene.view_settings.exposure = -.40 if night else -1.05


def stock(key):
    if key not in bpy.data.materials:
        mat = bpy.data.materials.new(key)
        c, r, metal, *_ = looks.PLAIN.get(key, ((.025, .026, .027), .62, 0))
        bs = mat.node_tree.nodes.get("Principled BSDF")
        for name, value in (("Base Color", (*c, 1)), ("Roughness", r), ("Metallic", metal)):
            bs.inputs[name].default_value = value
    return bpy.data.materials[key]


def finish(mat, choice, role=0, wear=None):
    tree = mat.node_tree
    tree.nodes.clear()
    b = _N(tree)
    sliders = paint.numbers({**spec.new("truck", design="truck_long_round", seed=3), "paint": {}, **(wear or {"dirt": 0.})})
    angle = b.new("ShaderNodeValue")
    angle.name = "Pixel angle"
    width = b.m("MULTIPLY", angle.outputs[0], b.new("ShaderNodeCameraData").outputs["View Distance"])
    socket = cab_surface.shader(b, choice, role=role, footprint=width, sliders=[sliders[k] for k in ("r", "e1", "e2")])
    b.put(b.new("ShaderNodeOutputMaterial").inputs[0], socket)
    return mat


def mesh(part, material):
    data = bpy.data.meshes.new(part.name)
    v = part.V
    data.from_pydata(v.tolist(), [], part.T.tolist())
    data.polygons.foreach_set("use_smooth", np.ones(len(part.T), bool))
    data.normals_split_custom_set_from_vertices(part.N.tolist())
    # Hip and shoulder patches, or the two hands on the wheel.
    cuts = cab_surface.cuts(part, (1, 0, 2) if part.name.startswith("CUSHION") else (1, 2, 0))
    if part.node == "steer":
        patch = (0, 0, .74), (np.inf, np.inf, .125)
    elif part.name.startswith("CUSHION"):
        patch = (.13, 0, 0), (.17, .23, np.inf)
    else:
        patch = (0, .14, .68), (np.inf, .18, .18)
    touch = cab_surface.touch(v, patch)
    data.attributes.new("rest", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", cuts.astype('f').ravel())
    data.attributes.new("cab_touch", "FLOAT", "POINT").data.foreach_set("value", touch.astype('f'))
    data.materials.append(material)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(part.name, data))


def seat():
    room = cab_room.room("long_round", "high")
    place = cab_room.places(room)["in_driver_seat"]
    m, why = cab_room.choose(place, "plain_seat")
    assert m, why
    return m.make(cab_room.values_at(m, place, room, {}).at("full", True)).parts


def covered(p):
    return p.name.startswith(("BACK ", "CUSHION ", "HEAD ")) and p.mat == "seat_graphite"


def shot(s, at, target, lens, size):
    aim(s.camera, at, target)
    s.camera.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = size
    for m in bpy.data.materials:
        if m.node_tree and (angle := m.node_tree.nodes.get("Pixel angle")):
            angle.outputs[0].default_value = s.camera.data.sensor_width * 1000 / (lens * max(size))
    with tempfile.TemporaryDirectory() as folder:
        s.render.filepath = str(Path(folder) / "shot.png")
        bpy.ops.render.render(write_still=True)
        with Image.open(s.render.filepath) as img:
            return img.convert("RGB")


def save(image, name):
    for q in (95, 92, 88, 82, 76):
        path = HERE / (name + ".jpg")
        image.save(path, quality=q, optimize=True)
        if path.stat().st_size < 300000:
            return
    raise ValueError(name)


def samples(keys):
    s = studio()
    mat = bpy.data.materials.new("Sample")
    for p in seat():
        mesh(p, mat if covered(p) else stock(p.mat))
    mesh(kit.rbox("PANEL", "black", (.058, .304, .77), (-.072, .440, .605), .028, 6), mat)
    mesh(kit.rbox("PLINTH", "black", (.12, .236, .23), (-.081, .440, .115), .012, 3), stock("dark"))
    for k in keys:
        s.cycles.samples = 3 if k in ("cab_clear", "cab_polished", "cab_carbon") else 2
        s.cycles.max_bounces = 6 if k == "cab_clear" else 2
        finish(mat, cab.Choice(k))
        sheet = Image.new("RGB", (988, 872), "#ffffff")
        for i in range(2):
            light(s, i)
            d = Vector((1, .12, .23)).normalized()
            far, near = Vector((0, .136, .575)), Vector((-.04, .264, .695))
            sheet.paste(shot(s, far + d, far, 22, (452, 432)), (0, 440*i))
            sheet.paste(shot(s, near + d * .3, near, 50, (528, 432)), (460, 440*i))
        save(sheet, k[4:])
        print("Saved", k, flush=True)


# Name, insert, trim, wheel inlay, sewing, three colour overrides, pitch in mm.
SETS = [
    ("Slate", "twill", "pebble", "brushed", "seam", ("#516376", "#233342", "#BCC7CD"), 5),
    ("Oat", "herringbone", "smooth", "ash", "double", ("#C0AD91", "#574237", "#F8E3B0"), 5),
    ("Cedar", "grained", "smooth", "walnut_lacquered", "diamonds", ("#85472E", "#48251F", "#EFC493"), 6),
    ("Claret", "smooth", "vinyl", "cherry_lacquered", "pipes", ("#762635", "#341520", "#ECA387"), 5),
    ("Linen", "suede", "grained", "maple", "buttons", ("#D6BD98", "#876B4F", "#F4D6AB"), 5),
    ("Midnight", "velour", "smooth", "piano", "piping", ("#465C8C", "#121B31", "#F5E9CE"), 4),
    ("Smoke", "perforated", "microfibre", "carbon", "double", ("#404349", "#121419", "#D64138"), 4),
    ("Forest", "embossed", "grained", "oak", "diamonds", ("#29413A", "#172620", "#B79866"), 6),
    ("Saddle", "old", "grained", "ebony_lacquered", "pipes", ("#935431", "#391A11", "#DDA56D"), 6),
    ("Brick", "check", "vinyl", "painted", "seam", ("#743331", "#312B2D", "#E8CEC1"), 5),
]


def insert(u, v):
    from fresing_render.core.vehicles.cab_inside._upholstery import waist
    t = v / .52
    y = (u - .149) * waist((v + .05)/.61)
    z = .376 + v
    x = -.019 - (z - .32)*.05 + .021*np.sin(2*np.pi*(v + .058)/.61)*(1 - (y/.17)**2)
    return np.stack((x, y, z), -1)


def wheel(grip, inlay):
    # A display stand holds a rim and a horn pad alongside each seat.
    at = (.06, .57, .74)
    def ring(a, r, offset=0):
        return np.stack((0*a + offset, r*np.cos(a), r*np.sin(a)), -1)
    def add(part, mat):
        mesh(part.moved(t=at, node="steer"), mat)
    angles = np.linspace(0, 2*np.pi, 96, endpoint=False)
    add(kit.tube("RIM", "dark", ring(angles, .218), .018, 14, closed=True), grip)
    for start in (.64, np.pi + .64):
        arc = np.linspace(start, start + np.pi - 1.28, 42)
        add(kit.tube("TRIM", "dark", ring(arc, .218), .01865, 16), inlay)
        for end in (arc[0], arc[-1]):
            add(kit.tube("BAND", "steel", ring(np.array([end-.012, end+.012]), .218), .0195, 16), stock("steel"))
    for a in (0, np.pi, -np.pi/2):
        rot = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
        for x, y, size, r, mat in ((-.008, .132, (.029, .167, .055), .012, stock("dark")),
                                   (.007, .138, (.008, .104, .029), .003, inlay)):
            add(kit.rbox("SPOKE", "dark", size, (x, y, 0), r, 3).moved(rot), mat)
    add(kit.rbox("HUB", "dark", (.08, .214, .146), (.007, 0, -.01), .036, 5), grip)
    add(kit.tube("CENTRE", "steel", ring(angles, .028, .047), .002, 8, closed=True), stock("steel"))
    mesh(kit.rbox("STAND", "dark", (.055, .077, .74), (0, .57, .37), .01, 2), stock("dark"))
    mesh(kit.rbox("FOOT", "dark", (.27, .285, .035), (0, .57, .018), .015, 3), stock("dark"))


def pair(i, wear=None, suffix=""):
    from fresing_render.core.vehicles.cab_inside import _sewn
    s = studio()
    title, key, trim, metal, pattern, colours, pitch = SETS[i]
    choice = cab.Choice("cab_" + key, pattern, colours, pitch)
    def make(label, ch, role=0):
        return finish(bpy.data.materials.new(label), ch, role, wear)
    mats = [make(str(j), choice, j) for j in range(3)]
    edge = make("Trim", cab.Choice("cab_" + trim, colours=(colours[1],)))
    accent = make("Wheel", cab.Choice("cab_" + metal))
    parts = seat()
    for part in parts:
        if covered(part):
            mat = mats[0] if "CENTRE" in part.name or "INSERT" in part.name else edge
        elif part.name.endswith("WELT"):
            mat = mats[1]
        else:
            mat = stock(part.mat)
        mesh(part, mat)
    pad = _sewn.panel("BACK INLAY", choice, (.298, .52), insert, node="back", depth=.028, repeat=(.10, .13),
                      remaining=modular.FULL_MOST["inside"] - kit.triangles(parts))
    print(title, "triangles", kit.triangles(parts + pad), flush=True)
    for part in pad:
        mesh(part, mats[_sewn.role(part)])
    wheel(edge, accent)
    light(s, False)
    if pattern == "buttons":
        bpy.data.lights["0"].size = .48
        bpy.data.lights["0"].energy = 90
        bpy.data.lights["1"].energy = 7
        s.world.color = (.18, .24, .33)
    sheet = Image.new("RGB", (1448, 756), "white")
    sheet.paste(shot(s, (1.38, .53, .91), (0, .252, .52), 30, (830, 756)))
    sheet.paste(shot(s, (.25, .156, .77), (-.03, .014, .655), 49, (610, 756)), (838, 0))
    save(sheet, title.lower() + suffix)


if __name__ == "__main__":
    if "--pairs" in sys.argv:
        for i in [int(a) for a in sys.argv[2:]] or range(len(SETS)):
            pair(i)
    elif "--wear" in sys.argv:
        pair(2, {"dirt": 0., "paint": {"wear": "faded", "wear_cab": 1.}}, "-worn")
        pair(2, {"dirt": .88, "paint": {"wear": "muddy", "wear_cab": 1.}}, "-dirty")
    else:
        samples(["cab_" + arg for arg in sys.argv[1:]] or list(cab.BOOK))
