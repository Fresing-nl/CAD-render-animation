"""1017o. The assembled Full trucks in Cycles. Pass the wanted family names, or none for all."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parent / "c1")]
from pictures import material, cab_sheet, _new_mesh
from fresing_render.core.vehicles import parts, spec, truck_frame


def shoot(name, ps, target, distance, direction, lens, age=0, clay=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material.cache_clear()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 2
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 736, 460, 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    scene.render.filepath = str(HERE / (name+".jpg"))
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (.39, .46, .54)
    ps = [q for q in ps if q.V[:, 0].max() > (-.72 if name.startswith("bonnet") else .34) and q.V[:, 2].min() < 3.5]
    starts = np.cumsum([0]+[len(q.V) for q in ps])
    mesh = _new_mesh(name, np.concatenate([q.V for q in ps]), np.concatenate([q.N for q in ps]),
                     np.concatenate([q.T+k for q, k in zip(ps, starts)]))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.materials.clear()
    keys = list(dict.fromkeys(q.mat for q in ps))
    for k in keys:
        m = material("grey clay" if clay else k, "comfort", False)
        if age and not clay:
            nodes = m.node_tree.nodes
            shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
            texture = nodes.new("ShaderNodeTexNoise")
            texture.inputs["Scale"].default_value = 120
            texture.inputs["Detail"].default_value = 5
            ramp = nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = .41
            ramp.color_ramp.elements[0].color = shader.inputs["Base Color"].default_value
            ramp.color_ramp.elements[1].position = .86
            dust = np.array([.146, .092, .054, 1])
            ramp.color_ramp.elements[1].color = np.array(ramp.color_ramp.elements[0].color)*(1-age)+dust*age
            # Hold back the dirt beneath the raised lid.
            world = nodes.new("ShaderNodeNewGeometry")
            split = nodes.new("ShaderNodeSeparateXYZ")
            limit = nodes.new("ShaderNodeMapRange")
            limit.inputs[1].default_value = .7
            limit.inputs[2].default_value = 1.94
            limit.inputs[3].default_value = 1.10
            limit.inputs[4].default_value = .74
            scale = nodes.new("ShaderNodeMath")
            scale.operation = "MULTIPLY"
            link = m.node_tree.links.new
            link(world.outputs["Position"], split.inputs[0])
            link(split.outputs["Z"], limit.inputs[0])
            link(limit.outputs[0], scale.inputs[1])
            link(texture.outputs[0], scale.inputs[0])
            link(scale.outputs[0], ramp.inputs[0])
            m.node_tree.links.new(ramp.outputs[0], shader.inputs["Base Color"])
            shader.inputs["Roughness"].default_value += age*.26
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", np.repeat([keys.index(q.mat) for q in ps], [len(q.T) for q in ps]).astype("i4"))
    scene.collection.objects.link(bpy.data.objects.new(name, mesh))
    data = bpy.data.cameras.new("Lens")
    cam = bpy.data.objects.new("Camera", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    eye = Vector(target) + Vector(direction).normalized()*distance
    cab_sheet.aim(cam, eye, target, lens)
    data.clip_start = .016
    for pos, power, size, col in [((3.1, -2, 2.1), 300, 2.1, (1., .86, .73)), ((2., 2., 1.4), 185, 1.8, (.76, .86, 1.)),
                               ((-.4, 1.6, 4.), 390, 2.0, (1., .94, .85)), ((3., .1, .88), 40, 1.3, (1., 1., 1.))]:
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.energy, lamp.color, lamp.size = power, col, size
        ob = bpy.data.objects.new("Light", lamp)
        scene.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.render.render(write_still=True)


def truck(kind):
    sp = spec.new("truck", design="truck_"+kind, seed=3, quality="full")
    if kind == "long_round":
        sp = spec.change(sp, cab="high")
    model = truck_frame.make(spec.change(sp, cab_set="show"), "full", True)
    return model.parts, model.doors


def transmission(ps, doors):
    # Hide the cowl and screen for a view of the through-shafts.
    first = next(i for i, p in enumerate(ps) if p.name == "WIPER CHANNEL")
    end = next(i for i, p in enumerate(ps[first:], first) if p.name == "WASHER TEE")
    drive = [p for p in ps if p.node.endswith("_spindle_arm")]
    drive += [p for p in ps[first:end] if p.name not in ("MOTOR CABLE", "P CLIP", "SWAGE")]
    for name, f in (("park", 0.), ("sweep", 1.)):
        moved = parts.opened(drive, doors, {"behind_hatch.crank": f})
        target = (1.29, .395, 2.552) if f else (1.29, .045, 2.255)
        shoot(name, moved, target, 2.5, (1, -.24, .12), 54 if f else 42)


def series(kind, ps, doors):
    if kind == "long_round":
        transmission(ps, doors)
    if kind == "old_bonnet":
        opened = parts.opened(ps, doors, {"hatch":1.})
        for side, sign in (("right", -1), ("left", 1)):
            shoot("bonnet-"+side, opened, (.26, 0, 1.44), 2.85, (.4, sign, .66), 40)
        return
    target = {"long_round":(1.43, 0, 1.51), "site":(1.26, 0, 1.49), "electric":(1.25, 0, 1.43)}[kind]
    cap = next(q.V.mean(0) for q in ps if q.name=="WASHER FILL CAP")
    for pos, angle in (("open", 1.), ("half", .5), ("shut", 0.)):
        moved = parts.opened(ps, doors, {"hatch":angle})
        shoot(kind+"-"+pos+"-3", moved, target, 3, (1, .11, -.08), 34)
        for tag, d in (("1", 1.), ("05", .5)):
            close = cap+(.04, -np.sign(cap[1])*.098, .055)
            if pos == "shut":
                close[0] += .14
            direction = (1, -np.sign(cap[1])*.18, -.21)
            if pos == "half":
                direction = (1, np.sign(cap[1])*.32, -.88)
                close[2] -= .024
            shoot(kind+"-"+pos+"-"+tag, moved, close, d, direction, 29)
        if pos=="open" and kind=="long_round":
            detail = parts.opened(ps, doors, {"hatch":1., "behind_hatch.fuses":1., "behind_hatch.washer_lid":1.})
            for name, part in (("fuses", "FUSE BOARD"), ("neck", "WASHER NECK")):
                centre = next(q.V.mean(0) for q in ps if q.name == part)
                shoot(name, detail, centre, .50, (1, -.28, -.33), 46)
            for key, age in (("new", 0.), ("used", .35), ("old", .86)):
                shoot(key, moved, target, 2.05, (1, -.12, -.11), 33, age)
            shoot("clay", moved, target, 2.2, (1, .12, -.11), 33, clay=True)


if __name__ == "__main__":
    for kind in (sys.argv[1:] or ("long_round", "site", "electric", "old_bonnet")):
        series(kind, *truck(kind))
