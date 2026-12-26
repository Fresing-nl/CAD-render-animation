"""The equipment file of a built-in crane class (task 0191) – plain Python.

The format of study 0180 section 4 (``core/lifting_library.py`` reads it): ``kind``, ``class``, ``name``, ``units``,
masses and centres of gravity per moving group, ``rig`` (the render-kit sheet's joints / cylinders / poses by part
names, plus what L4 needs to place and move it), ``charts`` (invented SAMPLE charts, ``charts.py``), ``hook_blocks``,
``outriggers`` / ``tracks`` / ``axles``, ``limits``, ``"sample": true`` and ``source``.

The centres of gravity come from the maker's solids (``common.group_cogs``); everything else from ``classes`` and
``charts``. Lengths in m, masses in t; the rig keeps the sheet's own units (mm, degrees) and says so.
"""

from __future__ import annotations

import math

from . import charts as K
from . import classes as C

FORMAT = "fresing-lifting-equipment"
FORMAT_VERSION = "1.0"
K_SHEAVE = round(1.0 / 0.98, 4)       # friction per sheave of the built-in and made cranes
SOURCE = "invented sample – Fresing Render"
NOTE = ("SAMPLE DATA – NOT FOR REAL LIFTS. An invented crane of this size class (Fresing Render, task 0191): the charts "
        "have a plausible shape only and belong to no real crane. Enter the chart of your real crane before you plan "
        "a lift.")


def _cls(name_or_cls):
    """A class by name, or a made crane's own dataclass (task 0204: ``params.to_class``)."""
    return C.find(name_or_cls) if isinstance(name_or_cls, str) else name_or_cls


