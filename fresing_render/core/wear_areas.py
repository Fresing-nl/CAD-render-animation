"""Local changes to a machine's wear. Geometry in metres in its as-drawn axes, Z up here."""

from __future__ import annotations

import uuid

import numpy as np

from . import condition as CO

AREAS = "fr_wear_areas"            # machine: ordered choices, active index
MARKS = "fr_wear_marks"            # part: chosen membership or the measured plane, by area id
PREFIX = "fr_wa_"                  # derived shader vectors on a part
ACTIVE = "fr_wa_active"
DIRECTION = "fr_wa_direction"
LAYOUT = "fr_wa_layout"            # derived list of active masks on FR wear numbers
KINDS = {
    "LEVEL": ("Below a height", "Drag a level on this machine. The mark moves with the machine"),
    "BOX": ("In a box", "Put a box round the place to change. Move its centre and set the three widths"),
    "BALL": ("In a ball", "Set the centre and radius of a round patch"),
    "PARTS": ("Chosen parts", "Keep the parts you picked on this machine, including parts inside a picked assembly"),
    "SEA": ("Where the water came", "Read every frame of the built animation. Keep the highest sea line on each part"),
}
# Label, six signed changes, soft edge, raggedness (m) and tooltip.
PRESETS = {
    "SPLASH": ("Splash zone", (.47, .92, .16, .02, -.6, 0), .11, .085,
               "Put a broken band of rust just above the water or round the edge of the patch"),
    "UNDER": ("Under water", (.39, .62, .32, .14, -.9, -.15), .055, .045,
              "Dull the surface under the line, with patches of growth and little dust"),
    "CABLE": ("Rubbed by a cable", (.92, -.55, -.25, -.55, -.8, .25), .012, .006,
              "Rub the paint back to metal and leave some grease"),
    "WALK": ("Walked on", (.62, -.45, -.18, .24, -.7, 0), .045, .023,
             "Scuff the paint, rub away dust and leave dirt from boots"),
}


def preset(a, key):
    _, changes, soft, ragged, _ = PRESETS[key]
    a.update(profile=key, delta=list(changes), soft=soft, ragged=ragged)


def area(kind, lo=(-.5, -.5, 0.), hi=(.5, .5, 1.)):
    centre = (np.array(lo) + hi) / 2
    extent = np.maximum(.01, np.subtract(hi, lo))
    a = dict(id=uuid.uuid4().hex, kind=kind, centre=centre.tolist(), size=(extent * .5).tolist(),
             radius=float(extent.max() / 4), profile="", delta=[0, .6, 0, 0, 0, 0], soft=.03, ragged=.02)
    return a


def adjust(c, a):
    """The last area changing a channel wins there. Every change is relative to the ordinary choice."""
    values = tuple(min(1., max(0., (v if on else 0.) + d)) for v, on, d in zip(c.v, c.on, a["delta"]))
    return CO.Choice(values, differ=c.differ)


def plane(world, sea_z):
    """The water is below normal · local point = offset. Keep scale so distances are in metres."""
    return (*map(float, world[2, :3]), float(sea_z - world[2, 3]))


def axes(y_up):
    return np.array(((1., 0., 0., 0.), (0., 0., -1., 0.), (0., 1., 0., 0.), (0., 0., 0., 1.))) if y_up else np.eye(4)


def signature(index, a):
    """Identical slots on different machines use the same nodes. An absent attribute switches a slot off."""
    channels = ''.join(str(i) for i, d in enumerate(a["delta"]) if d)
    if not channels:
        return ""
    shape = {"LEVEL": "L", "SEA": "L", "BOX": "X", "BALL": "B", "PARTS": "P"}[a["kind"]]
    style = "S" if a["profile"] == "SPLASH" else "U" if a["profile"] == "UNDER" else "N"
    return f"{index}_{shape}{style}{int(bool(a['ragged']))}{a.get('planes', 1)}_{channels}"


def groups(sig):
    """Only store the channels this area changes. The first vector's presence is also its on/off switch."""
    channels = [CO.SLIDERS[int(i)] for i in sig.split('_')[2]]
    keys = [k for k in CO.KEYS if CO.OF[k] in channels]
    if "rust" in channels:
        keys.append("salt")
    if sig.split('_')[1][1] == "U":
        keys.append("growth")
    return [keys[i:i+3] for i in range(0, len(keys), 3)]


def vectors(sig, a, place, mark, role, choice, off):
    """A plane, point or box in part space. No tessellation, so even one large flat face can carry the boundary."""
    kind = a["kind"]
    if kind in ("SEA", "PARTS") and mark is None:
        return {}
    values = CO.amounts(role, adjust(choice, a), off)
    values["salt"] = max(0., a["delta"][1])
    values["growth"] = max(0., a["delta"][3])
    out = {str(i): tuple(values[k] for k in group) + (0.,) * (3 - len(group)) for i, group in enumerate(groups(sig))}
    if kind != "PARTS":
        if kind in ("LEVEL", "SEA"):
            line = mark[0] if kind == "SEA" else plane(place, a["centre"][2])
            for i in range(1, a.get("planes", 1)):
                extra = mark[i] if i < len(mark) else line
                out[f"n{i}"], out[f"o{i}"] = extra[:3], (extra[3], 0., 0.)
            out["n"], offset = line[:3], line[3]
        elif kind == "BALL":
            # CAD placements are rigid. Transform the centre once instead of every shaded pixel.
            out["p"] = tuple(place[:3, :3].T @ (a["centre"] - place[:3, 3]))
            offset = a["radius"]
        else:
            out["p"] = tuple(place[:3, 3] - a["centre"])
            for i, k in enumerate("xyz"):
                out[k] = tuple(place[i, :3])
            offset = 0.
            out["half"] = tuple(np.array(a["size"]) / 2)
        out["rim"] = (offset, 1. / max(.000001, a["soft"]), a["ragged"])
    return {PREFIX + sig + k: v for k, v in out.items()}
