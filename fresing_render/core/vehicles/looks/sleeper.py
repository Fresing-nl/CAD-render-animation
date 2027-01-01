"""Dyed upholstery and blackout cloth for the Full sleeper (1017b3)."""
LOOKS = {
    "bunk_slate": ((.075, .085, .092), .86, 0, 0, .35),
    "bunk_blue": ((.035, .090, .155), .80, 0, 0, .3),
    "bunk_wine": ((.205, .029, .028), .49, 0, .12, .4),
    "bunk_ivory": ((.69, .61, .48), .79, 0, 0, .5),
}
GRAIN = {key: (820., .27, .00065) for key in LOOKS}
