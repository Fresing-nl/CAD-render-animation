"""Roof trusses across a door: is it said? Built-in halls (typed sizes) and an ordinary flat hall"""
from _c import *
from fresing_render.core import workshop as W, workshop_presets as P, workshop_steel as ST, workshop_doors as D
def cross(ws):
    """triangles' edges of the steel crossing the doors' clear opening pushed 1.2 m into the hall"""
    ps=W.parts(ws); hit=[]
    for o in ws.openings:
        if o.kind=="window": continue
        w=ws.wall(o.wall); (ax,ay),(bx,by)=ws.nodes[w.a],ws.nodes[w.b]; L=math.hypot(bx-ax,by-ay); d=((bx-ax)/L,(by-ay)/L)
        for n,p in ps.items():
            if not n.startswith("steel"): continue
            co=np.asarray(p.arrays()["co"]).reshape(-1,3)
            # bottom chord: lowest steel z near this wall (within 1.2 m of its line, inside the door's width)
            off=np.abs((co[:,0]-ax)*-d[1]+(co[:,1]-ay)*d[0]); al=(co[:,0]-ax)*d[0]+(co[:,1]-ay)*d[1]; T=np.asarray(p.arrays()["tri"] if "tri" in p.arrays() else 0); z=co[(off<1.2)&(np.abs(al-o.at)<o.width/2)][:,2]
            if len(z) and z.min()<o.height-0.01: hit.append((o.id,o.kind,"clear height",round(o.height,2),"steel 1.2 m in front of it comes down to",round(float(z.min()),2)))
    return hit
print("a ready-made hall's own steel:",{b:P.builtin(b,size=(30,20,6)).rooms[0].steel for b in P.BY_ID})
for bid in P.BY_ID:
    for size in ((30,20,5),(30,20,6),(40,24,6),(60,40,7),(60,40,8)):
        ws=P.builtin(bid,size=size); ws.rooms[0].steel=ST.default_steel(ws,"r1"); h=cross(ws)
        if h: print(bid,size,ws.rooms[0].steel,h[0],"| said:",[p.code for p in W.check(ws)])
ws=W.rectangle(30,20,eaves=6,roof="flat",doors=False); ws.rooms[0].steel=ST.default_steel(ws,"r1"); w=ws.walls[-1]
ws.add_opening(w.id,ws.length(w.id)/2,"sectional",width=4,height=4.6); print("drawn hall 30 x 20 x 6",ws.rooms[0].steel,cross(ws),"| said:",[p.code for p in W.check(ws)])
