"""0780: cards accepted after the project changed; an accept that fails half way."""
from _env import *
from fresing_render.blender import render
def tryacc(sc, card):
    try: c = P.accept(sc, card); print("  accept: done;", [r["said"] for r in c["records"]], c["notes"])
    except P.No as e: print("  accept refused (No):", str(e)[:300])
    except Exception as e: print("  accept RAISED", type(e).__name__, str(e)[:300])
def J(sc): return [(j.name, j.kind, round(joints.get_value(j),3)) for j in sc.fresing.joints]
def call(s, t, a):
    out = helper.call(s, t, a); print("  call", t, "->", str({k:v for k,v in out.items() if k in ("card","state","refused","why")})[:300]); return out
def film(sc):
    a = sc.fresing.animations["Boom up"]; sc.fresing.animations_index = sc.fresing.animations.find("Boom up")
    animation.bake(sc, a); print("  film built:", animation.has_keys(sc), "steps of undo", len(STEPS))

head("C1 a joint card; the user names a joint the same meanwhile; the film is built; Accept")
sc = make("crane"); s = ses(sc)
out = call(s, "add_joint", {"name":"Swing","kind":"ROTATE","parts":["TROLLEY.ASM"],"axis":"pin:BOOM.PIN","plus":"up"})
if "card" in out:
    sc.fresing.joints["Trolley"].name = "Swing"; film(sc)
    tryacc(sc, out["card"]); print("  film still built:", animation.has_keys(sc), "undo steps", STEPS, "card", P.S["cards"][out["card"]]["state"])


head("C2 every light look and surroundings card: accepted, or refused after it was written?")
sc = make("crane"); s = ses(sc)
LK = next(t for t in H.TOOLS if t.name == "light_look").schema["properties"]["look"]["enum"]
def st(): f = sc.fresing; return (f.background, f.lighting, f.floor, round(f.sun_elevation,3), round(f.light_strength,3), tuple(round(x,3) for x in f.background_color))
import io, contextlib
def step(tool, a):
    was = st(); n = len(STEPS)
    with contextlib.redirect_stdout(io.StringIO()): out = helper.call(s, tool, a)
    if "card" not in out: print("  ", tool, a, "no card:", str(out)[:160]); return
    try: P.accept(sc, out["card"]); r = "accepted"
    except P.No as e: r = f"REFUSED: {e}"
    if r != "accepted": print("  ", tool, a, "|", r[:200], "| changed all the same:", was != st(), "undo steps", len(STEPS) - n)
for l in LK: step("light_look", {"look": l})
for w in ("COLOR","SKY","SEA","DECK","QUAY","FACTORY"): step("surroundings", {"where": w})
for h in (0, -20, 5, 89, 120, 400): step("surroundings", {"where":"SKY","sun_height":h})
for l in LK: step("light_look", {"look": l})
print("  done", len(LK), "looks", len(STEPS), "steps")

head("C3 a part hidden from a card while the film is built, then Stop / Build again")
sc = make("crane"); s = ses(sc); film(sc)
out = call(s, "hide_parts", {"parts":["COVER"]})
if "card" in out:
    tryacc(sc, out["card"])
    cov = [o for o in helper.meshes(sc, helper.objects(sc, "COVER"))]
    print("  hidden after Accept:", [o.hide_render for o in cov]); animation.clear_keys(sc); print("  after Stop:", [o.hide_render for o in cov], "card says", P.S["cards"][out["card"]]["state"])
    logic.set_hidden_many(cov, False); film(sc); logic.set_hidden_many(cov, True); animation.clear_keys(sc); print("  by hand the same way:", [o.hide_render for o in cov])

head("C4 an old conversation after another project was opened")
sc = make("crane", name="first"); s = ses(sc); call(s, "hide_parts", {"parts":["COVER"]}); n1 = sc.name
sc2 = make("crane", name="second"); print("  scene names", n1, sc2.name)
P._on_load()
out = call(s, "hide_parts", {"parts":["COVER"]}); print("  project now:", os.path.basename(bpy.data.filepath), "- the old session made a card in it:", "card" in out)

head("C5 joint card made at rest; the boom stands at 20 deg at Accept: same axis?")
def ax(sc, n):
    o, d = joints.axis_world(sc.fresing.joints[n]); return [round(x,4) for x in (*o, *d)]
res = []
for deg in (0, 20):
    sc = make("crane"); s = ses(sc); joints.remove(sc, sc.fresing.joints["Trolley"]) if hasattr(joints, "remove") else None
    out = call(s, "add_joint", {"name":"Trol","kind":"SLIDE","parts":["TROLLEY.ASM"],"axis":"along:BOOM","plus":"away:BOOM.PIN","rides_on":"Boom","low":0,"high":1000})
    joints.set_value(sc.fresing.joints["Boom"], rad(deg)); bpy.context.view_layer.update()
    if "card" in out: tryacc(sc, out["card"])
    joints.set_value(sc.fresing.joints["Boom"], 0.0); bpy.context.view_layer.update()
    if "Trol" in sc.fresing.joints:
        j = sc.fresing.joints["Trol"]; a0 = ax(sc, "Trol"); joints.set_value(j, 0.5); bpy.context.view_layer.update()
        print("  boom at", deg, "axis with boom at 0:", a0)
