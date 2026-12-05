"""The render cost of every look (task 0314): each library material on the picker's swatch (a block, a knob, a disc),
rendered with Cycles on the processor at fixed samples, timed, divided by plain satin paint's time.

    ~/venv/bin/python tools/look_costs.py [--samples 32] [--size 256] [--repeat 2] [--ids a,b] [--write]

Each look is rendered ``--repeat`` times (the fastest counts, after one warm-up render of plain paint). ``--write``
writes ``fresing_render/data/look_costs.json``, which the picker's "slower" badge reads
(``core/look_adjust.SLOWER``). Also prints plain paint with Wear and with the Adjust sliders moved (for the report).
Runs with Blender as a Python module (bpy); generic shapes only.

**Pack looks (task 0360):** ``--pack <the pack folder>`` times every material and finish of a Fresing assets pack
against its code twin on the same swatch – the code look, then the pack's (a project whose source is "pack") – and
says which are slower than the owner's limit (``core/assets_pack.SLOWER``, 1.3 x, pick 10) without the pack row's
``approved_slower``. Exit code 1 when one is. Writes nothing (the pack's own ``cost`` column is the pack maker's)::

    ~/venv/bin/python tools/look_costs.py --pack "dist/Fresing Assets" [--samples 32] [--size 256] [--repeat 2]
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import platform
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


def machine() -> str:
    cpu = platform.processor() or ""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return f"{cpu} ({os.cpu_count()} threads), {platform.system()}, Cycles on the processor"


def _material_of(asset) -> str:
    """The library material a pack row is pictured on: its own id, or (a finish) the first material with that finish."""
    from fresing_render.core import materials_lib as ML
    if asset.kind == "material":
        return asset.code_id
    return next((m for m, spec in ML.MATERIALS.items() if spec.get("finish") == asset.code_id), "")


def pack_costs(folder: str, samples: int = 32, size: int = 256, repeat: int = 2) -> list:
    """Task 0360: every material / finish of the pack at ``folder`` timed against its code twin on the swatch. The app
    must be registered (bpy). Rows: id, material, code_s, pack_s, ratio, used_pack (the pack's group was in the
    material), limit, approved. The pack folder and the project's source are put back afterwards."""
    import bpy
    from fresing_render.blender import assets, assets_looks
    from fresing_render.blender import material_pictures as MPic
    from fresing_render.core import assets_pack as AP
    from fresing_render.core import finishes as fin_core
    from fresing_render.core import material_files as F
    from fresing_render.core import materials_lib as ML
    old = os.environ.get(AP.ENV)
    out = os.path.join(tempfile.mkdtemp(prefix="fresing_pack_costs_"), "x.png")
    os.environ[AP.ENV] = folder
    assets.forget()
    kept = [(sc, sc.fresing.assets_source, sc.fresing.assets_version) for sc in bpy.data.scenes
            if getattr(sc, "library", None) is None and hasattr(sc, "fresing")]     # as stored (also "nothing")
    rows = []
    try:
        reg = assets.registry()
        scene = MPic.build_scene()

        def time_of(mid: str, source: str):
            assets._set_source(source, reg.version if source == "pack" else "")
            assets_looks.forget()
            colour = F.PICTURE_COLOURS.get(mid, F.DEFAULT_PICTURE_COLOUR) if ML.needs_color(mid) else ""
            fin = fin_core.defaults(mid) if fin_core.get(mid) else None
            mat = MPic.plain_material(mid, colour, 0.0, 0.0, fin)
            MPic.put(scene, mat)
            MPic.render(scene, out, samples, size)                 # warm-up (the pack's pictures load once)
            t = min(MPic.render(scene, out, samples, size) for _ in range(max(1, repeat)))
            return t, bool(assets_looks.pack_trees(mat))

        for a in sorted(reg.items("material") + reg.items("finish"), key=lambda x: x.id):
            mid = _material_of(a)
            if not mid:
                continue
            code_s, _ = time_of(mid, "code")
            pack_s, used = time_of(mid, "pack")
            rows.append(dict(id=a.id, material=mid, code_s=code_s, pack_s=pack_s,
                             ratio=round(pack_s / max(code_s, 1e-6), 2), used_pack=used, limit=AP.SLOWER,
                             approved=a.approved_slower, declared=a.cost))
    finally:
        for sc, src, ver in kept:
            sc.fresing.assets_source, sc.fresing.assets_version = src, ver
        if old is None:
            os.environ.pop(AP.ENV, None)
        else:
            os.environ[AP.ENV] = old
        assets.forget()
        assets_looks.forget()
    return rows