def groups(name) -> dict:
    """Mass group -> {"parts": sub-assemblies / parts, "exclude": what inside them is another group's, "moves_with":
    the joint that carries it}. The maker works out each group's centre of gravity from these."""
    c = _cls(name)
    if c.kind == "AT":
        beams = [f"OUTRIGGER BEAM {f}{s}.ASM" for f in "FR" for s in "LR"]
        return {
            "carrier": {"parts": ["CARRIER.ASM"] + beams, "exclude": [], "moves_with": None},
            "superstructure": {"parts": ["SUPERSTRUCTURE.ASM", "LUFF CYLINDER BARREL", "LUFF CYLINDER ROD"],
                               "exclude": ["BOOM BASE.ASM", "COUNTERWEIGHT.ASM"], "moves_with": "Slew"},
            "counterweight": {"parts": ["COUNTERWEIGHT.ASM"], "exclude": [], "moves_with": "Slew"},
            "boom": {"parts": ["BOOM BASE.ASM"], "exclude": ["HOOK SWING.ASM"], "moves_with": "Luff"},
            "hook_block": {"parts": ["HOOK BLOCK.ASM"], "exclude": [], "moves_with": "Hoist"},
        }
    if c.kind == "CC":
        g = {
            "lower": {"parts": ["LOWER WORKS.ASM"], "exclude": [], "moves_with": "Travel"},
            "upper": {"parts": ["UPPER WORKS.ASM"] + [f"BOOM PENDANT {k} {s}" for k in ("BAR", "ROD") for s in "LR"],
                      "exclude": ["LATTICE BOOM.ASM", "COUNTERWEIGHT.ASM"], "moves_with": "Slew"},
            "counterweight": {"parts": ["COUNTERWEIGHT.ASM"], "exclude": [], "moves_with": "Slew"},
            "boom": {"parts": ["LATTICE BOOM.ASM"], "exclude": ["HOOK SWING.ASM", "LUFFING JIB.ASM"],
                     "moves_with": "Luff"},
            "hook_block": {"parts": ["HOOK BLOCK.ASM"], "exclude": [], "moves_with": "Hoist"},
        }
        if c.jib_cad > 0:
            g["jib"] = {"parts": ["LUFFING JIB.ASM"] + [f"JIB PENDANT {k} {s}" for k in ("BAR", "ROD") for s in "LR"],
                        "exclude": ["HOOK SWING.ASM"], "moves_with": "Jib"}
        return g
    if c.kind == "AF":
        return {
            "base": {"parts": ["BASE.ASM", "TILT HYDRAULIC CYLINDER BARREL L", "TILT HYDRAULIC CYLINDER BARREL R"], "exclude": [], "moves_with": None},
            "frame": {"parts": ["FRAME.ASM", "TILT HYDRAULIC CYLINDER ROD L", "TILT HYDRAULIC CYLINDER ROD R"], "exclude": ["HOOK SWING.ASM"], "moves_with": "Tilt"},
            "hook_block": {"parts": ["HOOK BLOCK.ASM"], "exclude": [], "moves_with": "Hoist"},
        }
    if c.kind in C.SHIP_KINDS:
        def pair(word):
            return [f"{word} CYLINDER {k} {s}" for k in ("BARREL", "ROD") for s in "LR"]
        g = {"base": {"parts": ["PEDESTAL.ASM"], "exclude": [], "moves_with": None},
             "column": {"parts": ["COLUMN.ASM"] + pair("LUFFING"), "exclude": ["MAIN BOOM.ASM"], "moves_with": "Slew"},
             "main_boom": {"parts": ["MAIN BOOM.ASM"], "exclude": ["HOOK SWING.ASM", "OUTER BOOM.ASM"], "moves_with": C.layout(c).pts["luff"]}}
        if c.kind == "SK":
            g["main_boom"]["parts"] += pair("KNUCKLE")
            g["outer_boom"] = {"parts": ["OUTER BOOM.ASM"], "exclude": ["HOOK SWING.ASM"], "moves_with": "Knuckle"}
        g["hook_block"] = {"parts": ["HOOK BLOCK.ASM"], "exclude": [], "moves_with": "Hoist"}
        return g
    beams = [f"STABILISER BEAM {f}{s}.ASM" for f in "FR" for s in "LR"]
    return {
        "truck": {"parts": ["TRUCK.ASM"] + beams, "exclude": [], "moves_with": None},
        "column": {"parts": ["COLUMN.ASM", "MAIN CYLINDER BARREL", "MAIN CYLINDER ROD"], "exclude": ["MAIN BOOM.ASM"],
                   "moves_with": "Slew"},
        "main_boom": {"parts": ["MAIN BOOM.ASM", "KNUCKLE CYLINDER BARREL", "KNUCKLE CYLINDER ROD"],
                      "exclude": ["OUTER BOOM.ASM"], "moves_with": "Main boom"},
        "outer_boom": {"parts": ["OUTER BOOM.ASM"], "exclude": ["HOOK SWING.ASM"], "moves_with": "Knuckle"},
        "hook_block": {"parts": ["HOOK BLOCK.ASM"], "exclude": [], "moves_with": "Hoist"},
    }


def masses(name) -> dict:
    c = _cls(name)
    if c.kind == "AT":
        return {"carrier": c.mass_carrier, "superstructure": c.mass_upper, "counterweight": max(c.counterweights),
                "boom": c.mass_boom, "hook_block": c.hook_mass}
    if c.kind == "CC":
        m = {"lower": c.mass_lower, "upper": c.mass_upper, "counterweight": max(c.counterweights),
             "boom": c.mass_boom, "hook_block": c.hook_mass}
        if c.jib_cad > 0:
            m["jib"] = c.mass_jib
        return m
    if c.kind == "AF":
        return {"base": c.mass_base, "frame": c.mass_frame, "hook_block": c.hook_mass}
    if c.kind in C.SHIP_KINDS:
        m = {"base": c.mass_base, "column": c.mass_upper, "main_boom": c.mass_boom, "hook_block": c.hook_mass}
        if c.kind == "SK":
            m["outer_boom"] = c.mass_jib
        return m
    return {"truck": c.mass_truck, "column": c.mass_column, "main_boom": c.mass_main, "outer_boom": c.mass_outer,
            "hook_block": c.hook_mass}


