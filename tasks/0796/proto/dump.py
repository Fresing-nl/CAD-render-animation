"""python dump.py <rock|wheels> <out.pkl> – the patch and the things' path, to try the solver without Blender."""
import sys, pickle, scenes, numpy as np
sc, W, i = getattr(scenes, sys.argv[1])()
p = W.p
pickle.dump(dict(x0=p.x0, y0=p.y0, dx=p.dx, bed=p.b0, surf=p.app, u0=p.u0, v0=p.v0, fps=p.fps,
                 bodies=[(b.name, b.wheel, b.P if hasattr(b, 'P') else b.points) for _n, b in W.things], path=W.path, start=W.start, edge=W.edge_app),
            open(sys.argv[2], 'wb'))
