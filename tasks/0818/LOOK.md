# How the plants of 0818a grow – every fact with its source

Looked up on 22 Dec 2026 (search results and the publishers' pages). Heights = grown plants; the app's own range per kind is
in `core/plant_sets/base.py` (`tall`), a little inside these. The Dutch plants: `tasks/0814/LOOK.md`.

| Plant (way) | What was looked up | Source |
| --- | --- | --- |
| Coconut palm (palm) | 10 – 20 m, to 30; trunk 30 – 40 cm thick; fronds 4 – 7 m with 80 – 120 leaflets a side | [NParks](https://www.nparks.gov.sg/florafaunaweb/flora/5/6/5618), [US Forest Service](https://research.fs.usda.gov/download/treesearch/45147.pdf) |
| Umbrella acacia (umbrella) | 5 – 20 m, flat top, spread often more than the height | [Wikipedia](https://en.wikipedia.org/wiki/Vachellia_tortilis), [FAO](https://www.fao.org/4/Q2934E/Q2934E05.htm), [SANBI](https://pza.sanbi.org/node/9642) |
| Italian cypress (column) | 12 – 18 m high, 1 – 4 m wide | [RHS](https://www.rhs.org.uk/plants/133025), [UF/IFAS](https://ask.ifas.ufl.edu/publication/ST225) |
| Weeping willow (hanging) | 8 – 15 m, as wide as high; leaves 8 – 15 cm, twigs to the ground | [UF/IFAS](https://ask.ifas.ufl.edu/publication/ST576), [RHS](https://www.rhs.org.uk/plants/66012) |
| Cedar of Lebanon (tiers) | 12 – 18 m, to 40; flat tiers; needles 2 – 4 cm | [UF/IFAS](https://ask.ifas.ufl.edu/publication/ST136), [RHS](https://www.rhs.org.uk/plants/100314) |
| Baobab (thick) | 5 – 25 m; trunk to about 9 m thick, smooth grey folded bark; bare in the dry season | [Wikipedia](https://en.wikipedia.org/wiki/Adansonia_digitata), [SANBI](https://pza.sanbi.org/node/9652) |
| Moso bamboo (culms) | 10 – 28 m, about 18; stems 11 cm, to 18; joints 35 – 50 cm apart; leaves 8 – 10 cm | [Guadua Bamboo](https://www.guaduabamboo.com/blog/phyllostachys-edulis) |
| Olive (stems) | 6 – 10 m, to 15; leaves 4 – 10 cm, grey-green above, silver below | [NC State](https://plants.ces.ncsu.edu/plants/olea-europaea/) |
| Red mangrove (stilts) | 6 – 23 m; stilt roots over 10 – 33 % of the height; leaves 4 – 15 cm | [UF/IFAS](https://ask.ifas.ufl.edu/publication/FP502) |
| Saguaro (cactus) | 3 – 16 m, 30 – 75 cm thick, 12 – 30 ribs, arms from above 1.8 m | [National Park Service](https://www.nps.gov/sagu/learn/nature/saguaros.htm) |
| Century plant (rosette) | 0.9 – 1.8 m high, 1.8 – 3 m wide; leaves to 1.8 m, 8 – 15 cm wide | [Purdue](https://www.arboretum.purdue.edu/explorer/?p=5091), [NC State](https://plants.ces.ncsu.edu/plants/agave-americana), [RHS](https://www.rhs.org.uk/Plants/95075/Agave-americana/Details) |
| Dead tree (dead) | first the needles or leaves go, then the fine branches, then bark and larger branches | [US Forest Service](https://www.fs.usda.gov/media/218293) |
| Tall dry grass (blades) | thatching grass: tufts of 30 – 80 cm, to 1 m | [SANBI](https://pza.sanbi.org/node/10418) |

**The map's words:** OpenStreetMap [`leaf_type`](https://wiki.openstreetmap.org/wiki/Key:leaf_type),
[`leaf_cycle`](https://wiki.openstreetmap.org/wiki/Key:leaf_cycle),
[`natural=tree`](https://wiki.openstreetmap.org/wiki/Tag:natural%3Dtree). ESA WorldCover's class numbers:
[product user manual](https://pure.iiasa.ac.at/18983/1/WorldCover_PUM_V2.0.pdf).

**Tree heights (item 5):** ETH's global canopy height map (10 m, 2020) is
[CC BY 4.0](https://langnico.github.io/globalcanopyheight/); who fetches it credits Lang et al. 2023, Nature Ecology &
Evolution. Nothing is fetched here; `maker_scatter.HEIGHTS` takes a function that gives a height at a point.

**Regions:** Ecoregions2017 © Resolve, CC BY 4.0, [Dinerstein et al. 2017](https://doi.org/10.1093/biosci/bix014); which
ecoregion gives which region: `REGIONS.md`.
