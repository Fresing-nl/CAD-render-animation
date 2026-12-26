"""The plants of the Netherlands (task 0814) as rows of the world's list: a region's mix may use them. Their shapes are
``core/plant_shapes.py``'s own; what an older project shows (no region picked) does not come from here but from
``core/scatter.KINDS``, as before."""
from __future__ import annotations

from . import Plant

_LOOK = ("tasks/0814/LOOK.md",)              # where each was looked up


def _own(pid, name, latin, kind, what, tall, **more):
    return Plant(pid, name, latin, kind, "dutch", tall, {"what": what}, source=_LOOK, **more)


PLANTS = (
    _own("oak", "Oak", "Quercus robur", "broadleaf", "oak", (9.0, 16.0), reach=5.6, cycle="deciduous", genera=("quercus",),
         species=("quercus robur", "quercus petraea")),
    _own("birch", "Birch", "Betula pendula", "broadleaf", "birch", (8.0, 15.0), reach=3.8, cycle="deciduous",
         genera=("betula",)),
    _own("alder", "Alder", "Alnus glutinosa", "broadleaf", "alder", (8.0, 14.0), reach=4.3, cycle="deciduous",
         genera=("alnus",)),
    _own("spruce", "Spruce", "Picea abies", "conifer", "spruce", (10.0, 20.0), reach=3.8, leaf="needleleaved",
         genera=("picea",)),
    _own("scots_pine", "Scots pine", "Pinus sylvestris", "conifer", "pine", (9.0, 17.0), reach=3.9, leaf="needleleaved",
         genera=("pinus",), species=("pinus sylvestris",)),
    _own("hawthorn", "Hawthorn", "Crataegus monogyna", "bush", "hawthorn", (0.9, 2.2), reach=1.1, cycle="deciduous",
         genera=("crataegus",)),
    _own("dogwood", "Dogwood", "Cornus sanguinea", "bush", "dogwood", (0.9, 2.0), reach=1.0, cycle="deciduous",
         genera=("cornus",)),
    _own("grey_willow", "Grey willow", "Salix cinerea", "bush", "grey willow", (0.8, 2.0), reach=1.2, cycle="deciduous",
         species=("salix cinerea",)),
    _own("meadow", "Meadow grass", "Poaceae", "grass", "meadow", (0.2, 0.36), reach=0.2, shapes=6, leaf="",
         genera=("poa", "lolium", "festuca")),
)

LIKE = {"tilia": "oak", "fagus": "oak", "acer": "oak", "fraxinus": "alder", "ulmus": "oak", "aesculus": "oak",
        "castanea": "oak", "platanus": "oak", "juglans": "oak", "prunus": "alder", "malus": "alder", "pyrus": "alder",
        "sorbus": "alder", "robinia": "birch", "carpinus": "alder", "abies": "spruce",
        "pseudotsuga": "spruce", "larix": "spruce", "tsuga": "spruce", "corylus": "hawthorn", "rosa": "hawthorn",
        "sambucus": "dogwood"}
