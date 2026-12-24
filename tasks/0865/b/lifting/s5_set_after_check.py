"""A set of the Lifting gear window is put on, hung and the path checked; then a weaker sling is picked in the window. Path check, sheet rows and the sheet's own gear list?"""
from common import *
import test_gear_rating_0833a_app as GA
from fresing_render.blender import gear_nodes as GN, gear_window as GW
def two(w): return GA._two_slings(wll=w,length=2.0)
sc,c,ld=GA._box(4.0,two(5.0),((-1.0,0.0),(1.0,0.0))); GW.put_on(bpy.context,ld); GA._hang(sc,c,ld); up(); L=BL.plan(sc)
h=BL.hook_world(sc,c); assert LP.propose(sc,c,ld,point=(h[0],h[1]-3.0,0.0)).ok
def say(what):
    st=LP.stale(sc); r={r.id:(r.status,r.value,r.words) for r in PL.sheet_rows(sc,c,ld,PL.units(sc),not st) if r.id in("C2","C3","C4")}
    g=PL.gear_of(ld); print(f"{what}: check out of date={st}, hang out of date={RG.stale(sc,ld)}\n   rows {r}\n   gear list: {g.summary}",flush=True)
LP.check(sc,c,ld); say("checked")
g=GN.graph(ld)
for n in g.nodes:
    if n["kind"]=="round_sling": n["wll"]=1.0
GN.set_graph(ld,g); up(); say("both slings 5 t -> 1 t in the window")
LP.check(sc,c,ld); say("Check pressed again")
d=PL.write_pdf(sc,os.path.join("/tmp/claude-0/s/057026957399/scratchpad","p.pdf"),with_picture=False)
import subprocess
try:
    import pypdfium2 as P; t="\n".join(p.get_textpage().get_text_range() for p in P.PdfDocument(d["path"])); print("printed plan:",[x.strip() for x in t.splitlines() if "%" in x or "out of date" in x.lower() or "again" in x][:14])
except Exception as e: print(e)
