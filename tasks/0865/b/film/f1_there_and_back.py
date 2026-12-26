"""And back again on random ways out (3 lead motions, overlapping, partial, with pauses, stops, jumps, a second lead motion on the same joint): is the machine back where the film found it, is the way back the way out in a mirror, does a second click add nothing?"""
from common import *
import random
from fresing_render.blender import lead_motions as LM
from fresing_render.blender.tour_sets import film_shots as F
from fresing_render.core import lead_motions as LC
sc=fresh("test_mill_cabinet.step"); F.set_up(sc); s=sc.fresing; a=s.animations[F.FILM_ANIM]; s.animations_index=0
LM.add(sc,"Set up",rows=[LC.Row("Table",0,-0.10,0,50),LC.Row("Spindle",0,0.02,50,100)],seconds=3.0)
NAMES=("Table","Spindle","Door left","Door right"); J=[joints.find(sc,n) for n in NAMES]
def at(f): sc.frame_set(int(f),subframe=f-int(f)); return np.array([joints.get_value(j) for j in J])
EAS=[e.identifier for e in a.blocks[0].bl_rna.properties["easing"].enum_items]; print("easings",EAS)
rng=random.Random(8652); t0=time.time(); bad=0; n=0
while time.time()-t0<70 and n<60:
    n+=1; animation.clear_keys(sc); a.blocks.clear(); pos={}; t=rng.choice((0,.5)); same=rng.random()<.3; txt=[]
    for k in range(rng.randint(1,5)):
        lm=rng.choice([x for x in s.lead_motions if same or x.name!="Set up"]); p0=pos.get(lm.name,0.0); p1=rng.choice([x for x in (0,25,50,60,100) if x!=p0])
        dur=rng.choice((.6,1.,2.)); b=LM.add_step(sc,a,lm,p0,p1,start=t,seconds=dur,use_from=bool(pos) and rng.random()<.7); b.easing=rng.choice(EAS); pos[lm.name]=p1
        txt.append(f"{lm.name} {p0:g}>{p1:g} @{t:g}+{dur:g} {b.easing}"); t+=dur*rng.choice((1.,1.,.5,1.5))
        if any(x.split(" @")[0].startswith(lm.name) for x in txt[:-1]): t=max(t,b.start+dur)
    out_end=max(animation.block_end(b) for b in a.blocks); m=len(a.blocks)
    lab=LM.and_back(sc,a); again=LM.and_back(sc,a)
    r=animation.bake(sc,a); fps=int(a.fps); first,last=at(1),at(r["frames"]); off=np.abs(first-last).max()*1000
    steps=[b for b in a.blocks]; jump=max(np.abs(at(f+1)-at(f)).max() for f in range(int(out_end*fps),r["frames"]))*1000
    if off>.05 or again or r["warnings"]:
        bad+=1; print(f"#{n} same joint twice={same}: ends {off:.1f} mm from where it began; second click {again}; {txt} -> {lab}; {r['warnings']}",flush=True)
print(n,"films,",bad,"with a remark")
