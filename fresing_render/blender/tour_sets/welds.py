"""Test tour set "welds": Welds – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

import os

from ..tour import Build, DATA, LOOK, _camera, _check, _look, _points_of, _shot, _update, stop, tour_set


@tour_set("welds", "Welds", "test_weldment.step", added="0.2.231", changed="0.2.604", order=50)
def build_welds(b: Build):
    import bpy

    from .. import build, logic, welds
    sc = b.scene
    _look("PRODUCT")
    welds.set_up_test_model(sc)
    welds.settings(sc).symbols = True             # task 0320: the ISO 2553 symbols (view only)
    view = _camera(b, "ISO", "Tour view")
    _shot(b, "@welds")
    first = build.model_roots(sc)[0]
    # task 0323: the Inventor-like CAD-weld frame beside it – its welds come in with the import
    have = set(build.model_roots(sc))
    res = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_weldment_cad_inventor.step"), quality="draft")
    _check(res == {"FINISHED"}, f"the CAD-weld frame's import returned {res}")
    root = next(r for r in build.model_roots(sc) if r not in have)
    root.matrix_basis.translation.y -= 0.45
    build.set_mat(root, build.PROP_REST_BASIS, root.matrix_basis)
    _update()
    cad_cam = _camera(b, "ISO", "Tour CAD welds", points=_points_of(root))   # task 0368: this frame only
    # task 0521 (B8 F1 row 8): each stop shows only its own weldment – the other one (and so its weld symbols) hidden
    logic.set_hidden(root, True)
    sc.camera = view
    _update()
    _shot(b, "@welds")
    logic.set_hidden(root, False)
    logic.set_hidden(first, True)
    sc.camera = cad_cam
    _update()
    _shot(b, "@welds_cad")
    logic.set_hidden(first, False)
    sc.camera = view
    _update()


def _check_welds(scene):
    from .. import welds
    own = [it for it in welds.items(scene) if not it.from_cad]      # (the CAD-weld frame beside it: stop welds_cad)
    st = {"welds": len(own), "seams": sum(1 for it in own for x in it.seams if x.enabled),
          "metres": sum(float(it.get("fr_length", 0.0)) for it in own), "lost": sum(1 for it in own if it.lost)}
    _check(st["welds"] == len(welds.TEST_WELDS), f"{st['welds']} welds, not {len(welds.TEST_WELDS)}")
    _check(st["lost"] == 0, f"{st['lost']} welds lost their faces")
    beads = sum(1 for it in own for o in welds.objects_of(it) if o.get("fr_kind") == welds.KIND)
    _check(beads == st["welds"], f"only {beads} of {st['welds']} welds have a bead")
    _check(2.0 < st["metres"] < 2.5, f"{st['metres']:.2f} m of bead, not about 2.2 m")
    from ...core import weld_symbols as core_symbols     # task 0320: the symbols are on, in the view only
    from .. import weld_symbols
    s = welds.settings(scene)
    _check(s.symbols and not s.symbols_render, "the weld symbols are not on (view only)")
    texts = [core_symbols.one_line(weld_symbols.symbol_of(it, i + 1)) for i, it in enumerate(own)]
    _check(texts[0] == "a5 ◺/◸ 200 < 135", f"weld 1's symbol reads '{texts[0]}'")
    _check(sum(t.startswith("○") for t in texts) == 3, f"{sum(t.startswith('○') for t in texts)} all-round symbols, not 3")
    return f"{st['welds']} welds, {st['seams']} seams, {st['metres']:.2f} m of bead; symbols {', '.join(texts[:2])} …"


def _check_welds_cad(scene):
    """Task 0323: the Inventor-like frame's six beads became welds at its import, with their sizes."""
    from .. import build, weld_cad, welds
    rows = sorted((r[1], r[2], round(r[3]), r[4]) for r in weld_cad.table(scene))
    want = sorted([("FILLET", 5.0, 200, False), ("FILLET", 4.0, 120, False), ("FILLET", 4.0, 189, True),
                   ("FILLET", 4.0, 240, True), ("FILLET", 4.0, 80, False), ("BUTT", 15.5, 300, False)])
    _check(len(rows) == 6, f"{len(rows)} welds from the CAD file, not 6")
    for got, exp in zip(rows, want):
        _check(got[0] == exp[0] and abs(got[1] - exp[1]) <= 0.5 and abs(got[2] - exp[2]) <= 1 and got[3] == exp[3],
               f"a weld from the CAD file reads {got}, not {exp}")
    cad = [it for it in welds.items(scene) if it.from_cad]
    _check(all(it.cad_shape and len(welds.objects_of(it)) == 2 for it in cad), "a CAD weld has no bead or heat zone")
    src = [o for o in build.iter_parts(scene) if o.get(weld_cad.SOURCE)]
    _check(len(src) == 1 and src[0].get(build.PROP_EXCLUDED), "the CAD welds part shows (it should be left out)")
    inter = next((it for it in cad if it.intermittent), None)
    _check(inter is not None, "the intermittent weld is not one weld")
    return "6 welds from the CAD file: " + ", ".join(f"{k.lower()} {s:g} mm" for k, s, _l, _c in rows[:3]) + " …"


