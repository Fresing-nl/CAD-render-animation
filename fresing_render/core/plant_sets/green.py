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