def _r(v, n=3):
    return round(float(v) / 1000.0, n)


def rig(name, step: str | None = None) -> dict:
    """The rig: the sheet's joints, cylinders and poses (mm, degrees – the STEP's own units) and, for L4, the mass
    groups, the hook, the hoist rope (a cable of 4 Motion > Cables and paths) and the crawler tracks."""
    c = _cls(name)
    L = C.layout(c)
    cyl = [{k: v for k, v in cy.items() if k != "fit"} for cy in L.cylinders]
    r = {
        "step": step or f"{c.name}.step", "units": "mm", "angles": "deg", "up_axis": "Z",
        "frame": "ground z = 0, slew axis = z axis, boom along +x in the CAD pose (joint values 0)",
        "joints": L.joints, "cylinders": cyl, "poses": L.poses, "start_pose": L.poses[0]["name"],
        "groups": {g: {"parts": d["parts"], "moves_with": d["moves_with"]} for g, d in groups(name).items()},
        "hook": {"assembly": L.hook_asm, "point": [round(v, 3) for v in L.hook_point], "joint": "Hoist",
                 "plumb": "the hook swing joints follow the boom's turns (ratio -1): the block hangs plumb"},
        "cables": [{"name": "Hoist rope", "part": "HOIST ROPE", "end_on": L.hook_asm, "look": "ROPE",
                    "note": "drawn in the CAD from the head sheave to the hook block: make it a cable whose end "
                            "stays on the hook block, so it follows the hoist"}],
    }
    if c.kind in C.SHIP_KINDS:
        r["frame"] = ("deck z = 0, slew axis = z axis, boom along +x and level in the CAD pose (joint values 0)" if c.kind != "AF" else
                      "deck z = 0, the hinges along y, +x = outboard, the legs upright in the CAD pose (joint values 0)")
        r["hook"]["falls"] = c.hook_falls
    if c.kind == "CC":
        r["tracks"] = [{"name": f"{side} track", "wheels": [f"DRIVE SPROCKET {s}", f"IDLER {s}"],
                        "link": f"TRACK LINK {s}", "riders": [f"TRACK SHOE {s}"], "joint": "Travel"}
                       for side, s in (("Left", "L"), ("Right", "R"))]
    return r


def limits(name) -> dict:
    c = _cls(name)
    L = C.layout(c)
    p = L.pts
    out = {"slew": [-180.0, 180.0], "hoist": [0.0, _r(p["hmax"], 2)], "max_line_pull": c.line_pull}
    if c.kind in C.SHIP_KINDS:
        if c.kind == "AF":
            out = {"hoist": out["hoist"], "max_line_pull": c.line_pull, "tilt_angle": list(c.tilt)}
        elif c.kind == "SK":
            out.update(main_boom_angle=[0.0, c.luff_max], knuckle_angle=[c.knuckle_min, 0.0])
        else:
            out.update(boom_angle=[0.0, c.luff_max])
        out.update(off_lead=c.off_lead, side_lead=c.side_lead)
    elif c.kind == "AT":
        out.update(boom_angle=[0.0, c.luff_max], boom_length=[_r(c.L0, 2), _r(c.Lmax, 2)],
                   telescope_sections=c.sections - 1, counterweight_steps=list(c.counterweights),
                   outrigger_spreads=[_r(s, 2) for s in c.spread])
    elif c.kind == "CC":
        out.update(boom_angle=[c.luff_min, c.luff_max], boom_lengths=list(c.boom_lengths),
                   model_boom=_r(c.boom_cad, 1), counterweight_steps=list(c.counterweights))
        if c.jib_cad > 0:
            out.update(jib_lengths=list(c.jib_lengths), model_jib=_r(c.jib_cad, 1),
                       jib_angle_to_boom=[-55.0, 5.0], jib_charts_boom_angle=80.0)
    else:
        out.update(slew=[-200.0, 200.0], main_boom_angle=list(c.main_range), knuckle_angle=list(c.knuckle_range),
                   extensions=c.extensions, lifting_moment_tm=c.moment, stabiliser_spreads=[_r(s, 2) for s in c.spread])
    return out


