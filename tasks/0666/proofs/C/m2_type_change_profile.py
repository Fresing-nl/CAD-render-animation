"""M2: where an ocean-type change goes at N extra parts (cProfile, top 25 by cumulative time).
Run: ~/venv/bin/python tasks/0666/proofs/C/m2_type_change_profile.py [N] [type]"""
import cProfile, io, os, pstats, sys, time
sys.argv = [sys.argv[0]] + sys.argv[1:]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 25000
TYPE = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = [sys.argv[0], str(N)]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "m1_hs_typing_25k.py")).read().split("for label, fn in")[0]
exec(compile(src, "m1", "exec"))
items = [i.identifier for i in s.sea.bl_rna.properties["type"].enum_items]
print("M2 types:", items)
tid = TYPE or items[3]
pr = cProfile.Profile()
t = time.perf_counter()
pr.enable(); s.sea.type = tid; bpy.context.view_layer.update(); pr.disable()
print(f"M2 {N} parts, type -> {tid}: {time.perf_counter() - t:.2f} s")
out = io.StringIO(); pstats.Stats(pr, stream=out).sort_stats("cumulative").print_stats(28); print(out.getvalue()[:6000])
