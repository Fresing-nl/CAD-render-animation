"""Inspect a maker result before baking. Run with the project's bpy Python.

    python tools/build_check.py truck --out /tmp/truck
    python tools/build_check.py mobile --pose '{"Luff":45,"Slew":90}'
    python tools/build_check.py cutter --source ../detached --travel

--source selects a trusted checkout of the maker. Never writes in that tree.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from functools import lru_cache
import itertools
import json
from pathlib import Path
import sys
import time

import bpy  # noqa: F401 – mathutils
import numpy as np

if __name__ != "__main__":
    from fresing_render.core import build_check as core_check


def _mobile(name):
    from fresing_render.core.cylinders import axis_frame
    from fresing_render.demo_model import geom
    from fresing_render.lifting_model import classes as C, equipment, make, picture
    from fresing_render.core.vehicles import kit

    root, layout = make.model(name)
    meshes, parts = {}, []
    for node, uid, W, label, path in geom.walk(root):
        if not isinstance(node, geom.Part) or node.name == "HOIST ROPE":
            continue  # the app hides the single CAD line when it reeves the hoist
        if id(node) not in meshes:
            meshes[id(node)] = picture._mesh(node.shape, 2.).reshape(-1, 3)
        v = (meshes[id(node)] @ W[:3, :3].T + W[:3, 3]) / 1000
        if not len(v):
            continue
        joint = next((j for child in reversed(path) if (j := C.moved_by(layout, child.node.name))), "body")
        parts.append(kit.Part(node.name, "", v, np.arange(len(v)).reshape(-1, 3), np.zeros_like(v), joint))
    limits = {q["name"]: q["limits"] for q in layout.joints if q.get("limits") and not q.get("follows")}
    data = equipment.reeving(name)
    falls = C.CLASSES[name].hook_falls

    def state(values):
        motions = C.motions(layout, values)
        # Re-aim the cylinder halves about their own pins (CAD coordinates in mm).
        for cyl in layout.cylinders:
            old, new = [], []
            for key in ("barrel_pin", "rod_pin"):
                pin = cyl[key]
                m = motions.get(C.moved_by(layout, pin["carrier"]), np.eye(4))
                if key == "barrel_pin":
                    axis = np.asarray(pin["axis"])
                    carried = m[:3, :3] @ axis
                old.append(np.array(pin["point"]))
                new.append((m @ np.r_[old[-1], 1])[:3])
            # Match the app's locked track. The line between the eyes alone
            # leaves the cylinder free to roll away from the pin as it slews.
            rest = np.column_stack(axis_frame(*old, axis))
            posed = np.column_stack(axis_frame(*new, carried))
            R = posed @ rest.T
            for i, key in enumerate(("barrel", "rod")):
                for part in cyl[key]:
                    M = np.eye(4)
                    M[:3, :3], M[:3, 3] = R, new[i] - R @ old[i]
                    motions[part] = M
        out = []
        for p in parts:
            m = motions.get(p.name, motions.get(p.node))
            out.append(p if m is None else p.moved(m[:3, :3], m[:3, 3]/1000))
        return out, _reeve(layout, data, falls, motions, out)
    return limits, state


@lru_cache(maxsize=32)
def _layers(falls, diameter, radius, width, travel):
    from fresing_render.core import lifting_reeve as rv
    spec = rv.Reeving(falls, 0., 0., 0., 0., diameter, radius, width)
    return rv.drum_table(spec, travel)


def _reeve(layout, data, falls, motions, parts, *, mesh=True):
    """Same frames and drawing as blender/lifting_rope, without a scene."""
    from fresing_render.core import lifting_reeve as rv
    from fresing_render.core.vehicles import kit
    spec = rv.from_data(data, falls)
    hoist = next(j for j in layout.joints if j["name"] == "Hoist")
    frames = {}

    def frame(name, joint, point):
        M = motions[joint].copy()
        M[:3, 3] = (M @ np.r_[point, 1])[:3] / 1000
        frames[name] = M

    frame("drum", data["drum"]["joint"], data["drum"]["centre"])
    frame("head", hoist["rides_on"], hoist["point"])
    frame("block", "Hoist", layout.hook_point + np.array([0, 0, data["block_above_hook"]]))
    for i, g in enumerate(data.get("guides", ()), 1):
        frame(f"guide {i}", g["joint"], g["centre"])
    H, D = frames["head"], frames["drum"]
    dh = H[:3, :3].T @ (D[:3, 3]-H[:3, 3])
    hd = D[:3, :3].T @ (H[:3, 3]-D[:3, 3])
    rd = spec.drum_r + spec.rope_d/2
    live = bool(data.get("head_centre"))
    if live:
        travel = hoist["limits"][1] / 1000
        table = _layers(spec.falls, spec.rope_d, spec.drum_r, spec.drum_w, travel)
        down = (H[:3, 3] - frames["block"][:3, 3]) @ H[:3, 2]
        rest = (hoist["point"][2] - layout.hook_point[2] - data["block_above_hook"]) / 1000
        rd = max(rd, np.interp(down - rest, table.hoist, table.outside) - spec.rope_d/2)
    # Blender supplies the crawler's main drum. Other winches and the
    # guy mast can sit close to the line without carrying it.
    drums, wheels = [], []
    for i, p in enumerate(parts):
        if p.name == "HOIST WINCH DRUM":
            group = drums
        elif p.name.endswith(("SHEAVE", "GUIDE ROLLER")) and not p.name.startswith(("AUXILIARY ", "GUY ")):
            group = wheels
        else:
            continue
        group.append((i, (p.V.min(0) + p.V.max(0))/2))
    ropes = []
    for k in range(spec.ropes):
        # --source can point to a checkout from before moving contacts.
        drawing = rv.path(spec, dh, hd, drum_out=rd, rope=k, frames=frames) if live else rv.path(spec, dh, hd, rope=k)
        path, contacts = [], []
        side = -1 if spec.ropes > 1 and k == 0 else 1
        # Derive the anchor from the hardware, independently of the drawn end.
        lanes = {role: rv.rope_ys(spec, n, pitch, k) for role, n, pitch in
                 (("head", spec.head, spec.head_pitch), ("block", spec.block, spec.block_pitch))}
        if spec.dead_end == "head":
            lateral = lanes["head"][-1] + side * (spec.dead or spec.head_pitch)
            anchor = (-spec.head_r, lateral, 0)
        else:
            lateral = lanes["block"][-1] + spec.block_pitch if spec.block else 0
            anchor = (spec.block_r, lateral, 0)
        target = (frames[spec.dead_end] @ np.r_[anchor, 1])[:3]
        lanes = {name: iter(ys) for name, ys in lanes.items()}
        for key, group in itertools.groupby(drawing, key=lambda pair: pair[0]):
            M = frames[key]
            start = len(path)
            path.extend(M[:3, :3] @ p + M[:3, 3] for _, p in group)
            role, name = key, key
            axis = M[:3, 1]
            if key == "drum":
                r, y = rd, drawing[0][1][1]
            elif key.startswith("guide"):
                g = spec.guides[int(key.split()[1])-1]
                if live and g.under:
                    axis = -axis
                role, name, r, y = "guide", g.name, g.r, side*g.y
            elif len(path) == len(drawing):
                role, name, r, y = "anchor", "dead end", 0., 0.
            else:
                r, y = getattr(spec, key + "_r"), next(lanes[key])
            centre = M[:3, 3] + y*M[:3, 1] if r else target
            matches = drums if role == "drum" else wheels
            index = min(matches, key=lambda pair: np.linalg.norm(centre-pair[1]))[0] if matches and r else None
            wheel = core_check.Wheel(name, tuple(centre), tuple(axis), r, role, index)
            contacts.append((wheel, start, len(path)-1))
        order = ("drum", *(g.name for g in spec.guides),
                 *("head" if i % 2 == 0 else "block" for i in range(spec.falls)), "dead end")
        ropes.append(core_check.Rope(len(parts), np.array(path), spec.rope_d, tuple(contacts), order, falls//spec.ropes))
        if mesh:  # tangent-only tests need just the centreline
            parts.append(kit.tube(f"HOIST LINE {k+1}", "steel", path, spec.rope_d/2, 8))
    return ropes


def specification(name, *, design=None, kind=None, seed=None, choices=None, options=None):
    """Keep the original named examples, or ask the normal picker for any design."""
    from fresing_render.core import boats, vehicles
    from fresing_render.core.vehicles import machine_frame
    options = dict(options or {})
    if name == "mobile":
        return {"class": design or options.get("class", "AT-40")}
    water = name in ("boat", "ship", "cutter", "platform")
    family = boats if water else vehicles
    if "fmt" in options:
        if design or kind or seed is not None:
            raise ValueError("Use either a complete spec or picker arguments")
        return family.change(options, **choices) if choices else options
    if name == "tele" and not design and seed is None:
        sp = machine_frame.starts("telehandler_compact")["compact_6m"][1]
    else:
        design = design or options.pop("design", None)
        kind = kind or options.pop("kind", None)
        if name == "truck":
            kind = "truck"
            if not design and seed is None:
                design = "truck_site"
                example = dict(body="flat", axles="6x4", crane="loader", crane_size="m", crane_tool="winch")
                options = {**example, **options}
        if name in ("cutter", "platform") and not design:
            design, length = ("cutter_dredger", 49.3) if name == "cutter" else ("crane_platform", 201.6)
            options.setdefault("length", length)
        if design:
            d = family.design(design)
            if d is None or kind and d.kind != kind:
                raise ValueError(f"Unknown design {design!r} for {kind or name}")
            kind = d.kind
        if seed is not None:
            hold = {"kind": kind} if kind else {}
            if design:
                hold["design"] = design
            elif name == "machine":
                hold["group"] = "machine"
            sp = family.random_spec(seed, hold)
        elif kind:
            sp = family.new(kind, **({"design": design} if design else {}))
        else:
            raise ValueError(f"{name} needs --design, --kind, --seed or a full spec in --options")
    if options:
        sp = family.change(sp, **options)
    return family.change(sp, **choices) if choices else sp


def maker(name, options, level="close", *, rules=None):
    if name == "mobile":
        return _mobile(options.get("class", "AT-40"))
    sp = specification(name, options=options)
    limits, state, own = core_check.prepare(sp, level)
    if rules is not None:
        rules.update(own)
    return limits, state


def check(thing, level="normal", **options):
    """As core.check, plus the lifting classes (one CAD level)."""
    if isinstance(thing, str) or isinstance(thing, dict) and "class" in thing:
        _, state = _mobile(thing if isinstance(thing, str) else thing["class"])
        parts, ropes = state({})
        return core_check.check(parts, level, ropes=ropes, **options)
    return core_check.check(thing, level, **options)


def picture(parts, fault, file):
    """Two orthographic cutaways around the actual witness. Draw both silhouettes
    translucently so that even a line inside a beam stays visible.
    """
    from PIL import Image, ImageDraw
    canvas = Image.new("RGB", (800, 400), "#f3f5fa")
    radius = max(.24, min(5., 2.4 * fault.depth))
    for j, index in enumerate(dict.fromkeys(fault.parts)):
        p = parts[index]
        tri = p.V[p.T] - np.array(fault.point)
        tri = tri[np.all((tri.min(1) < radius) & (tri.max(1) > -radius), axis=1)]
        for view, axes in enumerate(((0, 2), (1, 2))):
            mask = Image.new("L", (400, 400))
            pen = ImageDraw.Draw(mask)
            for coords in (200 + tri[:, :, axes] * [180/radius, -180/radius]).reshape(-1, 6).tolist():
                pen.polygon(coords, fill=193)
            x = view * 400
            canvas.paste(("#007cba", "#f06b18")[j], (x, 0, x+400, 400), mask)
    draw = ImageDraw.Draw(canvas)
    draw.line((400, 0, 400, 400), "#ffffff", 4)
    for x, label in ((200, "XZ"), (600, "YZ")):
        draw.ellipse((x-11, 189, x+11, 211), outline="white", width=4)
        draw.ellipse((x-13, 187, x+13, 213), outline="#162431", width=2)
        draw.text((x-186, 12), label, fill="#152233", font_size=25)
    canvas.resize((400, 200), Image.Resampling.LANCZOS).save(file)


def report(folder, results, metrics):
    folder.mkdir(parents=True, exist_ok=True)
    records, text, groups = [], [], {}
    for number, (fault, pose, parts) in enumerate(sorted(results, key=lambda row: row[0].rank()), 1):
        filename = f"{number:04}.png" if fault.parts else ""
        if filename:
            picture(parts, fault, folder / filename)
        rows = [f"#{i} {parts[i].node}/{parts[i].name}" for i in fault.parts]
        records.append(dict(asdict(fault), pose=pose, picture=filename, pieces=rows))
        measurement = f"{fault.depth*1000:.1f} mm" if fault.depth else ""
        if fault.area:
            measurement += f", ~{fault.area:.4g} m²"
        visibility = ("visible" if fault.visible else "hidden") if fault.parts else ""
        point = str(tuple(round(x, 4) for x in fault.point)) if fault.point else ""
        line = " · ".join(filter(None, (filename, visibility, fault.kind, " / ".join(rows or fault.names),
                                         measurement, fault.detail, point, str(pose) if pose else "")))
        text.append(line)
        groups.setdefault((fault.kind, fault.names), []).append(line)
    summary = [f"{len(lines)} × {lines[0]}" for lines in groups.values()]
    (folder / "findings.json").write_text(json.dumps(dict(metrics, findings=records), indent=2), encoding="utf-8")
    (folder / "findings.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"{len(text)} findings in {len(groups)} groups. {folder}")
    print(*summary, sep="\n")


def run(args):
    started = time.perf_counter()
    options = specification(args.model, design=args.design, kind=args.kind, seed=args.seed,
                            choices=args.choices, options=args.options)
    rules = {}
    level = core_check.maker_level(options, args.level) if args.model != "mobile" else "CAD"
    limits, state = maker(args.model, options, args.level, rules=rules)
    poses = itertools.chain([{}], core_check.poses(limits) if args.travel else ())
    allowed = dict(rules.get("allowed", {}))
    allowed.update({(a, b): reason for a, b, reason in args.allow})
    ends = dict(rules.get("ends", {}))
    ends.update({(a, end): target for a, end, target in args.ends})
    used = set()
    saved, times = {}, []
    for pose in poses:
        values = {**args.pose, **pose}
        unknown = set(values) - limits.keys()
        if unknown:
            raise ValueError(f"Unknown control {unknown}. Available: {limits}")
        parts, ropes = state(values)
        if args.shift:
            index, *delta = args.shift
            if not index.is_integer() or not 0 <= index < len(parts):
                raise ValueError(f"Expected a part number from 0 to {len(parts)-1}")
            i = int(index)
            parts[i] = parts[i].moved(t=delta)
            ropes = [replace(r, path=r.path+delta) if r.part == i else r for r in ropes]
        if args.lift_end:
            if not ropes:
                raise ValueError("--lift-end needs a reeved hoist")
            from fresing_render.core.vehicles import kit
            r = ropes[0]
            path = r.path.copy()
            path[-1, 2] += args.lift_end
            ropes[0] = replace(r, path=path)
            parts[r.part] = kit.tube(parts[r.part].name, "steel", path, r.diameter/2, 8)
        before = time.perf_counter()
        opened = {key for key, value in values.items() if value}
        faults = core_check.inspect(parts, detailed=True, ropes=ropes, allowed=allowed, opened=opened, ends=ends, used=used)
        times.append(time.perf_counter()-before)
        counts = {}
        for fault in faults:
            # Keep each occurrence, with the most visible/deep pose as the example.
            key = fault.kind, fault.parts, fault.names
            counts[key] = counts.get(key, 0) + 1
            key = (*key, counts[key])
            if key not in saved or fault.rank() < saved[key][0].rank():
                saved[key] = fault, values, {i: parts[i] for i in fault.parts}
    for fault in core_check.unused(allowed, used):
        saved[fault.names] = fault, {}, {}
    elapsed = time.perf_counter()-started
    metrics = dict(model=args.model, options=options, level=level, requested_level=args.level, controls=limits, states=len(times),
                   shift=args.shift, lift_end=args.lift_end, seconds=elapsed, check_seconds=times, parts=len(parts))
    states = "1 state" if len(times) == 1 else f"{len(times)} states"
    print(f"{len(parts)} parts, {states}, {sum(times):.3f} s checking, {elapsed:.3f} s including maker")
    report(args.out, saved.values(), metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=("cutter", "platform", "truck", "tele", "mobile",
                                          "vehicle", "machine", "boat", "ship"))
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--design")
    parser.add_argument("--kind")
    parser.add_argument("--level", default="close", help="Traffic, Normal, Close-up or Full")
    parser.add_argument("--number", "--seed", dest="seed", type=int)
    parser.add_argument("--choices", type=json.loads, default={}, help="JSON choices applied after the draw")
    parser.add_argument("--ends", type=json.loads, default=[], help="JSON list of [line, 0 or -1, target]")
    parser.add_argument("--options", type=json.loads, default={})
    parser.add_argument("--pose", type=json.loads, default={})
    parser.add_argument("--allow", type=json.loads, default=[], help="JSON list of [name, name, reason]")
    parser.add_argument("--shift", type=float, nargs=4, metavar=("INDEX", "DX", "DY", "DZ"))
    parser.add_argument("--lift-end", type=float, default=0., help="lift the first hoist rope's free end by this many metres")
    parser.add_argument("--travel", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("build-check"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    import fresing_render.core as core
    # Select this checker even if the detached maker has an older copy.
    import importlib.util
    path = Path(__file__).resolve().parents[1] / "fresing_render/core/build_check.py"
    global core_check
    spec = importlib.util.spec_from_file_location(core.__name__ + ".build_check", path)
    core_check = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = core_check
    spec.loader.exec_module(core_check)
    args.level = core_check.detail(args.level)
    run(args)


if __name__ == "__main__":
    main()
