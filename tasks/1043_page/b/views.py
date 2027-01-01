"""Run from either checkout with the project venv. Output directory, then view names."""
import inspect
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path.cwd()))
import fresing_render
from fresing_render.blender import maker_world_parts as draw, world
from fresing_render.core import place_details as D, plant_shapes, road_edges, road_mountain, ways_small

OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
ROADS = dict(IT=1938, AT=1955, FR=2001, JP=2004, NO=2018, CH=2012)
PATHS = ("forest","sand","gravel","track","chalk","clay","boardwalk","cobblestone","pasture","steps","kerb")
NEW = "ground" in inspect.signature(ways_small.build).parameters


def put(part):
    return draw._object(bpy.context.scene.collection,part.name,draw._mesh(part,None))


def strip(rows, name="bank", finish="grass"):
    v,f = road_edges._loft(rows)
    ob = put(D.Mesh(name,"way",v,f,finish))
    ob.data.polygons.foreach_set("use_smooth",np.ones(len(f),bool))


def plant(kind,x,y,z,size):
    key = kind+str(rng.randrange(3))
    if key not in assets:
        buf = getattr(plant_shapes,kind)(seed=rng.randrange(500), **({} if kind=="grass_clump" else dict(lod="LIGHT")))
        def colour(k):
            if kind == "rock":
                return "granite"
            if "wood" in k or "bark" in k:
                return "root"
            return "moss" if kind != "grass_clump" else "blade"
        data = bpy.data.meshes.new(key)
        data.from_pydata(buf.verts().tolist(),[],buf.f)
        keys = [colour(k) for k in buf.m]
        mapping = {}
        for k in sorted(set(keys)):
            mapping[k] = len(mapping)
            data.materials.append(draw.material(k,"way"))
        data.polygons.foreach_set("material_index",np.array([mapping[k] for k in keys],np.int32))
        assets[key] = data
    ob = draw._object(bpy.context.scene.collection,key,assets[key])
    ob.location = x,y,z
    ob.rotation_euler.z = rng.random()*6.28
    ob.scale = (size,)*3


def path_data(which):
    width = 3. if which=="track" else 1.65 if which!="steps" else 1.4
    def line(x):
        return 1.12*np.sin(x*.31) if which!="steps" else x*0.
    slope = .21 if which=="steps" else .004
    def ground(x,y):
        d = np.maximum(0.,abs(y-line(x))-width*.47)
        return slope*x+np.minimum(d,3)*(.17+.068*np.cos(x*.9)+.026*np.sin(2*y))-.055
    x = np.arange(0., 33.1 if which!="steps" else 14.1, 1.)
    tags = dict(highway="path",surface=which,width=width)
    events = []
    if which=="track":
        tags.update(highway="track",surface="ground")
    if which=="forest":
        events = [dict(kind="root", at=4.2),dict(kind="root",at=9.7)]
    if which=="clay":
        events = [dict(kind="puddle", at=5.1), dict(kind="wet",at=5.6,width=3)]
    if which=="steps":
        tags.update(highway="steps",material="stone",step_count=19,handrail="no",wall="no")
    if which=="kerb":
        tags.update(highway="footway",surface="paving_stones",edge="kerb")
    row = dict(id="walk",line=list(zip(x,line(x),slope*x)),tags=tags,events=events)
    data = ways_small.build([row],country="NO",detail="near", **(dict(ground=ground) if NEW else {}))
    p, = data["pieces"]
    return p,ground,line,slope,width


def trail(which):
    p,ground,line,slope,width = path_data(which)
    mesh = p["mesh"]
    attrs = {"fr_"+k:mesh[k] for k in ("wet","margin") if k in mesh}
    put(D.Mesh("walk","way",mesh["verts"],mesh["faces"],mesh["materials"],attrs))
    grid = np.linspace(-9,57,330)
    strip([np.column_stack((grid,grid*0+y,ground(grid,y))) for y in np.linspace(-16,16,161)])
    for i in range(440):
        tree = i<24
        u = rng.uniform(8,38) if tree else rng.uniform(-1,23)
        d = (width/2+rng.uniform(4.5,10)) if tree else width/2+.24+7*rng.random()**2
        y = line(u)+(d+(.72 if i<45 else 0))*rng.choice((-1,1))
        kind = "spruce" if tree else "bush" if i<45 else "rock" if i<87 else "grass_clump"
        size = rng.uniform(.4,1.25) if tree else rng.uniform(.17,.61) if kind=="rock" else rng.uniform(.32,.85)
        plant(kind,u,y,ground(u,y)-.015,size)
    return (1.,line(1.),1.6+slope),(6.,line(6.),.19+slope*6)


