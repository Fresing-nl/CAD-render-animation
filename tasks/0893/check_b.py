"""Parts in each other and loose ends in the closed bodies of task 0893b (by hand, not part of the app).

    ~/venv/bin/python tasks/0893/check_b.py <1023a's checkout> <out.txt> [only=<text>,<text>] [part=0/4] [deep=6]

Every shot of ``shots_b.py`` and the states between them (``on_the_way``), as the picture draws them (Close-up, the whole truck). Two looks at each: ``core/build_check.inspect`` of task 1023a, as its own
command calls it, kept where one of the pieces is the body's; and every pair of the body's own solids with a common piece over ``deep`` mm in all three directions (Manifold).
"""
from __future__ import annotations

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shots_b as B
import shots_d as D

C, S, G = dict(body="catering", body_cargo="trolleys", body_rear="roller", body_open="all"), dict(body="stage", body_open="set"), dict(body="beverage", body_cargo="crates")


SHELL = set("BODY BEAM,CROSS BEARER,SIDE SILL,BODY FLOOR,BOX FRONT,BOX WALL,BOX LINING,CORNER POST,CORNER CAP,FRONT SILL,FRONT RAIL,ROOF RAIL,ROOF SHEET,ROOF LINING,ROOF BOW,REAR POST,REAR HEAD,REAR SILL,LAMP FOOT,END MARKER,BEAM BRACKET,BEAM STRIP,"
            "SIDE DOOR FRAME,VENT FRAME,HATCH FRAME,WINDOW FRAME,ROLLER GUIDE,ROLLER DOOR,ROLLER LOCK,ROLLER FOOT,ROOF COVER,WINDOW,DRIP RAIL,LOCK KEEPER,FLOOR DRAIN,DOOR SEAL,DOOR EDGING,BOX DOOR,BOX HINGE,LOCK BAR,LOCK GUIDE,LOCK CAM,LOCK HANDLE,DOOR KEEPER,"
            "SIDE DOOR,SIDE DOOR SEAL,DOOR CATCH,DOOR BOWL,WINDOW HINGE,WINDOW BORDER,WINDOW STAY,CONTOUR TAPE,SHUTTER,SHUTTER GUIDE,SHUTTER FOOT,SHUTTER BOX,STEP SIDE,COLD WALL,CARTONS,CARTON TAPE,CRATES,CRATE GRIP,BOTTLE CAP,WALL FRAME,WALL LINING,END POST,BAY POST".split(","))


JOINED = [set(p.split("/")) for p in ("RUBBER BUFFER/REAR SILL,DOOR KICK PLATE/BOX LINING,TROLLEY BAR/WHEEL STOP,LEG HOSE/SCISSOR FRAME,LEG BEAM/SCISSOR FRAME,DECK EDGE/SIDE POST,DECK EDGE/CORNER POST,DECK EDGE/DECK,CAR WHEEL/COVERED CAR,CAR WHEEL RIM/COVERED CAR,"
                                      "COVERED CAR/WHEEL STRAP,COVERED CAR/WHEEL NET,TRACK EDGE/WHEEL TRACK,TRACK EDGE/INNER DECK,WHEEL TRACK/INNER DECK,LOADING BOARD/WAY TIP,LOADING BOARD/WAY GRIP,TIP RIB/WAY TIP,DECK RIB/INNER DECK,SHELF EDGE/SHELF,HOOD/CHIMNEY,CHIMNEY/ROOF SHEET,CHIMNEY/ROOF BOW,WARM PANS/BENCH TOP,HEAD GRILLE/STALL PARTITION,HEAD GRILLE/STALL FRAME,PARCEL TAPE/PARCELS,MAILER/TOTE,BODY BEAM/SLIDE BEAM,SIDE SILL/SLIDE BEAM,SIDE SILL/SLIDE RAIL,DECK SIDE/INNER DECK,CAR UNDERSIDE/COVERED CAR,COLD WALL/KICK PLATE,BODY BEAM/LEG HOSE,DOOR KNOB/SIDE DOOR LINING,BOX WALL/SIDE POST,REAR WALL/WINDOW FRAME,SLIDE WALL/WINDOW FRAME,CORNER CAP/SIDE PLANK,DOOR KICK PLATE/SIDE DOOR LINING,CANT RAIL/CORNER CAP,CANT RAIL/CORNER POST,CANT RAIL/REAR POST,CANT RAIL/REAR HEAD,CANT RAIL/CURTAIN,CURTAIN/CORNER CAP,CURTAIN RAIL/SIDE SILL,CURTAIN RAIL/CORNER POST,CURTAIN RAIL/SIDE MARKER,CURTAIN/SIDE MARKER,CORNER CAP/ROOF RUNNER,STANCHION/BODY FLOOR,STANCHION/SIDE SILL,STANCHION/CROSS BEARER,SIDE SLAT/SLAT POCKET,SLAT POCKET/STANCHION,SIDE SLAT/STANCHION,STAGE FRAME/SIDE SILL,STAGE FRAME/BOX WALL,STAGE FRAME/ROOF RAIL,SLIDE WALL/WINDOW,CAMERA/REAR HEAD,REAR WALL/SIDE DOOR FRAME,SIDE MARKER/STAIR HOOK,RAMP FRAME/SIDE SILL,RAMP FRAME/BOX WALL,POST TROLLEY/STANCHION INSERT,CURTAIN RAIL/DOOR HOLDER,ROOF SKIRT/CORNER CAP,LEG SCREW/STAGE LEG,COOLER FRAME/FRONT RAIL,LASHING RAIL/WAY SPRING,WINCH LEAD/BODY FLOOR,WHEEL CHOCK/WHEEL TRACK,TOOL HOOK/TOOL WALL,COOLER PIPE/FRONT SILL").split(",")]


