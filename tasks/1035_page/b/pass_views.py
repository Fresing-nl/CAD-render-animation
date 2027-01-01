"""Reproduce the invented 1035b pictures from the repository root.
python3 tasks/1035_page/b/pass_views.py /path/to/python-with-bpy [view ...]
The first interpreter needs NumPy and SciPy. The second uses Blender 5.2.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

# Country, detail, camera location on the pass, look ahead, height, side
VIEWS = {
    "italy": ("IT", "near", 102, 27, 1.65, -1.6),
    "france": ("FR", "near", 184, 33, 1.65, -1.5),
    "norway": ("NO", "near", 292, 29, 1.65, -1.4),
    "japan": ("JP", "near", 60, 33, 1.65, -1.5),
    "farm": ("GB", "near", 63, 24, 1.65, -.7),
    "bend": ("IT", "normal", 152, 0, 30, -42),
    "shed": ("JP", "normal", 113, 0, 30, -48),
    "above": ("IT", "far", 0, 0, 0, 0),
    "grey": ("FR", "near", 109, 38, 3.4, -2.),
}


def terrain(x, y):
    broad = np.clip((np.abs(x)-152)/120, 0, 1)
    ridge = np.maximum(y-628, 0)*.62+np.maximum(abs(x)-190, 0)*.26
    return (.32*y+2.3*np.sin(x*.043)*np.sin(y*.066)+.24*np.sin(y*.28+x*.045)
            +ridge*(.70+.14*np.sin(x*.006+y*.005)+.065*np.sin(x*.011-y*.008))
            +broad*(9*np.sin(x*.028+y*.017)+4*np.cos(y*.055)+2*np.sin(.048*x+.042*y)))


def ground(p):
    from scipy.spatial import Delaunay, cKDTree
    # Stitch the triangulated hillside to the exact two outside toes.
    x, y = np.meshgrid(np.arange(-195,196,1.7), np.arange(-35,638,1.7))
    xx, yy = np.meshgrid(np.arange(-1000,1000,10), np.arange(-720,1480,10))
    outside = (abs(xx)>196) | (yy < -36) | (yy > 638)
    xy = np.column_stack((np.r_[x.ravel(), xx[outside]], np.r_[y.ravel(), yy[outside]]))
    tree = cKDTree(p.xy)
    toes = [p.sides[k].toe for k in (-1, 1)]
    dist = np.array([np.linalg.norm(t[:,:2]-p.xy,axis=1) for t in toes])
    def keep(xy, margin):
        d, i = tree.query(xy)
        left = np.sum(p.normal[i]*(xy-p.xy[i]), axis=1)>0
        return (d >= dist[left.astype(int),i]+margin) | ((i==0) | (i==len(p.s)-1))
    xy = xy[keep(xy, .85)]
    xyz = np.vstack([np.column_stack((xy, terrain(*xy.T))), *toes])
    faces = Delaunay(xyz[:,:2]).simplices
    return xyz, faces[keep(xyz[faces,:2].mean(1), -.04)]


def scene(view, path):
    from fresing_render.core import road_mountain, road_edges
    country, detail, at, ahead, height, side = VIEWS[view]
    settings = dict(id="ridge", kind="main", a=(0,0), b=(0,600), span=240, gullies=[38,275,640])
    if country == "JP":
        settings.update(galleries=[(80,143)], wall="concrete", edge="steel")
    if country == "FR":
        settings.update(edge="wood", wall="mortared")
    if country == "NO":
        settings.update(wall="rock", edge="steel", snow=True)
    if view == "farm":
        settings = dict(id="track", kind="farm", line=[(-90,30),(-10,35),(65,50),(125,50)], edge="none")
    p = road_mountain.fit(settings, terrain, country=country, year=1940 if country=="IT" else 2005)
    def point(v, u=0., h=0.):
        i = np.searchsorted(p.s, v)
        return np.r_[p.xy[i]+u*p.normal[i], p.z[i]+h]
    if view == "above":
        eye, target, lens = (130,-365,1020), (0,280,92), 36
    elif ahead:
        eye, target, lens = point(at, side, height), point(at+ahead, 0., 1.4), 27
    else:
        eye, target, lens = point(at, side, height), point(at), 31
        target[2] += 7
        if view == "shed":
            eye[0] -= 29
    # One object per finish. All generated structures come from the core.
    parts = {}
    near = (at-100,at+155)
    for level, win in ([(detail, None)] if detail != "near" else
                       [("far",(0,near[0])), ("near",near), ("far",(near[1],p.s[-1]))]):
        if win and win[1] <= 0:
            continue
        for mesh in road_edges.pieces(p,level,window=win):
            v, f, n = parts.setdefault(mesh.material, [[],[],0])
            v.append(mesh.vertices)
            f.append(mesh.faces+n)
            parts[mesh.material][2] += len(mesh.vertices)
    data = dict(eye=eye, target=target, lens=lens)
    for mat,(v,f,_) in parts.items():
        data["v"+mat],data["f"+mat] = np.vstack(v), np.vstack(f)
    data["vhills"],data["fhills"] = ground(p)
    np.savez(path, **data)


PALETTE = {
    "asphalt":"525252", "steel":"98a2a3", "zinc":"bac4c8", "timber":"915f38",
    "stone":"605a50", "concrete":"9c998c", "cap":"aaa693", "rubber":"17191b",
    "grass":"747641", "gravel":"948a76", "dirt":"80644b", "hills":"73723e",
    "rock":"766e61", "white":"f9f4e3", "red":"e54a23", "amber":"ff9c21", "yellow":"ffd034",
    "blue":"2844a9", "shadow":"393838", "ashlar0":"948a78", "ashlar1":"887e6e", "ashlar2":"79756c",
}


def render(view, path):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 5
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1200, 760
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 85
    sc.render.filepath = str(HERE/(view+".jpg"))
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    tree = sc.world.node_tree
    sky = tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "HOSEK_WILKIE"
    sky.sun_direction = (.42,-.8,.47)
    sky.turbidity = 3.4
    tree.links.new(sky.outputs[0],tree.nodes["Background"].inputs[0])
    tree.nodes["Background"].inputs[1].default_value = 2.45
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = Vector((-.58,.65,-.62)).to_track_quat("-Z","Y").to_euler()
    sun.data.energy = 3.6
    sun.data.angle = .055
    sun.data.color = (1.,.88,.72)
    data = np.load(path)
    bpy.ops.object.camera_add(location=data["eye"])
    sc.camera = bpy.context.object
    sc.camera.rotation_euler = (Vector(data["target"])-sc.camera.location).to_track_quat("-Z","Y").to_euler()
    sc.camera.data.lens = float(data["lens"])
    sc.camera.data.clip_end = 4500
    for key in data.files:
        if not key.startswith("v"):
            continue
        name = key[1:]
        me = bpy.data.meshes.new(name)
        me.from_pydata(data[key].tolist(), [], data["f"+name].tolist())
        if name == "hills":
            me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),bool))
        obj = bpy.data.objects.new(name, me)
        sc.collection.objects.link(obj)
        ma = bpy.data.materials.new(name)
        me.materials.append(ma)
        ma.use_nodes = True
        t = ma.node_tree
        bs = t.nodes["Principled BSDF"]
        metal = name in ("steel","zinc")
        bs.inputs["Roughness"].default_value = .39 if metal else .86
        bs.inputs["Metallic"].default_value = .55 if metal else 0
        col = bytes.fromhex("b2b2b2" if view=="grey" else PALETTE.get(name,"88857c"))
        base = np.array([(x/255)**2.2 for x in col])
        bs.inputs["Base Color"].default_value = (*base,1)
        if view=="grey":
            continue
        coordinate = t.nodes.new("ShaderNodeTexCoord").outputs["Object"]
        def texture(scale):
            tex = t.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = scale
            tex.inputs["Detail"].default_value = 5.
            t.links.new(coordinate,tex.inputs["Vector"])
            return tex.outputs[0]
        ramp = t.nodes.new("ShaderNodeValToRGB")
        hills = name in ("hills","grass")
        for el,pos,colour in zip(ramp.color_ramp.elements,(.32,.68),(.72*base,1.27*base)):
            el.position = pos
            el.color = (*colour,1)
        if hills:
            ramp.color_ramp.elements[0].color = (.043,.079,.031,1.)
            ramp.color_ramp.elements[1].color = (.25,.213,.108,1.)
        t.links.new(texture((.023 if name=="hills" else .85) if hills else 3.5),ramp.inputs[0])
        colour = ramp.outputs[0]
        if name.startswith("ashlar"):
            mix = t.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = .38
            t.links.new(colour, mix.inputs[1])
            t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"],mix.inputs[2])
            colour = mix.outputs[0]
        if hills or name == "asphalt":
            mix = t.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MIX" if hills else "MULTIPLY"
            t.links.new(colour, mix.inputs[1])
            if hills:
                split = t.nodes.new("ShaderNodeSeparateXYZ")
                t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Normal"],split.inputs[0])
                rock = t.nodes.new("ShaderNodeMapRange")
                rock.inputs[1].default_value = .95
                rock.inputs[2].default_value = .69
                t.links.new(split.outputs[2],rock.inputs[0])
                t.links.new(rock.outputs[0],mix.inputs[0])
                mix.inputs[2].default_value = (.20,.195,.18,1)
            else:
                mix.inputs[0].default_value = .43
                t.links.new(texture(90.),mix.inputs[2])
            colour = mix.outputs[0]
        t.links.new(colour,bs.inputs["Base Color"])
        bump = t.nodes.new("ShaderNodeBump")
        t.links.new(texture(8 if hills else 65),bump.inputs["Height"])
        bump.inputs["Strength"].default_value = .52
        bump.inputs["Distance"].default_value = .09 if hills else .0007 if metal else .005
        t.links.new(bump.outputs[0],bs.inputs["Normal"])
    bpy.ops.render.render(write_still=True)


def cost():
    """Incremental core work beside a live 1 km² town, Linux, no renderer or UI."""
    import json
    import resource
    import time
    sys.path.insert(0, str(HERE.parents[2]/"tools"))
    import make_test_places as made
    from fresing_render.core import mapdata, real_place, road_mountain, road_edges

    data = json.dumps(made.big("town", 1000).data()).encode()
    start = time.perf_counter()
    town = real_place.make(mapdata.read(data), made.LAT, made.LON, 1000)
    base = time.perf_counter()-start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    plan = road_mountain.fit(dict(id="pass", a=(0,-300), b=(0,300), span=240, kind="main",
                                  gullies=[45,634], galleries=[(30,75)]), lambda x,y: .32*y, country="IT")
    parts = list(road_edges.pieces(plan))
    elapsed = time.perf_counter()-start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(len(town.terrain.stamps), "stamps,", len(plan.turns), "returns")
    print("seconds", base, elapsed, elapsed/base, "peak KiB", rss, peak, peak/rss)
    print("normal geometry bytes", sum(q.vertices.nbytes+q.faces.nbytes for q in parts))
    for level in ("near","normal","far"):
        print(level, 2*sum(len(q.faces) for q in road_edges.pieces(plan,level)), "triangles")


if __name__ == "__main__":
    if sys.argv[1] == "--cost":
        cost()
    elif sys.argv[1] == "--draw":
        render(*sys.argv[2:])
    else:
        with tempfile.TemporaryDirectory() as work:
            for name in sys.argv[2:] or VIEWS:
                path = str(Path(work)/"pass.npz")
                scene(name, path)
                subprocess.run([sys.argv[1], __file__, "--draw", name, path], check=True)
