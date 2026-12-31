# Water on painted steel

I looked at the [metric drawing](https://commons.wikimedia.org/wiki/File:Draft_scale_metric.svg) and these photographs on Commons before making the change.

- [Bulb and scale](https://commons.wikimedia.org/wiki/File:Draft_scale_at_the_ship_bow_%28PIC00110%29.jpg)
- [Midships](https://commons.wikimedia.org/wiki/File:733_how-deep.jpg)
- [Ferry side](https://commons.wikimedia.org/wiki/File:Ahming_%28Rheinf%C3%A4hre_Mary_Roos%29.jpg)
- [Stern at the quay](https://commons.wikimedia.org/wiki/File:Baie_Comeau_at_Jarvis_Slip_06.jpg)
- [Blue bow](https://commons.wikimedia.org/wiki/File:Bow_-_Flickr_-_Stiller_Beobachter.jpg)
- [Dry bulb and boot-top](https://commons.wikimedia.org/wiki/File:Bulbous_bow_container_feeder.jpg)
- [Reflections at the stem](https://commons.wikimedia.org/wiki/File:Draft_marks_on_a_ship%27s_bow%2C_with_reflections.jpg)
- [Older paint and rust](https://commons.wikimedia.org/wiki/File:Estia_Waterline.JPG)
- [Wet forefoot](https://commons.wikimedia.org/wiki/File:GDY-18_-_znaki_zanurzenia_dziobu.jpeg)
- [Water streaming off the bow](https://commons.wikimedia.org/wiki/File:Nord_Independence_bulbous_bow.JPG)

The scale marks are 20 cm apart in the drawing. The straight colour boundaries on the blue and red bows are paint. Rust runs down from fittings. Both stay put. Water leaves a broken reflection very close to the moving surface. Even the spray on the red bulb is concentrated in one place.

## What to build

1. Keep the welded steel, paint, weld ridges, scupper stains and existing boot-top. The fresh film is a surface finish with no modelled thickness. It clings to the paint as the ship rolls. It changes reflection and darkening only.
2. Find contact on the displaced sea triangles, in coordinates fixed to the painted part. A wall and the ship tied up beside it can even share a mesh. Their water histories must stay separate. Watch the moving edge, including the little crests. Use the same rule on concrete and piles.
3. [Van der Meer et al., update of EurOtop, section on steep slopes and vertical walls](https://doi.org/10.9753/icce.v35.structures.40) relates run-up to wave height and slope. The paper's 2% is an exceedance probability. It does **not** give a percentage to add on top of a crest already drawn at the wall. Use 3% of the local wave range as an artistic estimate for the small extra wash requested by the owner. Flat water adds nothing.
4. Fresh water gives a glossy reflection. Leave a weaker dark trace as that film drains. Dry it downwards over a couple of minutes in direct sun, more slowly in shade. Keep the transition soft inside the reach. Use broken drops and narrow downward trails only at actual spray. Times and texture sizes are visual guesses.

## Before the fix

The old shot matches the quay/ship camera, North Sea at Beaufort 5, 25 frames/s. The moored hull belongs to the quay's structure mesh. It got the full 1.9 wall multiplier. The resulting 1.941 m damp height never dried. The sine/cosine envelope and ragged edge could push the top higher. The old truncated sine sum alone differed from the evaluated mesh by 16.6 cm RMS. No heave or roll here.

I cast rays down onto the evaluated water at 40 points on the side, 1 m apart, from frame −499 through 325. For frames 1 through 325 I compared the highest hit over the preceding 500 intervals including now with the upper limit of either wet effect. I used the old node equations for an upright face, including the static noise rendered by Cycles, sampled vertically every 5 mm at the waterline XY. This is shader reach, not a threshold on brightness. At the curved ends the upright probe approximates the plating.

All 13,000 readings were high. Minimum 0.31 m, median 1.07 m, 95th percentile 1.51 m, maximum 2.00 m. At frame 121 and x = 1.5 m the water had just reached 0.883 m above still water but the film could reach 2.88 m. The highest water in the entire sample was 1.369 m.
