import os, builtins, importlib.util
spec = importlib.util.spec_from_file_location("qs", "/home/user/CAD-render-animation/fresing_render/core/queue_store.py")
qs = importlib.util.module_from_spec(spec); spec.loader.exec_module(qs)
import tempfile; P = os.path.join(tempfile.mkdtemp(), "queue.json")
if os.path.exists(P): os.remove(P)
for i in range(3):
    qs.edit(P, lambda d, i=i: qs.add(d, {"id": f"j{i}", "project": "p"}))
print("before", [j["id"] for j in qs.read(P)["jobs"]])
real_open = builtins.open
def busy(path, *a, **k):          # Windows: another program (virus scan, sync) holds the file for > 1 s
    if str(path) == P and (not a or "r" in a[0]): raise PermissionError(32, "in use")
    return real_open(path, *a, **k)
builtins.open = busy
qs.edit(P, lambda d: qs.add(d, {"id": "new", "project": "q"}))
builtins.open = real_open
print("after ", [j["id"] for j in qs.read(P)["jobs"]])
# truncated file (power loss after replace without fsync)
open(P, "w").close()
qs.edit(P, lambda d: qs.add(d, {"id": "x", "project": "q"}))
print("after empty file:", [j["id"] for j in qs.read(P)["jobs"]])
