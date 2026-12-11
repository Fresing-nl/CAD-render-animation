"""Test tour set "finishes": Finishes – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _look, _shot, stop, tour_set

# task 0274: the finishes on the sample board of test_finishes.step (tools/make_test_finishes.py): part name -> (the
# library material, its colour); the headset shows the owner's photo of study 0270 (knurled knob, spun cap, moulded
# cross-hatch shell, soft-touch band, speaker cloth, leather cushions)
FINISH_BOARD = {
    "KNOB DIAMOND KNURL": ("knurl_diamond", ""), "KNOB STRAIGHT KNURL": ("knurl_straight", ""),
    "GRIP HANDLE": ("rubber_grip", "RAL 9005"), "CAP SPUN": ("spun", ""), "SHAFT FACED": ("faced", ""),
    "BUSHING HONED": ("honed", ""), "CUP CROSS-HATCH": ("crosshatch", "RAL 5010"),
    "DISC SPEAKER CLOTH": ("fabric", "RAL 7016"), "DISC GRILLE": ("grille", "RAL 9005"), "PLATE TREAD": ("tread", ""),
    "PLATE PERFORATED": ("perforated", ""), "PLATE EXPANDED": ("expanded", ""), "WAY SCRAPED": ("scraped", ""),
    "BAND SOFT-TOUCH": ("soft_touch", "RAL 7021"), "BLOCK BEAD-BLASTED": ("bead_blasted", ""),
    "BLOCK SHOT-BLASTED": ("shot_blasted", ""), "BLOCK HAMMERTONE": ("hammertone", "RAL 6011"),
    "BLOCK WRINKLE": ("wrinkle", "RAL 9005"), "PLATE ANTI-SKID": ("antiskid", "RAL 7040"),
    "CUP VDI 30": ("vdi", "RAL 7012"), "CUP LEATHER": ("leather", "RAL 8017"), "PLATE SPANGLE": ("spangle", ""),
    "BLOCK AS-CAST": ("as_cast", ""),
    "HEADSET BAND": ("soft_touch", "RAL 9005"), "HEADSET YOKE": ("bead_blasted", ""),
    "HEADSET CUP": ("crosshatch", "RAL 5010"), "HEADSET CUSHION": ("leather", "RAL 9005"),
    "HEADSET DISC": ("fabric", "RAL 9005"), "HEADSET CAP": ("spun", ""), "HEADSET KNOB": ("knurl_diamond", ""),
    # task 0318: carbon fibre on curved parts and folds, perlage, the Rust slider on six metals
    "CUP CARBON": ("carbon_fibre", ""), "TUBE CARBON": ("carbon_fibre", ""), "PANEL CARBON": ("carbon_fibre", ""),
    "HOOD CARBON": ("carbon_fibre", ""), "PLATE CARBON": ("carbon_fibre", ""), "DISC PERLAGE": ("perlage", ""),
    "PLATE RUST BARE STEEL": ("steel_raw", ""), "BLOCK RUST CAST IRON": ("cast_iron", ""),
    "BLOCK RUST PAINTED": ("paint_satin", "RAL 5010"), "BLOCK RUST GALVANIZED": ("galvanized", ""),
    "PLATE RUST STAINLESS": ("stainless_brushed", ""), "PLATE RUST ALUMINIUM": ("aluminium_machined", ""),
}

#: task 0318: the rust row's Wear and Rust (stainless and aluminium have no Rust slider: the value stays unused)
RUST_BOARD = {"PLATE RUST BARE STEEL": (0.0, 0.7), "BLOCK RUST CAST IRON": (0.3, 0.45), "BLOCK RUST PAINTED": (0.5, 0.8),
              "BLOCK RUST GALVANIZED": (0.4, 0.6), "PLATE RUST STAINLESS": (0.0, 0.8),
              "PLATE RUST ALUMINIUM": (0.0, 0.8)}

#: the carbon panel and hood show the plain weave, matte; the rest the 2x2 twill, glossy
CARBON_PLAIN = ("PANEL CARBON",)


def finishes_demo(scene) -> dict:
    """Task 0274: every part of the finishes test model in a group of its own with its finish (the board's 23 and the
    headset's). Returns {part name: group}. Used by the test tour and the PC check."""
    from .. import build, logic
    s = scene.fresing
    by_name: dict = {}
    for ob in build.iter_parts(scene):
        by_name.setdefault(ob.get(build.PROP_NAME, ""), []).append(ob)
    groups = {}
    for name, (mat_id, colour) in FINISH_BOARD.items():
        obs = by_name.get(name)
        if not obs:
            continue
        group = f"Finish: {name.title()}"
        for ob in obs:
            ob["fr_group_manual"] = group
        logic.ensure_group(s, group)
        groups[name] = group
    logic.apply_rules(scene)
    for name, group in groups.items():
        g = s.groups[group]
        mat_id, colour = FINISH_BOARD[name]
        g.material = mat_id
        if colour:
            g.color = colour
        if name in RUST_BOARD:
            g.wear, g.rust = RUST_BOARD[name]
        if name in CARBON_PLAIN:
            g.fin_kind, g.fin_amount = "PLAIN", 0.0
    logic.refresh_group_materials(scene)
    from .. import cameras
    cameras.update_pixel_angle(scene)
    return groups


@tour_set("finishes", "Finishes", "test_finishes.step", added="0.2.229", changed="0.2.464", order=70)
def build_finishes(b: Build):
    """Task 0274: the 23 finishes on the sample board and the headphone-like set, seen from the front; task 0318: the
    carbon fibre and perlage samples and the rust row in front of them."""
    sc = b.scene
    _look("PRODUCT")
    finishes_demo(sc)
    _camera(b, "HIGH", "Tour finishes", lens=50.0)
    _shot(b, "@finishes")


def _check_finishes(scene):
    """Every board part has its finish; the knurled knob carries the face data (round faces with a whole number of
    teeth, end faces on its axis); the fade's pixel angle follows the camera."""
    import numpy as np

    from ...core import finishes as fin_core
    from .. import build, cameras, finishes
    parts = {ob.get(build.PROP_NAME, ""): ob for ob in build.iter_parts(scene)}
    missing = [n for n in FINISH_BOARD if n not in parts]
    _check(not missing, f"missing parts: {', '.join(missing)}")
    wrong = [n for n, (m, _c) in FINISH_BOARD.items()
             if parts[n].active_material is None or parts[n].active_material.get("fr_material") != m]
    _check(not wrong, f"without their finish: {', '.join(wrong)}")
    built = {parts[n].active_material.get(finishes.PROP_FINISH) for n in FINISH_BOARD} - {None}
    _check(len(built) == len(fin_core.on_board()), f"{len(built)} finishes built, not {len(fin_core.on_board())}")
    # task 0318: the rust row rusts where it is logical, the carbon dome is a sphere, the tube has a closed ring
    from .. import rust
    rusty = [n for n in RUST_BOARD if float(parts[n].active_material.get(rust.PROP, 0.0)) > 0]
    _check(sorted(rusty) == sorted(n for n in RUST_BOARD if "STAINLESS" not in n and "ALUMINIUM" not in n),
           f"rusty: {', '.join(rusty)}")
    cup = parts["CUP CARBON"].data
    kc = np.empty(len(cup.polygons), np.float32)
    cup.attributes["fr_fx_k"].data.foreach_get("value", kc)
    _check((np.abs(kc) == 3).any(), "the carbon cup's dome was not read as a sphere")
    knob = parts["KNOB DIAMOND KNURL"].data
    _check(finishes.has_faces(knob), "the knurled knob has no face data")
    k = np.empty(len(knob.polygons), np.float32)
    knob.attributes["fr_fx_k"].data.foreach_get("value", k)
    r = np.empty(len(knob.polygons), np.float32)
    knob.attributes["fr_fx_r"].data.foreach_get("value", r)
    _check((k == 1).any() and (k == 2).any(), "the knob's round face or end faces were not found")
    radius = float(np.median(r[k == 1]))
    _check(abs(radius - 0.010) < 0.0003, f"the knob's round face has radius {radius * 1000:.2f} mm, not 10")
    angle = scene.get(fin_core.PIXEL_PROP, 0.0)
    _check(abs(angle - cameras.pixel_angle(scene)) <= 0.011 * angle, "the fade's pixel angle is not the camera's")
    n = fin_core.teeth(radius, 0.0008, 30.0)
    return (f"{len(built)} finishes; knob Ø{radius * 2000:.1f} mm: {n} teeth round it; pixel angle {angle:.2e} rad; "
            f"{len(rusty)} rusty groups")


stop("finishes", LOOK, "finishes", "Finishes, carbon fibre and rust",
     "A board of 23 samples in their finishes, from the back row: diamond and straight knurled knobs, a rubber grip, a "
     "spun cap, a shaft with a faced end, a honed half bushing; a blue cross-hatch cup, speaker cloth, a black grille "
     "with holes, tread, perforated and expanded plates; scraped way, soft-touch arch, bead- and shot-blasted, "
     "hammertone and wrinkle blocks; anti-skid plate, VDI and leather cups, a spangled plate, an as-cast block. In "
     "front of them: carbon fibre on a cup, a tube with a cone, a U-shaped folded panel (plain weave, matte), a "
     "free-form hood and a plate – the weave runs on round the curves and across the folds without a seam – and a "
     "perlage disc; then the rust row: rusty bare steel, a cast iron block with rust patches, a blue painted block "
     "rusting at its worn edges with short streaks below, a galvanized block with white rust, and stainless and "
     "aluminium plates that stay clean. On the left a headphone-like set: knurled knob, spun cap, cross-hatch cups, "
     "leather cushions. Look in rendered view and zoom in: the patterns show up close and fade calmly further away.",
     where="3 Looks: a group's Material (Metal, Plastic & rubber, Paint …) and its own settings under it (Pitch, "
           "Angle, Metal, Kind …); Rust under Wear", since="0.2.229", changed="0.2.237", check=_check_finishes,
     order=150)
