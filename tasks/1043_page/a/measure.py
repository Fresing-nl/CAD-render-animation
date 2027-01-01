"""venv python tasks/1043_page/a/measure.py [animation]
Use the generated meshes, before film grain and motion blur.
"""
from pathlib import Path
import runpy
import sys
import time

import bpy
import numpy as np

draw = runpy.run_path(str(Path(__file__).with_name("draw.py")))


def edge(line):
    delta = np.diff(line.astype(float), axis=0)
    length = np.linalg.norm(delta, axis=1)
    unit = delta[length > 1.e-6]/length[length > 1.e-6, None]
    turn = np.arccos(np.clip(np.sum(unit[1:]*unit[:-1], axis=1), -1, 1))
    return f"{length.max():.2f} / {np.degrees(turn.max()):.1f}"


def edges():
    print("Water | Right shoulder | Right margin | Left margin | Left shoulder | Lip | Toe")
    print("---|---|---|---|---|---|---")
    for view in ["peat", "brook", "lowland", "gravel", "tail", "steps", "fan", "fork", "veil", "plunge",
                 "slide", "strands", "block", "curtain"]:
        r, _, _ = draw["site"](view, (1., 6.))
        bed, wet = [r.meshes[k]["V"].reshape(len(r.s), -1, 3) for k in ("bed", "water")]
        # Above and below a drop are separate edges. The cliff itself is measured across.
        spans = [slice(None)]
        ends = []
        if r.drops:
            d, = r.drops
            i, j = np.searchsorted(r.s, [d.along, d.toe])
            spans = [slice(None, i+1), slice(j, None)]
            ends = [edge(wet[k]) for k in (i, j)]
        else:
            ends = ["–", "–"]
        print(view, *[" · ".join(edge(line[k]) for k in spans)
                      for line in (bed[:, 0], wet[:, 0], wet[:, -1], bed[:, -1])], *ends, sep=" | ")


def animation():
    """Watch the actual evaluated geometry at every frame. Loose padding
    vertices do not contribute to any surface or to the point count.
    """
    draw["fresing_render"].register()
    sc, ob, _, points = draw["scene"]("fan", 320, 2)
    draw["player"]._look(ob, "water", None)
    draw["river_look"].rings(ob)
    assert sc.render.fps == 25
    counts = []
    start = time.perf_counter()
    for frame in range(1, 251):
        sc.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        row = []
        for obj in [ob, *points]:
            evaluated = obj.evaluated_get(graph)
            geometry = evaluated.evaluated_geometry()
            cloud = geometry.pointcloud
            mesh = evaluated.data
            vertices = cloud.points if cloud else mesh.vertices
            co = np.empty(3*len(vertices), "f")
            vertices.foreach_get("co", co)
            assert np.isfinite(co).all()
            row.append(len(vertices) if cloud else len(mesh.polygons))
        counts.append(row)
    print("250 frames", time.perf_counter()-start)
    counts = np.asarray(counts)
    print("water / drops / splash / mist")
    print("min", counts.min(0), "max", counts.max(0))
    print("max adjacent change", np.abs(np.diff(counts, axis=0)).max(0))
    assert counts.min() > 0 and np.all(np.ptp(counts, axis=0) > 0)
    draw["fresing_render"].unregister()


if __name__ == "__main__":
    animation() if "animation" in sys.argv else edges()
