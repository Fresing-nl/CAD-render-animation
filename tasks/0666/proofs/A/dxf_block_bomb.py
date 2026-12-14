"""A tiny DXF whose blocks repeat inside each other: core/dxf_read has a cap per arc (256 pieces), per INSERT array
(10,000 copies) and per depth (12), but none on the total. The loader runs on Blender's main thread (Load plan…),
so the app hangs while it reads – and memory grows with every line. Here 3 levels of a 30 x 30 array of a circle:
900^2 x 1 circle (~64 pieces) would be 52 M segments; we time 2 levels and extrapolate."""
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from fresing_render.core import dxf_read  # noqa: E402


def pairs(*kv):
    return "".join(f"{c}\n{v}\n" for c, v in kv)


def block(name, *ents):
    return pairs((0, "BLOCK"), (8, "0"), (2, name), (70, 0), (10, 0.0), (20, 0.0)) + "".join(ents) + pairs((0, "ENDBLK"))


def insert(name, n, step):
    return pairs((0, "INSERT"), (8, "0"), (2, name), (10, 0.0), (20, 0.0), (70, n), (71, n), (44, step), (45, step))


def dxf(levels, n=30):
    blocks = [block("L0", pairs((0, "CIRCLE"), (8, "0"), (10, 0.0), (20, 0.0), (40, 200.0)))]
    for k in range(1, levels):
        blocks.append(block(f"L{k}", insert(f"L{k - 1}", n, 500.0 * n ** (k - 1))))
    top = insert(f"L{levels - 1}", n, 500.0 * n ** (levels - 1))
    return (pairs((0, "SECTION"), (2, "HEADER"), (9, "$INSUNITS"), (70, 4), (0, "ENDSEC"),
                  (0, "SECTION"), (2, "BLOCKS")) + "".join(blocks) + pairs((0, "ENDSEC"), (0, "SECTION"),
                                                                            (2, "ENTITIES")) + top
            + pairs((0, "ENDSEC"), (0, "EOF")))


for levels in (1, 2):
    text = dxf(levels)
    t0 = time.perf_counter()
    d = dxf_read.read_bytes(text.encode())
    dt = time.perf_counter() - t0
    print(f"levels {levels}: file {len(text)} bytes -> {len(d.segments):,} segments in {dt:.1f} s")
seg3 = len(d.segments) * 900
print(f"FOUND: levels 3 (file ~{len(dxf(3))} bytes) would give ~{seg3:,} segments, ~{dt * 900 / 60:.0f} min on the "
      f"main thread, never refused (no total cap)")
