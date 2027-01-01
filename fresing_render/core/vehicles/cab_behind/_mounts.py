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
    # Extra stations where the hem turns around the lower front corner.
    fine = np.array([.010, .020, .032, .044, .058, .073])
    xs = np.sort(np.r_[xs, xs[-1]-fine, xs[0]+fine])
    zs = np.unique(np.round(np.r_[zs, low+fine, low+.054, low+.070], 4))
    x, z = np.meshgrid(xs, zs, indexing="ij")
    skin = _reach(r.body.field, np.stack((x.ravel(), np.zeros(x.size), z.ravel()), 1), (0, 1, 0)).reshape(x.shape)
    # A horizontal ray below the wheel arch can miss the cab. Only use hits on the side.
    y = float(r.across(xs[len(xs)//2], max(low + .2, r.floor))) + WALL
    for row in skin:
        hit = row > .7 * y
        if hit.any():
            row[:] = np.interp(zs, zs[hit], row[hit])
    skin -= y
    outline = _line((a - hx, z - low) for a, z in d["outline"])
    windows = tuple((n, _line((a - hx, z - low) for a, z in o)) for n, look, o in r.windows
                    if n.startswith("DOOR") and look == "side" and xs[0] < np.mean(o, axis=0)[0] < xs[-1])
    # The rear window pocket ends above the wheel recess. A narrow
    # divided window has to stop before the return at the door pull.
    stop = .230 if node == "door_rl" else .520
    if any(n == "DOOR GLASS VENT" for n, o in windows):
        stop = min(stop, .116)
    facts = dict(swing=abs(d["far"]), glass_band=r.blocks[0].glass_band, window_stop=stop,
                 wall=_line(zip(zs - low, skin[1:-1].min(0))), outline=outline, hinge=_r((0., hy - y)),
                 openings=windows, door_skin=grid(xs - hx, zs - low, skin))
    bounds = _box((xs[0] - hx-.072, max(.080, xs[-1] - hx)), (min(skin.min() - .095, hy-y-.12), max(hy-y+.046, skin.max())), (0, high - low))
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
    rise = float(r.body.roof_at(x+.2) - r.body.roof_at(x))/.2
    mid = float(r.body.roof_at(x)) - base + .014
    lid = _r((mid+rise*length/2, mid-rise*length/2))
    put("behind_roof", (back, 0., base), 2 * width, depth, WALL - .01,
        z=(float(crown.min()) - base-.012, max(*lid, float(crown.max()) - base + WALL)+.02),
        says=dict(lid_face=lid, roof=_line(zip(xs, line - base)), crown=grid(xs, ys, crown - base), vent=_r((x - back, length, wide))))


def boards(main, put):
    """Some cabs have separate running boards with no opening cut into a shell."""
    boxes = np.array(main.boards)
    lo, hi = boxes[:, 0].min(0), boxes[:, 1].max(0)
    x = (lo[0] + hi[0]) / 2
    put("behind_steps", (x, hi[1], lo[2] - .025), hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2] + .025,
        x=(lo[0] - x, hi[0] - x), y=(lo[1] - hi[1], 0), pair=True, on="frame",
        says=dict(outline=_line(((lo[0] - x, 0), (hi[0] - x, 0), (hi[0] - x, hi[2] - lo[2] + .025), (lo[0] - x, hi[2] - lo[2] + .025))),
                  treads=tuple(_r((b[2] - lo[2] + .025, b[1] - a[1], b[2] - a[2])) for a, b in boxes), open_steps=True))


def _clear_journals(p, axis):
    """Relieve a wraparound service panel where it reaches the door pin line."""
    from .. import kit
    x, y, _ = axis
    corner = p.name == "CORNER PANEL"
    radius = .072 if corner else .014
    if p.V[:, 1].max() < y-radius or p.V[:, 0].min() > x+radius:
        return p
    panel = kit.manifold(p)
    low, high = p.V[:, 2].min()-.01, p.V[:, 2].max()+.01
    for side in (-y, y):
        if corner:
            # Turn the edge of the wrap clear of the clevis and its fixing.
            cut = kit.rbox("CLEARANCE", "steel", (.200, .196, high-low),
                           (x-.028, side+np.sign(side)*.035, (low+high)/2), .016, 3)
        else:
            cut = kit.tube("CLEARANCE", "steel", [(x, side, low), (x, side, high)], radius, 20)
        panel -= kit.manifold(cut)
    face = kit.solid(p.name, p.mat, panel, node=p.node)
    face.panel = p.panel
    return face


def attach(parts, filled, axis=None):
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
        elif p.name in ("HATCH", "CORNER PANEL") and "behind_door" in filled and axis is not None:
            p = _clear_journals(p, axis)
        elif p.node in directions:
            if p.name == "DOOR GLASS":
                p = replace(p, node=panes[p.node])
            elif p.name.startswith(trim):
                delta = {"DOOR LINING": .008, "DOOR LINING POCKET": .034}.get(p.name, .019)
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
            yield prefix + "_r.lift", replace(lift, pivot=(x, -y, z), far=(0., -lift.far[1], lift.far[2]), on=place.on[:-1] + "r")
        if place.slot == "behind_roof" and "vent" in st.part.moving:
            vent = st.part.make(st.v.at("full", True)).doors["vent"]
            yield "behind_roof.vent", replace(vent, pivot=tuple(np.add(place.at, vent.pivot)))
