"""0776 / 0777 / 0779: the review folder after Save As, over another project's folder, broken files; ids after paste / undo."""
from _env import *
import shutil, json
from fresing_render.blender import states
def mark(sc, name="Boom"):
    M.refresh(sc); k = next(r["key"] for r in M.S["rows"] if r["name"] == name and r["kind"] == "joint")
    M.go(bpy.context, k)
    try: M.mark(sc); print("  mark: said", repr(M.S["said"]))
    except Exception as e: print("  mark refused:", type(e).__name__, str(e)[:200])
    M.close()
def marks(sc): M.refresh(sc); return {r["name"]: r["mark"] for r in M.S["rows"] if r["mark"]}, "line:", M.S["no_store"]
def files(p): return {f: open(os.path.join(p, f)).read().count("\n") for f in os.listdir(p) if f.endswith(".frreview")}, json.load(open(os.path.join(p,"project.json")))["project"]

head("F1 Save As under a new name: the marks, and the line that says where they are")
sc = make("crane", name="crane"); mark(sc); A = R.folder(); print("  before", marks(sc))
B = os.path.join(os.path.dirname(A), "crane v2.blend"); bpy.ops.wm.save_as_mainfile(filepath=B); M._clean(); sc = bpy.context.scene
print("  after Save As", marks(sc)); mark(sc, "Trolley"); print("  after one new mark", marks(sc)); print("  state says:", repr(R.state(sc)["says"]))

head("F2 Save As over the place of another project that has review notes")
sc = make("crane", name="other"); mark(sc, "Trolley"); OF = R.folder(); other = bpy.data.filepath
R._WHO.update(id="w-0829abcd")
sc = make("crane", name="mine"); mark(sc)
print("  other's folder before", files(OF))
bpy.ops.wm.save_as_mainfile(filepath=other); M._clean(); sc = bpy.context.scene
print("  the list says", marks(sc)[2]); mark(sc)
M.refresh(sc)
j = sc.fresing.joints["Boom"]; RT.open_try(sc, "joint", j, "rot_max", rad(30)); r = RT.apply_try(sc); print("  Apply: not written?", repr(r.get("not_written")))
print("  other's folder after", files(OF), "this project's id", R.project_id(sc))

head("F3 a new project saved under the name of a deleted one: its old folder is still there")
sc = make("crane", name="job"); mark(sc); F = R.folder(); path = bpy.data.filepath; keep = tempfile.mkdtemp(dir=TMP); shutil.copytree(F, os.path.join(keep, "f"))
os.remove(path)
sc = make("crane", name="tmp"); bpy.ops.wm.save_as_mainfile(filepath=path); M._clean(); sc = bpy.context.scene
print("  a new project, never checked:", marks(sc), "id", R.project_id(sc))

head("F4 broken files: half last line, a deep line, a folder that cannot be read or written")
sc = make("crane", name="brk"); mark(sc); st = R.store(sc); f = st.my_file
with open(f, "ab") as fh: fh.write(b'{"e":"check","id":"x"')
print("  half line:", marks(sc)); mark(sc, "Trolley"); print("  then a mark:", marks(sc), RS.Store(R.folder(), R.who()).read().says())
with open(f, "ab") as fh: fh.write(b'{"e":"check","id":"x","n":1,"w":"w-0829abcd","a":' + b"["*100000 + b"]"*100000 + b"}\n")
print("  max line", RS.MAX_LINE); print("  deep line:", marks(sc))

head("F3b the new project now carries the deleted one's id")
sc = make("crane", name="tmp2"); print("  own id before", repr(R.project_id(sc))); bpy.ops.wm.save_as_mainfile(filepath=path); M._clean(); sc = bpy.context.scene; M.refresh(sc)
print("  after only looking at the list:", R.project_id(sc), "| old folder's id", json.load(open(os.path.join(F, "project.json")))["project"], "| owner", R.store(sc, make=False).owner())
