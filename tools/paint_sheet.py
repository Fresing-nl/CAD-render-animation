"""The page of paint schemes (task 0883k): one truck in every scheme, twelve different trucks, finishes, wear, trailers and vans.

    ~/venv/bin/python tools/paint_sheet.py --out tasks/0883_page/k                       (all; --page-only writes the page again)
    ~/venv/bin/python tools/paint_sheet.py --out /tmp/look --only one_white,one_swoosh --width 640 --samples 8
"""
from __future__ import annotations

import argparse
import html
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

BOX = ("truck", {"design": "truck_town", "body": "box", "bed": 6.2})
S = {                                                    # the one truck in every scheme: its colours, a name where one belongs to it
    "white": {}, "one": {"c1": "RAL 5010"}, "cab": {"c1": "RAL 3020", "c2": "RAL 9010"}, "line": {"c1": "RAL 1015", "c2": "RAL 6005", "c3": "RAL 3003", "name": "Halmerick"},
    "stripes": {"c1": "RAL 9016", "c2": "RAL 5010", "c3": "RAL 5015"}, "broad": {"c1": "RAL 9016", "c2": "RAL 5002", "c3": "RAL 1021", "name": "NORVAREL"},
    "fine": {"c1": "RAL 7016", "c2": "RAL 9006", "c3": "RAL 9006", "name": "Brevholm & Zn."}, "swoosh": {"c1": "RAL 9016", "c2": "RAL 6029", "c3": "RAL 6018", "name": "Ostrivel"},
    "diagonal": {"c1": "RAL 9016", "c2": "RAL 7016", "c3": "RAL 2004", "name": "VELDRANK"}, "fade": {"c1": "RAL 5002", "c2": "RAL 6027", "name": "Tamsloot"},
    "letters": {"c1": "RAL 1021", "c2": "RAL 5002", "name": "QUILLANDER", "number": "27"}, "old": {"c1": "RAL 3004", "c2": "RAL 9005", "c3": "RAL 1015", "name": "A. Merrowby & Sons"},
    "halves": {"c1": "RAL 6018", "c2": "RAL 7016", "c3": "RAL 9010"}, "works": {"c1": "RAL 1003", "wear": "worn"},
    "contractor": {"c1": "RAL 1007", "name": "LUMMERTON"}, "municipal": {"name": "Oudermare", "number": "8"}, "rescue": {"c2": "RAL 5010", "name": "RESCUE", "number": "12"},
    "utility": {"c2": "RAL 5010", "name": "Voltarrin"}, "heavy": {"c1": "RAL 5011", "c2": "RAL 3003", "c3": "RAL 9010", "name": "TORVEGAARD"},
    "rental": {"c2": "RAL 2004", "name": "Huurwel", "number": "41"}, "primer": {"c1": "RAL 9016"}, "bare": {"c1": "RAL 5010"}}


