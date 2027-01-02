"""City stock (1045). Each entry builds ordinary editable cars, not a new saved design.
Metres from the rail head. Measurements and estimates in tasks/1045/REF.md.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import consist, spec, train_row


@dataclass(frozen=True)
class Fleet:
    name: str
    kind: str
    bodies: int
    wide: float
    floor: float
    high: float
    doors: int                     # per side of a car or hanging tram section
    length: float                  # end car or hanging tram section
    trim: str
    colours: str                   # scheme and RAL numbers
    power: str = "wire"
    cabs: int = 2
    panes: str = "band"
    seating: str = "along"
    face: str = "slim"

    @property
    def use(self):
        return "tram" if self.kind in ("low", "classic") else "metro"

    def choices(self, design, rear=False):
        d = dict(body_across=self.wide, body_bed=self.floor, body_top=self.high, body_trim=self.trim,
                 body_inside=self.seating, body_panes=self.panes)
        if self.use == "metro":
            middle = design == "rail_metro_mid"
            length = round(self.length - (1.406 if middle else 0), 3)
            d.update(length=length, body_doors=str(self.doors), body_pane_wide=1.35 if self.panes == "single" else 2.,
                     body_door_wide=1.4 if self.doors == 3 else 1.3, gear_shoes="no" if self.power == "wire" else "yes")
            if self.kind == "tube":
                d.update(gear_motor="yes", power=300)
            if self.kind != "tube":
                d.update(gear_running=self.kind, pivots=round(length * .62, 2),
                         body_leaves="outside" if self.power == "wire" else "pocket")
                if self.power == "wire" and middle:
                    d["roof"] = ["pantograph", "air_flat"]
            if not middle:
                d.update(head_lamps=self.face, head_mask="slim" if self.panes == "single" else "cap",
                         head_way_out="yes" if self.kind == "tube" or self.face == "round" else "no")
        elif self.kind == "classic":
            d.update(length=self.length, body_doors=str(self.doors), head_lamps=self.face,
                     body_pane_wide=.85 if self.doors == 2 else 1.05, body_entry=.39)
        elif design == "rail_tram_mid":
            d.update(length=self.length, body_doors=str(self.doors), body_door_wide=1.4)
            if self.bodies == 3:
                d["roof"] = ["pantograph", "resistor"]
        elif design == "rail_tram_end":
            d.update(head_lamps=self.face, head_mask="cap" if self.panes == "band" else "slim",
                     head_eyes="cameras" if self.face == "slim" else "mirrors")
        if self.cabs == 1 and (rear or self.kind == "classic"):
            d["tail" if self.kind == "classic" else "head"] = "wall"
            if rear:
                d = {k: v for k, v in d.items() if not k.startswith("head_")}
        return d

    def train(self, seed=0):
        if self.kind in ("classic", "tube"):
            row = train_row.item("rail_tram_old" if self.kind == "classic" else "rail_metro_tube")
        elif self.kind == "low":
            row = consist.unit("tram", bodies=str(self.bodies))
        else:
            row = consist.unit("metro", cars=str(self.bodies))
        scheme, *codes = self.colours.split()
        paint = {"scheme": scheme, **{f"c{i}": "RAL " + col for i, col in enumerate(codes, 1)}}
        cars = []
        for i, car in enumerate(row):
            sp = car["v"]
            v = spec.change(sp, **self.choices(sp["design"], car["turned"]), paint=paint,
                            seed=int(spec.draw(seed, self.name, i) * 2**31))
            cars.append({**car, "v": v})
        return train_row.made(cars)


FLEETS = {f.name.lower(): f for f in (
    Fleet("Reed", "rail", 6, 3.00, 1.10, 3.77, 4, 20.296, "lagoon", "line 9010 5021", "third"),
    Fleet("Spindle", "rail", 3, 2.65, 1.02, 3.54, 3, 18.4, "fern", "broad 1015 6005", "third", panes="single", face="round"),
    Fleet("Petal", "rubber", 3, 2.78, 1.15, 3.62, 3, 17.8, "plum", "cab 4007 9006", "third"),
    Fleet("Burrow", "tube", 1, 2.68, .70, 2.883, 3, 16.66, "walnut", "line 5004 1007", "third", 1, "single", face="round"),
    Fleet("Kiln", "rail", 6, 3.14, 1.17, 3.85, 4, 21.2, "ember", "diagonal 9006 3003 7016", "third", panes="single", seating="mixed", face="round"),
    Fleet("Lyre", "rail", 3, 2.90, 1.08, 3.58, 4, 19.6, "indigo", "swoosh 5010 9010 2004"),
    Fleet("Fjord", "rail", 3, 3.10, 1.12, 3.74, 3, 22., "fern", "broad 5021 1015", "third", seating="across"),
    Fleet("Ripple", "rail", 6, 2.86, 1.14, 3.68, 4, 20., "lagoon", "line 7035 4007", panes="single", face="round"),
    Fleet("Polder", "low", 5, 2.40, .36, 3.55, 2, 7.2, "lagoon", "line 9010 6018", seating="mixed"),
    Fleet("Kite", "low", 7, 2.30, .32, 3.51, 2, 6.7, "plum", "cab 4007 1015", cabs=1, seating="across", face="round"),
    Fleet("Chime", "classic", 1, 2.35, .82, 3.14, 2, 14., "walnut", "broad 3003 1015", cabs=1, panes="single", seating="rows", face="one"),
    Fleet("Flint", "low", 5, 2.65, .34, 3.60, 2, 8.1, "indigo", "diagonal 9010 5010 1007", seating="across"),
    Fleet("Dune", "low", 3, 2.55, .35, 3.58, 2, 7.8, "ember", "swoosh 7016 2004 9010", seating="mixed", face="round"),
    Fleet("Linden", "classic", 1, 2.54, .85, 3.1, 3, 15., "fern", "line 1015 6005", panes="single", seating="rows", face="round"),
    Fleet("Cove", "low", 5, 2.50, .33, 3.52, 1, 6.5, "ember", "broad 5018 9006", panes="single", face="round"),
    Fleet("Skein", "low", 7, 2.45, .34, 3.57, 2, 7.5, "indigo", "line 5004 1021", seating="mixed"),
)}

# The same choice for every line of this use in the place, including the next tile.
USUAL = {"NL": ("reed", "polder"), "DE": ("spindle", "kite"), "BE": ("spindle", "chime"),
         "FR": ("petal", "flint"), "GB": ("burrow", "dune"), "US": ("kiln", "linden"),
         "SE": ("fjord", "cove"), "NO": ("fjord", "skein"), "DK": ("reed", "flint"), "JP": ("ripple", "chime")}


def local(country, use):
    return USUAL.get(country, ("lyre", "polder"))[use == "tram"]


def for_line(country, track, use):
    if track is not None and track.use == use:
        chosen = FLEETS.get(track.fleet)
        if chosen and chosen.use == use:
            return chosen
        country = track.style or country
    return FLEETS[local(country, use)]
