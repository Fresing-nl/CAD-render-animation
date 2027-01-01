"""Twelve public, invented examples of loose supports. Run with the project's bpy Python."""
import math
import os
import sys

import spmt_sheet as S

import bpy
import numpy as np

from fresing_render.blender import vehicle_supports as SU
from fresing_render.core.vehicles import dunnage as D
from fresing_render.core.vehicles.kit import rbox, revolve, tube, FRONT
from fresing_render.core.vehicles.heavy_parts._kit import slab

OUT = os.path.join(S.ROOT, "tasks", "1041", "g")
WHITE, STEEL, BLUE = "load_white", "support_galv", "support_blue"


def machine():
    yield rbox("SKID", "load_grey",(2.75,1.08,.12),(0,0,.06))
    for x in (-.68,.68):
        yield rbox("CASE",WHITE,(1.33,1,.96),(x,0,.61),.032)
        yield rbox("DOOR","support_grey",(1.24,.032,.83),(x,-.511,.61))
        yield rbox("DOOR",WHITE,(1.22,.034,.81),(x,-.514,.61))
        yield rbox("HANDLE","pad_rubber",(.04,.04,.18),(x+.48,-.55,.61))
        for i in range(13):
            yield rbox("VENT","load_inside",(.58,.018,.014),(x-.21,-.535,.33+i*.038),.004)
        for side in (-1,1):
            yield rbox("RAIL",BLUE,(1.32,.08,.08),(x,side*.44,1.1))
            for z in (.32,.90):
                yield rbox("HINGE",STEEL,(.026,.03,.095),(x-.61,-.54,z),.004)
    for i in range(23):
        yield rbox("FIN", "support_grey",(.09,.022,.73),(1.369,(i-11)*.034,.62),.003)


def cylinder(drum):
    end = 1.16 if drum else 1.9
    mat = "load_red" if drum else "support_grey"
    yield revolve("BARREL",mat,[(.57,-end),(.57,end),(.54,end),(.54,-end)],96,"x",closed=True)
    for s in (-1,1):
        x = end*s
        yield revolve("RIM",STEEL,[(.54,x),(.54,x+.04*s),(.63,x+.04*s),(.63,x)],64,"x",closed=True)
        if drum:
            yield revolve("END",mat,[(0,x),(.54,x),(.54,x+.015*s),(0,x+.015*s)],64,"x")
            yield revolve("BOSS",STEEL,[(.08,x),(.08,1.26*s),(.15,1.26*s),(.15,x)],48,"x",closed=True)
        for t in np.linspace(0,2*math.pi,28,endpoint=False):
            yield revolve("BOLT","support_bare",[(0,x),(.019,x),(.019,x+.055*s),(0,x+.055*s)],6,"x").moved(t=(0,.59*math.sin(t),.59*math.cos(t)))
        for dx in (.29,.33):
            yield revolve("BAND","load_yellow",[(.569,x-s*dx),(.573,x-s*dx),(.573,x-s*(dx+.012)),(.569,x-s*(dx+.012))],64,"x",closed=True)


def boat():
    arc = [(1.2*math.sin(a),1.2-1.2*math.cos(a)) for a in np.linspace(-.97,.97,65)]
    yield slab("HULL",BLUE,[*arc,(1.05,.78),(-1.05,.78)],FRONT,-2,1.7,.012,sides=2)
    for i in range(28):
        s = 1-i/29
        yield slab("BOW",BLUE,[(y*s,z*s+.78*(1-s)) for y,z in [*arc,(1.05,.78),(-1.05,.78)]],FRONT,1.7+i*.035,1.736+i*.035)
    yield rbox("DECK",WHITE,(3.74,2.14,.065),(-.15,0,.79))
    yield rbox("CABIN",WHITE,(1.6,1.45,.82),(-.1,0,1.21),.075)
    yield rbox("WINDOWS","load_inside",(1.62,1.47,.36),(-.1,0,1.34),.06)
    yield rbox("ROOF",WHITE,(1.95,1.74,.085),(-.1,0,1.64),.034)
    for s in (-1,1):
        for x in (-.85,-.32,.16,.64):
            yield rbox("POST",WHITE,(.05,.04,.42),(x,.73*s,1.34))
        for x in np.linspace(-1.94,1.65,7):
            yield tube("POST",STEEL,[(x,s,.81),(x,s,1.16)],.014)
        yield tube("RAIL",STEEL,[(-1.94,s,1.16),(1.65,s,1.16)],.018)


def put(scene, name, parts, at):
    ob = bpy.data.objects.new(name,SU.V._mesh(name,*SU.SH.arrays(list(parts)),[]))
    scene.collection.objects.link(ob)
    ob.location = at
    return ob


def main():
    scene, cam, sun = S.ready(5)
    scene.cycles.max_bounces = 3
    for i,k in enumerate(("beam","stack","crib","ribs","studs","stand","round","vee","saddle","round","saddle","vee"),1):
        if sys.argv[1:] and str(i) not in sys.argv[1:]:
            continue
        model = "machine" if i<=6 else "pipe" if i<=8 else "drum" if i<=10 else "boat"
        hull = model=="boat"
        curved = i>6
        r = 1.2 if hull else .57
        d = 1.12 if hull or model=="pipe" else .62 if curved else .90
        height = [.19,.4,.5,.055,.048,.64,.26,.3,.34,.25,.44,.4][i-1]
        l = 2.45 if hull else 1.65 if curved else 1.4
        p = D.Piece(k,l,.38 if curved or i<=2 else .65,height,r,i in (2,8,12),i in (1,7,10,12))
        parts = boat() if hull else cylinder(model=="drum") if curved else machine()
        obs = [put(scene,model,parts,(0,0,p.bearing+(r if curved and not hull else 0)))]
        for x in (-d,d):
            obs.append(put(scene,k,D.draw(p),(x,0,0)))
        close = i in (2,4,5,7,10,12)
        at = (d+.65,-l/2-.65,height+.38) if close else (3.4,-5.7,2.05)
        target = (d,-l*.32,height*.69) if close else (0,0,height*.85+.28)
        S.shoot(scene,cam,sun,os.path.join(OUT,f"{i:02}_{model}_{k}.jpg"),at,target,36 if close or hull else 47,.655,900,turn=-38)
        bpy.data.batch_remove(obs)


if __name__ == "__main__":
    main()