def items() -> list:
    """[(id, group, title, a line about it, kind, choices, paint, trailer or None, view)]."""
    from fresing_render.core.vehicles import paint
    out = [(f"one_{s}", "One truck in every scheme", paint.SCHEMES[s][0], "", *BOX, {"scheme": s, **pt}, None, "front") for s, pt in S.items()]
    out += [("one_municipal_rear", "One truck in every scheme", "Municipal, from behind", "", *BOX, {"scheme": "municipal", **S["municipal"]}, None, "rear"),
            ("one_rescue_rear", "One truck in every scheme", "Rescue, from behind", "", *BOX, {"scheme": "rescue", **S["rescue"]}, None, "rear")]
    T = lambda d, **kw: ("truck", {"design": "truck_" + d, **kw})                                       # noqa: E731
    curtain, box, tipper, tank, reefer, flat = (("semi_curtain", "semi_curtain_long"), ("semi_box", "semi_box_ribbed"), ("semi_tipper", "semi_tipper_box"), ("semi_tank", "semi_tank_silo"),
                                                ("semi_reefer", "semi_reefer_long"), ("semi_flat", "semi_flat_long"))
    g = "Twelve different trucks"
    out += [("t01", g, "Swoosh over cab and curtain", "", *T("long_round"), {"scheme": "swoosh", "c1": "RAL 9016", "c2": "RAL 5010", "c3": "RAL 5015", "name": "Tamsloot", "number": "14"}, curtain, "side"),
            ("t02", g, "Large lettering, coloured cab and curtain", "", *T("long_square"), {"scheme": "letters", "c1": "RAL 3003", "c2": "RAL 9010", "name": "QUILLANDER"}, curtain, "side"),
            ("t03", g, "Old style, on a bonnet truck", "", *T("old_bonnet", body="flat"), {"scheme": "old", "c1": "RAL 6005", "c2": "RAL 9005", "c3": "RAL 1015", "name": "Gebr. Wouderloo", "wheels": "RAL 3003"}, None, "front"),
            ("t04", g, "Contractor, muddy, frame and crane apart", "", *T("site", body="flat", crane="loader"), {"scheme": "contractor", "c1": "RAL 1007", "crane": "RAL 3020", "frame": "RAL 7016", "name": "Graverink", "wear": "muddy"}, None, "front"),
            ("t05", g, "Municipal orange", "", *T("electric", body="box"), {"scheme": "municipal", "name": "Oudermare", "number": "3"}, None, "front"),
            ("t06", g, "Heavy haulage", "", *T("long_square"), {"scheme": "heavy", "c1": "RAL 5011", "c2": "RAL 2004", "c3": "RAL 9006", "name": "TORVEGAARD", "wheels": "RAL 9006"}, flat, "side"),
            ("t07", g, "Rental white", "", *T("town", body="box"), {"scheme": "rental", "c2": "RAL 6018", "name": "rentavaro", "number": "56"}, None, "front"),
            ("t08", g, "Broad stripe with fine lines, metallic", "", *T("long_round"), {"scheme": "broad", "c1": "RAL 9006", "c2": "RAL 5010", "c3": "RAL 7016", "name": "NORVAREL", "finish": "metallic"}, box, "side"),
            ("t09", g, "Cab red, body white, dusty", "", *T("town", body="box"), {"scheme": "cab", "c1": "RAL 3020", "c2": "RAL 9010", "name": "Dorvenbeek", "wear": "dusty"}, None, "front"),
            ("t10", g, "Diagonal bands", "", *T("electric"), {"scheme": "diagonal", "c1": "RAL 9016", "c2": "RAL 6029", "c3": "RAL 6018", "name": "VELDRANK"}, reefer, "side"),
            ("t11", g, "One colour, salted in winter", "", *T("long_square"), {"scheme": "one", "c1": "RAL 5010", "name": "Halmerick", "wear": "salted"}, tipper, "side"),
            ("t12", g, "Faded and rusty", "", *T("old_bonnet", body="tipper"), {"scheme": "line", "c1": "RAL 5001", "c2": "RAL 9002", "c3": "RAL 9002", "wear": "faded"}, None, "front")]
    g = "A colour for each part, and the finishes"
    out += [("p1", g, "Lower cab, frame, wheels, edges, tarpaulin each in their own colour", "", *T("long_round"), {"scheme": "one", "c1": "RAL 9010", "low": "RAL 7016", "frame": "RAL 3020", "wheels": "RAL 3020", "edges": "RAL 7016", "tarp": "RAL 5010", "name": "Brevholm & Zn."}, curtain, "side"),
            *[(f"f_{f}", g, w, "", *T("long_round"), {"scheme": "one", "c1": c, "finish": f}, None, "close") for (f, w), c in zip(paint.FINISHES.items(), ("RAL 3003", "RAL 5010", "RAL 5001", "RAL 7016"))]]
    own = {"scheme": "company", "c1": "RAL 9016", "c2": "RAL 5010", "kit": "Your company"}
    out += [("co1", g, "Your own company: colours and logo (here its name) on side, cab and rear", "", *BOX, {**own, "logo_at": ("side", "cab", "rear")}, None, "front"),
            ("co2", g, "The same from behind, a larger logo", "", *BOX, {**own, "c1": "RAL 7016", "c2": "RAL 2004", "logo_at": ("side", "rear"), "logo_size": 1.25}, None, "rear")]
    g = "Wear"
    out += [(f"w_{w}", g, t[0], "", *BOX, {"scheme": "cab", "c1": "RAL 5010", "c2": "RAL 9016", "name": "Halmerick", "wear": w}, None, "front") for w, t in paint.WEAR.items()]
    g = "The same schemes on a van"
    V = ("van", {"design": "van_draft"})
    out += [("v1", g, "Electrician", "", *V, {"scheme": "white", "name": "J. Appelstee", "ink": "RAL 5010"}, None, "front"), ("v2", g, "Swoosh", "", *V, {"scheme": "swoosh", "c1": "RAL 9016", "c2": "RAL 3020", "c3": "RAL 7016", "name": "Dorvenbeek"}, None, "front"),
            ("v3", g, "Utility, from behind", "", *V, {"scheme": "utility", "c2": "RAL 6029", "name": "Voltarrin"}, None, "rear"), ("v4", g, "Fine stripes on dark metallic", "", *V, {"scheme": "fine", "c1": "RAL 7016", "c2": "RAL 9006", "c3": "RAL 9006", "name": "VELDRANK", "finish": "metallic"}, None, "front")]
    del tank
    return out


