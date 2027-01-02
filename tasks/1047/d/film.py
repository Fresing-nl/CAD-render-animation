"""Public studies. Compile stage.cpp in WORK, run film.py WORK meadow|dike [all]."""
import ctypes as C
from functools import lru_cache
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from fresing_render.core import life, life_farm as farm, terrain

work, shot = Path(sys.argv[1]).resolve(), sys.argv[2]
dike = shot == "dike"
stage = C.CDLL(str(work/"stage.so"))
stage.draw.argtypes = [C.c_void_p, C.c_int, C.c_void_p, C.c_int, C.c_int]
stage.start.argtypes = [C.c_float]*5
stage.finish.argtypes = [C.c_void_p]
slope = .225 if dike else 0
eye = (0., -13., 2.45) if dike else (0., -17., 6.05)
stage.start(eye[2], 1750 if dike else 1840, eye[1], slope, 265 if dike else 94)
w = life.World(240,24,eye=np.array(eye))
t = terrain.Terrain.new(80, 80, 1.)
t.base[:] = slope*t.grid(t.whole())[1]
ring = np.array([[-22.,-7 if dike else 4.2],[22.,-7 if dike else 4.2],[22.,7.8 if dike else 29],[-22.,7.8 if dike else 29]])
t.add_stamp(farm.Fence(points=tuple(map(tuple,ring)),closed=True))
t.refresh_all()
sun = np.array([-.64,-.47,1.])
sun /= np.linalg.norm(sun)
rng = np.random.default_rng(832)
image = np.empty((450,800,3), np.uint8)


def draw(p, c, f, shadow=True):
    v = np.ascontiguousarray(np.column_stack((p, np.broadcast_to(c,p.shape))), np.float32)
    faces = np.ascontiguousarray(f, np.int32).reshape(-1,3)
    stage.draw(v.ctypes.data, len(v), faces.ctypes.data, len(faces), shadow)


def block(centre,size,colour,roof=1.):
    v = np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                  [-roof,-1,1],[roof,-1,1],[roof,1,1],[-roof,1,1]])*.5*size+centre
    f = [[0,1,4],[4,1,5],[1,2,5],[5,2,6],[2,3,6],[6,3,7],[3,0,7],[7,0,4],[4,5,7],[7,5,6]]
    draw(v, np.array(colour)*np.array([.58,.54,.48,.55,1,.76,.72,.83])[:,None], f, False)


def scenery():
    if not dike:
        # A broken tree line in the distance and a pair of barns.
        # Far farms are broken up by a low hedge, scrub and intermittent tall trees.
        for x,y,size in [(-23,90,1.),(-16,96,.68),(25,105,1.25)]:
            block((x,y,1.6*size),(8*size,9,3.2*size),(.42,.295,.22))
            block((x,y,4.24*size),(9*size,10,2.1*size),(.185,.19,.175),.01)
            block((x,y-4.54,1.42*size),(3.8*size,.13,2.84*size),(.142,.153,.127))
            for side in (-1,1):
                block((x+side*2.9*size,y-4.55,1.8*size),(size,.12,.9*size),(.186,.22,.216))
        for x,y in rng.uniform([-67,110],[67,154],(185,2)):
            z = rng.uniform(2,9)
            block((x,y,z*.45),(.28,.28,z*.9),(.136,.117,.082))
            for _ in range(10):
                a = np.arange(14)*np.pi/7
                dx,dy,dz = rng.normal(0,z*.107,3)
                r = z*rng.uniform(.09,.24)*rng.uniform(.72,1.24,len(a))
                p = np.column_stack((x+dx+r*np.sin(a),np.full(len(a),y+dy),z+dz+r*np.cos(a)))
                c = np.array([.084,.132,.052])*rng.uniform(.5,1.5)+np.array([.60,.66,.68])*(y-62)*.002
                draw(p,c*rng.uniform(.76,1.26,(len(a),1)),[[0,i,i+1] for i in range(1,len(a)-1)],False)
        for y in (105,75,46):
            for x in np.arange(-54,54,.22):
                z = 1.16+.48*np.sin(x*.63)+.25*np.sin(x*2.2)+rng.uniform(-.28,.28)
                a = np.arange(14)*np.pi/7
                r = rng.uniform(.72,1.18,14)
                p = np.column_stack((x+.48*r*np.sin(a),np.full(14,y),z*(.41+.66*r*np.cos(a))))
                draw(p,rng.uniform(.65,1.22,(14,1))*np.array([.095,.148,.053])+.0008*y,
                     [[0,i,i+1] for i in range(1,13)],False)
    y = 7.8 if dike else 4.2
    for x in np.arange(-12,13,2.4):
        block((x,y,slope*y+.52),(.095,.089,1.04),(.188,.139,.085))
    for z in (.35,.71,.96):
        block((0,y,slope*y+z),(25,.016,.018),(.123,.135,.112))
    stage.freeze()


