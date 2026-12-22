"""Real deck / quay / ground: shapes in the machine's room or between camera and machine, for many machine sizes."""
import sys, collections
sys.path.insert(0, __file__.split("/tasks/")[0])
from fresing_render.core import surroundings as S
def tops(kind,size,detail,**k):
    lay=S.build(kind,size,detail,look="REAL",**k); bad=collections.Counter(); view=collections.Counter()
    for role,shapes in lay.parts.items():
        for sh in shapes:
            if sh.mat in ("open_ground",): continue
            try: over=S.overlaps_keepout(sh,lay.keepout)
            except Exception as e: over=False; bad[f"{sh.mat} {type(e).__name__}"]+=1
            if over: bad[f"{role}:{sh.mat}"]+=1; f=S.footprint(sh); bad[f"{role}:{sh.mat} e.g. {[round(v,1) for v in f]}"]=1
            elif role!="floor" and S.blocks_view(sh,lay): view[f"{role}:{sh.mat}"]+=1
    return lay,dict(list(bad.items())[:6]),dict(view)
for kind in ("DECK","QUAY","GROUND"):
    for size in ((.05,.05,.05),(1,.6,.18),(6.4,2.4,2),(25,8,14),(8,25,14),(70,20,30),(80,20,40),(20,120,30),(120,60,150),(4,4,120),(400,60,60)):
        for detail in ("SIMPLE","DETAILED"):
            lay,b,v=tops(kind,size,detail)
            print(kind,size,detail,"keepout",[round(q,1) for q in lay.keepout],"IN THE MACHINE'S ROOM" if b else "free",b or "","VIEW" if v else "",v or "")