def footprint(name) -> dict:
    """``outriggers`` / ``tracks`` / ``axles`` for the ground checks C5 / C6 (m)."""
    c = _cls(name)
    L = C.layout(c)
    p = L.pts
    if c.kind in C.SHIP_KINDS:                         # it stands bolted on a ship: no supports of its own
        return {}
    if c.kind == "CC":
        tr = p["track"]
        return {"tracks": {"gauge": _r(c.gauge), "length": _r(tr["contact"]), "width": _r(c.shoe_w),
                           "centre": [0.0, 0.0], "joint": "Travel"}}
    jx = p["out_x"]
    pad = round((C.mobile_pad(c) if c.kind == "AT" else C.knuckle_pad(c)) / 1000.0, 3)   # task 0533: Pad size
    spreads = c.spread
    key = "outriggers"
    out = {key: {"centre": [_r((jx[0] + jx[1]) / 2), 0.0], "a": _r(abs(jx[0] - jx[1]) / 2),
                 "spreads": {lab: _r(s / 2) for lab, s in zip(("full", "middle", "narrow")
                                                               if len(spreads) == 3 else ("full", "narrow"), spreads)},
                 "spread_meaning": "b = half the spread across (pad centre to the crane's middle line)",
                 "stages": C.STAGES, "b_in": _r(p["pad_in"]),
                 "joint_meaning": f"each of the {C.STAGES} beam stages moves the joint's value: "
                                  f"b = b_in + {C.STAGES} x value",
                 "pad": [pad, pad],
                 "joint": "Outriggers" if c.kind == "AT" else "Stabilisers",
                 "jack_joint": "Jacks" if c.kind == "AT" else "Legs"},
           "axles": {"x": [_r(x) for x in p["axles"]], "tyres_per_axle": 2}}
    return out


