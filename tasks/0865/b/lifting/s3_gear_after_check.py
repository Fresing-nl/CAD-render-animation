"""Check the path (green slings), then shorten the legs so that they stand flat: what do check, sheet and gear say?"""
from common import *
sc=T._new(None); c=crane(sc,"AT-40"); L=BL.plan(sc)
ld=box(sc,4.0,(8.0,0.0,0.0),size=(3.0,2.4,1.0),leg=4.0); lift(sc,c,ld,2.0)
h=BL.hook_world(sc,c); assert LP.propose(sc,c,ld,point=(h[0],h[1]+3.0,0.0)).ok
def sheet():
    st=LP.stale(sc); print({r.id:(r.status,r.value,r.words) for r in PL.sheet_rows(sc,c,ld,PL.units(sc),not st) if r.id in("C2","C3","C4")},"| check out of date",st,"| hang out of date",RG.stale(sc,ld),flush=True)
LP.check(sc,c,ld); print("checked:"); sheet(); print("gear",ld.sling,ld.shackle)
for p in ld.points: p.length=2.05
up(); print("the four legs typed 2.05 m:"); sheet()
LP.check(sc,c,ld); print("Check pressed again:"); sheet()
LP.forget(); LP.check(sc,c,ld); print("the app started again, then Check:"); sheet()
try: RG.hang(sc,c,ld); up(); LP.check(sc,c,ld); print("hung again + checked:"); sheet()
except Exception as e: print("  hang again:",e)
