"""Random edits: the parts remade in place (maker_workshop._change's own rule) against a fresh build of the same settings"""
from _c import *
import random, copy, collections, time
from fresing_render.core import workshop as W, workshop_mezz as MZ, workshop_marks as MK, workshop_site as S, workshop_presets as P
def sig(p):
    a=p.arrays(); return tuple(np.asarray(a[k]).round(4).tobytes() if np.asarray(a[k]).dtype.kind=="f" else str(a[k]) for k in sorted(a))
bad=collections.Counter(); ex={}; t0=time.time(); n=0
for seed in range(400):
    if time.time()-t0>75: break
    R=random.Random(seed); ws=W.example() if seed%2 else P.builtin("ASSEMBLY",size=(24,16,8)); ws=P._copy(ws)
    S.add_building(ws,"store",(80,10),R.choice((0,30)),R.choice((0,1.5)))
    have={k:sig(v) for k,v in W.parts(ws).items()}; log=[]
    for step in range(8):
        was=W.topology(ws); was_names=set(W.part_names(ws)); kw={}; extra=set(); back=P._copy(ws)
        k=R.choice(["corner","room","mezz","setmezz","rmmezz","mark","level","movebld","rmwall","opening","steel"])
        try:
            if not ws.rooms or not S.buildings(ws): break
            r=R.choice(ws.rooms)
            if k=="corner": i=R.choice(sorted(ws.nodes)); x,y=ws.nodes[i]; ws.move_node(i,x+R.uniform(-1.5,1.5),y+R.uniform(-1.5,1.5)); kw={"node":i}
            elif k=="room": a,v=R.choice([("roof",R.choice(W.ROOFS)),("eaves",R.uniform(5,10)),("pitch",R.uniform(10,25)),("teeth",R.randrange(4)),("saw_flip",True),("ridge","short"),("columns","grid"),("lamps","highbay")]); setattr(r,a,v); kw={"room":r.id}; k+=" "+a
            elif k=="steel": r.steel=R.choice(W.STEELS); kw={"room":r.id}
            elif k=="mezz": m=MZ.new_id(ws); ws.mezzanines.append(MZ.along_wall(ws,r.id,R.choice(("back","front")),4.0,mid=m)); kw={"mezzanine":m}
            elif k in("setmezz","rmmezz"):
                if not ws.mezzanines: continue
                m=R.choice(ws.mezzanines)
                if k=="rmmezz": ws.mezzanines.remove(m)
                else: m["deck"]=R.uniform(2.5,4.5); m["x"]+=R.uniform(-30,30)
                kw={"mezzanine":m["id"]}
            elif k=="mark": m=MK.new_id(ws); x,y=R.choice(list(ws.nodes.values())); ws.markings.append({"id":m,"kind":R.choice(MK.KINDS),"points":[[x,y],[x+5,y+1],[x+3,y+6]]}); kw={"marking":m}
            elif k=="level": b=R.choice(S.buildings(ws)); S.set_level(ws,b,R.choice((0,1,-.5))); kw={"level":b.rooms[0]}
            elif k=="movebld": b=R.choice(S.buildings(ws)); S.move_building(ws,b,R.uniform(-3,3),R.uniform(30,40),R.uniform(-30,30)); kw={"level":b.rooms[0]}
            elif k=="rmwall": w=R.choice(ws.walls); e=(w.a,w.b); ws.remove_wall(w.id); l=[q for q in e if q in ws.nodes]; kw={"node":l[0]} if l else {}
            elif k=="opening": w=R.choice(ws.walls); o=ws.add_opening(w.id,ws.length(w.id)*R.uniform(.3,.7),R.choice(("door","roller"))); kw={"opening":o.id}
        except W.WorkshopError: ws=back; continue
        log.append(k); n+=1
        names=W.changes(ws,was=was,**kw); now=set(W.part_names(ws)); names=(set(names)&now)|(now-was_names)|(now-set(have))
        for q in set(have)-now: have.pop(q)
        have.update({q:sig(v) for q,v in W.parts(ws,only=names).items()})
        fresh={q:sig(v) for q,v in W.parts(ws).items()}
        stale=[q for q in fresh if have.get(q)!=fresh[q]]
        if stale or set(have)!=set(fresh):
            for q in stale: bad[(k.split()[0],q.split()[0])]+=1; ex.setdefault((k.split()[0],q.split()[0],"rmwall" in log),(seed,list(log),q))
            have=fresh
print("edits",n,"stale parts by (edit, part kind):",dict(bad))
for k,v in ex.items(): print(k,v)