def hook_blocks(name) -> list:
    c = _cls(name)
    most = c.max_cap if c.kind == "KB" else c.rated
    # task 0833e: a plate never says more than the rope lifts (whole 100 kg, rounded down)
    wll = round(min(most, math.floor(carries(c.line_pull, c.hook_falls) * 10.0 + 1e-6) / 10.0), 2)
    out = [{"name": "main", "mass": c.hook_mass, "falls": c.hook_falls, "sheaves": c.hook_falls // 2, "wll": wll}]
    if c.kind == "KB" and wll < most:                  # the largest loads hang on a hook fixed to the boom's end
        out.append({"name": "fixed", "mass": C.fixed_hook_mass(c), "falls": 0, "sheaves": 0, "wll": round(most, 2),
                    "assembly": "FIXED HOOK.ASM", "hoist": round(c.block_h - C.layout(c).pts["d0"], 1)})
    return out


def full_drum(rope_d: float, r: float, w: float, falls: int, hoist: float) -> float:
    """The flanges' radius of a hoist drum as the app draws it (``blender/lifting_rope._drum``) with all its rope on, mm, or
    a few mm more: layer by layer until ``falls`` x ``hoist`` mm of rope and three dead turns lie on it."""
    left = falls * min(max(hoist, 1000.0), 300000.0) + 6.0 * math.pi * (r + rope_d / 2)
    turns = max(1.0, math.floor(w / rope_d) - 0.5)
    out = r
    while left > 0.0 and out < 20.0 * r:
        left -= turns * 2 * math.pi * (out + rope_d / 2)
        out += rope_d
    return out + rope_d


def reeving(name) -> dict:
    """Task 0232: the hoist rope's reeving (mm, the rig's units): the rope's middle round a head and a block sheave,
    their pitch across the axle, the rope's diameter (from the winch's line pull: ``classes.rope_d``), where the block's
    sheave axle sits above the hook point, and the winch drum (centre in the CAD pose, barrel radius, width between its
    flanges, the joint it rides on). The drum of a crawler and a knuckle-boom crane is not in their model: the app draws it
    there. Task 0833e: on how many ropes the block hangs, where the rope ends beside the sheaves, the rollers it runs over
    on its way to the head (``rope_way``); the friction of real blocks (tasks/0833/REEVING.md)."""
    from . import rope_way
    c = _cls(name)
    L = C.layout(c)
    p = L.pts
    d = C.rope_d(c.line_pull)
    head_r = p["head_r"]
    block_r = min(head_r, 0.26 * c.block_h)
    ropes = C.ropes_of(c.hook_falls)
    wx, wz, wr = p["winch"]
    drum = {"centre": [round(wx, 1), 0.0, round(wz, 1)], "r": round(wr, 1), "w": round(p["winch_w"], 1),
            "joint": p.get("winch_joint", "Slew")}
    if c.kind in C.SHIP_KINDS:                         # its drum is a part of the model: the app draws the rope on it
        drum["own"] = True
    if ropes > 1:
        drum["y"] = round(p["winch_side"], 1)
    way = rope_way.way(c, L, dict(drum, r=wr + d / 2), head_r)
    if way:
        drum["leave"] = way.pop("leave")
    return {"units": "mm", "rope_d": d, "ropes": ropes, "head_r": round(head_r, 1), "block_r": round(block_r, 1),
            "head_pitch": round(C.PITCH * d, 1), "block_pitch": round(C.PITCH * d, 1), "dead_end": round(C.DEAD * d, 1),
            "block_above_hook": round(0.7564 * c.block_h, 1), "drum": drum, **way, "k": K_SHEAVE, "bearings": "roller",
            "source": "sheave efficiency 0.98 (rolling bearings), DIN 15020-1: K = 1 / 0.98"}


def carries(line_pull: float, falls: int) -> float:
    """What the falls lift at the winch's largest line pull (t): falls x pull x the reeving's efficiency."""
    from ..core import lifting_reeve as RV
    ropes = C.ropes_of(falls)
    return falls * line_pull * RV.efficiency(falls // ropes, K_SHEAVE)


def data(name, cogs: dict, step: str | None = None, cls_word: str | None = None) -> dict:
    """The whole equipment file of a class; ``cogs`` = group -> [x, y, z] m (from the maker's solids). A made crane
    (task 0204) passes its dataclass, its STEP file name and its size-class word ('AT-120')."""
    c = _cls(name)
    m = masses(name)
    missing = sorted(set(m) - set(cogs))
    if missing:
        raise ValueError(f"{name}: no centre of gravity for {', '.join(missing)}")
    cog = {g: [round(float(v), 3) for v in cogs[g]] for g in m}
    d = {
        "format": FORMAT, "format_version": FORMAT_VERSION,
        "kind": C.kind_of(c), "class": cls_word or c.name, "name": c.name,
        "units": {"mass": "t", "length": "m"},
        "mass": m,
        "cog": cog,
        "rig": rig(name, step),
        "charts": K.charts_of(c, cog),            # from the file's own centres of gravity (0349)
        "hook_blocks": hook_blocks(name),
        "limits": limits(name),
        "reeving": reeving(name),
        "sample": True,
        "source": SOURCE,
    }
    d.update(footprint(name))
    if c.kind in C.SHIP_KINDS:
        d["stands_on"] = "vessel"
        d["winch"] = {"speed": c.speed, "accel": c.accel, "delay": c.delay, "modes": list(c.modes)}
        if c.kind == "AF":
            wx, wz, wr = C.layout(c).pts["winch"]
            d["format_version"] = "1.1"
            d["winch"].update(lead=[round(wx, 1), 0.0, round(wz + wr, 1)], hold=True)
            d.pop("charts")
            d["tilt_charts"] = K.tilt_charts(c)
    return d