def truck():
    import bpy
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, looks
    spec = V.change(V.new("truck", design="truck_site", seed=3),body="flat")
    model = bake.model(spec,"light",True)
    result = []
    for part in model.parts:
        colour = looks.PLAIN.get(part.mat, ((.115,.128,.139),))[0]
        if part.mat in looks.GLASS:
            colour = (.052,.096,.135)
        elif part.mat=="body":
            colour = (.72,.148,.029)
        elif part.mat=="rubber":
            colour = (.024,.022,.021)
        pivot = bake.pivot(model,part.node)
        result.append((part.V,part.N,part.T,colour,pivot if "wheel" in part.node else None))
    done = []
    for _,_,_,_,hub in result.copy():
        if hub is None or hub[1] >= 0:
            continue
        if any(np.linalg.norm(hub-h)<.001 for h in done):
            continue
        done.append(hub)
        a = np.arange(24)*np.pi/12
        for radius, offset, colour in [(.275,0,.33),(.21,0,.10),(.103,0,.46)]+[(.023,i,.018) for i in range(10)]:
            u = .161 if radius<.03 else 0
            centre = np.array([hub[0]+u*np.cos(offset*np.pi/5),-1.25-.05*(.28-radius),
                               hub[2]+u*np.sin(offset*np.pi/5)])
            p = centre+radius*np.column_stack((np.cos(a),0*a,np.sin(a)))
            result.append((p,np.tile((0,-1.,0),(len(p),1)),[(0,i,i+1) for i in range(1,len(p)-1)],
                           (colour,)*3,hub))
    return result


@lru_cache(None)
def mesh(key,code):
    p, faces, c = life.kinds()[key].shape(code,False)
    f = np.array([(row[0], row[i],row[i+1]) for row in faces for i in range(1,len(row)-1)])
    normal = np.zeros_like(p)
    a,b,d = p[f].transpose(1,0,2)
    face = np.cross(b-a,d-a)
    for vertex in f.T:
        np.add.at(normal,vertex,face)
    normal /= np.maximum(1e-10,life.distance(normal)[:,None])
    return p,normal,f,c


def pose(points, normals, faces, colours, loc, rot, scale):
    x,y,z = rot
    a,b,c = np.cos(rot)
    d,e,f = np.sin(rot)
    m = np.array([[c,-f,0],[f,c,0],[0,0,1]]) @ np.array([[b,0,e],[0,1,0],[-e,0,b]]) @ np.array([[1,0,0],[0,a,-d],[0,d,a]])
    lit = (.29+.85*np.maximum(0,normals @ (m.T@sun)))[:,None]
    draw(scale*points@m.T+loc, colours*lit, faces)


def tracks():
    rows = [(-7.65,.83,.08,"walk"),(-4.9,5.75,.43,"graze"),(-2.,4.8,2.6,"look"),
            (7.,4.65,3.18,"walk"),(5.9,1.8,-1.7,"graze"),(-3,-1.6,-.65,"graze"),
            (1,-1.1,-.41,"browse"),(4,-2,2.88,"graze")] if dike else [
            (-7.35,7,.13,"graze"),(-2.8,7.65,-.28,"rise"),(2.35,7.8,2.83,"rest"),
            (7.2,7.6,3.36,"graze"),(-5.4,23.4,-.03,"walk")]
    key = "sheep" if dike else "cow"
    kind = life.kinds()[key]
    if not dike:
        lo = np.column_stack((lorry-10, w.t*0-1.6,w.t*0))
        w.boxes.append(life.Box(lo,lo+(12,3.2,4.2),True))
    herd = []
    for i,(x,y,yaw,action) in enumerate(rows):
        travel, codes = farm.motion(w,key,action,rng)
        if not dike and i == 3:
            u = w.t-7.25
            lift = np.clip(np.minimum(u/1.12,(3.4-u)/1.35),0.,1.)
            codes = np.where(u>0, 176+np.rint(lift*40).astype(int), (w.t*12+9).astype(int)%48)
        if action == "rise":
            codes = np.rint(np.clip((w.t-.38)/3.,0,1)*71).astype(int)+72
            codes[w.t>3.38] = 144+((w.t[w.t>3.38]-3.38)*8).astype(int)%32
        if key=="cow" and i in {2,3}:
            codes = codes%500+500
        scale = rng.uniform(.89,1.)
        tr = farm.track(t,ring,np.array([x,y]),yaw,travel,codes,scale,kind.radius)
        assert tr is not None and life.clear(w,tr,kind.radius*scale,10), (i,action)
        assert all(min(life.distance(tr.xyz-other.xyz))>kind.radius*(tr.scale+other.scale) for other in herd), i
        herd.append(tr)
    return key,herd


lorry = -18+4.4*w.t
key, animals = tracks()
scenery()
parts = [] if dike else truck()
all_frames = "all" in sys.argv
if all_frames:
    encoder = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","800x450",
                                "-framerate","24","-i","-","-c:v","libx264","-threads","2","-preset","fast",
                                "-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(work/(shot+".mp4"))],
                               stdin=subprocess.PIPE)
for i in range(240) if all_frames else (0,49,116,239):
    stage.reset()
    for tr in animals:
        pose(*mesh(key,int(tr.pose[i])), tr.xyz[i], tr.rot[i], tr.scale)
    x = lorry[i]
    if -11 < x < 21:
        for p,n,f,c,hub in parts:
            if hub is None:
                pose(p,n,f,c,(x,0,0),(0,0,0),1.)
            else:
                pose(p-hub,n,f,c,hub+(x,0,0),(0,x/hub[2],0),1.)
    stage.finish(image.ctypes.data)
    if i in (0,49,116,239):
        Image.fromarray(image).save(work/f"{shot}{i}.jpg",quality=95)
    if all_frames:
        encoder.stdin.write(image.tobytes())
    if i%24 == 0:
        print(shot,i,flush=True)
if all_frames:
    encoder.stdin.close()
    assert encoder.wait()==0
