import os, time, importlib.util
spec = importlib.util.spec_from_file_location("qs", "/home/user/CAD-render-animation/fresing_render/core/queue_store.py")
qs = importlib.util.module_from_spec(spec); spec.loader.exec_module(qs)
for n in (20, 60, 150):
    P = os.path.abspath(f"t3/q{n}.json"); os.makedirs("t3", exist_ok=True)
    if os.path.exists(P): os.remove(P)
    def fill(d):
        for i in range(n):
            qs.add(d, {"id": f"{i:08x}", "project": f"C:/Projects/p{i%3}/model {i%3}.blend", "name": "model", "session": "abcd",
                       "blend": "C:/r/_queue/copies/2026-12-05_220000_abc123/model.blend", "kind": "STILL", "shot": "Shot 1",
                       "animation": "", "camera": "Camera", "quality": "final", "watermark": False, "scheme": "", "piece": [],
                       "label": "Image: Shot 1", "size": [1920, 1080], "out_dir": "C:/Users/x/Renders/model", "also_dir": "",
                       "message": "Waiting"})
    qs.edit(P, fill)
    projs = [j["project"] for j in qs.read(P)["jobs"]]
    t = time.perf_counter()
    for row in range(n):                      # one redraw of the list: per row several_projects + 2 store reads
        seen = []
        for p in projs:
            if not any(qs.same_project(p, q) for q in seen):
                seen.append(p)
                if len(seen) > 1: break
        qs.find(qs.read(P), f"{row:08x}"); qs.find(qs.read(P), f"{row:08x}")
    print(n, "jobs:", round((time.perf_counter() - t) * 1000, 1), "ms per list redraw")