def verdict(rows) -> list:
    """The ids slower than the owner's limit (1.3 x its code twin) that were not approved on a pick page."""
    from fresing_render.core import assets_pack as AP
    return [r["id"] for r in rows if r["ratio"] > AP.SLOWER and not r.get("approved")]


def _app():
    import bpy
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    return bpy


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--repeat", type=int, default=2)
    ap.add_argument("--ids", default="")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--pack", default="", help="a Fresing assets pack folder: time its looks against their code twins")
    a = ap.parse_args(argv)
    if a.pack:
        _app()
        rows = pack_costs(os.path.abspath(a.pack), a.samples, a.size, a.repeat)
        for r in rows:
            flag = "" if r["ratio"] <= r["limit"] else ("  approved slower" if r["approved"] else "  TOO SLOW")
            print(f"{r['id']:32s} code {r['code_s']:6.2f} s  pack {r['pack_s']:6.2f} s  {r['ratio']:5.2f} x"
                  f"{'' if r['used_pack'] else '  (pack look NOT used)'}{flag}", flush=True)
        bad = verdict(rows) + [r["id"] for r in rows if not r["used_pack"]]
        print(f"{len(rows)} pack looks timed on {machine()}; limit {rows[0]['limit'] if rows else 1.3} x; "
              f"{'all within' if not bad else 'too slow or not used: ' + ', '.join(bad)}")
        return 1 if bad else 0
    _app()
    from fresing_render.blender import material_pictures as MPic
    from fresing_render.core import finishes as fin_core
    from fresing_render.core import look_adjust as LA
    from fresing_render.core import material_files as F
    from fresing_render.core import materials_lib as ML

    scene = MPic.build_scene()
    out = os.path.join(tempfile.mkdtemp(prefix="fr_costs_"), "x.png")

    def time_of(mid: str, wear: float = 0.0, adjust: dict | None = None) -> float:
        colour = F.PICTURE_COLOURS.get(mid, F.DEFAULT_PICTURE_COLOUR) if ML.needs_color(mid) else ""
        fin = fin_core.defaults(mid) if fin_core.get(mid) else None
        mat = MPic.plain_material(mid, colour, wear, 0.0, fin, adjust)
        MPic.put(scene, mat)
        return min(MPic.render(scene, out, a.samples, a.size) for _ in range(max(1, a.repeat)))

    time_of("paint_satin")                                   # warm-up
    base = time_of("paint_satin")
    ids = [x for x in a.ids.split(",") if x] or [m for m in ML.MATERIALS if m != "blender_material"]
    looks = {}
    for mid in ids:
        try:
            t = time_of(mid)
        except Exception as exc:  # noqa: BLE001
            print(f"{mid}: not rendered ({exc})")
            continue
        looks[mid] = round(t / base, 2)
        flag = "  SLOWER" if looks[mid] >= LA.SLOWER else ""
        print(f"{mid:32s} {t:6.2f} s  {looks[mid]:5.2f} x{flag}", flush=True)
    looks["paint_satin"] = 1.0
    extra = {"paint_satin + Wear 0.6": round(time_of("paint_satin", 0.6) / base, 2),
             "paint_satin + Adjust (shine 0.3, dirt 0.5, coat 0.5)":
                 round(time_of("paint_satin", 0.0, {"shine": 0.3, "dirt": 0.5, "coat": 0.5}) / base, 2)}
    for k, v in extra.items():
        print(f"{k}: {v} x")
    data = {"measured": datetime.date.today().isoformat(), "machine": machine(), "samples": a.samples,
            "size": a.size, "repeat": a.repeat, "base_seconds": base, "slower_at": LA.SLOWER,
            "extra": extra, "looks": dict(sorted(looks.items()))}
    print(f"plain satin paint: {base} s; {sum(v >= LA.SLOWER for v in looks.values())} of {len(looks)} looks "
          f"at {LA.SLOWER} x or more")
    if a.write:
        with open(LA.COSTS, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, sort_keys=False)
            fh.write("\n")
        print("written:", LA.COSTS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