def road_data(which):
    def slope(x,y):
        return .018*x+(.46+.07*np.sin(.18*x))*(y-3+3*np.cos(.051*x))+.18*np.sin(.31*x)
    row = dict(id="high",kind="main",line=[(0,0),(22,1),(50,6),(90,5)],
               gullies=[14],bays=[(34,"view"),(69,"passing")])
    plan = road_mountain.fit(row,slope,country=which,year=ROADS[which])
    return plan,slope


def road(which):
    plan,slope = road_data(which)
    for q in road_edges.pieces(plan,"near"):
        put(D.Mesh(q.name,"climb",q.vertices,q.faces,q.material))
    # The demo pass has no neighbouring map tiles. Put a second, invented
    # valley beyond its shoulders, below the road at the inner boundary.
    from fresing_render.core.terrain import fbm
    t,r = np.meshgrid(np.linspace(-1.3,1.3,375),np.linspace(105.,730.,152))
    x,y = r*np.cos(t),r*np.sin(t)
    ridges = 1-abs(fbm(x,y,180,7,311,.64))
    h = -62+np.clip((r-125)/300,0,1)*(154*ridges+68*fbm(x,y,280,6,109,.62))
    strip(np.stack((x,y,h),-1)[::-1],"hills","bluestone")
    for sign,side in plan.sides.items():
        rows = [side.toe]
        for offset in np.geomspace(.15,28,44):
            x,y = (rows[0][:,:2]+offset*sign*plan.normal).T
            rows.append(np.column_stack((x,y,slope(x,y)+.12*np.sin(y*2)*np.minimum(1,offset))))
        strip(rows[::sign],str(sign))
        for i in range(150):
            idx = rng.randrange(len(plan.s))
            d = rng.uniform(2,16) if i<23 else rng.uniform(.18,5)
            x,y = side.toe[idx,:2]+d*sign*plan.normal[idx]
            plant("spruce" if i<23 else "bush" if i<41 else "rock",x,y,slope(x,y)-.09,rng.uniform(.24,.76))
    return (2.5,-.65,plan.z[5]+1.6),(14.,.8,plan.z[28]+.3)


def render(name):
    global rng, assets
    rng = random.Random(115)
    bpy.data.batch_remove(list(bpy.data.objects))
    s = bpy.context.scene
    which = name.split("-")[0]
    eye,target = road(which) if which in ROADS else trail(which)
    if name.endswith("-30"):
        eye,target=(0,-18,30),(12,0,0)
    if name.endswith("-above"):
        eye,target=(15,0,44),(15,0,0)
    cfg = s.fresing
    cfg.floor = "NONE"
    cfg.env_look = "PLAIN"  # the test square already supplies its own land
    cfg.background = "SKY"
    cfg.sky_weather = "OVERCAST" if name.endswith("-grey") else "SUN"
    cfg.sun_elevation = 22 if name.endswith("-morning") else 58
    cfg.light_rotation = 224 if name.endswith("-morning") else 130
    world.apply(s,cfg)
    cam = s.camera = bpy.data.objects.new("Eye",bpy.data.cameras.new("Eye"))
    s.collection.objects.link(cam)
    cam.data.lens = 28
    cam.location = eye
    cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
    s.render.engine = "CYCLES"
    s.cycles.samples = 4
    s.cycles.max_bounces = 3
    s.cycles.use_denoising = True
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 720,432,100
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 90
    s.render.filepath = str(OUT/(name+".jpg"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assets = {}
    fresing_render.register()
    for name in sys.argv[2:] or [*PATHS,*ROADS,"forest-grey","forest-morning","track-30","track-above"]:
        render(name)
    fresing_render.unregister()
