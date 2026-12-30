"""A checked lift path; then ANOTHER machine's boom is moved into the load's way by its joints. Is the check still 'valid'?"""
from common import *
sc=T._new(None); c=crane(sc,"AT-40"); L=BL.plan(sc)
ld=box(sc,3.0,(9.0,0.0,0.0)); lift(sc,c,ld,3.0)
d=crane(sc,"AT-40",(18.0,9.0,0.0),0.0); L.crane_index=0
h=BL.hook_world(sc,c); assert LP.propose(sc,c,ld,point=(h[0],h[1]+5.0,0.0)).ok
def ck(): LP.check(sc,c,ld); r=rows(sc); return r["CLR"]
base=ck(); print("checked: clearance",base,"out of date:",LP.stale(sc),flush=True)
keep=L.path_result
a=BL.hook_to(sc,d,(h[0],h[1]+2.5,4.0)); up(); print("the other crane's hook put in the load's way:",a.ok,a.reason, BL.hook_world(sc,d).round(2), "load's hook", BL.hook_world(sc,c).round(2))
st=LP.stale(sc); w=[r.words for r in PL.sheet_rows(sc,c,ld,PL.units(sc),not st) if r.id=="CLR"]
print("check out of date:",st,"| the sheet prints:",w)
print("Check pressed again:",ck())
LP.forget(); LZ.forget(); print("the app started again, then Check:",ck())
