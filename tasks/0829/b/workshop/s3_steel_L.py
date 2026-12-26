"""Roof steel in an L-shaped hall"""
from _c import *
from fresing_render.core import workshop as W, workshop_steel as ST
def lroom(steel, roof="flat"):
    ws=W.Workshop(name="L"); pts=[(0,0),(30,0),(30,10),(12,10),(12,24),(0,24)]
    n=[ws.add_node(*p) for p in pts]
    for i in range(6): ws.add_wall(n[i],n[(i+1)%6],0.3,sync=False)
    ws.sync_rooms(); r=ws.rooms[0]; r.eaves=7; r.roof=roof; r.columns="walls"
    r.steel=ST.default_steel(ws,r.id) if steel is None else steel
    return ws
if __name__=="__main__":
  for roof in ("flat","pitched","sawtooth"):
      ws=lroom(None,roof); pr=[]
      ps=W.parts(ws,problems=pr); r=ws.rooms[0]
      poly=[(0,0),(30,0),(30,10),(12,10),(12,24),(0,24)]
      def far(p): 
          if W._point_in(poly,*p[:2]): return 0
          return min(W._seg_dist(p[0],p[1],*poly[i],*poly[(i+1)%6]) for i in range(6))
      for name in (f"steel {r.id}","columns "+r.id,"lamps "+r.id):
          if name not in ps: continue
          a=ps[name].arrays(); co=np.asarray(a["co"]).reshape(-1,3)
          d=[far(p) for p in co]
          print(roof, "steel =",r.steel, name, "points", len(co), "more than 0.5 m outside the hall:", sum(x>0.5 for x in d), "furthest", round(max(d),2),"m; z", co[:,2].min().round(2), co[:,2].max().round(2))
      print("   problems:", [p.sentence() for p in W.check(ws)], pr)
