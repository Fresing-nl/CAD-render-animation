"""Real 3D water (way b): Newton's own example "MPM Water Dam Break" at several sizes, on this PC's card. Plain Python,
no Blender. python water3d.py <out folder> [--cpu --cells 0.2 --frames 3]"""
import argparse, json, os, sys, time
ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--cpu", action="store_true")
ap.add_argument("--cells", default="0.1,0.07,0.05,0.035")
ap.add_argument("--frames", type=int, default=30)
A = ap.parse_args()
L = []


def say(t=""):
    print(t, flush=True)
    L.append(t)
    with open(os.path.join(A.out, "results 3D water.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


import warp as wp                                       # noqa: E402
wp.config.quiet = True
wp.init()
if not A.cpu and not wp.is_cuda_available():
    say("Real 3D water: no NVIDIA card that it can use (or its driver is too old).")
    sys.exit(0)
wp.set_device("cpu" if A.cpu else "cuda:0")
import newton                                           # noqa: E402
from newton.examples.mpm import example_mpm_water_dam_break as ex     # noqa: E402

rows = []
say(f"Real 3D water: Newton {newton.__version__}, its own example (2 x 1 x 1 m of water falls into a 4 x 1 m tank)")
say(f"{'cells':>8}{'drops':>12}{'water ms':>11}{'skin ms':>10}{'pict./s':>9}{'memory MB':>11}{'triangles':>11}")
for c in [float(x) for x in A.cells.split(",")]:
    try:
        d = wp.get_device()
        a = ex.Example.create_parser().parse_args(["--fps", "24", "--substeps", "4", "--voxel-size", str(c)])
        e = ex.Example(newton.viewer.ViewerNull(), a)
        for _ in range(2):
            e.step()
            e.render()
        wp.synchronize()
        tw = ts = 0.0
        for _ in range(A.frames):
            t = time.perf_counter()
            e.step()
            wp.synchronize()
            t1 = time.perf_counter()
            e.render()
            wp.synchronize()
            tw, ts = tw + t1 - t, ts + time.perf_counter() - t1
        w, s = 1e3 * tw / A.frames, 1e3 * ts / A.frames
        mem = (d.total_memory - d.free_memory) / 1e6 if d.is_cuda else 0
        row = dict(cell_cm=c * 100, drops=int(e.model.particle_count), water_ms=w, skin_ms=s, memory_mb=mem, triangles=int(e.surface_triangle_count))
        rows.append(row)
        say(f"{c * 100:>5.1f} cm{row['drops']:>12,}{w:>11.1f}{s:>10.1f}{1000 / (w + s):>9.1f}{mem:>11,.0f}{row['triangles']:>11,}")
        del e
    except Exception as x:                              # noqa: BLE001
        say(f"{c * 100:>5.1f} cm: did not work – {type(x).__name__}: {str(x)[:200]}")
json.dump(rows, open(os.path.join(A.out, "results 3D water.json"), "w"), indent=1)