WELDING = "Welding"

WELDING_SHOWS = ("FRESING_PT_welds", "FRESING_PT_looks", "FRESING_PT_import", "FRESING_PT_scene", "FRESING_PT_camera",
                 "FRESING_PT_output")

WELDING_HIDES = ("FRESING_PT_motion", "FRESING_PT_animation", "FRESING_PT_cnc", "FRESING_PT_cables",
                 "FRESING_PT_queue", "FRESING_PT_web3d")


def _welding_open(scene):
    """Task 0321: the stop switches the welds project to the workspace Welding, its Workspace row open."""
    from .. import panels, workspaces
    workspaces.switch(scene, WELDING)
    panels.set_open("FRESING_PT_workspace", True)
    panels.set_open("FRESING_PT_welds", True)


def _check_workspace_welding(scene):
    """Workspaces round 3 (task 0321): Welding shows the welds and the render options, hides motion and the rest; the
    welds stay as they are."""
    from ...core import workspaces as W
    from .. import lock, welds, workspaces
    before = welds.stats(scene)["welds"]
    if workspaces.name_of(scene) != WELDING:
        workspaces.switch(scene, WELDING)
    for p in WELDING_SHOWS:
        _check(not workspaces.panel_hidden(scene, p), f"Welding hides {p[11:]}")
    for p in WELDING_HIDES:
        _check(workspaces.panel_hidden(scene, p), f"Welding shows {p[11:]}")
    _check(not lock.ON[0], "Welding locks the project")
    _check(welds.stats(scene)["welds"] == before, "switching the workspace changed the welds")
    names = [n for n, _note, _own in workspaces.names()]
    for key in ("welding", "builder", "video", "houses"):
        _check(W.NAMES[key] in names, f"{W.NAMES[key]} is not in the Workspace list")
    n = len(workspaces._state(scene)[1])
    return f"Welding: {n} functions; the list has {len(names)} workspaces"


stop("welds", LOOK, "welds", "Welds",
     "A small invented weldment: a blue painted fillet along the fin's foot (the paint over the ripples), a grey MAG "
     "weld with spatter under the gusset, a rusty one up its side, a stainless all-round weld with straw, purple and "
     "blue heat tint round the post, a pickled (matt, no tint) one round the branch, a bright aluminium saddle where "
     "the branch meets the tube and a butt joint ground flush to the extension plate. Beside each weld its ISO 2553 "
     "symbol with its number 1–7: 'a5' and a triangle on both sides of the line for the fin, a circle at the bend for "
     "the three all-round welds, the process number (135, 141, 131) in the tail. They show in the view only. (The "
     "second weldment, of the next stop, is hidden here.)",
     where="3 Looks > Welds (Weld symbols, Weld list…)", check=_check_welds, since="0.2.231", changed="0.2.370",
     models=("TEST.WELDMENT",), order=70)

stop("welds_cad", LOOK, "welds", "Welds from the CAD file",
     "A second invented weldment, exported as Inventor does (all its solid welds one part 'Welds'), seen close up. Its "
     "six beads came in with the import as welds: a fillet along the rib's foot, four short pieces on its other side "
     "(one intermittent weld), a ring round the tube, one bead round the box post's four corners, a fillet with "
     "unequal legs at the stiffener and a V groove with its cap between the two blue plates. Each keeps its CAD shape "
     "and has the app's looks: painted blue like the plate, ripples showing through, a narrow tint strip beside it. "
     "In the list they have the import icon; open one: 'From the CAD file (by its name) · fillet a4 · legs 10 × 6 mm'. "
     "Their symbols carry the numbers 8 to 13 (the first weldment's welds are 1 to 7; it is hidden here).",
     where="3 Looks > Welds (From the CAD file)", check=_check_welds_cad, since="0.2.251", changed="0.2.370",
     models=("TEST.WELDMENT.CAD",), order=80)

stop("workspace_welding", LOOK, "welds", "The workspace Welding",
     "The same weldment, the Workspace row on the left panel now says 'Welding' (its small arrow open). The side "
     "panel shows only what welding needs: 1 Import, 2 Structure, 3 Looks with Welds open, 5 Scene & Render (light, "
     "camera, picture). 4 Motion, 6 Animation, the render queue and the CNC machine are gone; the welds are all still "
     "there, with their symbols. Open the Workspace list: Welding, Machine builder, Video producer and Houses are new, each with its own "
     "icon and a star. Pick All functions to have everything back.",
     where="The Workspace row on the left panel", since="0.2.242", shot="Welds", setup=_welding_open,
     check=_check_workspace_welding, auto=lambda ctx, scene, st: "", models=("TEST.WELDMENT",), order=90)
