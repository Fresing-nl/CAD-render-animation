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

## Task 0818b – cold and temperate lands

Height = what the app grows (grown plants stay a little inside the source's height; a street or wood edge has few record trees).
Crown, bark and leaf numbers: the rows of `core/plant_sets/cold.py` and `temperate.py`. Looked up 22 Dec 2026, from search
results, not every page read in full.

| Plant | Height grown | Source |
| --- | --- | --- |
| Norway spruce (*Picea abies*, whorls) | 12 – 24 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/st448), [plantdatabase.uconn.edu](https://plantdatabase.uconn.edu/detail.php?pid=309) |
| Narrow northern spruce (*Picea obovata*, whorls) | 9 – 18 m | [conifers.org](https://conifers.org/pi/Picea_obovata.php) |
| Larch (*Larix decidua*, whorls) | 11 – 22 m | [naturescalendar.woodlandtrust.org.uk](https://naturescalendar.woodlandtrust.org.uk/what-we-record-and-why/species-we-record/trees/european-larch/), [plants.ces.ncsu.edu](https://plants.ces.ncsu.edu/plants/larix-decidua/common-name/european-larch) |
| Scots pine, tall (*Pinus sylvestris*, tree) | 12 – 22 m | [rhs.org.uk](https://www.rhs.org.uk/plants/13141/pinus-sylvestris/details), [dendro.cnre.vt.edu](https://dendro.cnre.vt.edu/DENDROLOGY/carddetail.cfm?ID=112) |
| Silver birch (*Betula pendula*, hanging) | 10 – 20 m | [rhs.org.uk](https://www.rhs.org.uk/plants/2261/betula-pendula/details), [vdberk.co.uk](https://www.vdberk.co.uk/trees/betula-pendula/) |
| Mountain birch (*Betula pubescens*, stems) | 3 – 7 m | [nina.no](https://www.nina.no/Portals/NINA/Bilder%20og%20dokumenter/PDF%202022/Mountain%20birch.pdf), [pmc.ncbi.nlm.nih.gov](https://pmc.ncbi.nlm.nih.gov/articles/PMC4242221) |
| Aspen (*Populus tremula*, tree) | 10 – 20 m | [gabrielhemery.com](https://gabrielhemery.com/knowledge/species/populus-tremula/), [scottishwildlifetrust.org.uk](https://scottishwildlifetrust.org.uk/?p=1760277) |
| Rowan (*Sorbus aucuparia*, tree) | 5 – 11 m | [rhs.org.uk](https://www.rhs.org.uk/plants/17539/sorbus-aucuparia/details), [forest.jrc.ec.europa.eu](https://forest.jrc.ec.europa.eu/media/atlas/Sorbus_aucuparia.pdf) |
| Juniper (*Juniperus communis*, shrub) | 1 – 3.2 m | [rhs.org.uk](https://www.rhs.org.uk/plants/9557/wd/details), [stihl.com](https://www.stihl.com/792.aspx?idTree=49) |
| Bilberry (*Vaccinium myrtillus*, shrub) | 0.25 – 0.55 m | [silvafennica.fi](https://silvafennica.fi/pdf/9899), [pub.epsilon.slu.se](https://pub.epsilon.slu.se/id/document/20420632) |
| Heather (*Calluna vulgaris*, shrub) | 0.3 – 0.7 m | [fs.usda.gov](https://www.fs.usda.gov/database/feis/plants/shrub/calvul/all.html) |
| Dwarf birch (*Betula nana*, shrub) | 0.4 – 1 m | [wikipedia.org](https://en.wikipedia.org/wiki/Betula_nana), [bsbi.org](https://bsbi.org/download/5687) |
| Downy willow (*Salix lapponum*, shrub) | 0.6 – 1.5 m | [rhs.org.uk](https://www.rhs.org.uk/plants/16261/salix-lapponum/details), [wikipedia.org](https://en.wikipedia.org/wiki/Salix_lapponum) |
| Dwarf mountain pine (*Pinus mugo*, shrub) | 1 – 3 m | [rhs.org.uk](https://www.rhs.org.uk/plants/13101/wd/details), [woodyplants.cals.cornell.edu](https://woodyplants.cals.cornell.edu/plant/print/177) |
| Cushions and moss (*Silene acaulis*, shrub) | 0.05 – 0.12 m | [rhs.org.uk](https://www.rhs.org.uk/plants/17314/wd/details), [wikipedia.org](https://en.wikipedia.org/wiki/Silene_acaulis) |
| Sedge and hair grass (*Carex*, blades) | 0.18 – 0.42 m | [data.jncc.gov.uk](https://data.jncc.gov.uk/data/a17ab353-f5be-49ea-98f1-8633229779a1/IllustratedGuideBritishUplandVegetation-2004.pdf) |
| Beech (*Fagus sylvatica*, tree) | 14 – 24 m | [rhs.org.uk](https://www.rhs.org.uk/plants/7127/fagus-sylvatica/details), [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST244) |
| Old oak (*Quercus robur*, tree) | 11 – 20 m | `tasks/0814/LOOK.md` |
| Lime (linden) (*Tilia x europaea*, tree) | 11 – 21 m | [rhs.org.uk](https://www.rhs.org.uk/plants/18225/tilia-cordata/details), [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST637) |
| Norway maple (*Acer platanoides*, tree) | 9 – 18 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST028) |
| Purple Norway maple (*Acer platanoides*, tree) | 8 – 14 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST028), [ifas.ufl.edu](https://ask.ifas.ufl.edu/st037) |
| Ash (*Fraxinus excelsior*, tree) | 12 – 23 m | [forest.jrc.ec.europa.eu](https://forest.jrc.ec.europa.eu/media/atlas/Fraxinus_excelsior.pdf), [woodlandtrust.org.uk](https://woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/ash/) |
| Dutch elm (*Ulmus x hollandica*, tree) | 10 – 19 m | [vdberk.co.uk](https://www.vdberk.co.uk/index.php/en_GB/pdf/tree/3110/ulmus-lobel.pdf), [wur.nl](https://wur.nl/upload_mm/1/6/4/a32d65df-b1ba-472c-9ffd-714cd04d0452_ulmholf.pdf) |
| Horse chestnut (*Aesculus hippocastanum*, tree) | 11 – 20 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST061), [trees.umn.edu](https://trees.umn.edu/horse-chestnut-aesculus-hippocastanum) |
| London plane (*Platanus x hispanica*, tree) | 11 – 23 m | [woodlandtrust.org.uk](https://www.woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/london-plane), [dendro.cnre.vt.edu](https://dendro.cnre.vt.edu/dendrology/syllabus/factsheet.cfm?ID=307) |
| Lombardy poplar (*Populus nigra 'Italica'*, column) | 14 – 25 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST501), [rhs.org.uk](https://www.rhs.org.uk/plants/65086/lombardy-poplar/details/) |
| White willow (*Salix alba*, tree) | 10 – 19 m | [ebben.nl](https://www.ebben.nl/en/treeEbb/saalba-salix-alba/) |
| Pollard willow (knotwilg) (*Salix alba*, pollard) | 4.2 – 6.6 m | [edepot.wur.nl](https://edepot.wur.nl/270391), [bnnvara.nl](https://www.bnnvara.nl/vroegevogels/artikelen/wild-wil-wilg) |
| Cherry (*Prunus avium*, tree) | 5 – 11 m | [woodlandtrust.org.uk](https://woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/wild-cherry/) |
| Douglas fir (*Pseudotsuga menziesii*, whorls) | 16 – 30 m | [rhs.org.uk](https://www.rhs.org.uk/plants/14090/Pseudotsuga-menziesii/Details), [forestryengland.uk](https://www.forestryengland.uk/tree-species/douglas-fir) |
| Fir (*Abies alba*, whorls) | 12 – 24 m | [treesandshrubsonline.org](https://www.treesandshrubsonline.org/articles/abies/abies-alba) |
| Hazel (*Corylus avellana*, shrub) | 1.8 – 4.2 m | [rhs.org.uk](https://www.rhs.org.uk/plants/4511/corylus-avellana/details), [forestryandland.gov.scot](https://forestryandland.gov.scot/learn/trees/hazel) |
| Elder (*Sambucus nigra*, shrub) | 1.6 – 3.6 m | [rhs.org.uk](https://rhs.org.uk/advice/profile?PID=848) |
| Bramble (*Rubus fruticosus*, shrub) | 0.6 – 1.3 m | [wildlifetrusts.org](https://www.wildlifetrusts.org/index%2Ephp/node/407) |
| Wind-bent pine (*Pinus nigra*, tree) | 4 – 9 m | [conifers.org](https://conifers.org/pi/Pinus_contorta_contorta.php), [srs.fs.usda.gov](https://www.srs.fs.usda.gov/pubs/misc/ag_654/volume_1/pinus/nigra.htm) |
| Wind-shorn dune oak (*Quercus robur*, stems) | 2.8 – 6 m | [nature.scot](https://www.nature.scot/landscapes-and-habitats/habitat-types/coast-and-seas/coastal-habitats/sand-dunes), `tasks/0814/LOOK.md` |
| Sea buckthorn (*Hippophae rhamnoides*, shrub) | 1 – 2.6 m | [wildlifetrusts.org](https://www.wildlifetrusts.org/node/570) |
| Gorse (*Ulex europaeus*, shrub) | 0.8 – 2 m | [treesandshrubsonline.org](https://treesandshrubsonline.org/articles/ulex/ulex-europaeus/) |
| Marram grass (*Calamagrostis arenaria*, blades) | 0.55 – 1 m | [naturalresourceswales.gov.uk](https://naturalresourceswales.gov.uk/media/r4tawyj5/information-note-marram.pdf) |
| Reed (*Phragmites australis*, blades) | 1.4 – 2.6 m | [rhs.org.uk](https://www.rhs.org.uk/plants/54026/i-phragmites-australis-i/details), [pladias.cz](https://pladias.cz/en/factsheet/default/3702) |
| Stone pine (*Pinus pinea*, umbrella) | 9 – 18 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST472), [rhs.org.uk](https://www.rhs.org.uk/plants/13122/i-pinus-pinea-i/details) |
| Aleppo pine (*Pinus halepensis*, tree) | 7 – 16 m | [rhs.org.uk](https://www.rhs.org.uk/plants/13085/pinus-halepensis/details), [uv.es](https://www.uv.es/jgpausas/pinus-halepensis.html) |
| Holm oak (*Quercus ilex*, tree) | 6 – 15 m | [rhs.org.uk](https://www.rhs.org.uk/plants/14264/quercus-ilex/details), [wikipedia.org](https://en.wikipedia.org/wiki/Quercus_ilex) |
| Mastic (maquis scrub) (*Pistacia lentiscus*, shrub) | 0.8 – 2.4 m | [wikipedia.org](https://en.wikipedia.org/wiki/Pistacia_lentiscus) |
| Lavender and rosemary (*Lavandula*, shrub) | 0.4 – 0.9 m | [rhs.org.uk](https://www.rhs.org.uk/plants/91398/lavandula-angustifolia/details) |
| Japanese cedar (sugi) (*Cryptomeria japonica*, whorls) | 12 – 24 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST217), [woodyplants.cals.cornell.edu](https://woodyplants.cals.cornell.edu/plant/print/79) |
| Japanese black pine (*Pinus thunbergii*, tiers) | 5 – 13 m | [udel.edu](https://www.udel.edu/content/dam/udelImages/canr/factsheets/TreesForDEChart.pdf) |
| Japanese maple (*Acer palmatum*, stems) | 3.5 – 8 m | [dendro.cnre.vt.edu](https://dendro.cnre.vt.edu/dendrology/lab2.cfm?t1=11) |
| Ginkgo (*Ginkgo biloba*, tree) | 9 – 20 m | [rhs.org.uk](https://www.rhs.org.uk/plants/7990/wd/details) |
| Camphor tree (*Cinnamomum camphora*, tree) | 9 – 18 m | [ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST167) |
| Azalea (*Rhododendron*, shrub) | 0.6 – 1.4 m | [rhs.org.uk](https://rhs.org.uk/plants/15290/rhododendron-indicum-(ea)/details) |

Which kinds stand where in the Netherlands: street trees after the
[Bomenstichting's list](https://www.bomenstichting.nl/images/1808pdf/Bomenstraten_Aart_de_Veer_2022.pdf) (lime, beech, hawthorn,
chestnut, oak, maple, willow, birch, elm); pollard willows along wet ground. The shares in `MIXES` are a judgement, not a count.

## Task 0818c – warm, dry and tropical lands

Height = what the app grows, inside the source's height. Crown, bark and leaf numbers: the rows of `core/plant_sets/tropic.py` and
`dry.py`. Looked up 24 Dec 2026, from search results, not every page read in full. Not found there and judged by eye: the kapok's
bark colour and leaflet length, the creosote bush's leaf size. A desert bush's tiny leaves are drawn larger than life (one
drawn leaf stands for a few).

| Plant | Height grown | Source |
| --- | --- | --- |
| Royal palm (*Roystonea regia*, palm) | 11 – 20 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST574), [nparks.gov.sg](https://www.nparks.gov.sg/FloraFaunaWeb/Flora/2/6/2682) |
| Casuarina (beach she-oak) (*Casuarina equisetifolia*, tree) | 10 – 22 m | [wiki.bugwood.org](https://wiki.bugwood.org/Casuarina_equisetifolia), [nparks.gov.sg](https://nparks.gov.sg/florafaunaweb/flora/2/7/2793) |
| Sea grape (*Coccoloba uvifera*, stems) | 3 – 8 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/st175) |
| Sea almond (*Terminalia catappa*, tiers) | 8 – 18 m | [apps.worldagroforestry.org](https://apps.worldagroforestry.org/treedb2/speciesprofile.php/docs/policydocument.pdf?Spid=1616), [nparks.gov.sg](https://www.nparks.gov.sg/florafaunaweb/flora/3/1/3181) |
| Beach naupaka (*Scaevola taccada*, shrub) | 0.9 – 2.6 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/FP538) |
| Bougainvillea (*Bougainvillea glabra*, shrub) | 0.9 – 2.4 m | [en.wikipedia.org](https://en.wikipedia.org/wiki/Bougainvillea_glabra), [rhs.org.uk](https://www.rhs.org.uk/plants/91850/bougainvillea-glabra/details) |
| Hibiscus (*Hibiscus rosa-sinensis*, shrub) | 1.2 – 3 m | [hort.ifas.ufl.edu](https://hort.ifas.ufl.edu/shrubs/HIBROSA.PDF), [plants.ces.ncsu.edu](https://plants.ces.ncsu.edu/plants/all/hibiscus-rosa-sinensis/) |
| Cogon grass (*Imperata cylindrica*, blades) | 0.4 – 1 m | [warcapps.usgs.gov](https://warcapps.usgs.gov/PlantID/Species/Details/623), [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/WG202) |
| Kapok tree (*Ceiba pentandra*, tree) | 22 – 38 m | [en.wikipedia.org](https://en.wikipedia.org/wiki/Ceiba_pentandra), [nparks.gov.sg](https://www.nparks.gov.sg/florafaunaweb/flora/2/7/2797) |
| Meranti (*Shorea leprosula*, tree) | 20 – 34 m | [mybis.gov.my](https://www.mybis.gov.my/art/374), [uses.plantnet-project.org](https://uses.plantnet-project.org/en/Shorea_leprosula_(PROSEA)), [nparks.gov.sg](https://nparks.gov.sg/florafaunaweb/flora/3/1/3124) |
| Fig tree (banyan) (*Ficus benghalensis*, tree) | 13 – 25 m | [nparks.gov.sg](https://www.nparks.gov.sg/florafaunaweb/flora/2/8/2899), [plants.ces.ncsu.edu](https://plants.ces.ncsu.edu/plants/ficus-benghalensis/) |
| Forest fan palm (*Livistona rotundifolia*, palm) | 8 – 18 m | [nparks.gov.sg](https://www.nparks.gov.sg/florafaunaweb/flora/2/6/2653), [hortflora.rbg.vic.gov.au](https://hortflora.rbg.vic.gov.au/taxon/adad5c1c-5340-11e7-b82b-005056b0018f) |
| Banana (*Musa*, palm) | 2.4 – 4.4 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST409), [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/MG040) |
| Tree fern (*Sphaeropteris cooperi*, palm) | 2.5 – 7 m | [vicflora.rbg.vic.gov.au](https://vicflora.rbg.vic.gov.au/flora/taxon/54339fa7-f51d-4f21-ba58-889c43a3388a), [en.wikipedia.org](https://en.wikipedia.org/wiki/Sphaeropteris_cooperi) |
| Heliconia (*Heliconia*, rosette) | 1.2 – 2.6 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/fp249) |
| Rain tree (*Samanea saman*, umbrella) | 12 – 22 m | [nparks.gov.sg](https://www.nparks.gov.sg/florafaunaweb/flora/3/1/3106), [heritagetrees.nparks.gov.sg](https://heritagetrees.nparks.gov.sg/ht-2001-08) |
| Teak (*Tectona grandis*, tree) | 14 – 28 m | [dendro.cnre.vt.edu](https://dendro.cnre.vt.edu/dendrology/syllabus/factsheet.cfm?ID=1104), [en.wikipedia.org](https://en.wikipedia.org/wiki/Teak) |
| Giant bamboo (*Dendrocalamus giganteus*, culms) | 15 – 27 m | [prosea-bamboos.linnaeus.naturalis.nl](https://prosea-bamboos.linnaeus.naturalis.nl/linnaeus_ng/app/views/species/taxon.php?id=95654), [nparks.gov.sg](https://www.nparks.gov.sg/florafaunaweb/flora/6/3/6393) |
| Sugar palm (palmyra) (*Borassus flabellifer*, palm) | 9 – 20 m | [ecocrop.apps.fao.org](https://ecocrop.apps.fao.org/ecocrop/srv/en/cropView?id=3765), [cmch-vellore.edu](https://www.cmch-vellore.edu/wp-content/uploads/sites/14/2023/11/Palmyra-Palm.pdf) |
| Mango (*Mangifera indica*, tree) | 7 – 16 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/st404), [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/MG216) |
| Flame tree (*Delonix regia*, umbrella) | 6 – 12 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST228) |
| Elephant grass (*Cenchrus purpureus*, blades) | 1.6 – 3.2 m | [weeds.brisbane.qld.gov.au](https://weeds.brisbane.qld.gov.au/weeds/elephant-grass), [feedipedia.review.fao.org](https://feedipedia.review.fao.org/node/395) |
| Marula (*Sclerocarya birrea*, tree) | 6 – 13 m | [pza.sanbi.org](https://pza.sanbi.org/node/10927), [apps.worldagroforestry.org](https://apps.worldagroforestry.org/treedb2/speciesprofile.php/docs/policydocument.pdf?Spid=1513) |
| Sickle bush (*Dichrostachys cinerea*, shrub) | 1.2 – 2.5 m | [apps.worldagroforestry.org](https://apps.worldagroforestry.org/treedb2/speciesprofile.php/docs/policydocument.pdf?Spid=675) |
| Date palm (*Phoenix dactylifera*, palm) | 6 – 15 m | [fao.org](https://www.fao.org/4/y4360e/y4360e05.htm), [en.wikipedia.org](https://en.wikipedia.org/wiki/Date_palm) |
| Ghaf (*Prosopis cineraria*, tree) | 4 – 9 m | [feedipedia.review.fao.org](https://feedipedia.review.fao.org/node/261), [ecocrop.apps.fao.org](https://ecocrop.apps.fao.org/ecocrop/srv/en/cropView?id=8947) |
| Tamarisk (athel) (*Tamarix aphylla*, stems) | 3.5 – 10 m | [dendro.cnre.vt.edu](https://dendro.cnre.vt.edu/dendrology/syllabus/factsheet.cfm?ID=579), [landscapeplants.oregonstate.edu](https://landscapeplants.oregonstate.edu/plants/tamarix-aphylla) |
| Desert thorn bush (*Lycium shawii*, shrub) | 0.7 – 2 m | [en.wikipedia.org](https://en.wikipedia.org/wiki/Lycium_shawii), [apps.worldagroforestry.org](https://apps.worldagroforestry.org/treedb2/AFTPDFS/Ziziphus_nummularia.pdf) |
| Palo verde (*Parkinsonia florida*, stems) | 4 – 8 m | [arboretum.arizona.edu](https://arboretum.arizona.edu/totw-parkinsonia-florida), [desertmuseum.org](https://desertmuseum.org/visit/sheets/Parflo.pdf) |
| Desert fan palm (*Washingtonia filifera*, palm) | 7 – 16 m | [ask.ifas.ufl.edu](https://ask.ifas.ufl.edu/publication/ST669), [research.fs.usda.gov](https://research.fs.usda.gov/feis/species-reviews/wasfil) |
| Creosote bush (*Larrea tridentata*, shrub) | 0.7 – 1.9 m | [dendro.cnre.vt.edu](https://dendro.cnre.vt.edu/DENDROLOGY/syllabus/factsheet.cfm?ID=522) |
| River red gum (*Eucalyptus camaldulensis*, tree) | 12 – 26 m | [publish.csiro.au](https://www.publish.csiro.au/samples/euclidsample/html/Eucalyptus_camaldulensis_var._camaldulensis.htm), [en.wikipedia.org](https://en.wikipedia.org/wiki/Eucalyptus_camaldulensis) |
| Ghost gum (*Corymbia aparrerinja*, tree) | 8 – 17 m | [publish.csiro.au](https://www.publish.csiro.au/samples/euclidsample/html/Corymbia_aparrerinja.htm), [en.wikipedia.org](https://en.wikipedia.org/wiki/Corymbia_aparrerinja) |
| Golden wattle (*Acacia pycnantha*, stems) | 3 – 7.5 m | [vicflora.rbg.vic.gov.au](https://vicflora.rbg.vic.gov.au/flora/taxon/20f70d14-0560-467d-a05e-e23eefc93ac6), [anbg.gov.au](https://anbg.gov.au/acacia/species/A-pycnantha.html) |
| Old man saltbush (*Atriplex nummularia*, shrub) | 0.8 – 2.4 m | [vicflora.rbg.vic.gov.au](https://vicflora.rbg.vic.gov.au/flora/taxon/1c3973ea-5147-4b9a-9009-f089bd793e6f) |
| Spinifex hummock (*Triodia*, shrub) | 0.35 – 0.85 m | [parksaustralia.gov.au](https://parksaustralia.gov.au/uluru/discover/nature/plants/spinifex), [anbg.gov.au](https://anbg.gov.au/gnp/interns-2015/triodia-scariosa.html) |
| Plains cottonwood (*Populus deltoides*, tree) | 12 – 25 m | [research.fs.usda.gov](https://research.fs.usda.gov/feis/species-reviews/popdel), [nps.gov](https://www.nps.gov/bica/learn/nature/cottonwood-trees.htm) |
| Sagebrush (*Artemisia tridentata*, shrub) | 0.5 – 1.6 m | [plants.usda.gov](https://plants.usda.gov/DocumentLibrary/plantguide/pdf/pg_artrs2.pdf), [nps.gov](https://www.nps.gov/arch/learn/nature/asteraceae_artemisia_tridentata.htm) |
| Tall prairie grass (*Andropogon gerardii*, blades) | 0.6 – 1.3 m | [plants.usda.gov](https://plants.usda.gov/DocumentLibrary/plantguide/pdf/pg_ange.pdf), [gobotany.nativeplanttrust.org](https://gobotany.nativeplanttrust.org/species/andropogon/gerardii/) |
| Feather grass (*Stipa pennata*, blades) | 0.4 – 0.8 m | [mobot.org](https://mobot.org/MOBOT/research/russia/stipa.shtml), [rhs.org.uk](https://www.rhs.org.uk/plants/69499/stipa-capillata/details) |

## Task 0818c, round 2 – the five kinds from close up (0.5–5 m)

Read in search results on 26 Dec 2026, the pages not read in full. What no source gave is marked *(judged)*.

- **Coconut palm.** Leaf scars 10–20 cm apart, the trunk cracks lengthwise, most at its foot; the foot swells to about 80 cm; 90–120
  leaflets a side, about 100 × 2–5 cm. Kew, Plants of the World Online (powo.science.kew.org, Cocos nucifera, general information) ·
  NParks Flora & Fauna Web 5/6/5618.
- **Date palm.** The cut leaf bases ("boots") stand in a spiral and wear away with age; thorns of 7–10 cm at the foot of a leaf;
  leaflets folded to a V, 20–40 cm. University of Florida IFAS, publication FR314 · NParks 3/4/3414 · FAO y4360e, chapter 5.
- **Umbrella acacia.** Bark rough, fissured, grey to black, the cracks twist round the stem; hooked thorns to 5 mm and straight white
  ones of 1–8 (10) cm; leaflets 0.5–4 mm; pods coiled. FAO Q2934E · University of Arizona Campus Arboretum, Vachellia tortilis ·
  Kew POWO 77132778-1. *A leaflet of 2 mm is not drawn one by one: a triangle is a side leaf with its row of leaflets.*
- **River red gum.** Smooth, mottled white, grey, buff and red, shed in patches; rough slabs at the foot; leaves 8–30 × 0.7–2 cm,
  hanging. CSIRO EUCLID · VicFlora (Royal Botanic Gardens Victoria).
- **Kapok.** Cone-shaped prickles on the trunk, fewer with age; plank buttresses; 5–9 leaflets of 8–16 (20) cm on one stalk.
  NParks 2/7/2797 · World Agroforestry, Ceiba pentandra. *The green breath on the bark, the lichen and the moss are judged.*
- **For all, judged:** 5 in 100 leaves dry, the browned leaf edges, how many leaves and twigs lie on the ground, the dead twigs.
