"""Common datums for Full front parts. Heights are relative to the hatch sill.
All forward offsets start at the pressed wall. Only the frame sees the engine ports.
"""
from dataclasses import replace
import numpy as np

from .. import kit
from ._front import Assembly


def survey(r, places):
    """Use the actual cowl, lower intake and bonnet. Roof changes need no new layout."""
    hatch = places.get("behind_hatch")
    if not hatch or "behind_grille" not in places:
        return
    x, _, z = hatch.at
    plane = x + hatch.says["carrier"]
    old = not hatch.says["outline"]
    site = places["behind_bumper"].says["skid"]
    electric = r.kind == "electric"
    inlet = next((o for b in r.blocks for name, _, o in b.cuts
                  if name == ("GRILLE" if old else "INTAKE")), ())
    if not inlet:
        return
    low, high = np.min(inlet, 0)[1], np.max(inlet, 0)[1]
    nose = places["behind_grille" if old else "behind_bumper"].at[0]
    feet = tuple((round(float(r.blocks[0].body.front_at(y, h))-x, 5), y, round(h-z, 5))
                 for y, h in sorted(r.blocks[0].feet))
    bay = (electric, site, old, hatch.high, hatch.says["sill_height"])
    for slot in ("behind_hatch", "behind_engine_wall", "behind_grille", "behind_lamps"):
        p = places[slot]
        facts = dict(p.says, bay=bay, sill=round(z-p.at[2], 4))
        if slot == "behind_hatch":
            facts["feet"] = feet
            limits = ((min(hatch.says["carrier"]-.29, min(q[0] for q in feet)-.16), p.box[0][1]),
                      p.box[1], (0., max(q[2] for q in feet)+.09))
            p = replace(p, box=limits)
        if slot == "behind_grille":
            # The intake is in the bumper, well below the styling grille.
            # The cab survey has no engine. The truck adds its actual connections.
            facts.update(carrier=round(plane-x, 5), mouth=tuple(round(q, 4) for q in
                         (nose-x, low-z, high-z)), pack=())
            p = replace(p, at=hatch.at, on="frame", wide=hatch.wide, high=hatch.high,
                        deep=nose-x+1.1, box=((-1.1, nose-x), hatch.box[1], (low-z, hatch.high)))
        if slot == "behind_engine_wall":
            p = replace(p, box=((-0.26, 0.), *p.box[1:]))
        places[slot] = replace(p, says=facts)


def layout(bay, hand):
    """Washer, header, oil, filter (centre and size), dry box. Hand follows pedals only."""
    electric, site, old, height, cowl = bay
    if old:
        return (-.555, .60), (.38, .675), (-.36, .525), (0., .86, .32, .10), (.53, .58)
    if electric:
        return (-.73, .19), (.38, .18), None, (-.46, .31, .410, .175), (.565, .325)
    if site:
        return (.60, .245), (-.68, .275), (-.76, .11), (-.475 if hand > 0 else -.36, .42, .32, .125), (.46, .42)
    if height > .8:
        return (-.72, .31), (.575, .385), (.675, .185), (-.54, .565, .410, .175), (.735, .575)
    return (-.645, .26), (.49, .30), (.635, .123), (-.43, .458, .32, .125), (.61, .46)


def surround(a, name, mat, at, size, rim, node="body"):
    """Four rails around an open throat, not a shallow solid."""
    x, y, z = at
    d, w, h = size
    for s in (-1, 1):
        a.box(name, mat, (x, y+s*(w-rim)/2, z), (d, rim, h), .001, node)
        a.box(name, mat, (x, y, z+s*(h-rim)/2), (d, w-2*rim, rim), .001, node)


def neck(a, name, at, radius, colour, flip=False):
    x, y, z = at
    ring = kit.revolve(name+" NECK", "plastic",
                       [(radius-.009, 0), (radius-.004, 0), (radius-.004, .021),
                        (radius-.002, .023), (radius-.002, .026), (radius-.009, .026)],
                       24, "x", closed=True)
    a.parts.append(ring.moved(t=at))
    node = name.lower()+"_lid"
    a.doors[node] = (kit.Door((x+.026, y, z+radius), "y", 108) if flip else
                     kit.Door((x+.026, y, z), "x", 115))
    a.boss(name+" FILL CAP", colour, (x+.026, y, z), radius, .012, 24, node)
    if flip:
        a.box(name+" CAP HINGE", "steel", (x+.024, y, z+radius), (.010, .025, .009))
        a.box(name+" THUMB TAB", colour, (x+.032, y, z-radius), (.012, .025, .012), .003, node)
        a.line("SCREEN SYMBOL", "plate_white", [(x+.039, y+dy, z+dz) for dy, dz in
               [(-.015, .005), (-.011, -.008), (.011, -.008), (.015, .005), (0, .009), (-.015, .005)]], .001, node, 0)
    else:
        for i in range(12):
            t = i*np.pi/6
            a.boss(name+" GRIP", colour, (x+.027, y+(radius-.001)*np.sin(t), z+(radius-.001)*np.cos(t)),
                   .0025, .01, 6, node)
        a.box(name+" TURN BAR", colour, (x+.040, y, z), (.006, .044, .008), .002, node)


class Bay(Assembly):
    def run(self, name, mat, path, radius, node="body"):
        """Crimp both ends. Retain the intermediate bends with rubber lined clips."""
        self.line(name, mat, path, radius, node, 0)
        for i, centre in enumerate(path):
            u = np.subtract(path[min(i+1, len(path)-1)], path[max(i-1, 0)])
            d = u/np.linalg.norm(u)*min(.006, radius)
            end = i in (0, len(path)-1)
            self.line("SWAGE" if end else "P CLIP", "zinc" if end else "black",
                      [centre-d, centre+d], radius+.0018, node, 0)
