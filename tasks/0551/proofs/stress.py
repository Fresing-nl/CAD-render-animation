import sys, os, multiprocessing as mp, time, importlib.util
spec = importlib.util.spec_from_file_location("qs", "/home/user/CAD-render-animation/fresing_render/core/queue_store.py")
qs = importlib.util.module_from_spec(spec); spec.loader.exec_module(qs)
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t", "queue.json")
def work(k):
    for i in range(60):
        qs.edit(P, lambda d: qs.add(d, {"id": f"{k}-{i}", "project": "x"}))
if __name__ == "__main__":
    for f in os.listdir("t"): os.remove(os.path.join("t", f))
    ps = [mp.Process(target=work, args=(k,)) for k in range(6)]
    t=time.time(); [p.start() for p in ps]; [p.join() for p in ps]
    print("jobs", len(qs.read(P)["jobs"]), "of", 360, "in", round(time.time()-t,2), "s", os.listdir("t"))
