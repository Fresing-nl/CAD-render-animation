"""Pictures of a truck body in its ready paints and with a logo, in the app's own materials (task 0894b): what ``Body.ready``, ``painted`` and ``spots`` give.

    ~/venv/bin/python tools/body_paint_sheet.py --out /tmp/p --body mixer                      (every ready paint)
    ~/venv/bin/python tools/body_paint_sheet.py --out /tmp/p "mixer ready=blue_white kit=Halmerick at=drum,tank,flaps @rear as=logo pose=work"

A text = the body, ``ready=`` a ready paint, ``kit=`` a name or a brand kit (``_`` = a space), ``at=`` where, ``name=``, ``c1= … vessel=`` paint words, ``dirt=``, ``@front|side|rear|close|tail``, ``as=``; anything
else is a choice of the body's (``pose=work``) or the truck's own (``cab= axles= guards=``). ``--jobs`` programs side by side.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
TRUCK = ("cab", "axles", "guards", "hubs", "rim", "tyre", "design", "left", "right", "roof")


def item(text: str) -> tuple:
    """As ``paint_sheet.items`` has them."""
    import truck_special_sheet as T
    from fresing_render.core.vehicles import page, paint
    words = text.split()
    said = dict(w.split("=", 1) for w in words[1:] if "=" in w)
    view = next((w[1:] for w in words if w[0] == "@"), "front")
    truck = dict(w.split("=", 1) for w in T.SUIT[words[0]][0].split())
    pick = {k: said.pop(k) for k in ("ready", "kit", "at", "as", "dirt") if k in said}
    wish = {"design": "truck_site", **truck, "body": words[0], **{k: v.split(",") if k in ("left", "right", "roof") else v for k, v in said.items() if k in TRUCK}}
    pt = {k: v.replace("_", " ") for k, v in said.items() if k in ("scheme", "c1", "c2", "c3", "name", "number", "finish", "wear", *paint.PARTS)}
    from fresing_render.core.vehicles import truck_frame
    texts = {f.id for f in truck_frame.module("body", words[0]).fields if f.sort == "one"}
    wish.update({"body_" + k: float(v) if re.fullmatch(r"-?[\d.]+", v) and k not in texts else v for k, v in said.items() if k not in TRUCK and k not in pt})
    if "ready" in pick:
        from fresing_render.core import vehicles as V
        p = page.Page(V.change(V.new("truck", design=wish["design"]), body=words[0]))
        r = next(r for r in p.ready() if r.id == pick["ready"])
        pt, wish = {**r.paint, **pt}, {**wish, **{"body_" + k: v for k, v in r.choose.items()}}
    if "kit" in pick:
        pt.update(kit=pick["kit"].replace("_", " "), logo_at=pick.get("at", "side").split(","))
    name = pick.get("as") or re.sub(r"\W+", "_", text)
    return name, "", name, "", "truck", wish, pt, None, view


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("texts", nargs="*")
    a.add_argument("--body", default="")
    a.add_argument("--out", required=True)
    a.add_argument("--width", type=int, default=760)
    a.add_argument("--samples", type=int, default=20)
    a.add_argument("--jobs", type=int, default=1)
    o = a.parse_args()
    texts = list(o.texts)
    if o.body:
        import bpy  # noqa: F401
        from fresing_render.core import vehicles as V
        from fresing_render.core.vehicles import page
        texts += [f"{o.body} ready={r.id} as=ready_{r.id}" for r in page.Page(V.change(V.new("truck", design="truck_site"), body=o.body)).ready()]
    if o.jobs > 1 and len(texts) > 1:
        run = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--out", o.out, "--width", str(o.width), "--samples", str(o.samples), *texts[k::o.jobs]]) for k in range(min(o.jobs, len(texts)))]
        return max(p.wait() for p in run)
    import bpy  # noqa: F401
    import paint_sheet
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paint_sheet.pictures([item(t) for t in texts], os.path.abspath(o.out), o.width, o.samples, lambda t: print(t, flush=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
