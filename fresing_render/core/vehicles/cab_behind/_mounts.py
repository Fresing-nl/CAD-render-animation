"""1017c2. The survey records dimensions only. No drawing or cab names here."""
import numpy as np

from ..cab_room import WALL, Place, _box, _line, _r, _reach, down


def grid(axis, cross, heights):
    return (_r(axis), _r(cross), tuple(_r(row) for row in heights))


def door(r, node):
    d = r.doors[node]
    hx, hy, _ = d["hinge"]
    low, high = d["low"], d["high"]
    xs = np.linspace(d["rear"], d["front"], 23)
    zs = np.linspace(low, high, 31)
    x, z = np.meshgrid(xs, zs, indexing="ij")
    skin = _reach(r.body.field, np.stack((x.ravel(), np.zeros(x.size), z.ravel()), 1), (0, 1, 0)).reshape(x.shape)
    # A horizontal ray below the wheel arch can miss the cab. Only use hits on the side.
    y = float(r.across(xs[11], max(low + .2, r.floor))) + WALL
    for row in skin:
        hit = row > .7 * y
        if hit.any():
            row[:] = np.interp(zs, zs[hit], row[hit])
    skin -= y
    outline = _line((a - hx, z - low) for a, z in d["outline"])
    windows = tuple((n, _line((a - hx, z - low) for a, z in o)) for n, look, o in r.windows
                    if n.startswith("DOOR") and look == "side" and xs[0] < np.mean(o, axis=0)[0] < xs[-1])
    facts = dict(wall=_line(zip(zs - low, skin[1:-1].min(0))), outline=outline, hinge=_r((0., hy - y)),
                 openings=windows, door_skin=grid(xs - hx, zs - low, skin))
    bounds = _box((xs[0] - hx, xs[-1] - hx), (skin.min() - WALL, skin.max() - .025), (0, high - low))
    return Place("behind_door", _r((hx, y, low)), down(WALL - .01), down(xs[-1] - xs[0]), down(high - low), bounds, facts, True, node)


def roof(r, put):
    back = r.back
    depth = r.dash - back
    xs = np.linspace(.075, depth - .045, 33)
    line = r.above(xs + back)
    width = float(r.across(r.says["mid"], float(line.min()) - .05))
    ys = np.linspace(0, .84 * width, 13)
    crown = r.above(xs[:, None] + back, ys[None, :])
    base = float(line.min())
    x, length, wide = r.blocks[0].vent
    put("behind_roof", (back, 0., base), 2 * width, depth, WALL - .01,
        z=(float(crown.min()) - base, float(crown.max()) - base + WALL),
        says=dict(roof=_line(zip(xs, line - base)), crown=grid(xs, ys, crown - base), vent=_r((x - back, length, wide))))


def boards(main, put):
    """Some cabs have separate running boards with no opening cut into a shell."""
    boxes = np.array(main.boards)
    lo, hi = boxes[:, 0].min(0), boxes[:, 1].max(0)
    x = (lo[0] + hi[0]) / 2
    put("behind_steps", (x, hi[1], lo[2] - .025), hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2] + .025,
        x=(lo[0] - x, hi[0] - x), y=(lo[1] - hi[1], 0), pair=True, on="frame",
        says=dict(outline=_line(((lo[0] - x, 0), (hi[0] - x, 0), (hi[0] - x, hi[2] - lo[2] + .025), (lo[0] - x, hi[2] - lo[2] + .025))),
                  treads=tuple(_r((b[2] - lo[2] + .025, b[1] - a[1], b[2] - a[2])) for a, b in boxes), open_steps=True))


def attach(parts, filled):
    """Keep the original glazing and lid, on their new joints in a split Full truck.

    The back of the old pull and pocket reached through the service sheet.
    Move the trim together onto its dry side, including on an already swung leaf.
    """
    from dataclasses import replace
    panes = {"door_fl": "behind_door.lift", "door_fr": "behind_door_r.lift",
             "door_rl": "behind_rear_door.lift", "door_rr": "behind_rear_door_r.lift"}
    trim = ("DOOR LINING", "DOOR ARM REST", "DOOR POCKET", "DOOR SWITCHES", "DOOR PULL", "DOOR LATCH")
    directions = {}
    if "behind_door" in filled:
        for p in parts:
            if p.name == "DOOR GLASS" and p.node in panes:
                # The narrow direction of the pane in plan gives the inward normal.
                normal = np.linalg.eigh(np.cov(p.V[:, :2].T))[1][:, 0]
                directions[p.node] = normal * (-1 if p.node.endswith("l") else 1) * np.sign(normal[1])
    for p in parts:
        if p.name == "ROOF HATCH" and "behind_roof" in filled:
            p = replace(p, node="behind_roof.vent")
        elif p.node in directions:
            if p.name == "DOOR GLASS":
                p = replace(p, node=panes[p.node])
            elif p.name.startswith(trim):
                delta = {"DOOR LINING": .008, "DOOR LINING POCKET": .023}.get(p.name, .019)
                p = p.moved(t=(*directions[p.node] * delta, 0.))
        yield p


def shared_joints(stands):
    """The core carries the glass and lid. Give their separate baked meshes the
    same local axes as the parts which drive them, even before joining the truck.
    """
    from dataclasses import replace
    for st in stands:
        place = st.place
        if place.slot == "behind_door" and "lift" in st.part.moving:
            lift = st.part.make(st.v.at("full", True)).doors["lift"]
            prefix = "behind_rear_door" if place.on == "door_rl" else "behind_door"
            x, y, z = np.add(place.at, lift.pivot)
            yield prefix + ".lift", replace(lift, pivot=(x, y, z), on=place.on)
            yield prefix + "_r.lift", replace(lift, pivot=(x, -y, z), on=place.on[:-1] + "r")
        if place.slot == "behind_roof" and "vent" in st.part.moving:
            vent = st.part.make(st.v.at("full", True)).doors["vent"]
            yield "behind_roof.vent", replace(vent, pivot=tuple(np.add(place.at, vent.pivot)))
