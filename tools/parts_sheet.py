"""Pictures of the parts of a cab, each on its truck (task 0903b): one Blender renders many sets one after the other, so an option costs about the time of its picture.

    ~/venv/bin/python tools/parts_sheet.py site --set "bumper=site_beam" --set "bumper=site_beam headlamps=lamp_matrix" --shot face --out /tmp/look
    ~/venv/bin/python tools/parts_sheet.py site --slot bumper,headlamps --out /tmp/look            (every option of these slots, and one sheet of all: sheet.jpg)
    ~/venv/bin/python tools/parts_sheet.py site --slot bumper --count                              (no picture: triangles per level and what ``slots.check_part`` says)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import cab_sheet as C                                                                                                    # noqa: E402

# where one looks at a slot: the camera's place, what it looks at, lens, the picture's height by its width
VIEW = {"bumper": ((4.9, -3.0, 1.25), (1.25, -.12, .84), 50, .62), "intake": ((4.6, -1.9, 1.15), (1.45, -.05, .86), 55, .56), "headlamps": ((4.2, -2.5, 1.2), (1.45, -.86, .90), 85, .66),
        "foglamps": ((3.9, -2.5, .85), (1.45, -.90, .60), 85, .60), "hatch": ((5.2, -2.7, 1.95), (1.25, -.05, 1.58), 50, .62), "grille": ((4.8, -1.8, 1.75), (1.40, -.05, 1.50), 55, .56),
        "visor": ((5.0, -2.8, 2.2), (1.1, -.05, 2.78), 50, .60), "mirrors": ((4.7, -3.3, 2.5), (1.05, -1.05, 2.42), 62, .80), "steps": ((2.6, -4.1, 1.15), (.86, -1.15, .62), 62, .66),
        "arches": ((1.6, -5.2, 1.2), (.1, -1.15, .86), 55, .60), "deflectors": ((-1.2, -7.6, 2.4), (-.45, -.6, 2.35), 48, .92)}
RISE = {"site": {"visor": -.28, "mirrors": -.18, "deflectors": -.25, "hatch": -.05, "bumper": .08, "intake": .15, "headlamps": .07, "foglamps": .10, "steps": .03}, "long_round": {}}
_KEPT: dict = {}


def fast():
    """Every shape is made once in this run."""
    from fresing_render.core.vehicles import modular
    if getattr(modular, "_plain_model_of", None):
        return
    modular._plain_model_of = make = modular.model_of

    def model_of(p, level, split, budget):
        k = (p.key, p.mirrored, level, split)
        if k not in _KEPT:
            _KEPT[k] = make(p, level, split, budget)
        return _KEPT[k]
    modular.model_of = model_of


def text(kind, size="", choices=None, more=None):
    """The vehicle's text with these choices, and what was said about them."""
    from fresing_render.core import vehicles as V
    sp = V.new("truck", design="truck_" + kind, dirt=0.0, seed=3)
    sp, _s = V.change_said(sp, **{**({"cab": size} if size else {}), "roof": [], **(more or {})})
    said = []
    for k, v in (choices or {}).items():                                              # one after the other: a part's own choices are there once it is
        sp, s = V.change_said(sp, **{k: v})
        said += s
    return sp, said


def put(scene, sp, level="close", colour="", state="OFF", hide=()):
    import bpy
    from fresing_render.blender import vehicles as B, lamps as L
    from fresing_render.core.vehicles import bake, cab_kit, modular, truck_frame as F
    fast()
    lay = F.FRAME.layout(sp)
    m = modular.joined(lay.pieces(), lay.axle_list(), level, False, F.BUDGET)
    parts = [p for p in m.parts if not (state is None and p.mat in ("clear", "lens_glass")) and not p.name.startswith(hide or ("~",))]
    a, names = bake._arrays(parts, m, {})
    me = B._mesh("truck", a, names, m.lamps)
    ob = bpy.data.objects.new("truck", me)
    scene.collection.objects.link(ob)
    kind = sp["design"].partition("_")[2]
    sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour or cab_kit.cabs()[kind].colour}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if state is not None:
        L.add(scene, ob, state, lights=state != "OFF")
    return ob


def clear(scene, ob):
    import bpy
    for o in [ob, *ob.children_recursive]:
        bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_local_ids=True, do_recursive=True)


def options(kind, slots, size=""):
    """[(slot, part, {choice: value})] of every part of these slots and every option of its own choices, one at a time."""
    from fresing_render.core import vehicles as V
    out = []
    sp, _s = text(kind, size)
    fields = {f.id: f for f in V.fields(sp)}
    for s in slots:
        for o in fields[s].options if s in fields else ():
            out.append((s, o.id, {s: o.id}))
            if o.id in ("standard", "none"):
                continue
            try:
                q, _s = text(kind, size, {s: o.id})
            except ValueError:                                                        # (made for the opening another part brings)
                out.pop()
                continue
            for f in V.fields(q):
                if f.id.startswith(s + "_"):
                    out += [(s, o.id, {s: o.id, f.id: w.id}) for w in f.options[1:]]
    return out


def views(kind, slot):
    at, to, lens, shape = VIEW[slot]
    dz = RISE.get(kind, {}).get(slot, 0.0)
    return (at[0], at[1], at[2] + dz), (to[0], to[1], to[2] + dz), lens, shape


