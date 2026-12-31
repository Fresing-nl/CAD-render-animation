"""Rebuild the review photographs with the app's Cycles materials. Give shot names to update a subset."""

import json
import math
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def cam(at, aim, lens=38, look="day"):
    return {"at": at, "aim": aim, "lens": lens, "look": look}


def detail(aim, direction, lens=27):
    return cam([a + 3 * d / math.hypot(*direction) for a, d in zip(aim, direction)], aim, lens)


RUNS = [
    (
        {"length": 48, "hull_fill": 35},
        {
            "bow": cam([81, -64, 30], [10, 5, 5], 38),
            "side": cam([25, -94, 14], [10, 0, 6], 43),
            "aft": cam([-59, 58, 27], [6, 5, 5], 37),
            "deck": cam([-4, -5.5, 3.2], [15, -2, 5.3], 25),
            "drive": detail([-16.5, 1.94, 2.52], [0.33, 1, 0.63]),
            "scale": detail([11.5, -6.4, 5.16], [0.73, -1, 0.45]),
            "hinge": detail([21.5, 0, 4.35], [1, -0.72, 0.34]),
            "elbow": detail([28.89, -0.42, 14], [-0.35, -1, 0.74], 20),
            "bucket": detail([33.6, 0, 5.45], [-0.91, -1, 0.01], 19),
            "cab": detail([21.25, 2.54, 5.6], [1, 0.77, 0.24]),
            "bridge": detail([-5.94, 0, 5.62], [-1, 0.05, 0.11], 38),
            "lines": detail([3.2, 8.94, 2.3], [0.08, 0.32, 1], 22),
            "winch": detail([7.5, 6.55, 2.14], [-0.73, -0.84, 0.61]),
            "walk": detail([-19.5, -1.2, 2.2], [-0.85, -1, 0.84]),
            "grey": cam([81, -64, 35], [10, 5, 4], 37, "grey"),
            "dusk": cam([66, 55, 22], [10, 6, 6], 35, "dusk"),
        },
    ),
    ({"length": 48, "hull_scoop": 3}, {"furrow": cam([39, -7.8, -3], [35.5, 0, -6.8], 34, "dry")}),
    ({"length": 35.87, "hull_scoop": 3}, {"small": cam([25, -62, 9], [6, 0, 4], 40)}),
    (
        {"length": 72, "hull_scoop": 19.7, "hull_fill": 67},
        {"large": cam([106, 81, 62], [13, 11, 6], 38), "tip": cam([54, 9, 20], [30, 22, 4], 34)},
    ),
    ({"length": 48, "hull_mode": "astern", "hull_step": 165}, {"step": cam([8, -85, 8], [6, 0, 4], 39, "grey")}),
]


def shoot(spec, shots):
    """The generic open sea crosses a second vessel. Clip both water
    surfaces inside the hold without changing the app or the shared tool.
    """
    from unittest.mock import patch

    sys.path.insert(0, str(ROOT))
    import bpy

    from fresing_render.core import boats
    from fresing_render.core.boats.backhoe_scow import Scow
    from tools import ship_pictures

    sp = boats.new("offshore", design="backhoe_dredger", **spec)
    p = boats.design(sp["design"]).frame.layout(sp).form.plan
    ocean = ship_pictures.sea

    def sea(*args, **kwargs):
        water = ocean(*args, **kwargs)
        graph = water.data.materials[0].node_tree
        make, link = graph.nodes.new, graph.links.new
        pos = make("ShaderNodeNewGeometry").outputs["Position"]
        xy = make("ShaderNodeSeparateXYZ")
        link(pos, xy.inputs[0])

        def op(kind, a, b=None):
            m = make("ShaderNodeMath")
            m.operation = kind
            link(a, m.inputs[0])
            if isinstance(b, (float, int)):
                m.inputs[1].default_value = b
            elif b is not None:
                link(b, m.inputs[1])
            return m.outputs[0]

        def inside(axis, centre, half):
            return op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", xy.outputs[axis], centre)), half)

        mask = op("MULTIPLY", inside(0, p.length / 2 - p.bow, 16.3 * p.g), inside(1, Scow(p).y, 5.45 * p.g))
        surface = next(node for node in graph.nodes if node.type == "OUTPUT_MATERIAL").inputs[0]
        mix = make("ShaderNodeMixShader")
        link(mask, mix.inputs[0])
        link(surface.links[0].from_socket, mix.inputs[1])
        link(make("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[2])
        link(mix.outputs[0], surface)
        return water

    slab = ship_pictures.slab

    def floor(scene, name, box, colour, rough=0.85):
        # The bed belongs to the site, never to the travelling hull. Show
        # the cut in section with the water hidden for the low working view.
        if name != "floor" or "furrow" not in shots:
            return slab(scene, name, box, colour, rough)
        from dataclasses import replace

        import numpy as np

        bed = p.bed - p.water
        base = slab(scene, name, (-3000, 3000, -3000, 3000, bed - 1, bed - 0.02), (0.17, 0.088, 0.035))
        track = [replace(p, scoop=t).point("tooth") for t in np.linspace(p.scoop, 0, 50)]
        ring = p.length / 2 - p.bow
        half = 1.25 * p.k
        top = bed + 0.5 * p.k
        profile = [(ring + x, z - p.water) for x, _, z in track]
        start, end = profile[0][0], profile[-1][0]
        for x0, x1, y0, y1 in ((start - 15, start, -12, 12), (end, end + 15, -12, 12), (start, end, -12, -half), (start, end, half, 12)):
            slab(scene, "Bank", (x0, x1, y0, y1, bed - 0.1, top), (0.27, 0.16, 0.08))
        # Fill up to the sampled cutting edge between the uncut banks.
        from fresing_render.core.boats import ship_kit as K

        strip = K.side("Cut", "sand", [(start, bed - 0.05), (end, bed - 0.05), *reversed(profile)], -half, half)
        mesh = bpy.data.meshes.new("Tooth trace")
        mesh.from_pydata(strip.V.tolist(), [], strip.T.tolist())
        mesh.materials.append(base.data.materials[0])
        scene.collection.objects.link(bpy.data.objects.new("Tooth trace", mesh))
        return base

    with patch.object(ship_pictures, "sea", sea), patch.object(ship_pictures, "slab", floor):
        ship_pictures.main(
            [
                "--design",
                "backhoe_dredger",
                "--out",
                str(HERE),
                "--level",
                "close",
                "--samples",
                os.getenv("SAMPLES", "8"),
                "--width",
                "980",
                "--quality",
                "87",
                "--set",
                json.dumps(spec),
                "--cam",
                json.dumps(shots),
            ]
        )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--shoot"]:
        shoot(json.loads(sys.argv[2]), json.loads(sys.argv[3]))
    else:
        for spec, cameras in RUNS:
            shots = {k: v for k, v in cameras.items() if not sys.argv[1:] or k in sys.argv[1:]}
            if shots:
                subprocess.run([sys.executable, __file__, "--shoot", json.dumps(spec), json.dumps(shots)], check=True)
