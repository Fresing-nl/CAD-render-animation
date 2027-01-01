"""Small plants of the verge and garden, plus yew (1035j). Dimensions are drawing estimates."""
from . import Plant

MATS = {
    "leaf_yew": ("needle", (.012, .032, .012), (.045, .095, .028)),
    "leaf_box": ("leaf", (.024, .061, .009), (.098, .165, .023)),
    "leaf_nettle": ("leaf", (.038, .081, .012), (.12, .21, .033)),
    "petal_cream": ("leaf", (.72, .46, .06), (.93, .91, .78)),
    "petal_scarlet": ("leaf", (.34, .008, .004), (.85, .042, .025)),
}
_HERB = dict(height=.6, radius=.19, stems=5, points=86, twigs=420, twig=(.04, .13),
             per=7, leaf=.065, mat="leaf_nettle", bark="bark_green", feet=.35, middle=.66)
_WIKI = "https://en.wikipedia.org/wiki/"
PLANTS = (
    Plant("hay_tuft", "Flowering meadow grass", "Arrhenatherum elatius", "grass", "blades", (.29, .72),
          dict(height=.49, blades=104, spread=.21, wide=.006, stalks=9, head=1.5, dry=.12),
          leaf="", reach=.49, source=(_WIKI + "Arrhenatherum_elatius",)),
    Plant("straw_tuft", "Dry tussock", "Themeda triandra", "grass", "blades", (.32, .91),
          dict(height=.65, blades=136, spread=.19, wide=.006, lean=.64, stalks=8, dry=.72),
          leaf="", reach=.58, source=(_WIKI + "Themeda_triandra",)),
    Plant("litter", "Dry leaf litter", "Fagus sylvatica (fallen)", "grass", "blades", (.025, .08),
          dict(height=.064, blades=47, spread=.28, wide=.026, lean=1.45, dry=1.),
          leaf="", reach=.39, source=(_WIKI + "Plant_litter",)),
    Plant("yew", "English yew", "Taxus baccata", "conifer", "tree", (4., 13.),
          dict(height=9., radius=3.1, base=.65, form="full", trunk=.31, widest=.36, leaf=.12,
               wide=.32, mat="leaf_yew", bark="bark_red"), leaf="needleleaved", genera=("taxus",),
          source=(_WIKI + "Taxus_baccata",)),
    Plant("box_hedge", "Cut box", "Buxus sempervirens", "bush", "shrub", (.55, .9),
          dict(height=.8, radius=.48, foot=.95, middle=.6, lumpy=.05, feet=.73, mat="leaf_box"),
          genera=("buxus",), source=(_WIKI + "Buxus_sempervirens",)),
    Plant("nettle", "Stinging nettle", "Urtica dioica", "bush", "shrub", (.55, 1.4),
          dict(_HERB, height=1., radius=.32, wide=.68), genera=("urtica",), source=(_WIKI + "Urtica_dioica",)),
    Plant("oxeye", "Oxeye daisy", "Leucanthemum vulgare", "bush", "shrub", (.32, .78),
          dict(_HERB, mat_b="petal_cream", part_b=.23), source=(_WIKI + "Leucanthemum_vulgare",)),
    Plant("poppy", "Field poppy", "Papaver rhoeas", "bush", "shrub", (.35, .76),
          dict(_HERB, mat_b="petal_scarlet", part_b=.16), source=(_WIKI + "Papaver_rhoeas",)),
)

# Distances beyond the individual leaf use the shared 0818 ways. In the close
# window green_close grows these same plants down to the stalks and fruit.
MATS.update({
    "leaf_holly": ("leaf", (.009, .032, .008), (.061, .138, .023)),
    "leaf_laurel": ("leaf", (.011, .044, .014), (.089, .171, .038)),
    "leaf_ivy": ("leaf", (.008, .026, .012), (.042, .109, .032)),
    "leaf_fallen": ("skin", (.052, .017, .004), (.35, .154, .032)),
    "moss_tip": ("skin", (.018, .041, .004), (.148, .214, .028)),
    "wood_break": ("skin", (.146, .071, .024), (.52, .31, .12)),
    "seed_husk": ("skin", (.13, .073, .021), (.48, .35, .119)),
    "flower_disk": ("skin", (.68, .21, .003), (.99, .66, .006)),
    "flower_eye": ("skin", (.007, .004, .011), (.042, .016, .027)),
    "fruit_holly": ("skin", (.27, .001, .001), (.74, .017, .003)),
    "fruit_bramble": ("skin", (.009, .002, .005), (.125, .007, .012)),
})
PLANTS += (
    Plant("holly", "Holly", "Ilex aquifolium", "bush", "shrub", (1., 4.),
          dict(height=2., radius=1., leaf=.062, mat="leaf_holly"),
          genera=("ilex",), source=(_WIKI+"Ilex_aquifolium",)),
    Plant("laurel", "Cherry laurel", "Prunus laurocerasus", "bush", "shrub", (1., 3.),
          dict(height=2., radius=1.1, leaf=.105, wide=.39, mat="leaf_laurel"),
          species=("prunus laurocerasus",), source=(_WIKI+"Prunus_laurocerasus",)),
    Plant("ivy", "Ivy", "Hedera helix", "bush", "shrub", (.23, 1.4),
          dict(height=.7, radius=.48, leaf=.14, wide=.92, mat="leaf_ivy"),
          genera=("hedera",), source=(_WIKI+"Hedera_helix",)),
    Plant("fern", "Male fern", "Dryopteris filix-mas", "bush", "shrub", (.32, .94),
          dict(height=.65, radius=.52, leaf=.15, wide=.19, mat="leaf_fern"),
          genera=("dryopteris",), source=(_WIKI+"Dryopteris_filix-mas",)),
    Plant("moss_mat", "Woodland moss", "Hypnum cupressiforme", "grass", "blades", (.04, .11),
          dict(height=.085, spread=.19, blades=89), leaf="", reach=.26, source=(_WIKI+"Moss",)),
    Plant("fallen_limb", "Fallen branch", "Quercus robur (dead wood)", "grass", "blades", (.12, .29),
          dict(height=.19, spread=.37, wide=.05, blades=9, dry=1.), leaf="", reach=.9,
          source=(_WIKI+"Coarse_woody_debris",)),
    Plant("mown", "Mown lawn", "Lolium perenne", "grass", "blades", (.045, .095),
          dict(height=.085, spread=.18, blades=86), leaf="", reach=.25, source=(_WIKI+"Lolium_perenne",)),
    Plant("trodden", "Trodden grass", "Poa annua", "grass", "blades", (.024, .053),
          dict(height=.043, spread=.17, lean=1.6, blades=64), leaf="", reach=.29, source=(_WIKI+"Poa_annua",)),
)