def pictures(todo, folder, width, samples, say) -> None:
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import paint
    import vehicle_sheet as sheet
    B.FOLDER[0] = os.environ.get("FRESING_SHEET_SHAPES", "")          # (drafts change: never an older shape from the cache)
    scene = bpy.context.scene
    os.makedirs(folder, exist_ok=True)
    cam, sun = sheet._stage(scene)
    r, c = scene.render, scene.cycles
    scene.view_settings.view_transform, scene.view_settings.exposure = "Standard", -.75       # (a paint's own colour, not a film's)
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    for i, _g, title, _t, kind, wish, pt, trailer, view in todo:
        t = time.time()
        sp = V.new(kind, design=wish["design"], seed=3)
        for n, v in wish.items():
            if n != "design" and not V.why_not(sp, n, v):
                sp = V.change(sp, **{n: v})
        sp = {**sp, "paint": pt, "dirt": paint.WEAR[pt["wear"]][1] if "wear" in pt else .04}
        obs, size = [], V.design_of(sp).size(sp)
        front, rear, high = size.front, size.rear, size.height
        if trailer:
            q = V.new(trailer[0], design=trailer[1], seed=4)
            sp["trailer"] = q
            q = paint.on_trailer(sp, q)
            s = V.design_of(q).size(q)
            obs.append(B.add(scene, q, (q["paint"]["on"][0], 0, 0), lights=False))
            rear, high = min(rear, s.rear + q["paint"]["on"][0]), max(high, s.height)
        obs.append(B.add(scene, sp, lights=False))
        for ob in obs:
            B.set_level(ob, "NEAR")
        shape = .42 if view == "side" else .625
        r.resolution_x, r.resolution_y = width, round(width * shape)
        turn = {"front": 48, "side": 66, "rear": 140, "close": 40}.get(view, 48)
        if view == "close":
            rear = max(rear, front - 3.2)
        long, a = front - rear, math.radians(turn)
        half = sheet.SENSOR / sheet.LENS / 2
        across = long * math.sin(a) + 2.55 * abs(math.cos(a))
        away = max(across / 2, high / 2 / shape) * 1.08 / half + (long * abs(math.cos(a)) + 2.55 * math.sin(a)) / 2 * .8
        mid = Vector(((front + rear) / 2, 0, 0))
        # from the left: a name is read there as from any side
        at, aim = mid + Vector((away * math.cos(a), away * math.sin(a), 1.75)), mid + Vector((0, 0, high * .47))
        lens = sheet.LENS
        if view.startswith("cam="):                               # @cam=x,y,z,aim x,y,z,lens
            q = [float(c) for c in view[4:].split(",")]
            at, aim, lens = Vector(q[:3]), Vector(q[3:6]), q[6] if len(q) > 6 else lens
        cam.data.lens = lens
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((at.x - mid.x, at.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(-32), 3, "Z") @ side + Vector((0, 0, .9))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, i + ".jpg")
        bpy.ops.render.render(write_still=True)
        for ob in obs:
            B.remove(scene, ob)
        say(f"{i}: {title}, {time.time() - t:.0f} s")


def page(all_items) -> str:
    import vehicle_sheet as sheet
    e, out, group, n = html.escape, [], "", 0
    for i, g, title, _t, _k, _w, _p, _tr, view in all_items:
        if g != group:
            out.append(("</div>" if group else "") + f"<h1>{e(g)}</h1><div class=\"six\">")
            group = g
        n += 1
        out.append(f'<section class="d{" wide" if view == "side" else ""}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(i)}"><h2>{n} · {e(title)}</h2></label>'
                   f'<a href="img/{i}.jpg"><img src="img/{i}.jpg" width="960" height="{403 if view == "side" else 600}" loading="lazy" alt="{e(title)}"></a>'
                   f'<input type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}"></section>')
    script = sheet.SCRIPT.replace("__TASK__", '"0883k"').replace("' pick: '", "' not good yet: '")
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Paint schemes for trucks and vans (0883k)</title><meta name="claude:search" content="A page of pictures of paint schemes for trucks, trailers and vans made in code: one truck in every scheme, twelve different trucks, finishes and wear. Tick what is not good yet, write a remark, and copy one line."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{sheet.STYLE}.six{{align-items:start}}.d h2{{font-size:19px}}.d{{margin:0}}.wide{{grid-column:span 2}}.d:has(input[type=checkbox]:checked){{border-color:#c8372e;background:rgba(200,55,46,.14)}}.d input[type=checkbox]{{accent-color:#c8372e}}.d input[type=text]{{margin-top:10px}}@media(max-width:800px){{.wide{{grid-column:auto}}}}</style></head>'
            '<body><header class="band top"><div class="in"><h1>Paint schemes for trucks, bodies, trailers and vans</h1><p>All names, signs and telephone numbers are invented. The cabs, bodies and the van are the drafts of other tasks: '
            "look only at the paint here. Tick what is not good yet, write what is wrong, then press Copy and paste the line in the chat. All good? Then say OK.</p></div></header>"
            f'<main class="band"><div class="in">{"".join(out)}</div></div></main><div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else">'
            f'<button id="copy" type="button">Copy</button></div></div><script>{script.replace("Copy my picks", "Copy")}</script></body></html>\n')


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=20)
    p.add_argument("--page-only", action="store_true")
    a = p.parse_args(argv)
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    every = items()
    todo = [i for i in every if not a.only or i[0] in a.only.split(",")]
    if not a.page_only:
        fresing_render.register()
        try:
            pictures(todo, os.path.join(a.out, "img"), a.width, a.samples, lambda t: print(t, flush=True))
        finally:
            fresing_render.unregister()
    if not a.only:
        with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page(every))
    return 0


if __name__ == "__main__":
    sys.exit(main())
