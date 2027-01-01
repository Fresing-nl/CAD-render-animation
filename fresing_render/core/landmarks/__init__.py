"""Named landmarks (1035n). See tasks/1035/n-API.md for the placement contract."""

import zlib
from dataclasses import dataclass

import numpy as np

from .pieces import LOOKS, Mesh, rotation


@dataclass(frozen=True)
class Site:
    name: str
    country: str
    wikidata: str
    notice: str
    # Overall length, width and road level at each end. None for buildings.
    deck: tuple = ()


ITALY = "Check Italian heritage permissions and fees with the custodian before selling a film."
CATALOGUE = {
    "eiffel": Site("Eiffel Tower", "FR", "Q243", "Use daylight or check permission for the tower's night lighting."),
    "khufu": Site(
        "Great Pyramid of Giza", "EG", "Q37200", "Check Egyptian heritage rules for commercial use of the pyramid."
    ),
    "golden": Site(
        "Golden Gate Bridge",
        "US",
        "Q44440",
        "Check location permits for on-site filming and rights to separate artwork.",
        (2737, 27.4, 75),
    ),
    "erasmus": Site(
        "Erasmusbrug",
        "NL",
        "Q1348188",
        "Keep the Rotterdam setting or check Dutch rights for an isolated or relocated view.",
        (802, 33.8, 15),
    ),
    "tower": Site(
        "Tower Bridge",
        "GB",
        "Q83125",
        "Check permits for filming on the bridge and rights to separate artwork.",
        (940 * 0.3048, 18, 10.8),
    ),
    "forth": Site(
        "Forth Bridge",
        "GB",
        "Q275",
        "Check location access and railway branding before commercial filming.",
        (2528, 9.8, 45.72),
    ),
    "sydney": Site(
        "Sydney Harbour Bridge",
        "AU",
        "Q54495",
        "Check location terms and rights to nearby artwork and Opera House branding.",
        (1149, 48.8, 53),
    ),
    "brandenburg": Site(
        "Brandenburg Gate",
        "DE",
        "Q82425",
        "Check public viewpoint, credits and alteration rules for a German exterior.",
    ),
    "arc": Site(
        "Arc de Triomphe", "FR", "Q64436", "Check French heritage conditions and rights to any recent installations."
    ),
    "pisa": Site("Leaning Tower of Pisa", "IT", "Q39054", ITALY),
    "atomium": Site(
        "Atomium", "BE", "Q180901", "Ask the Atomium rights holder about written permission for a featured view."
    ),
    "colosseum": Site("Colosseum", "IT", "Q10285", ITALY),
}


class Model:
    materials = tuple(LOOKS)

    def __init__(self, key, detail, seed, opening):
        self.site = CATALOGUE[key]
        self.notice = self.site.notice
        self.fine = ("far", "normal", "near").index(detail)
        self.seed = seed
        self.opening = opening
        self.parts = {}
        self.ends = ()
        self.guesses = []

    def part(self, name):
        # Edits to one support must not reshuffle the stones on its neighbour.
        if name not in self.parts:
            self.parts[name] = Mesh(zlib.crc32(name.encode(), self.seed), self.fine)
        return self.parts[name]

    @property
    def triangles(self):
        return sum(int(p["counts"].sum() - 2 * len(p["counts"])) for p in self.parts.values())


def build(key, detail="normal", *, at=(0, 0, 0), turn=0, scale=1, opening=0, seed=1, edits=None):
    """Apply edits in recipe space, then scale, rotate and translate all the pieces together."""
    if not (scale > 0 and 0 <= opening <= 100 and np.shape(at) == (3,) and np.isfinite([*at, turn, scale]).all()):
        raise ValueError("Use a positive scale, a finite placement and an opening from 0 to 100%.")
    model = Model(key, detail, seed, opening)
    transform = scale * rotation(turn).T
    if model.site.deck:
        from . import bridges as recipes

        length, width, level = model.site.deck
        model.ends = tuple(
            {
                "line": (np.array([s * length / 2, 0, level]) @ transform + at).tolist(),
                "level": at[2] + scale * level,
                "width": scale * width,
                "crossfall": 0.0,
                "direction": (s * rotation(turn)[:, 0]).tolist(),
                "surface": "rail" if key == "forth" else "asphalt",
                "footway": 0 if key == "forth" else 2 * scale,
            }
            for s in (-1, 1)
        )
    else:
        from . import monuments as recipes
    getattr(recipes, key)(model)
    for name in list(model.parts):
        mesh = model.parts.pop(name)
        edit = (edits or {}).get(name, {})
        if edit.get("delete") or not mesh.n:
            continue
        p = mesh.data()
        move = np.asarray(edit.get("move", (0, 0, 0)), float)
        if move.shape != (3,) or not np.isfinite(move).all():
            raise ValueError("Move a piece by three finite distances.")
        p["co"] = (p["co"] + move) @ transform + at
        if "material" in edit:
            p["mat"].fill(model.materials.index(edit["material"]))
        model.parts[name] = p
    return model


def from_map(thing, local=None, **options):
    from .place import from_map as place

    return place(thing, local, **options)
