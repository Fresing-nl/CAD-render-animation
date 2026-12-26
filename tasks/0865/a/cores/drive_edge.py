"""A drive's edges: one frame, odd fps, wait / spin / reverse, wheels' roll coming back to 0 after the same way back, store -> load of a spin; a rig in mm."""
from _here import say
import json, math
import numpy as np
from fresing_render.core import drive as D, drive_plan as P, drive_models as M, drive_car as C, drive_trailer as TR
for kind, name in (("car", "Car"), ("truck", "Truck, three axles"), ("crane", "Crane, five axles"), ("forklift", "Forklift")):
    m = M.make(kind, name)
    pts = np.array([(0, 0), (12, 0), (24, 4), (34, 14)], float); a = D.Piece(points=pts, start_dir=(1.0, 0.0))
    A = P.plan(D.Drive(kind, name, [a]), m, 25.0)
    n = 40; back = D.Piece(points=np.column_stack([A.x, A.y])[::-1][np.linspace(0, len(A) - 1, 14).astype(int)], reverse=True)
    d = D.Drive(kind, name, [a, back], ""); e = D.from_data(json.loads(json.dumps(D.to_data(d))))
    for fps in (25.0, 29.97, 1.0):
        T = P.plan(e, m, fps); w = C.wheels(m, T)
        say(f"{name} out and back {fps} fps: ends {math.hypot(T.x[-1] - T.x[0], T.y[-1] - T.y[0]):.2f} m, heading {math.degrees(T.heading[-1] - T.heading[0]):.2f} deg from the start; wheels end at {[round(float(w.of(q)[1][-1]), 3) for q in w.names][:4]} rad of {max(np.abs(w.of(q)[1]).max() for q in w.names):.1f}; notes {T.notes[:1]} {w.notes[:1]}")
    s = P.plan(D.Drive(kind, name, [D.Piece(kind="wait", seconds=0.0)]), m, 25.0) if 1 else None
    say("  a wait of 0 s:", len(s), "frames; wheels", C.wheels(m, s).of(C.wheels(m, s).names[0]))
