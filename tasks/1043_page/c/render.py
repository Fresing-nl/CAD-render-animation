"""Invented routes. Run from either checkout with the Blender project venv.

python render.py OUTPUT [picture names ...]. For the baseline use the same
script and the 'approach' and 'inside' cameras in the 1035z checkout.
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path.cwd()))
from fresing_render.blender import maker_world_parts as maker, world
from fresing_render.core import place_details as places, tunnel_ways as T, view_colours

# Section, length, sky, eye, target, lens.
VIEWS = {
    "approach": ("standard", 620, "morning", (-17,-2.7,1.63),(0,0,3.8),25),
    "wayout": ("standard",620,"noon",(11,-.4,1.6),(12.4,4.4,1.46),44),
    "inside": ("standard",620,"noon",(15,-1.62,1.6),(33,0,2.4),23),
    "escape": ("de-motorway",1200,"noon",(396,-5.7,1.63),(400,0,1.56),28),
    "station": ("fr-auto",620,"noon",(121,-2.3,1.63),(124,-4.3,1.32),26),
    "service": ("jp-express",620,"noon",(196,-2.15,1.65),(201,-5.2,1.52),25),
    "signal": ("us-interstate",1200,"grey",(-21,-2.7,1.63),(0,0,4.35),28),
    "cycle": ("nl-cycle",35,"grey",(-5,-1.4,1.6),(7,.5,1.52),23),
    "tram": ("nl-tram",85,"noon",(-9,-1.8,1.65),(8,0,2.3),25),
    "rail": ("rail-double",1150,"morning",(-22,-3,1.62),(0,0,5.3),25),
    "train": ("metro",1110,"noon",(24,2.45,1.78),(39,0,2.35),24),
    "brick": ("gb-brick",80,"morning",(-18,2.65,1.64),(0,0,4.2),27),
    "rock": ("no-55",160,"noon",(-14,-.5,1.68),(0,0,4),23),
    "mexico": ("mexico",80,"noon",(-20,1.65,1.67),(0,0,4.7),25),
    "gallery": ("alpine",60,"morning",(-16,-1.8,1.6),(-2,1.2,2.3),23),
    "duct": ("nl-immersed",1600,"grey",(781,1.55,1.62),(800,-1.,2.3),25),
    "plant": ("nl-immersed",1600,"grey",(789,-10,11.1),(800,0,11.8),32),
    "thirty": ("us-interstate",1200,"noon",(-23,-17,13),(0,0,3.5),33),
    "above": ("de-motorway",1200,"noon",(-15,-23,54),(1,0,2),39),
}


def draw(name, folder):
    profile, length, sky, eye, target, lens = VIEWS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 880, 528, 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 89
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    tree.nodes.clear()
    light = world._env_branch(tree, "OVERCAST" if sky=="grey" else "SKY", "", -62, 1,
                              20 if sky=="morning" else 60, 0, scene)
    tree.links.new(light, tree.nodes.new("ShaderNodeOutputWorld").inputs["Surface"])
    scene.view_settings.view_transform, scene.view_settings.look = view_colours.view(True)
    scene.view_settings.exposure = 0 if sky=="grey" else view_colours.GLARE

    def add(label, data):
        ob = bpy.data.objects.new(label, data)
        scene.collection.objects.link(ob)
        return ob

    path = profile == "nl-cycle"
    height = 3.8 if path else 10.7 if profile == "rail-double" else 9.5
    if profile in ("nl-tram","alpine","nl-immersed"):
        height = 6.7 if profile != "nl-immersed" else 9.5

    def ground(x,y):
        if path:
            return np.full_like(x,height,dtype=float)
        t = np.clip(1+np.minimum(x,length-x)/5.65,0,1)
        return t*t*(3-2*t)*(height+.48*np.sin(y*.19)*np.cos(x*.17)+.18*np.sin(y*.36))

    tags = {"tunnel":"yes","tunnel:section":profile}
    if profile=="standard":
        tags["tunnel:portal"]="bell"
    detail = "normal" if name in ("above", "plant", "thirty") else "near"
    out = T.build("invented", [(0,0,0),(length,0,0)], tags, ground, detail=detail, seed=17)
    assert not out.reason, out.reason
    for part in out.parts:
        faces = np.split(part.loops, np.cumsum(part.counts)[:-1])
        mesh = (places.tunnel_mesh(part,faces) if hasattr(places,"tunnel_mesh")
                else places.Mesh(part.name,"tunnel",part.co,faces,part.material))
        add(part.name,maker._mesh(mesh,None))
    for i, pos in enumerate(out.lights):
        if hasattr(places, "tunnel_mesh"):
            from fresing_render.blender import tunnel_materials
            lamp = tunnel_materials.lamp(out.watts[i])
        else:
            lamp = bpy.data.lights.new("Tunnel lamp","POINT")
            lamp.energy = 65
        add("Lamp",lamp).location = pos

    def mesh(label, v, f, mat):
        me = bpy.data.meshes.new(label)
        me.from_pydata(v.tolist(), [], f)
        me.materials.append(maker.material(mat,"tunnel"))
        return add(label,me)

    # Fine rolled verge. Cut the actual triangles, including the retaining toes.
    xs = np.unique(np.r_[np.arange(-130,-9,3), np.arange(-9,1,.25),
                         np.linspace(0,length,math.ceil(length/4)+1),length+np.arange(.25,10,.25),
                         length+np.arange(10,131,3)])
    ys = np.unique(np.r_[np.arange(-100,101,4),np.arange(-25,25,.5)])
    x,y = np.meshgrid(xs,ys)
    v = np.column_stack((x.ravel(),y.ravel(),ground(x,y).ravel()))
    a = np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    b = a+x.shape[1]
    tri = v[np.vstack((np.column_stack((a,a+1,b)),np.column_stack((b,a+1,b+1))))]
    tri = T.cut_ground(tri,out.cuts)
    mesh("Hill",tri.reshape(-1,3),np.arange(tri.size//3).reshape(-1,3).tolist(),"grass")
    if not path:
        for i, cut in enumerate(out.cuts):
            end = out.ends[i]
            across = np.array(end.line)
            centre = across.mean(0)
            vec = np.r_[end.direction,0.]
            side = (across[1]-across[0])/end.width
            begin = np.linalg.norm(centre[:2]-cut[2:4].mean(0))
            def ribbon(y,w,z,mat):
                a = centre + vec*begin + np.outer([y-w/2,y+w/2],side)
                mesh(mat,np.vstack([a,a+vec*156])+[0,0,z],[[0,1,3,2]],mat)
            ribbon(0,np.linalg.norm(cut[3]-cut[2]),.003,end.surface)
            if profile in ("rail-double", "nl-tram"):
                # Continue the same two track beds to the edge of this invented place.
                from fresing_render.core import tunnel_fittings, tunnel_kinds
                c = tunnel_kinds.choose(tags,"",None)
                apron = T.Tunnel("continuation")
                section = T._Draw(apron, T._Line([(0,0,0),(length,0,0)]), c, "near", {}, 17)
                distances = (begin+np.arange(0,157,1.))*vec[0]+centre[0]
                tunnel_fittings.tracks(section, distances, np.zeros_like(distances))
                section.publish()
                for part in apron.parts:
                    faces = np.split(part.loops, np.cumsum(part.counts)[:-1])
                    add(part.name,maker._mesh(places.tunnel_mesh(part,faces),None))
            if profile not in ("rail-double","metro"):
                for k in (-1,1):
                    ribbon(k*(end.width/2-.12),.12,.007,"white")
    # The road leaves the cut towards low hills.
    for sign in (-1,1):
        rows = []
        y = np.arange(-210,211,4)
        for t in (0., .5, 1.):
            x = sign*(82+60*t)+(length if sign>0 else 0)
            z = (13+4*np.cos(y*.18)+6*np.sin(y*.071))*t**2*np.clip((abs(y)-9)/32,0,1)
            rows.extend(np.column_stack((np.full_like(y,x), y,z-.04)))
        n = len(y)
        mesh("Ridge",np.array(rows),[(i,i+1,i+n+1,i+n) for i in range(2*n) if i%n!=n-1],"grass")
    cam = scene.camera = add("Eye",bpy.data.cameras.new("Eye"))
    cam.location = eye
    cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 5000
    scene.render.filepath = str(folder/(name+".jpg"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for key in sys.argv[2:] or VIEWS:
        draw(key,Path(sys.argv[1]).resolve())
