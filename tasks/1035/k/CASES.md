# 1035k · 25 invented trouble cases

See [the checks](../../../tests/test_real_parts.py). All numbers are local to the example.

| # | What the map says | What to keep |
| --- | --- | --- |
| 1 | No height on the wing | Use the outline height, mark the guess |
| 2 | Two levels under a pitched roof | Six metres of wall plus the roof |
| 3 | Five levels starting at level two | Three storeys on the lower two |
| 4 | Height in feet, including a single prime | Convert at 0.3048 m per foot |
| 5 | Feet and inches with straight or typographic marks | 10 feet 6 inches gives 3.2004 m |
| 6 | Inches alone | 120 inches gives 3.048 m |
| 7 | Decimal comma with metres | 3,5 m gives 3.5 m |
| 8 | Two answers separated by punctuation | Ignore the whole value |
| 9 | Negative height | Mark it and fall back |
| 10 | NaN, infinity or an extreme exponent | No non-finite coordinate |
| 11 | A height above 1,200 m | Ignore it |
| 12 | Metres followed by inches | Ignore the conflicting units |
| 13 | Height on the wrong part, lower than its own base | Leave the inverted part out by name |
| 14 | Empty ring or a corner at NaN | Leave it out by name |
| 15 | Zero-height building part | No degenerate solid |
| 16 | A part wholly outside | Name it and keep the outline |
| 17 | A tower partly outside | Cut at the site edge |
| 18 | A tower through a hall | Cut out the common volume once |
| 19 | A through-tower leaving two isolated patches | Fill both patches from the outline |
| 20 | A 1 cm slit between wings | Join the slit to a wing |
| 21 | A roof over a yard | Leave the hole all the way through |
| 22 | A ridge that would peak outside an L | Keep the declared peak on the actual plan |
| 23 | A drum over a missing support | At 6 m the outline carries it, at 7 m name the unsupported part |
| 24 | A missing relation member and a nearby unrelated part | Name the missing one, ignore the unrelated one |
| 25 | 900 coincident parts of a tower | Keep the tallest once and account for all 899 others |