def built_in(a, b) -> bool:
    """Two pieces of the shell or of one fitting: they are drawn one let into the other."""
    return {a, b} in JOINED or a in SHELL and b in SHELL or a.split()[0] == b.split()[0] or bool({w for n in (a, b) for w in n.split()} & {"SEAL", "RING", "PIN", "HINGE", "LAMP", "HEADS", "BOLT", "BRACKET", "FOOT", "GLAND", "PORT", "LUG", "CLAMP", "RATCHET", "HOUSING", "CASTOR", "EYE", "SLEEVE", "SINK", "CUP", "FAN", "NET", "EDGE", "HANDLE", "CATCH", "EDGING", "FLANGE"})


def on_the_way() -> dict:
    out = {f"way_catering_{u}": dict(C, body_up=u / 100) for u in (10, 50, 100, 130, 150, 200, 300)}
    out["way_catering_in"] = dict(C, body_bridge_out=0)
    out |= {f"way_beverage_{u}": dict(G, body_swing=u) for u in (5, 25, 50, 75, 90)}
    out["way_race_bare"] = dict(body="race_team", body_cargo="cars", body_length=9.0, body_open="set", body_awning="no")
    out["way_curtain_half"] = dict(body="curtain", body_roof="lifts", body_roof_open=50, body_post_kind="slide", body_posts=2, body_open="left")
    out["way_money_side"] = dict(body="money", body_open="all", body_hatch="side")
    out["way_live_three"] = dict(body="livestock", body_decks=3, body_open="rear", body_closed_front=2.0)
    out["way_rooms_cages"] = dict(body="reefer", body_open="rear", body_rooms="two", body_cargo="cages", body_length=7.2)
    out["way_rooms_meat"] = dict(body="reefer", body_open="rear", body_rooms="two", body_meat="yes", body_length=7.2)
    return out


def welded(p):
    import manifold3d as M
    from fresing_render.core.vehicles import kit
    W, T = kit.weld(p.V, p.T, 1e-6)
    m = M.Manifold(M.Mesh64(np.asarray(W, float), np.asarray(T, np.uint64)))
    return m if m.status() == M.Error.NoError and m.volume() > 0 else None


def solids(parts, deep):
    """(names, extent of the common solid in mm, where) of every pair deeper than ``deep``."""
    lo, hi = np.array([p.V.min(0) for p in parts]), np.array([p.V.max(0) for p in parts])
    kept = {}
    for i in range(len(parts)):
        hit = np.minimum(hi[i], hi[i + 1:]) - np.maximum(lo[i], lo[i + 1:])
        for j in np.flatnonzero((hit > deep).all(1)) + i + 1:
            if parts[i].name == parts[j].name or built_in(parts[i].name, parts[j].name):
                continue
            for k in (i, j):
                if k not in kept:
                    kept[k] = welded(parts[k])
            if kept[i] is None or kept[j] is None:
                continue
            m = kept[i] ^ kept[j]
            if m.is_empty():
                continue
            b = np.array(m.bounding_box())
            e = b[3:] - b[:3]
            if (e > deep).all() and m.volume() > deep ** 3 * 2:
                yield tuple(sorted((parts[i].name, parts[j].name))), np.round(e * 1000).astype(int), np.round((b[3:] + b[:3]) / 2, 3)


def main():
    A = dict(a.split("=", 1) for a in sys.argv[3:])
    import bpy                                                               # noqa: F401
    import fresing_render.core as core
    core.__path__.append(os.path.join(sys.argv[1], "fresing_render", "core"))
    from fresing_render.core import build_check
    from fresing_render.core.vehicles import modular, truck_frame as F
    states = {**{i: s[0] for i, s in B.shots().items()}, **on_the_way()}
    names = [i for i in states if not A.get("only") or any(t in i for t in A["only"].split(","))]
    k, n = (int(q) for q in A.get("part", "0/1").split("/"))
    deep = float(A.get("deep", 6)) / 1000
    lines = []
    for i in names[k::n]:
        try:
            lay = F.FRAME.layout(D.truck(**states[i]))
        except ValueError as e:
            lines.append(f"REFUSED {i}: {e}")
            continue
        parts, own = [], []
        for p in lay.pieces():
            m = modular.spun(modular.model_of(p, "close", False, F.BUDGET), p)
            parts += m.parts
            own += [p.kind == "body"] * len(m.parts)
        mine = [p for p, o in zip(parts, own) if o]
        faults = [f for f in build_check.inspect(parts, detailed=True) if any(own[q] for q in f.parts)]
        c, first = Counter((f.kind, f.names) for f in faults), {}
        for f in faults:
            first.setdefault((f.kind, f.names), f)
        pairs = list(solids(mine, deep))
        c2, most = Counter(q[0] for q in pairs), {}
        for q in pairs:
            if q[0] not in most or min(q[1]) > min(most[q[0]][1]):
                most[q[0]] = q
        lines.append(f"== {i}: 1023a {len(faults)} · solids {len(pairs)}")
        lines += [f"  1023a {q} x {f.kind} {' / '.join(f.names)} {f.depth * 1000:.0f} mm at {tuple(round(x, 2) for x in f.point)}{'' if f.visible else ' hidden'}" for (key, q) in c.most_common() for f in (first[key],)]
        lines += [f"  solid {q} x {' / '.join(key)} {tuple(map(int, most[key][1]))} mm at {tuple(map(float, most[key][2]))}" for key, q in c2.most_common()]
    open(sys.argv[2], "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
