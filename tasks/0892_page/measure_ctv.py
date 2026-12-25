"""Task 0892b: the crew vessel measured against the maker's drawing (real numbers read from it by hand: 60.67 pixels a metre from the side,
56.4 from above, 99.1 on the wheelhouse plan). Lengths from the transom, heights over the water, metres. Writes b/measured.json.

    ~/venv/bin/python tasks/0892_page/measure_ctv.py"""
import sys,json,math,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"..",".."))
import bpy, numpy as np
from mathutils import Vector as Vec
from mathutils.bvhtree import BVHTree
from fresing_render.core import boats as C
from fresing_render.core.boats import bake
sp=C.new("ctv",design="ctv_long_foredeck_2",load="crane"); m=bake.model(sp,"close")
F0=-12.6
def tree(*names,no=()):
    V,T,n=[],[],0
    for p in m.parts:
        if (not names or p.name.startswith(names)) and not (no and p.name.startswith(no)):
            V.append(p.V); T.append(np.asarray(p.T)+n); n+=len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(T).tolist())
def ray(t,o,d):
    h=t.ray_cast(Vec(o),Vec(d)); return h[0]
hull,bul,house,pane=tree("HULL"),tree("BULWARK"),tree("HOUSE"),tree("PANE")
allt=tree(no=("PERSON",))
X=lambda f:f+F0
def down(t,f,y): return ray(t,(X(f),y,30),(0,0,-1)).z
def up(t,f,y): return ray(t,(X(f),y,-30),(0,0,1)).z
def side(t,f,z): return ray(t,(X(f),30,z),(0,-1,0)).y
def fwd(t,y,z): return ray(t,(60,y,z),(-1,0,0)).x-F0
def aft(t,y,z): return ray(t,(-60,y,z),(1,0,0)).x-F0
rows=[]
def row(g,n,real,ours,lim=.05,unit="m"): rows.append((g,n,real,round(float(ours),3),lim,unit))

g="From the side"
row(g,"Aft deck over the water",1.58,down(hull,4.5,4.6)); row(g,"Foredeck over the water",2.34,down(hull,15,.8)); row(g,"Bow platform over the water, at the bow",3.63,down(hull,24.7,3.6))
cap=tree("BULWARK CAP")
for f,zz in ((9.8,2.83),(12.2,2.97),(15.8,3.17),(19.56,3.40)): row(g,f"Bulwark's upper edge, {f:g} m from the stern",zz,max(h.z for y in np.linspace(4.0,5.3,260) for h in [ray(cap,(X(f),y,30),(0,0,-1))] if h))
row(g,"Bulwark's lower edge, 15 m from the stern",2.43,min(h.z for y in np.linspace(4.7,5.1,60) for h in [ray(bul,(X(15),y,0),(0,0,1))] if h))
V_=lambda n:np.concatenate([p.V for p in m.parts if p.name==n])
v=V_("BOW FENDER"); row(g,"Stem",24.94,fwd(hull,3.45,.3)); row(g,"Bow fender's front",25.93,v[:,0].max()-F0); row(g,"Bow fender's lower edge",3.07,v[:,2].min()); row(g,"Bow fender's upper edge",3.67,v[:,2].max())
v=V_("ROOF EDGE"); row(g,"Roof's front edge",10.02,v[:,0].max()-F0); row(g,"Roof's after edge",2.46,v[:,0].min()-F0); row(g,"Roof's lower edge",6.44,v[:,2].min()); row(g,"Roof's upper edge",6.64,v[:,2].max()); row(g,"Roof's crown",6.84,down(tree("ROOF"),7.0,.3))
row(g,"House's front wall",9.47,fwd(house,2.0,2.7)); row(g,"House's after wall",1.94,aft(house,1.5,3.9)); row(g,"House's upper edge",4.39,V_("HOUSE EDGE")[:,2].max())
v=V_("DOOR LEAF"); v=v[(np.abs(v[:,1])>4.0)]; row(g,"Side door's after edge",6.06,v[:,0].min()-F0); row(g,"Side door's front edge",6.88,v[:,0].max()-F0); row(g,"Side door's sill",2.13,v[:,2].min()); row(g,"Side door's upper edge",3.97,v[:,2].max())
v=V_("MAST POLE"); row(g,"Top of the mast",10.20,v[:,2].max())
v=V_("RAIL TOP"); w=v[v[:,0]>X(22.9)]; row(g,"Rail round the platform, at the bow",4.72,w[:,2].max()); w=v[(v[:,0]>X(12))&(v[:,0]<X(16))]; row(g,"Rail over the bulwark",3.36,w[:,2].max())
v=V_("STERN FENDER"); row(g,"Stern fender's lower edge",1.07,v[:,2].min()); row(g,"Stern fender's upper edge",1.58,v[:,2].max()); row(g,"Stern fender's front end on the side",.52,v[:,0].max()-F0)
row(g,"Keel, 2 m from the stern",-1.03,min(up(hull,2,y) for y in np.linspace(3.3,3.7,15))); row(g,"Keel, 14 m from the stern",-1.48,min(up(hull,14,y) for y in np.linspace(3.3,3.7,15)))
g="From above"
for f,y in ((3,5.05),(10,5.10),(16,4.84),(20,4.50),(22.1,4.27)): row(g,f"Half her breadth, {f:g} m from the stern",y,side(hull,f,(1.45 if f<=10 else 1.80 if f<17 else 2.10 if f<21 else 2.27)))
v=V_("BOW FENDER"); row(g,"Half the bow fender",4.32,v[:,1].max()); row(g,"Side blocks' front",25.80,fwd(tree("BOW FENDER"),2.0,3.3)); row(g,"Middle block's front",25.97,fwd(tree("BOW FENDER"),0,3.3))
for y,f in ((.02,19.63),(1.24,20.25),(2.39,22.0)): row(g,f"Platform's round edge, {y if y>.1 else 0:g} m beside the middle",f,ray(hull,(X(16),y,3.0),(1,0,0)).x-F0)
row(g,"Half the house",4.17,side(house,5.6,2.6)); v=V_("HATCH LID"); w=v[v[:,0]>X(18)]; row(g,"Bow hatch: its middle from the stern",21.46,(w[:,0].max()+w[:,0].min())/2-F0)
G=[]
def g_(n,real,ours,lim,unit="m"): G.append((n,real,round(float(ours),3),lim,unit))
B=np.concatenate([p.V for p in m.parts if p.name in("HOUSE","WINDOW FRAME") and p.mat=="frame"]); B=B[(B[:,2]>4.9)]
def line(u,keep):   # edge of the band as f at two heights
    q=B[keep]; return q
