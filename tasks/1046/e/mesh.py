"""Render just the rebuilt workshop meshes with plain swatches, using the project's bpy Python in a fresh process."""
from trial import HERE, map_cards, score

if __name__ == "__main__":
    map_cards()  # set up paths for the example place
    ws = score()
    import bpy
    from mathutils import Vector
    from fresing_render.core import workshop, world_looks

    sc = bpy.data.scenes.new("Harbour Lane")
    sc.render.engine = "CYCLES"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 3
    sc.cycles.samples = 3
    sc.cycles.max_bounces = 2
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 2000
    sc.render.resolution_y = 420
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(HERE / "built.jpg")
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.color = (.63, .76, .86)

    def put(data):
        ob = bpy.data.objects.new(data.name, data)
        sc.collection.objects.link(ob)
        return ob

    def aim(ob, direction):
        ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()

    sc.camera = put(bpy.data.cameras.new("Front"))
    sc.camera.data.type = "ORTHO"
    sc.camera.data.ortho_scale = 114
    sc.camera.location = (15, -87, 28)
    aim(sc.camera, (-15, 100, -22))
    sun = put(bpy.data.lights.new("Morning", "SUN"))
    sun.data.energy = 2.6
    sun.data.angle = .07
    aim(sun, (.6, .65, -.8))
    colours = {"glass": "#335062", "leaf": "#223343", "frame": "#eeeade", "trim": "#e0dcd2",
               "roof": "#454749", "ground": "#b2b4ad"}
    palette = {}

    def swatch(kind, material):
        value = colours.get(kind, "#dcdcd5")
        if material:
            look = world_looks.from_workshop("roof_look" if kind.startswith("roof") else "walls", material)
            value = world_looks.COLOURS.get(look.partition(" ")[2], value)
        if value not in palette:
            mat = bpy.data.materials.new(value)
            mat.diffuse_color = [*(pow(int(value[i:i+2],16)/255, 2.2) for i in (1,3,5)), 1.]
            mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = mat.diffuse_color
            palette[value] = mat
        return palette[value]

    parts = workshop.parts(ws, "simple")
    print("Materials", sorted({(k,m) for p in parts.values() for k,m in zip(p.K, p.M)}))
    ground = workshop.Part("Ground")
    ground.flat([(-250,-250), (250,-250), (250,250), (-250,250)], -.02, "ground")
    for p in [ground, *parts.values()]:
        mesh = bpy.data.meshes.new(p.name)
        faces, start = [], 0
        for n in p.N:
            faces.append(tuple(range(start, start+n)))
            start += n
        mesh.from_pydata(p.V, [], faces)
        for face, kind, material in zip(mesh.polygons, p.K, p.M, strict=True):
            mat = swatch(kind, material)
            if mat.name not in mesh.materials:
                mesh.materials.append(mat)
            face.material_index = mesh.materials.find(mat.name)
        put(mesh)
    print(len(parts), "parts", sum(len(p.N) for p in parts.values()), "faces")
    bpy.ops.render.render(scene=sc.name, write_still=True)
