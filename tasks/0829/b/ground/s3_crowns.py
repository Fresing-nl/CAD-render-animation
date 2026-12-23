"""Every plant shape's real radius round its point against core/scatter.py's reach (what stamps keep plants off by)."""
import sys, numpy as np
sys.path.insert(0, __file__.split("/tasks/")[0])
from fresing_render.core import plant_shapes as P, scatter as S, terrain as T
for k in S.KINDS.values():
    for lod in ("DETAILED","LIGHT","VIEW"):
        r=[];h=[];lo=[]; hr=[]
        for v in range(k.variants):
            V=P.shape(k.id,v,lod).arrays()[0]; d=np.hypot(V[:,0],V[:,1]); r.append(d.max()); h.append(V[:,2].max()); lo.append(V[:,2].min()); hr.append(V[d.argmax(),2])
        print(f"{k.id:10} {lod:8} reach {k.reach:4} height {k.height:4} | radius {np.round(r,2)} at z {np.round(hr,1)} | top {np.round(h,2)} | lowest {np.round(lo,3)}")
