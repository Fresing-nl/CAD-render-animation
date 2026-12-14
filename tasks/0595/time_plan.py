import json, sys, time, cProfile, pstats
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "tools", "inventor", "prototype"))
import motion_plan as mp
if "--fast" in sys.argv: import fast_plan; sys.argv.remove("--fast")
t0 = time.time(); d = json.load(open(sys.argv[1])); t1 = time.time()
if len(sys.argv) > 2:
    cProfile.run("p = mp.plan(d)", "plan.prof")
    pstats.Stats("plan.prof").sort_stats("cumtime").print_stats(12)
else:
    p = mp.plan(d)
t2 = time.time()
print(json.dumps({"read_s": round(t1-t0, 2), "plan_s": round(t2-t1, 2), "joints": len(p["joints"]), "notes": len(p["notes"]), "left_out": len(p["left_out"])}))
for j in p["joints"][:20]: print(" ", j["name"], j["type"], j["limits"])
for n in p["notes"][:8]: print(" note", n[:150])
