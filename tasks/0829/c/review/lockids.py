"""0779: the Client view and the review buttons; a test move + save. 0776: ids after copy / paste, delete + undo-like re-add, model update. 0784: S7 / undo."""
from _env import *
from fresing_render.blender import build, copy as cp, lock, reimport
head("L1 review buttons in the Client view")
sc = make("crane"); M.refresh(sc); k = next(r["key"] for r in M.S["rows"] if r["name"] == "Boom")
M.go(bpy.context, k); 
try: M.mark(sc)
except Exception as e: print(e)
P.example(sc); n_wait = len(P.waiting()); print("  waiting cards", n_wait)
fps = {"rot": sc.fresing.joints["Boom"].rot_max}
workspaces.switch(sc, "client"); print("  locked", workspaces.locked(sc)); M._clean() if False else None
M.refresh(sc); print("  marks/remarks shown:", [ (r["mark"], len(r["checks"])) for r in M.S["rows"]][:3])
import inspect
from fresing_render.blender import ops_review
for c in ops_review.CLASSES:
    if not issubclass(c, bpy.types.Operator): continue
    print("  ", c.bl_idname, "| client view:", getattr(c, "fr_client_view", "-")[:70], "| poll ok:", end=" ")
    try: print(bool(c.poll(bpy.context)) if hasattr(c, "poll") else "always")
    except Exception as e: print(type(e).__name__, e)
def t(name, f):
    try: print("  ", name, "->", f())
    except Exception as e: print("  ", name, "-> refused:", type(e).__name__, str(e)[:120])
M.go(bpy.context, k)
t("mark", lambda: M.mark(sc)); t("try", lambda: M.try_value(sc, "rot_max", "50")); t("accept", lambda: P.accept(sc, P.waiting()[0]["id"])); t("skip", lambda: P.skip(sc, P.waiting()[0]["id"]))
md = M.model(sc); print("  card model keys/words:", {a: b for a, b in (md or {}).items() if isinstance(b, (str, bool, int)) and b})
print("  start move", M.start_move(sc)); print("  boom", joints.get_value(sc.fresing.joints["Boom"]))
bpy.ops.wm.save_mainfile(); print("  after save boom", joints.get_value(sc.fresing.joints["Boom"]), "rot_max same", sc.fresing.joints["Boom"].rot_max == fps["rot"])

head("I1 ids after Paste of the model beside itself")
sc = make("crane"); root = build.model_roots(sc)[0]; M.refresh(sc); M.go(bpy.context, M.S["rows"][0]["key"]); M.mark(sc)
bpy.ops.wm.save_mainfile(); print("  joints before", [(j.name, R.id_of("joint", j)) for j in sc.fresing.joints])
bpy.ops.fresing.copy(names=root.name); bpy.ops.fresing.paste(open_place=False); bpy.ops.wm.save_mainfile()
ids = [(j.name, R.id_of("joint", j)) for j in sc.fresing.joints]; print("  after", ids, "all different:", len({i for _n, i in ids}) == len(ids))
seen = {}
for o in sc.objects:
    v = o.get("fr_id")
    if v: seen.setdefault(v, []).append(o.name)
print("  part ids twice:", {a: b for a, b in seen.items() if len(b) > 1}); M._clean(); M.refresh(sc); print("  marks", [(r["name"], r["mark"], r["why"]) for r in M.S["rows"] if r["mark"]])