both=tree("HOUSE","PANE","WINDOW",no=("HOUSE INSIDE",))
band=tree("HOUSE",no=("HOUSE SILL","HOUSE INSIDE","HOUSE EDGE","HOUSE DECK","HOUSE MOULDING"))
f1,f2=fwd(both,.35,5.45),fwd(both,.35,6.10); g_("Front windows: lean",28.6,math.degrees(math.atan2(f2-f1,.65)),2,"°")
f0_=f1-(5.45-5.10)*(f2-f1)/.65
g_("Front windows: lower edge of the glass band, from the stern",9.13,f0_,.03); g_("Front windows: lower edge of the glass band, over the water",5.09,V_("HOUSE")[0:0].sum() or min(q.V[:,2].min() for q in m.parts if q.name=="HOUSE SILL"),.03)
g_("Front windows: upper edge of the glass band, from the stern",9.86,f2+(6.42-6.10)*(f2-f1)/.65,.03)
a1,a2=aft(both,1.3,5.45),aft(both,1.3,6.35); g_("After windows: lean",20.7,math.degrees(math.atan2(a1-a2,.90)),2,"°"); g_("After windows: lower edge, from the stern",2.98,a1+(5.45-5.37)*(a1-a2)/.9,.03)
v=np.concatenate([q.V for q in m.parts if q.name=="HOUSE SILL"]); w=v[np.abs(v[:,1])>3.8]; g_("Side windows: lower edge of the glass band",5.37,w[:,2].max(),.03)
P=[]
for p in m.parts:
    if p.name=="PANE":
        lab=np.arange(len(p.V))
        for _ in range(60):
            for a,b in ((0,1),(1,2),(2,0)):
                q=np.minimum(lab[p.T[:,a]],lab[p.T[:,b]]); np.minimum.at(lab,p.T[:,a],q); np.minimum.at(lab,p.T[:,b],q)
        P+=[p.V[lab==k] for k in np.unique(lab)]