def report(kind, slots, size):
    from fresing_render.core.vehicles import kit, slots as S, truck_frame as F
    bad = 0
    for s, part, ch in options(kind, slots, size):
        sp, said = text(kind, size, ch)
        lay = F.FRAME.layout(sp)
        f = lay.parts.fits[s]
        t = time.time()
        if f.part is None:
            continue
        n = [kit.triangles(_model(f, q).parts) for q in ("close", "near", "light")]
        why = S.check_part(f.part, f.slot, f.v, F.BUDGET, lay.cab.seam(lay.cab_values()))
        bad += len(why)
        print(f"{s:11s} {' '.join(f'{k}={v}' for k, v in ch.items() if k != s) or '-':22s} {part:22s} {n}  {time.time() - t:.1f} s", *said, *(f"\n      ! {w}" for w in why), flush=True)
    return bad


def _model(f, level):
    from fresing_render.core.vehicles import kit, modular, truck_frame as F
    with kit.at_level(level):
        return modular.model_of(modular.Piece(f.part, f.v, (0.0, 0.0, 0.0), kind="part"), level, False, F.BUDGET)


def sheet(files, path, width=360, cols=4):
    from PIL import Image, ImageDraw
    ims = [Image.open(f).convert("RGB") for f in files]
    h = max(round(i.height * width / i.width) for i in ims)
    rows = -(-len(ims) // cols)
    out = Image.new("RGB", (cols * width, rows * (h + 16)), "white")
    for k, (f, i) in enumerate(zip(files, ims)):
        x, y = k % cols * width, k // cols * (h + 16)
        out.paste(i.resize((width, round(i.height * width / i.width)), Image.LANCZOS), (x, y + 16))
        ImageDraw.Draw(out).text((x + 4, y + 2), os.path.basename(f)[:-4], fill="black")
    out.save(path, quality=88)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind")
    p.add_argument("--size", default="")
    p.add_argument("--set", action="append", default=[], help="choices as in the app: bumper=site_beam foglamps=fog_row")
    p.add_argument("--slot", default="", help="every option of these slots")
    p.add_argument("--only", default="", help="… whose names begin so")
    p.add_argument("--shot", default="", help="of cab_sheet.SHOTS or a slot's own")
    p.add_argument("--cam", default="")
    p.add_argument("--out", default="")
    p.add_argument("--width", type=int, default=420)
    p.add_argument("--samples", type=int, default=10)
    p.add_argument("--level", default="close")
    p.add_argument("--colour", default="")
    p.add_argument("--choice", nargs="*", default=[])
    p.add_argument("--grey", action="store_true")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--count", action="store_true")
    p.add_argument("--jobs", default="", help="a file with [{name, set, shot, ...}]")
    a = p.parse_args(argv)
    slots = [s for s in a.slot.split(",") if s]
    if a.count:
        import bpy                                                                                                       # noqa: F401
        return report(a.kind, slots, a.size)
    os.makedirs(a.out, exist_ok=True)
    scene = C.ready(a.samples)
    cam, sun = C.stage(scene, a.dusk, .42 if a.grey else 1.0)
    C.grey(scene, a.grey)
    scene.view_settings.exposure = 1.0 if a.dusk else 0.0
    jobs = [("_".join(re.sub(r"[^a-z0-9_]", "", w.split("=")[1]) for w in s.split()) or "standard", dict(w.split("=", 1) for w in s.split()), a.shot or (s.split("=")[0] if s else "face")) for s in a.set]
    jobs += [(f"{s}-{part}" + "".join(f"-{v}" for k, v in ch.items() if k != s), ch, a.shot or s) for s, part, ch in options(a.kind, slots, a.size) if part.startswith(a.only)]
    jobs = [(*j, a.colour, a.size, {}) for j in jobs]
    if a.jobs:
        with open(a.jobs) as fh:
            jobs += [(j["name"], j["set"], j["shot"], j.get("colour", ""), j.get("size", ""), j.get("more", {})) for j in json.load(fh)]
    files = []
    more = dict(w.split("=", 1) for w in a.choice)
    for name, ch, shot, colour, size, extra in jobs:
        t = time.time()
        sp, said = text(a.kind, size, ch, {**more, **extra})
        ob = put(scene, sp, a.level, colour, None if a.grey else "DRIVING" if a.dusk else "OFF")
        if a.dusk:                                                                          # the lamps look at the app's own sun for "from dusk"; this yard has none
            for w in ("low", "high", "pos", "fogf", "cab"):
                ob["fr_lamp_" + w] = 1.0
            ob["fr_lamp_drl"] = 0.0
            ob.update_tag()
        t1 = time.time()
        at, to, lens, shape = C.cam_text(a.cam) if a.cam else views(a.kind, shot) if shot in VIEW else C.SHOTS[shot]
        f = os.path.join(a.out, f"{a.kind}-{name}{'-dusk' if a.dusk else ''}{'-grey' if a.grey else ''}.jpg")
        C.shoot(scene, cam, sun, f, at, to, lens, shape, a.width, a.grey)
        clear(scene, ob)
        files.append(f)
        print(f, f"{t1 - t:.1f} + {time.time() - t1:.1f} s", *said, flush=True)
    if len(files) > 1 and not a.jobs:
        sheet(files, os.path.join(a.out, f"sheet-{a.kind}{'-' + '-'.join(slots) if slots else ''}{'-dusk' if a.dusk else ''}{'-grey' if a.grey else ''}.jpg"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
