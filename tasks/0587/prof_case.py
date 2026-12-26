"""Task 0587: cProfile of one tour set's clash check (call counts: how many NumPy calls, how big)."""
import cProfile, os, pstats, sys, io
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2]]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "run_solver.py")).read().replace("for sid in sys.argv[2:]:", "for sid in []:")
g = {"__file__": os.path.join(here, "run_solver.py"), "__name__": "x"}
exec(compile(src, "run_solver.py", "exec"), g)
import bpy
from fresing_render.blender import animation, clash, tour
sid = sys.argv[2]
folder = os.path.join(g["work"], "tour")
tour.build_all(folder, "9.9.9", only=(sid,))
tour.open_set(folder, "9.9.9", sid)
sc = bpy.context.scene
a = sc.fresing.animations[0]
animation.bake(sc, a)
pr = cProfile.Profile()
pr.enable()
clash.check(sc, store=False)
pr.disable()
s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("tottime").print_stats(30)
print(s.getvalue())
