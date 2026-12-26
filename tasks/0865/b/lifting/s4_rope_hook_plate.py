"""KB-50: the rope's hook carries 3.8 t. The user picks 'On the rope' for more, or makes the load heavier after hanging it: what is red?"""
from common import *
sc=T._new(None); c=crane(sc,"KB-50"); L=BL.plan(sc); print({b["name"]:b.get("wll") for b in HC.blocks(c)})
def live(ld): return {r.id:(r.status,None if r.use is None else round(r.use,2),r.words[:150]) for r in LP.live_rows(sc,c,ld,force=True) if r.id in("C1","C10","HOOK","C2","C3")}
ld=box(sc,3.4,(3.0,6.8,0.0),leg=1.2); print("wanted fixed",HC.wanted(sc,c,ld)); lift(sc,c,ld); print("3.4 t hangs on:",HC.words(c)); print(live(ld),flush=True)
ld.mass_t=5.0; up(); print("made 5 t while it hangs:",HC.words(c)); print(live(ld))
RG.hang(sc,c,ld); up(); print("hung again:",HC.words(c)); print(live(ld)); print(PL.rigging_words(ld))
BL.set_down if 0 else RG.set_down(sc,ld,c); up(); a=BL.hook_to(sc,c,BL.above_load(sc,ld,rigging=True,crane=c),ld); print("set down, Above the load:",a.ok,a.reason,HC.words(c),HC.in_use(c))
