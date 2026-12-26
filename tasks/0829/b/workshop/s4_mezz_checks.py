"""What a mezzanine / stair is let through with: other decks, stairs, inner rooms, a re-entrant corner, doors"""
from _c import *
from fresing_render.core import workshop as W, workshop_mezz as MZ
from s3_steel_L import lroom
def say(t, ws): print(t, "->", [(p.code, p.stops) for p in W.check(ws)] or "no problem said")
def hall(w=30,d=20,e=9):
    ws=W.rectangle(w,d,eaves=e,roof="flat",doors=False); return ws, ws.rooms[0]
def mz(i,x,y,l,dp,deck=3.2,edge="front",at=0,run="out",turn=0.0): return {"id":i,"x":x,"y":y,"length":l,"depth":dp,"turn":turn,"deck":deck,"stairs":[{"edge":edge,"at":at,"width":1.0,"run":run}],"rails":"free"}
ws,_=hall(); print("clean:"); ws.mezzanines=[mz("m1",15,17,10,4)]; say(" one deck",ws)
ws.mezzanines=[mz("m1",15,12,10,5),mz("m2",17,13,10,5,3.4)]; say("two decks 0.2 m apart in height, one through the other",ws)
ws.mezzanines=[mz("m1",15,17,10,4),mz("m2",15,11,10,4,3.2,"right")]; say("m1's stair comes down through the deck m2",ws)
ws.mezzanines=[mz("m1",15,17,10,4)]; P=MZ._Placed(W._Topo(ws),MZ.Mezz(ws.mezzanines[0])); print("   m1's stair footprint y", [round(q[1],2) for q in MZ.stair_outline(P,ws.mezzanines[0]["stairs"][0])], " m2 deck y 9..13")
# an office room standing in the hall, 4 m high, deck over/through it
ws,_=hall(); n=[ws.add_node(*p) for p in ((16,8),(22,8),(22,13),(16,13))]
for i in range(4): ws.add_wall(n[i],n[(i+1)%4],0.15,sync=False)
ws.sync_rooms(); small=min(W.layout(ws),key=lambda i:i.area).room; small.eaves=4.0; print("rooms",[ (i.room.id,round(i.area)) for i in W.layout(ws)])
ws.mezzanines=[mz("m1",13,14,12,6,3.2,"left")]; say("deck at 3.2 m through the walls of a 4 m high office in the hall",ws)
L=lroom("none"); L.mezzanines=[mz("m1",13,11,12,12,3.2,"left")]
print("L hall corners in the room:",[W._point_in([(0,0),(30,0),(30,10),(12,10),(12,24),(0,24)],*c) for c in MZ._Placed(W._Topo(L),MZ.Mezz(L.mezzanines[0])).corners()])
L.mezzanines=[dict(mz("m1",12.5,9.5,9,9,3.2,"left"),turn=135.0)]; pl=MZ._Placed(W._Topo(L),MZ.Mezz(L.mezzanines[0])); say(f"L hall, turned deck {[tuple(round(v,1) for v in c) for c in pl.corners()]}",L)
L.mezzanines=[dict(mz("m1",10,8,8,6,3.2,"left"),turn=-45.0)]; pl=MZ._Placed(W._Topo(L),MZ.Mezz(L.mezzanines[0])); say(f"L hall, deck {[tuple(round(v,1) for v in c) for c in pl.corners()]} with the inner wall corner (12, 10) under it: {W._point_in(pl.corners(),12,10)}",L)
ws,_=hall(); o=ws.add_opening("wCD",15,"roller",width=4,height=4.5); 
w=ws.wall("wCD"); print("roller 4 x 4.5 in the wall at y",ws.nodes[w.a][1]); ws.mezzanines=[mz("m1",15,17.3,10,5,3.2)]; say("deck at 3.2 m right across a 4.5 m roller door",ws)
# flights
bad=[(d/100,MZ.stair_steps(d/100,1.0)) for d in range(180,1201,5)]
worst=[]
for d,s in bad:
    zs=[d]+[t[2] for t in s["treads"]]+[0.0]; L_=[i for i,t in enumerate(s["treads"]) if t[1]-t[0]>=0.8-1e-9]
    cut=[0]+[i+1 for i in L_]+[len(zs)-1]; f=max(zs[a]-zs[b] for a,b in zip(cut[:-1],cut[1:]))
    if f>(4.0 if not L_ else 3.0)+1e-6: worst.append((d,round(f,3)))
print("decks whose longest flight is over 3 m (with landings):",worst[:8],"…",len(worst),"of",len(bad))