S_=sorted([q for q in P if q[:,2].min()>4.9 and q[:,1].mean()>3.7 and np.ptp(q[:,1])<.4],key=lambda q:q[:,0].mean())
co=[q for q in P if q[:,2].min()>4.9 and q[:,1].mean()>2.8 and np.ptp(q[:,1])>.6 and q[:,0].mean()>X(8)]
def at(q,h,lo): r=q[np.abs(q[:,2]-h)<.45]; return (r[:,0].min() if lo else r[:,0].max())-F0
mid=lambda a,b:(a[:,0].max()+b[:,0].min())/2-F0
g_("Front windows: number (photo)",3,len([q for q in P if q[:,2].min()>4.9 and q[:,0].mean()>X(9) and np.ptp(q[:,1])>1.2 and np.ptp(q[:,0])<.8 and abs(q[:,1].mean())<2.6]),0,"")
g_("Side windows: number on a side",2,len(S_),0,"")
g_("Side windows: post between them, from the stern",6.53,mid(S_[0],S_[1]),.03)
ring=lambda h:np.concatenate([p.V for p in m.parts if p.name=="HOUSE" and p.V[:,2].max()>6])
W=ring(0); low,top=W[np.abs(W[:,2]-5.10)<.012],W[np.abs(W[:,2]-6.42)<.012]
def ends(v): q=v[v[:,1]>v[:,1].max()-.03]; return q[:,0].min()-F0,q[:,0].max()-F0
(a0,b0),(a1,b1)=ends(low),ends(top); mid_=lambda u,w:u+(w-u)*(5.835-5.10)/1.32
g_("Side windows: front corner at mid height, from the stern",8.215,mid_(b0,b1),.03); g_("Side windows: after corner at mid height, from the stern",5.015,mid_(a0,a1),.03)
q=low[low[:,0]>low[:,0].max()-.03]; g_("Front windows: half their breadth at the sill",2.91,q[:,1].max(),.03); g_("Side windows: half the wheelhouse at the sill",3.91,low[:,1].max(),.03)
g_("Side door's window: lower edge",3.16,min(q[:,2].min() for p in m.parts if p.name=="DOOR PANE" for q in [p.V[(np.abs(p.V[:,1])>4)]] if len(q)),.03); g_("Side door's window: upper edge",3.72,max(q[:,2].max() for p in m.parts if p.name=="DOOR PANE" for q in [p.V[(np.abs(p.V[:,1])>4)]] if len(q)),.03)
# steps in depth: how far a piece stands in front of its neighbour (real = read from the drawing, None = the drawing does not say)
D=[]
def d_(n,real,ours): D.append((n,real,round(float(ours)*1000)))
VV=lambda n,mat=None:np.concatenate([p.V for p in m.parts if p.name==n and (mat is None or p.mat==mat)])
skin=fwd(both,.35,5.70); d_("Roof edge in front of the glass under it",160,V_("ROOF EDGE")[:,0].max()-F0-(f2+(6.42-6.10)*(f2-f1)/.65))
d_("House front in front of the foot of the wheelhouse glass",340,fwd(house,2.0,2.7)-f0_)
fd=[p for p in m.parts if p.name=="WINDOW FRAME"]; up=lambda n,y0,y1,z0,z1:(lambda v:v[(v[:,1]>y0)&(v[:,1]<y1)&(v[:,2]>z0)&(v[:,2]<z1)&(v[:,0]>X(9.2))][:,0].max()-F0)(VV(n))
wall=fwd(house,.95,2.75); d_("Cabin window: frame in front of the wall",None,up("WINDOW FRAME",.8,4,2.9,4.1)-wall); d_("Cabin window: glass behind its frame",None,up("WINDOW FRAME",.8,4,2.9,4.1)-up("PANE",.8,4,2.9,4.1))
d_("Front door: leaf in front of the wall",None,up("DOOR LEAF",-.6,.6,2.4,4.3)-wall)
v=V_("DOOR COAMING"); d_("Front door: its frame in front of the wall",None,v[(v[:,0]>X(9.2))][:,0].max()-F0-wall)
d_("Bow fender in front of the stem",990,V_("BOW FENDER")[:,0].max()-F0-fwd(hull,3.45,.3)); d_("Middle block in front of the others",170,fwd(tree("BOW FENDER"),0,3.3)-fwd(tree("BOW FENDER"),2.0,3.3))
v=V_("FENDER"); w=v[(np.abs(v[:,0]-X(12))<2.5)&(v[:,1]>0)&(v[:,2]>1.2)]; k=np.argmax(w[:,1]); d_("Rubbing strip out of the hull's side",None,w[k,1]-side(hull,w[k,0]-F0,w[k,2]-.12))
d_("Stern fender behind the transom",110,-(V_("STERN FENDER")[:,0].min()-F0)-0*aft(hull,3.5,1.2)); d_("Roof edge out over the side windows",None,V_("ROOF EDGE")[:,1].max()-top[:,1].max())
d_("Bulwark: open slot under its plate, height",None,min(h.z for y in np.linspace(4.7,5.1,60) for h in [ray(bul,(X(15),y,0),(0,0,1))] if h)-down(hull,15,side(hull,15,1.8)-.12))
open(os.path.join(HERE,"b","measured.json"),"w").write(json.dumps(dict(out=rows,glass=G,depth=D),indent=0)+"\n")
for r in D: print(r)
for r in rows: print(f"{r[0]:14}{r[1]:56}{r[2]:8}{r[3]:8} {round((r[3]-r[2])*1000):6} mm", "" if abs(r[3]-r[2])<=r[4] else "<<<")
for r in G: print(f"{r[0]:64}{r[1]:8}{r[2]:8}", "" if abs(r[2]-r[1])<=r[3] else "<<<")
